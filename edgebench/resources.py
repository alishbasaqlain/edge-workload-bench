"""Best-effort portable resource context. Unavailable readings remain null."""
import threading
import time

try:
    import psutil
except ImportError:
    psutil = None

def context():
    if psutil is None:
        return {"ram_total_bytes":None,"battery_percent":None,"plugged_in":None,"resource_backend":None}
    data = {"ram_total_bytes":None,"battery_percent":None,"plugged_in":None,"resource_backend":"psutil"}
    try:
        data["ram_total_bytes"] = psutil.virtual_memory().total
        battery = psutil.sensors_battery()
        if battery:
            data.update(battery_percent=battery.percent,plugged_in=battery.power_plugged)
    except (OSError, AttributeError, psutil.Error):
        pass
    return data

class SampleResources:
    """Parent RSS and machine-wide available RAM, sampled at 50ms; not peak guarantees."""
    def __init__(self):
        self.stop = threading.Event()
        self.thread = None
        self.peak = self.minimum = None

    def sample(self):
        if psutil is None:
            return
        try:
            rss = psutil.Process().memory_info().rss
            avail = psutil.virtual_memory().available
            self.peak = rss if self.peak is None else max(self.peak,rss)
            self.minimum = avail if self.minimum is None else min(self.minimum,avail)
        except (OSError, psutil.Error):
            return

    def _loop(self):
        while not self.stop.wait(0.05):
            self.sample()

    def __enter__(self):
        if psutil is not None:
            self.sample()
            self.thread=threading.Thread(target=self._loop,daemon=True)
            self.thread.start()
        return self

    def __exit__(self,*args):
        self.stop.set()
        if self.thread is not None:
            self.thread.join()
            self.sample()

    def report(self):
        return {"sampled_parent_peak_rss_bytes":self.peak,
                "sampled_system_min_available_ram_bytes":self.minimum,
                "sample_interval_s":0.05 if psutil is not None else None}
