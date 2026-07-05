"""Main page - Streamlit Android Automation."""
import os
import json
from pathlib import Path

import requests
import streamlit as st
from dotenv import load_dotenv

from config import DEVICE_PROFILES, RAM_OPTIONS, STORAGE_OPTIONS
from utils import get_api_health, get_running_emulators

load_dotenv()
API_BASE = os.getenv("API_BASE", "http://localhost:8000")
REPORTS_DIR = os.getenv("REPORTS_DIR", "../android-emulator-api/automation_reports")

st.set_page_config(
    page_title="AI Android Automation",
    page_icon="🤖",
    layout="wide",
)

st.title("🤖 AI Android Automation Studio")

with st.sidebar:
    st.header("System")
    health = get_api_health(API_BASE)
    if health and health.get("sdk_installed"):
        st.success("API v" + str(health.get("version", "?")))
    elif health:
        st.warning("SDK not installed")
    else:
        st.error("API offline: " + API_BASE)
        st.stop()
    st.divider()
    st.subheader("Running Emulators")
    emu_info = get_running_emulators(API_BASE)
    if emu_info["running"]:
        for s in emu_info["running"]:
            st.markdown("- " + s)
    else:
        st.info("None running")
    st.divider()
    st.markdown("**Dashboard**")
    st.markdown("Use the page navigation to see past runs.")

if "num_emulators" not in st.session_state:
    st.session_state.num_emulators = None
if "num_confirmed" not in st.session_state:
    st.session_state.num_confirmed = False

st.subheader("Step 1 - How many emulators?")
c1, c2 = st.columns([1, 2])
with c1:
    num = st.number_input(
        "Number of emulators",
        min_value=1, max_value=8,
        value=st.session_state.num_emulators if st.session_state.num_emulators else 1,
        step=1,
        key="num_input",
    )
with c2:
    st.write("")
    st.write("")
    if st.button("Confirm", type="primary", use_container_width=True):
        st.session_state.num_emulators = num
        st.session_state.num_confirmed = True

if not st.session_state.num_confirmed:
    st.info("Click Confirm to proceed.")
    st.stop()

st.divider()
st.subheader("Step 2 - Emulator Details")

emulator_configs = []
num_emu = int(st.session_state.num_emulators or 0)

for i in range(num_emu):
    st.markdown("### Emulator #" + str(i + 1))
    cols = st.columns([2, 2, 1, 1])
    with cols[0]:
        avd_name = st.text_input(
            "AVD Name",
            value="",
            placeholder="e.g. my_test_" + str(i + 1),
            key="avd_" + str(i),
        )
    with cols[1]:
        device = st.selectbox(
            "Device Profile",
            ["-- Select --"] + DEVICE_PROFILES,
            key="device_" + str(i),
        )
    with cols[2]:
        ram = st.selectbox(
            "RAM (MB)",
            ["-- Select --"] + [str(x) for x in RAM_OPTIONS],
            key="ram_" + str(i),
        )
    with cols[3]:
        storage = st.selectbox(
            "Storage (MB)",
            ["-- Select --"] + [str(x) for x in STORAGE_OPTIONS],
            key="storage_" + str(i),
        )
    if avd_name and device != "-- Select --" and ram != "-- Select --" and storage != "-- Select --":
        emulator_configs.append({
            "avd_name": avd_name,
            "device": device,
            "ram_mb": int(ram),
            "storage_mb": int(storage),
        })

st.divider()
st.subheader("Step 3 - Enter Task")
task = st.text_area(
    "Describe the automation task",
    placeholder="e.g. launch settings and navigate to Network and verify Wi-Fi text is on page",
    height=120,
)

st.divider()
st.subheader("Step 4 - Run")
all_valid = len(emulator_configs) == num_emu and bool(task and task.strip())
if not all_valid:
    if len(emulator_configs) != num_emu:
        st.warning("Fill all emulator fields above.")
    if not task or not task.strip():
        st.warning("Enter a task description.")

lc1, lc2, lc3 = st.columns([1, 2, 1])
with lc2:
    run_btn = st.button(
        "Run Automation",
        type="primary",
        use_container_width=True,
        disabled=not all_valid,
    )

if run_btn:
    st.divider()
    st.header("Execution")
    est = 60 + (30 * num_emu) + 60
    st.info("Estimated: ~" + str(est // 60) + " minutes.")
    progress = st.progress(0)
    status = st.empty()
    try:
        status.info("Sending request...")
        progress.progress(15)
        response = requests.post(
            API_BASE + "/run_automation",
            json={"emulators": emulator_configs, "task": task},
            timeout=1800,
        )
        progress.progress(100)
        status.empty()
        if response.status_code != 200:
            st.error("API returned " + str(response.status_code))
            try:
                st.json(response.json())
            except Exception:
                st.code(response.text[:1000])
            st.stop()
        result = response.json()
        overall = result.get("overall", "?")
        passed = result.get("passed_devices", 0)
        total = result.get("total_devices", 0)
        if overall == "PASS":
            st.success("Complete - Passed: " + str(passed) + "/" + str(total))
        else:
            st.error("Failed - Passed: " + str(passed) + "/" + str(total))
        st.info("See full results in the Dashboard page (sidebar).")
    except requests.exceptions.Timeout:
        st.error("Timeout - check API terminal")
    except Exception as e:
        st.error("Failed: " + str(e))