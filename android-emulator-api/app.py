"""Android Emulator + AI Automation API v10.0"""
import os
import subprocess
import time
import json
import datetime as dt
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Optional, List
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from dotenv import load_dotenv

load_dotenv()

DEFAULT_API_LEVEL = 33
DEFAULT_IMAGE_VARIANT = "google_apis"
DEFAULT_ARCH = "x86_64"
DEFAULT_HEADLESS = False
DEFAULT_BOOT_TIMEOUT = 300
DEFAULT_SETTLE_SECONDS = 15
DEFAULT_STARTING_PORT = 5554
PORT_INCREMENT = 2

APP_NAME_MAP = {
    "youtube": "com.google.android.youtube",
    "chrome": "com.android.chrome",
    "browser": "com.android.chrome",
    "gmail": "com.google.android.gm",
    "maps": "com.google.android.apps.maps",
    "calculator": "com.google.android.calculator",
    "settings": "com.android.settings",
    "photos": "com.google.android.apps.photos",
    "search": "com.google.android.googlequicksearchbox",
    "messages": "com.google.android.apps.messaging",
    "clock": "com.google.android.deskclock",
}

ANDROID_HOME = os.path.expanduser("~/Android/Sdk")
CMDLINE_BIN = ANDROID_HOME + "/cmdline-tools/latest/bin"
PLATFORM_TOOLS = ANDROID_HOME + "/platform-tools"
EMULATOR_BIN = ANDROID_HOME + "/emulator"
AVD_DIR = os.path.expanduser("~/.android/avd")
REPORTS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "automation_reports")
os.makedirs(REPORTS_DIR, exist_ok=True)

ENV = os.environ.copy()
ENV["ANDROID_HOME"] = ANDROID_HOME
ENV["ANDROID_SDK_ROOT"] = ANDROID_HOME
ENV["PATH"] = CMDLINE_BIN + ":" + PLATFORM_TOOLS + ":" + EMULATOR_BIN + ":" + ENV.get("PATH", "")

AVDMANAGER = CMDLINE_BIN + "/avdmanager"
ADB = PLATFORM_TOOLS + "/adb"
EMULATOR = EMULATOR_BIN + "/emulator"

app = FastAPI(title="Android Emulator + AI Automation API", version="10.0")


def log(avd_name, step, msg):
    ts = datetime.now().strftime("%H:%M:%S")
    print("[" + ts + "] [" + avd_name + "] [" + step + "] " + msg, flush=True)


def run(cmd, timeout=120):
    try:
        p = subprocess.run(cmd, shell=isinstance(cmd, str),
                           capture_output=True, text=True, timeout=timeout, env=ENV)
        return p.returncode, p.stdout.strip(), p.stderr.strip()
    except subprocess.TimeoutExpired as e:
        return -1, "", "Timeout: " + str(e)


def avd_exists(name):
    rc, out, _ = run([AVDMANAGER, "list", "avd"])
    if rc != 0:
        return False
    return any(("Name: " + name) in line for line in out.splitlines())


def is_running(serial):
    rc, out, _ = run([ADB, "devices"])
    if rc != 0:
        return False
    for line in out.splitlines()[1:]:
        if line.startswith(serial) and "device" in line:
            return True
    return False


def boot_completed(serial):
    rc, out, _ = run([ADB, "-s", serial, "shell", "getprop", "sys.boot_completed"])
    return rc == 0 and out.strip() == "1"


def _patch_config(name, ram_mb=None, storage_mb=None):
    cfg = os.path.join(AVD_DIR, name + ".avd", "config.ini")
    if not os.path.isfile(cfg):
        return False, "no config"
    with open(cfg) as f:
        lines = f.readlines()
    patches = {}
    if ram_mb:
        patches["hw.ramSize"] = str(ram_mb)
    if storage_mb:
        patches["disk.dataPartition.size"] = str(storage_mb) + "MB"
    if not patches:
        return True, {}
    keys_seen = set()
    new_lines = []
    for line in lines:
        if "=" in line:
            k = line.split("=", 1)[0].strip()
            if k in patches:
                new_lines.append(k + "=" + patches[k] + "\n")
                keys_seen.add(k)
                continue
        new_lines.append(line)
    for k, v in patches.items():
        if k not in keys_seen:
            new_lines.append(k + "=" + v + "\n")
    with open(cfg, "w") as f:
        f.writelines(new_lines)
    return True, patches


def _create_avd(name, device, ram_mb=None, storage_mb=None):
    if avd_exists(name):
        return True, {"status": "exists"}
    pkg = "system-images;android-" + str(DEFAULT_API_LEVEL) + ";" + DEFAULT_IMAGE_VARIANT + ";" + DEFAULT_ARCH
    cmd = 'echo "no" | ' + AVDMANAGER + ' create avd -n ' + name + ' -k "' + pkg + '" -d "' + device + '" --force'
    rc, out, err = run(cmd, timeout=180)
    if rc != 0:
        return False, {"status": "failed", "error": err or out}
    _patch_config(name, ram_mb, storage_mb)
    return True, {"status": "created"}


def _start_avd(name, port):
    serial = "emulator-" + str(port)
    if is_running(serial) and boot_completed(serial):
        return True, serial, 0.0
    if not is_running(serial):
        lf = open("/tmp/emulator_" + name + ".log", "w")
        args = [EMULATOR, "-avd", name, "-port", str(port),
                "-gpu", "swiftshader_indirect",
                "-no-audio", "-no-boot-anim", "-no-snapshot"]
        if DEFAULT_HEADLESS:
            args.append("-no-window")
        env = ENV.copy()
        for v in ("DISPLAY", "XAUTHORITY", "WAYLAND_DISPLAY", "XDG_RUNTIME_DIR"):
            if v in os.environ:
                env[v] = os.environ[v]
        subprocess.Popen(args, env=env, stdout=lf, stderr=lf, start_new_session=True)
    start = time.time()
    while time.time() - start < DEFAULT_BOOT_TIMEOUT:
        if is_running(serial) and boot_completed(serial):
            return True, serial, round(time.time() - start, 1)
        time.sleep(3)
    return False, serial, -1


def _wait_for_pm(serial, timeout=60):
    start = time.time()
    while time.time() - start < timeout:
        rc, out, _ = run([ADB, "-s", serial, "shell", "pm", "path", "android"], timeout=10)
        if rc == 0 and "package:" in out:
            return True, round(time.time() - start, 1)
        time.sleep(2)
    return False, -1


def _stop_avd(serial):
    if not is_running(serial):
        return True, "not running"
    rc, out, err = run([ADB, "-s", serial, "emu", "kill"], timeout=20)
    time.sleep(3)
    return (not is_running(serial)), "rc=" + str(rc)


def _get_foreground(serial):
    cmd = "dumpsys activity activities | grep -E 'topResumedActivity|mResumedActivity|mCurrentFocus' | head -5"
    rc, out, _ = run([ADB, "-s", serial, "shell", cmd], timeout=20)
    if rc != 0:
        return None, None, out
    for line in out.splitlines():
        for tok in line.split():
            if "/" in tok and "." in tok:
                tok = tok.strip("{}").rstrip(",")
                pl = tok.split("/")
                if len(pl) == 2 and pl[0] and pl[1]:
                    return pl[0], pl[1], out
    return None, None, out


def _screenshot(serial, save_as):
    os.makedirs(os.path.dirname(save_as) or "/tmp", exist_ok=True)
    with open(save_as, "wb") as f:
        p = subprocess.run([ADB, "-s", serial, "exec-out", "screencap", "-p"],
                           stdout=f, stderr=subprocess.PIPE, env=ENV, timeout=30)
    size = os.path.getsize(save_as)
    if size < 1000 or p.returncode != 0:
        raise RuntimeError("Screenshot failed size=" + str(size))
    return save_as, size


def _package_installed(serial, package_name):
    rc, out, _ = run([ADB, "-s", serial, "shell", "pm", "list", "packages"], timeout=30)
    return rc == 0 and ("package:" + package_name) in out


def _resolve_app_name(app_input):
    if "." in app_input:
        return app_input
    key = app_input.lower().strip().replace(" ", "_").replace("-", "_")
    return APP_NAME_MAP.get(key, app_input)


class EmulatorSpec(BaseModel):
    avd_name: str
    device: str
    ram_mb: int
    storage_mb: int


class LaunchAppReq(BaseModel):
    emulators: List[EmulatorSpec]
    app: str = Field("chrome")


class AutomationReq(BaseModel):
    emulators: List[EmulatorSpec]
    launch_app: Optional[str] = Field(None, description="Optional")
    task: str


@app.get("/")
def health():
    return {"status": "ok", "version": "10.0",
            "sdk_installed": os.path.isdir(PLATFORM_TOOLS)}


@app.get("/system_check")
def system_check():
    try:
        with open("/tmp/bootstrap_status.json") as f:
            return json.load(f)
    except FileNotFoundError:
        return {"error": "run.sh did not run bootstrap.py"}


@app.get("/app_name_map")
def app_name_map():
    return APP_NAME_MAP


@app.get("/list_emulators")
def list_emulators():
    rc, avds, _ = run([AVDMANAGER, "list", "avd", "-c"])
    rc2, devs, _ = run([ADB, "devices"])
    return {"avds": avds.splitlines() if rc == 0 else [],
            "devices": devs if rc2 == 0 else ""}




def _boot_only_lifecycle(emu, port):
    """Just boot emulator without launching an app - AI handles app launching."""
    steps = []
    serial = "emulator-" + str(port)
    started = time.time()
    NAME = emu.avd_name

    def add(name, ok, detail):
        st = "PASS" if ok else "FAIL"
        log(NAME, name, st + " - " + str(detail))
        steps.append({"step": name, "status": st, "detail": str(detail)})
        return ok

    def finish(failed=None):
        return {
            "avd_name": emu.avd_name,
            "device": emu.device,
            "ram_mb": emu.ram_mb,
            "storage_mb": emu.storage_mb,
            "port": port,
            "app_requested": "(AI decides)",
            "resolved_package": "",
            "overall": "PASS" if failed is None else "FAIL",
            "failed_step": failed,
            "steps": steps,
            "screenshot_path": None,
            "serial": serial,
            "total_time_sec": round(time.time() - started, 1),
        }

    log(NAME, "START", "port=" + str(port) + " boot-only mode")

    if not add("1_sdk", os.path.isdir(PLATFORM_TOOLS), "sdk"):
        return finish("1_sdk")

    ok, d = _create_avd(emu.avd_name, emu.device, emu.ram_mb, emu.storage_mb)
    if not add("2_avd", ok, str(d)):
        return finish("2_avd")

    ok, ser, boot = _start_avd(emu.avd_name, port)
    serial = ser
    if not add("3_start", ok, "boot=" + str(boot) + "s"):
        return finish("3_start")

    if not add("4_healthy", is_running(serial) and boot_completed(serial), "ok"):
        return finish("4_healthy")

    time.sleep(DEFAULT_SETTLE_SECONDS)
    ok, wt = _wait_for_pm(serial)
    if not add("5_settle", ok, "pm=" + str(wt) + "s"):
        return finish("5_settle")

    # Extra warmup for boot-only mode - wait for Home screen to be fully ready
    log(NAME, "6_warmup", "extra warmup - waiting for launcher to be interactive")
    time.sleep(10)
    # Dismiss any lingering ANR/system dialogs (best effort, don't crash on failure)
    adb_path = os.path.expanduser("~/Android/Sdk/platform-tools/adb")
    try:
        subprocess.run([adb_path, "-s", serial, "shell",
                        "am", "broadcast", "-a", "android.intent.action.CLOSE_SYSTEM_DIALOGS"],
                       capture_output=True, timeout=20)
    except Exception as e:
        log(NAME, "6_warmup", "close-dialogs skipped: " + str(e)[:60])
    # Go home to ensure clean state (best effort)
    try:
        subprocess.run([adb_path, "-s", serial, "shell", "input", "keyevent", "KEYCODE_HOME"],
                       capture_output=True, timeout=20)
    except Exception as e:
        log(NAME, "6_warmup", "home key skipped: " + str(e)[:60])
    time.sleep(3)
    add("6_warmup", True, "ready")

    return finish(None)


def _launch_app_lifecycle(emu, port, package_name, friendly_name, cleanup):
    steps = []
    serial = "emulator-" + str(port)
    started = time.time()
    NAME = emu.avd_name

    def add(name, ok, detail):
        st = "PASS" if ok else "FAIL"
        log(NAME, name, st + " - " + str(detail))
        steps.append({"step": name, "status": st, "detail": str(detail)})
        return ok

    def finish(failed=None, shot=None):
        return {"avd_name": emu.avd_name, "device": emu.device,
                "ram_mb": emu.ram_mb, "storage_mb": emu.storage_mb,
                "port": port, "app_requested": friendly_name,
                "resolved_package": package_name,
                "overall": "PASS" if failed is None else "FAIL",
                "failed_step": failed, "steps": steps,
                "screenshot_path": shot, "serial": serial,
                "total_time_sec": round(time.time() - started, 1)}

    log(NAME, "START", "port=" + str(port) + " app=" + friendly_name)
    if not add("1_sdk", os.path.isdir(PLATFORM_TOOLS), "sdk"):
        return finish("1_sdk")
    ok, d = _create_avd(emu.avd_name, emu.device, emu.ram_mb, emu.storage_mb)
    if not add("2_avd", ok, str(d)):
        return finish("2_avd")
    ok, ser, boot = _start_avd(emu.avd_name, port)
    serial = ser
    if not add("3_start", ok, "boot=" + str(boot) + "s"):
        return finish("3_start")
    if not add("4_healthy", is_running(serial) and boot_completed(serial), "ok"):
        return finish("4_healthy")
    time.sleep(DEFAULT_SETTLE_SECONDS)
    ok, wt = _wait_for_pm(serial)
    if not add("5_settle", ok, "pm=" + str(wt) + "s"):
        return finish("5_settle")
    if not add("6_installed", _package_installed(serial, package_name), package_name):
        return finish("6_installed")
    cmd = [ADB, "-s", serial, "shell", "monkey", "-p", package_name,
           "-c", "android.intent.category.LAUNCHER", "1"]
    rc, out, err = run(cmd, timeout=60)
    if not add("7_launch", rc == 0, "rc=" + str(rc)):
        return finish("7_launch")
    time.sleep(5)
    fg_pkg, _, raw = _get_foreground(serial)
    fg_ok = (fg_pkg and package_name in fg_pkg) or (package_name in (raw or ""))
    if not add("8_foreground", fg_ok, "fg=" + str(fg_pkg)):
        return finish("8_foreground")
    shot = None
    try:
        shot, _ = _screenshot(serial, "/tmp/flow_" + emu.avd_name + ".png")
        add("9_shot", True, shot)
    except Exception as e:
        add("9_shot", False, str(e))
    if cleanup:
        os_ok, ds = _stop_avd(serial)
        add("10_stop", os_ok, ds)
    else:
        add("10_stop", True, "kept alive")
    return finish(None, shot)


@app.post("/launch_app")
def launch_app(req: LaunchAppReq):
    package_name = _resolve_app_name(req.app)
    ports = [(e, DEFAULT_STARTING_PORT + i * PORT_INCREMENT)
             for i, e in enumerate(req.emulators)]
    results = []
    with ThreadPoolExecutor(max_workers=max(1, len(ports))) as pool:
        futures = {}
        for emu, port in ports:
            f = pool.submit(_launch_app_lifecycle, emu, port, package_name, req.app, True)
            futures[f] = emu.avd_name
        for f in as_completed(futures):
            results.append(f.result())
    passed = sum(1 for r in results if r["overall"] == "PASS")
    return {"overall": "PASS" if passed == len(results) else "FAIL",
            "passed": passed, "failed": len(results) - passed,
            "app_requested": req.app, "resolved_package": package_name,
            "results": results}


@app.post("/run_automation")
def run_automation(req: AutomationReq):
    """
    AI-driven automation on EACH emulator in parallel.
    Each device gets its own folder with screenshots, robot script, and report.
    """
    try:
        from agent.llm_agent import plan_automation
        from agent.appium_executor import execute_actions
        from agent.robot_generator import generate_robot_script
    except ImportError as e:
        raise HTTPException(500, "Agent import failed: " + str(e))

    run_id = dt.datetime.now().strftime("run_%Y%m%d_%H%M%S")
    run_dir = os.path.join(REPORTS_DIR, run_id)
    os.makedirs(run_dir, exist_ok=True)

    print("\n" + "=" * 70, flush=True)
    print("/run_automation: task='" + req.task + "'", flush=True)
    print("Run dir: " + run_dir, flush=True)
    print("=" * 70, flush=True)

    ports = [(e, DEFAULT_STARTING_PORT + i * PORT_INCREMENT)
             for i, e in enumerate(req.emulators)]

    # Phase 1: Boot emulators. If launch_app given, also launch app.
    # Otherwise just boot - the AI will launch app via actions.
    launch_results = []
    if req.launch_app:
        package_name = _resolve_app_name(req.launch_app)
        with ThreadPoolExecutor(max_workers=max(1, len(ports))) as pool:
            futures = {}
            for emu, port in ports:
                f = pool.submit(_launch_app_lifecycle, emu, port, package_name, req.launch_app, False)
                futures[f] = emu.avd_name
            for f in as_completed(futures):
                launch_results.append(f.result())
    else:
        # Just boot emulators - AI handles app launching
        print("No launch_app specified - AI will handle app launching", flush=True)
        with ThreadPoolExecutor(max_workers=max(1, len(ports))) as pool:
            futures = {}
            for emu, port in ports:
                f = pool.submit(_boot_only_lifecycle, emu, port)
                futures[f] = emu.avd_name
            for f in as_completed(futures):
                launch_results.append(f.result())

    running = []
    for r in launch_results:
        if r["overall"] == "PASS":
            running.append({"avd_name": r["avd_name"], "device": r["device"],
                            "ram_mb": r["ram_mb"], "storage_mb": r["storage_mb"],
                            "serial": r["serial"], "port": r["port"]})

    if not running:
        return {"overall": "FAIL", "reason": "No emulators launched",
                "launch_results": launch_results}

    # Phase 2: AI plans automation (ONE plan, executed on ALL devices)
    print("\nAsking Azure OpenAI agent to plan...", flush=True)
    try:
        plan = plan_automation(req.task, running)
    except Exception as e:
        return {"overall": "FAIL", "reason": "AI planning failed: " + str(e),
                "launch_results": launch_results}

    actions = plan.get("actions", [])
    print("Agent picked: " + str(plan.get("chosen_emulator")), flush=True)
    print("Reasoning: " + plan.get("reasoning", ""), flush=True)
    print("Number of actions: " + str(len(actions)), flush=True)
    print("Running on ALL " + str(len(running)) + " emulators in parallel...", flush=True)

    # Phase 3: Execute the SAME plan on EVERY emulator in parallel
    def _run_on_device(emu_info):
        avd = emu_info["avd_name"]
        serial = emu_info["serial"]
        device_dir = os.path.join(run_dir, avd)
        shots_dir = os.path.join(device_dir, "screenshots")
        os.makedirs(shots_dir, exist_ok=True)
        started = time.time()
        result = {"avd_name": avd, "device": emu_info["device"],
                  "ram_mb": emu_info["ram_mb"], "serial": serial,
                  "device_dir": device_dir, "shots_dir": shots_dir}
        try:
            print("[" + avd + "] Starting automation...", flush=True)
            exec_results = execute_actions(serial, actions, shots_dir)
            passed = sum(1 for s in exec_results if s.get("status") == "PASS")
            total = len(exec_results)
            overall = "PASS" if passed == total and total > 0 else "FAIL"
            result["overall"] = overall
            result["passed_steps"] = passed
            result["failed_steps"] = total - passed
            result["total_steps"] = total
            result["execution"] = exec_results
            print("[" + avd + "] Done: " + overall + " " + str(passed) + "/" + str(total), flush=True)
        except Exception as e:
            result["overall"] = "FAIL"
            result["error"] = str(e)[:300]
            result["execution"] = []
            print("[" + avd + "] EXCEPTION: " + str(e)[:200], flush=True)

        # Generate Robot Framework script for THIS device
        robot_path = os.path.join(device_dir, "generated.robot")
        try:
            generate_robot_script(actions, serial, req.task, robot_path)
            result["robot_script"] = robot_path
        except Exception as e:
            result["robot_script_error"] = str(e)[:200]

        # EXECUTE the Robot Framework script and generate HTML report
        robot_report_dir = os.path.join(device_dir, "robot_report")
        os.makedirs(robot_report_dir, exist_ok=True)
        try:
            print("[" + avd + "] Running Robot Framework script...", flush=True)
            robot_proc = subprocess.run(
                ["robot",
                 "--outputdir", robot_report_dir,
                 "--report", "report.html",
                 "--log", "log.html",
                 "--output", "output.xml",
                 "--name", "AI_Automation_" + avd,
                 robot_path],
                capture_output=True, text=True, timeout=600,
            )
            result["robot_report"] = os.path.join(robot_report_dir, "report.html")
            result["robot_log"] = os.path.join(robot_report_dir, "log.html")
            result["robot_output_xml"] = os.path.join(robot_report_dir, "output.xml")
            result["robot_rc"] = robot_proc.returncode
            result["robot_stdout"] = (robot_proc.stdout or "")[-800:]
            result["robot_stderr"] = (robot_proc.stderr or "")[-800:]
            if robot_proc.returncode == 0:
                result["robot_status"] = "PASS"
                print("[" + avd + "] Robot: PASS", flush=True)
            else:
                result["robot_status"] = "FAIL"
                print("[" + avd + "] Robot: FAIL rc=" + str(robot_proc.returncode), flush=True)
        except FileNotFoundError:
            result["robot_status"] = "SKIPPED"
            result["robot_error"] = "robot command not found - pip install robotframework"
            print("[" + avd + "] Robot: SKIPPED (not installed)", flush=True)
        except subprocess.TimeoutExpired:
            result["robot_status"] = "TIMEOUT"
            print("[" + avd + "] Robot: TIMEOUT", flush=True)
        except Exception as e:
            result["robot_status"] = "ERROR"
            result["robot_error"] = str(e)[:300]
            print("[" + avd + "] Robot: ERROR " + str(e)[:100], flush=True)

        # Now RUN the Robot Framework script to generate HTML reports
        robot_output_dir = os.path.join(device_dir, "robot_report")
        os.makedirs(robot_output_dir, exist_ok=True)
        try:
            print("[" + avd + "] Running Robot Framework script...", flush=True)
            robot_run = subprocess.run(
                ["robot", "--outputdir", robot_output_dir,
                 "--report", "report.html",
                 "--log", "log.html",
                 "--output", "output.xml",
                 robot_path],
                capture_output=True, text=True, timeout=600
            )
            result["robot_report"] = os.path.join(robot_output_dir, "report.html")
            result["robot_log"] = os.path.join(robot_output_dir, "log.html")
            result["robot_output_xml"] = os.path.join(robot_output_dir, "output.xml")
            result["robot_execution_rc"] = robot_run.returncode
            result["robot_stdout_tail"] = (robot_run.stdout or "")[-500:]
            result["robot_stderr_tail"] = (robot_run.stderr or "")[-500:]
            if robot_run.returncode == 0:
                print("[" + avd + "] Robot script PASSED", flush=True)
                result["robot_status"] = "PASS"
            else:
                print("[" + avd + "] Robot script rc=" + str(robot_run.returncode), flush=True)
                result["robot_status"] = "FAIL"
        except FileNotFoundError:
            result["robot_status"] = "SKIPPED"
            result["robot_error"] = "robot command not installed - pip install robotframework"
        except subprocess.TimeoutExpired:
            result["robot_status"] = "TIMEOUT"
        except Exception as e:
            result["robot_status"] = "ERROR"
            result["robot_error"] = str(e)[:300]

        # Save per-device report
        result["total_time_sec"] = round(time.time() - started, 1)
        report_path = os.path.join(device_dir, "report.json")
        with open(report_path, "w") as f:
            json.dump(result, f, indent=2, default=str)
        result["report_json"] = report_path
        return result

    device_results = []
    with ThreadPoolExecutor(max_workers=max(1, len(running))) as pool:
        futures = {pool.submit(_run_on_device, emu): emu["avd_name"]
                   for emu in running}
        for f in as_completed(futures):
            device_results.append(f.result())

    # Phase 4: Cleanup - stop all emulators
    print("\nStopping all emulators...", flush=True)
    for r in launch_results:
        serial = r.get("serial")
        if serial:
            ok_stop, ds = _stop_avd(serial)
            print("Stopped " + serial + ": " + str(ds), flush=True)

    # Phase 5: Build overall summary
    passed_devices = sum(1 for d in device_results if d.get("overall") == "PASS")
    total_devices = len(device_results)
    if passed_devices == total_devices:
        overall_status = "PASS"
    elif passed_devices == 0:
        overall_status = "FAIL"
    else:
        overall_status = "PARTIAL_FAIL"

    summary = {
        "run_id": run_id,
        "overall": overall_status,
        "task": req.task,
        "launch_app": req.launch_app,
        "agent_plan": plan,
        "agent_reasoning": plan.get("reasoning"),
        "total_devices": total_devices,
        "passed_devices": passed_devices,
        "failed_devices": total_devices - passed_devices,
        "run_dir": run_dir,
        "devices": [
            {
                "avd_name": d["avd_name"],
                "device": d["device"],
                "ram_mb": d["ram_mb"],
                "port": d.get("port"),
                "serial": d["serial"],
                "overall": d["overall"],
                "passed_steps": d.get("passed_steps", 0),
                "total_steps": d.get("total_steps", 0),
                "total_time_sec": d.get("total_time_sec", 0),
                "device_dir": d["device_dir"],
                "robot_script": d.get("robot_script"),
                "robot_report": d.get("robot_report"),
                "robot_log": d.get("robot_log"),
                "robot_status": d.get("robot_status"),
                "report_json": d.get("report_json"),
                "screenshots_dir": d["shots_dir"],
            }
            for d in device_results
        ],
    }

    # Save overall summary
    summary_path = os.path.join(run_dir, "summary.json")
    with open(summary_path, "w") as f:
        json.dump(summary, f, indent=2, default=str)

    print("\n" + "=" * 70, flush=True)
    print("SUMMARY: " + overall_status + " - " + str(passed_devices) + "/" + str(total_devices) + " devices passed", flush=True)
    for d in device_results:
        icon = "PASS" if d["overall"] == "PASS" else "FAIL"
        print("  [" + icon + "] " + d["avd_name"] + " (" + d["device"] + ")", flush=True)
    print("Run dir: " + run_dir, flush=True)
    print("=" * 70 + "\n", flush=True)

    return summary

