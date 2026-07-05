"""Helper functions."""
import requests
from pathlib import Path


def get_api_health(api_base):
    try:
        r = requests.get(api_base + "/", timeout=3)
        return r.json() if r.status_code == 200 else None
    except Exception:
        return None


def get_running_emulators(api_base):
    try:
        r = requests.get(api_base + "/list_emulators", timeout=5)
        data = r.json()
        devices_raw = data.get("devices", "")
        running = []
        for line in devices_raw.split("\n"):
            if "emulator-" in line and "device" in line:
                serial = line.split()[0]
                running.append(serial)
        return {"running": running, "all_avds": data.get("avds", [])}
    except Exception:
        return {"running": [], "all_avds": []}


def get_past_runs(reports_dir, limit=10):
    p = Path(reports_dir)
    if not p.exists():
        return []
    runs = [d for d in p.iterdir() if d.is_dir()]
    runs.sort(key=lambda x: x.stat().st_mtime, reverse=True)
    return runs[:limit]


def format_time(seconds):
    if seconds < 60:
        return str(int(seconds)) + "s"
    m = int(seconds // 60)
    s = int(seconds % 60)
    return str(m) + "m " + str(s) + "s"
