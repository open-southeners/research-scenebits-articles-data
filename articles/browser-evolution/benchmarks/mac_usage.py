"""Sample the macOS CPU time and memory footprint of a benchmark browser."""
import ctypes
from statistics import median
from threading import Event, Thread
from time import monotonic

MIB = 1024 ** 2


class RusageV0(ctypes.Structure):
    _fields_ = [("uuid", ctypes.c_uint8 * 16)] + [
        (name, ctypes.c_uint64) for name in (
            "user", "system", "package_wakeups", "interrupt_wakeups", "pageins",
            "wired", "resident", "footprint", "start", "exit",
        )
    ]



class MacUsage:
    def __init__(self, process, browser_name):
        self.lib = ctypes.CDLL(None)
        self.lib.proc_pid_rusage.argtypes = [ctypes.c_int, ctypes.c_int, ctypes.POINTER(RusageV0)]
        self.lib.proc_pid_rusage.restype = ctypes.c_int
        self.lib.proc_listallpids.argtypes = [ctypes.c_void_p, ctypes.c_int]
        self.lib.proc_listallpids.restype = ctypes.c_int
        self.lib.proc_listchildpids.argtypes = [ctypes.c_int, ctypes.c_void_p, ctypes.c_int]
        self.lib.proc_listchildpids.restype = ctypes.c_int
        self.lib.proc_name.argtypes = [ctypes.c_int, ctypes.c_void_p, ctypes.c_uint32]
        self.lib.proc_name.restype = ctypes.c_int
        self.lib.mach_absolute_time.restype = ctypes.c_uint64
        self.responsible = getattr(self.lib, "responsibility_get_pid_responsible_for_pid", None)
        if self.responsible:
            self.responsible.argtypes = [ctypes.c_int]
            self.responsible.restype = ctypes.c_int
        scale = (ctypes.c_uint32 * 2)()
        self.lib.mach_timebase_info(ctypes.byref(scale))
        self.seconds_per_tick = scale[0] / scale[1] / 1e9
        self.process = process
        self.browser_name = browser_name
        self.baseline = {}
        self.latest = {}
        self.samples = []
        self.errors = []
        self.stop_event = Event()
        self.thread = Thread(target=self.loop, daemon=True)
        self.ended = False

    def ids(self, function, *args):
        buffer = (ctypes.c_int * 2048)()
        count = function(*args, buffer, ctypes.sizeof(buffer))
        if count == len(buffer):
            buffer = (ctypes.c_int * 8192)()
            count = function(*args, buffer, ctypes.sizeof(buffer))
        return {pid for pid in buffer[:max(count, 0)] if pid > 0}

    def browser_pids(self):
        members = self.ids(self.lib.proc_listchildpids, self.process)
        if self.browser_name == "safari":
            names = ctypes.create_string_buffer(64)
            safari = set()
            helpers = set()
            for pid in self.ids(self.lib.proc_listallpids):
                if self.lib.proc_name(pid, names, ctypes.sizeof(names)) <= 0:
                    continue
                if names.value == b"Safari":
                    safari.add(pid)
                elif b"WebKit" in names.value or b"Safari" in names.value:
                    helpers.add(pid)
            members |= safari
            if self.responsible:
                members |= {pid for pid in helpers if self.responsible(pid) in safari}
        elif self.browser_name == "servo":
            members.add(self.process)  # Servoshell hosts its own driver.
        queue = list(members)
        while queue:
            children = self.ids(self.lib.proc_listchildpids, queue.pop()) - members
            members.update(children)
            queue.extend(children)
        return members

    def sample(self, initial=False):
        footprint = 0
        rss = 0
        count = 0
        pids = self.browser_pids()
        for pid in pids:
            info = RusageV0()
            if self.lib.proc_pid_rusage(pid, 0, ctypes.byref(info)) != 0:
                continue
            process = (pid, info.start)
            cpu = info.user + info.system
            if process not in self.baseline:
                self.baseline[process] = cpu if initial or info.start < self.started_ticks else 0
            self.latest[process] = cpu
            footprint += info.footprint
            rss += info.resident
            count += 1
        cpu_seconds = sum(max(0, last - self.baseline[pid]) for pid, last in self.latest.items())
        self.samples.append({
            "seconds": round(monotonic() - self.started, 3),
            "cpuSeconds": round(cpu_seconds * self.seconds_per_tick, 5),
            "physicalFootprintMiB": round(footprint / MIB, 2) if count else None,
            "residentMiB": round(rss / MIB, 2) if count else None,
            "sampledProcesses": count,
            "identifiedProcesses": len(pids),
        })

    def safe_sample(self, initial=False):
        try:
            self.sample(initial)
        except (OSError, ValueError) as error:
            self.errors.append(str(error))

    def loop(self):
        while not self.stop_event.wait(1):
            self.safe_sample()

    def start(self):
        self.started = monotonic()
        self.started_ticks = self.lib.mach_absolute_time()
        self.safe_sample(initial=True)
        self.thread.start()

    def finish(self):
        if not self.ended:
            self.stop_event.set()
            self.thread.join()
            self.safe_sample()
            self.ended = True
        observations = [sample for sample in self.samples if sample["sampledProcesses"]]
        result = {
            "accounting": "macOS proc_pid_rusage, summed across sampled browser processes",
            "scope": ("Safari and attributed WebKit processes, including existing Safari activity"
                      if self.browser_name == "safari" else "WebDriver browser descendants"),
            "sampleIntervalSeconds": 1,
            "distinctSampledProcesses": len(self.latest),
            "samples": self.samples,
        }
        if self.browser_name == "servo":
            result["scope"] = "Integrated servoshell browser and children"
        if self.browser_name == "safari" and not self.responsible:
            result["scope"] += "; XPC responsibility API unavailable"
        if self.errors:
            result["samplingErrors"] = sorted(set(self.errors))
        if observations:
            sample = observations[-1]
            seconds = self.samples[-1]["seconds"]
            result.update(
                cpuSeconds=sample["cpuSeconds"],
                meanCpuPercent=round(100 * sample["cpuSeconds"] / seconds, 2) if seconds else None,
                peakPhysicalFootprintMiB=max(s["physicalFootprintMiB"] for s in observations),
                medianPhysicalFootprintMiB=median(s["physicalFootprintMiB"] for s in observations),
                peakResidentMiB=max(s["residentMiB"] for s in observations),
            )
        return result
