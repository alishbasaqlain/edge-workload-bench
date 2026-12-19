"""Record measured external energy without inferring watts from software counters."""
import math

def record_meter(report: dict, initial_wh: float, final_wh: float, instrument: str) -> dict:
    if not all(math.isfinite(x) and x>=0 for x in (initial_wh,final_wh)) or final_wh<=initial_wh:
        raise ValueError("meter readings must be finite and final must exceed initial")
    if not instrument.strip() or len(instrument)>120:
        raise ValueError("provide a non-sensitive meter model/instrument label")
    system=report["system"]
    if system.get("energy_j") is not None:
        raise ValueError("report already contains an energy reading")
    system.update(energy_j=(final_wh-initial_wh)*3600,
                  energy_reason="user-recorded external meter readings; not independently verified",
                  energy_scope="entire measured session at wall outlet",
                  external_meter={"instrument":instrument,"initial_wh":initial_wh,"final_wh":final_wh})
    return report
