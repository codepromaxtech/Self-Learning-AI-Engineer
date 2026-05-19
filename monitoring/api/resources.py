import time
import psutil
from fastapi import APIRouter

router = APIRouter(prefix="/api/resources", tags=["resources"])

_net_baseline = None


def _get_net_io():
    global _net_baseline
    counters = psutil.net_io_counters()
    now = time.time()
    if _net_baseline is None:
        _net_baseline = (now, counters)
        return {"rx_bps": 0, "tx_bps": 0}
    prev_time, prev = _net_baseline
    elapsed = now - prev_time or 1
    rx = (counters.bytes_recv - prev.bytes_recv) / elapsed
    tx = (counters.bytes_sent - prev.bytes_sent) / elapsed
    _net_baseline = (now, counters)
    return {"rx_bps": round(rx), "tx_bps": round(tx)}


def _fmt_bytes(b: int) -> str:
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if b < 1024:
            return f"{b:.1f} {unit}"
        b /= 1024
    return f"{b:.1f} PB"


@router.get("/snapshot")
async def resource_snapshot():
    cpu_pct = psutil.cpu_percent(interval=0.2)
    cpu_freq = psutil.cpu_freq()
    per_cpu = psutil.cpu_percent(percpu=True)

    mem = psutil.virtual_memory()
    swap = psutil.swap_memory()

    disk = psutil.disk_usage("/")
    disk_io = psutil.disk_io_counters()

    net = _get_net_io()
    net_counters = psutil.net_io_counters()

    load = psutil.getloadavg()
    boot_time = psutil.boot_time()
    uptime_s = int(time.time() - boot_time)
    uptime = f"{uptime_s // 86400}d {(uptime_s % 86400) // 3600}h {(uptime_s % 3600) // 60}m"

    procs = list(psutil.process_iter(["pid", "name", "cpu_percent", "memory_percent", "status"]))
    top_procs = sorted(
        [{"pid": p.info["pid"], "name": p.info["name"], "cpu": round(p.info["cpu_percent"] or 0, 1), "mem": round(p.info["memory_percent"] or 0, 1)} for p in procs],
        key=lambda x: x["cpu"],
        reverse=True,
    )[:8]

    return {
        "cpu": {
            "percent": cpu_pct,
            "per_core": per_cpu,
            "cores_logical": psutil.cpu_count(),
            "cores_physical": psutil.cpu_count(logical=False),
            "freq_mhz": round(cpu_freq.current) if cpu_freq else 0,
            "freq_max_mhz": round(cpu_freq.max) if cpu_freq else 0,
            "load_1m": round(load[0], 2),
            "load_5m": round(load[1], 2),
            "load_15m": round(load[2], 2),
        },
        "memory": {
            "total": mem.total,
            "used": mem.used,
            "available": mem.available,
            "percent": mem.percent,
            "total_fmt": _fmt_bytes(mem.total),
            "used_fmt": _fmt_bytes(mem.used),
            "available_fmt": _fmt_bytes(mem.available),
        },
        "swap": {
            "total": swap.total,
            "used": swap.used,
            "percent": swap.percent,
            "total_fmt": _fmt_bytes(swap.total),
            "used_fmt": _fmt_bytes(swap.used),
        },
        "disk": {
            "total": disk.total,
            "used": disk.used,
            "free": disk.free,
            "percent": disk.percent,
            "total_fmt": _fmt_bytes(disk.total),
            "used_fmt": _fmt_bytes(disk.used),
            "free_fmt": _fmt_bytes(disk.free),
            "read_bytes": disk_io.read_bytes if disk_io else 0,
            "write_bytes": disk_io.write_bytes if disk_io else 0,
        },
        "network": {
            "rx_bps": net["rx_bps"],
            "tx_bps": net["tx_bps"],
            "rx_bps_fmt": _fmt_bytes(net["rx_bps"]) + "/s",
            "tx_bps_fmt": _fmt_bytes(net["tx_bps"]) + "/s",
            "total_rx": _fmt_bytes(net_counters.bytes_recv),
            "total_tx": _fmt_bytes(net_counters.bytes_sent),
        },
        "system": {
            "uptime": uptime,
            "uptime_seconds": uptime_s,
            "process_count": len(procs),
            "top_processes": top_procs,
        },
        "ollama": {
            "model": "qwen2.5-coder:7b",
            "url": "http://localhost:11434",
        },
    }
