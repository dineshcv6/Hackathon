"""bootstrap.py - Auto-installs everything before uvicorn starts."""
import json
import os
import subprocess
import sys
from datetime import datetime

ANDROID_HOME = os.path.expanduser("~/Android/Sdk")
CMDLINE_TOOLS_URL = "https://dl.google.com/android/repository/commandlinetools-linux-11076708_latest.zip"

STATUS = {"started_at": datetime.now().isoformat(), "steps": [], "final_status": "unknown"}


def log(msg, level="INFO"):
    ts = datetime.now().strftime("%H:%M:%S")
    print("[" + ts + "] [BOOTSTRAP] [" + level + "] " + msg, flush=True)


def record(step, status, detail=""):
    STATUS["steps"].append({"step": step, "status": status, "detail": detail})


def run_shell(cmd, capture=True, timeout=None):
    try:
        p = subprocess.run(cmd, shell=isinstance(cmd, str),
                           capture_output=capture, text=True, timeout=timeout)
        out = p.stdout.strip() if p.stdout else ""
        err = p.stderr.strip() if p.stderr else ""
        return p.returncode, out, err
    except subprocess.TimeoutExpired:
        return -1, "", "TIMEOUT"


def check_python():
    log("Checking Python...")
    if sys.version_info < (3, 9):
        record("python_version", "FAIL", "too old")
        return False
    v = sys.version.split()[0]
    record("python_version", "OK", v)
    log("Python " + v + " OK")
    return True


def install_python_packages():
    log("Installing Python packages...")
    if not os.path.isfile("requirements.txt"):
        record("python_packages", "FAIL", "missing")
        return False
    rc, out, err = run_shell([sys.executable, "-m", "pip", "install", "-q",
                              "-r", "requirements.txt"], timeout=600)
    if rc != 0:
        record("python_packages", "FAIL", err[:400])
        return False
    record("python_packages", "OK", "installed")
    log("Python packages installed")
    return True


def check_system_packages(specs):
    log("Checking system packages...")
    to_install = []
    for pkg, spec in specs.items():
        cmd = spec.get("check_cmd", "dpkg -s " + pkg)
        rc, out, err = run_shell(cmd, timeout=15)
        combined = (out + err) if spec.get("check_stderr") else out
        if rc == 0 or combined.strip():
            log("  " + pkg + ": present")
            record("system:" + pkg, "OK", "present")
        else:
            log("  " + pkg + ": MISSING")
            to_install.append(pkg)
    if not to_install:
        return True
    log("Installing: " + " ".join(to_install) + " (may prompt sudo)")
    apt_cmd = "sudo apt-get update -y && sudo apt-get install -y " + " ".join(to_install)
    rc, _, err = run_shell(apt_cmd, timeout=600, capture=False)
    if rc != 0:
        for pkg in to_install:
            record("system:" + pkg, "FAIL", "apt install failed")
        return False
    for pkg in to_install:
        record("system:" + pkg, "INSTALLED", "via apt")
    return True


def install_npm_globals(specs):
    log("Checking npm packages...")
    for pkg, spec in specs.items():
        rc, out, err = run_shell(spec["check_cmd"], timeout=30)
        if rc == 0 and out:
            log("  " + pkg + ": " + out.splitlines()[0])
            record("npm:" + pkg, "OK", out.splitlines()[0])
        else:
            log("  " + pkg + ": installing...")
            rc2, _, err2 = run_shell("sudo " + spec["install_cmd"], timeout=600, capture=False)
            if rc2 == 0:
                record("npm:" + pkg, "INSTALLED", spec["install_cmd"])
            else:
                record("npm:" + pkg, "FAIL", err2[:300])
                return False
    return True


def install_appium_drivers(specs):
    log("Checking Appium drivers...")
    for driver, spec in specs.items():
        rc, _, _ = run_shell(spec["check_cmd"], timeout=30)
        if rc == 0:
            log("  " + driver + ": present")
            record("appium_driver:" + driver, "OK", "present")
        else:
            log("  " + driver + ": installing...")
            rc2, _, err2 = run_shell(spec["install_cmd"], timeout=300, capture=False)
            if rc2 == 0:
                record("appium_driver:" + driver, "INSTALLED", "installed")
            else:
                record("appium_driver:" + driver, "FAIL", err2[:300])
                return False
    return True


def install_android_sdk(packages):
    log("Checking Android SDK...")
    cmdline_bin = ANDROID_HOME + "/cmdline-tools/latest/bin"
    sdkmanager = cmdline_bin + "/sdkmanager"
    if not os.path.isfile(sdkmanager):
        log("Downloading cmdline-tools...")
        os.makedirs(ANDROID_HOME + "/cmdline-tools", exist_ok=True)
        cmd = ("cd /tmp && wget -q " + CMDLINE_TOOLS_URL + " -O ct.zip && "
               "unzip -q -o ct.zip -d " + ANDROID_HOME + "/cmdline-tools && "
               "mv " + ANDROID_HOME + "/cmdline-tools/cmdline-tools "
               + ANDROID_HOME + "/cmdline-tools/latest && rm -f /tmp/ct.zip")
        rc, _, err = run_shell(cmd, timeout=300)
        if rc != 0:
            record("android_cmdline_tools", "FAIL", err[:300])
            return False
        record("android_cmdline_tools", "INSTALLED", "downloaded")
    else:
        record("android_cmdline_tools", "OK", "present")
    log("Accepting SDK licenses...")
    run_shell("yes | " + sdkmanager + " --sdk_root=" + ANDROID_HOME + " --licenses", timeout=120)
    for pkg in packages:
        log("  Installing " + pkg + "...")
        install_cmd = sdkmanager + ' --sdk_root=' + ANDROID_HOME + ' "' + pkg + '"'
        rc, _, err = run_shell(install_cmd, timeout=1800, capture=False)
        if rc == 0:
            record("android_sdk:" + pkg, "OK", "installed")
        else:
            record("android_sdk:" + pkg, "FAIL", err[:300] if err else "unknown")
            return False
    return True


def check_env_file():
    log("Checking .env...")
    if not os.path.isfile(".env"):
        record("env_file", "WARN", ".env missing")
        return True
    try:
        from dotenv import load_dotenv
        load_dotenv()
    except ImportError:
        record("env_file", "WARN", "dotenv not available yet")
        return True
    missing = []
    for key in ("AZURE_OPENAI_API_KEY", "AZURE_OPENAI_ENDPOINT"):
        if not os.getenv(key):
            missing.append(key)
    if missing:
        record("env_file", "WARN", "missing: " + str(missing))
    else:
        record("env_file", "OK", ".env valid")
    return True


def bootstrap():
    log("=" * 60)
    log("STARTING BOOTSTRAP")
    log("=" * 60)
    if not check_python():
        STATUS["final_status"] = "FAIL"
        return STATUS
    if not install_python_packages():
        STATUS["final_status"] = "FAIL"
        return STATUS
    if not os.path.isfile("system_requirements.json"):
        record("system_reqs", "FAIL", "missing")
        STATUS["final_status"] = "FAIL"
        return STATUS
    with open("system_requirements.json") as f:
        reqs = json.load(f)
    check_system_packages(reqs.get("system_packages", {}))
    install_npm_globals(reqs.get("npm_packages_global", {}))
    install_appium_drivers(reqs.get("appium_drivers", {}))
    install_android_sdk(reqs.get("android_sdk_packages", []))
    check_env_file()
    with open("/tmp/bootstrap_status.json", "w") as f:
        json.dump(STATUS, f, indent=2)
    fails = [s for s in STATUS["steps"] if s["status"] == "FAIL"]
    if fails:
        STATUS["final_status"] = "PARTIAL"
        log("BOOTSTRAP with " + str(len(fails)) + " FAILURES", "WARN")
    else:
        STATUS["final_status"] = "OK"
        log("BOOTSTRAP COMPLETED SUCCESSFULLY")
    log("=" * 60)
    with open("/tmp/bootstrap_status.json", "w") as f:
        json.dump(STATUS, f, indent=2)
    return STATUS


if __name__ == "__main__":
    r = bootstrap()
    sys.exit(0 if r["final_status"] != "FAIL" else 1)
