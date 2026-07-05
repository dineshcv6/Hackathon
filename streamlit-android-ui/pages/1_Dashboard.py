"""Dashboard - All emulator results with Robot Framework reports."""
import os
import json
import base64
from pathlib import Path
import streamlit as st
from dotenv import load_dotenv

load_dotenv()
REPORTS_DIR = os.getenv("REPORTS_DIR", "../android-emulator-api/automation_reports")

st.set_page_config(page_title="Dashboard", layout="wide")

st.markdown("""
<style>
.header-box {
    background: linear-gradient(135deg, #4facfe 0%, #00f2fe 100%);
    padding: 24px 30px;
    border-radius: 14px;
    color: white;
    margin-bottom: 24px;
    box-shadow: 0 4px 14px rgba(0,0,0,0.1);
}
.header-box h1 { margin: 0; font-size: 30px; }
.header-box p { margin: 8px 0 0 0; opacity: 0.9; }
.emu-pass { background: #d4edda; padding: 20px; border-radius: 10px; border: 2px solid #4caf50; margin: 8px 0; }
.emu-fail { background: #f8d7da; padding: 20px; border-radius: 10px; border: 2px solid #f44336; margin: 8px 0; }
.emu-pass h4, .emu-fail h4 { margin: 0 0 10px 0; }
.step-ok { background: #e8f5e9; padding: 8px 12px; border-left: 3px solid #4caf50; margin: 4px 0; border-radius: 4px; font-size: 13px; }
.step-err { background: #ffebee; padding: 8px 12px; border-left: 3px solid #f44336; margin: 4px 0; border-radius: 4px; font-size: 13px; }
.robot-box { background: #f0f4ff; padding: 15px; border-radius: 8px; border-left: 4px solid #667eea; margin: 10px 0; }
</style>
""", unsafe_allow_html=True)

st.markdown("""
<div class="header-box">
  <h1>Automation Dashboard</h1>
  <p>Complete view of all emulator runs including Robot Framework reports</p>
</div>
""", unsafe_allow_html=True)

# Load past runs
p = Path(REPORTS_DIR)
if not p.exists():
    st.warning("No reports folder yet at: " + str(p.absolute()))
    st.info("Run automation from main page first.")
    st.stop()

runs = [d for d in p.iterdir() if d.is_dir() and d.name.startswith("run_")]
runs.sort(key=lambda x: x.stat().st_mtime, reverse=True)

if not runs:
    st.info("No past runs. Go to main page to start automation.")
    st.stop()

# Run selector
st.subheader("Select a Run")
col_run, col_stats = st.columns([3, 1])
with col_run:
    run_names = [r.name for r in runs]
    selected = st.selectbox("Choose from past runs", run_names, index=0, key="run_selector")
with col_stats:
    st.metric("Total past runs", len(runs))

run_dir = p / selected
summary_file = run_dir / "summary.json"

if not summary_file.exists():
    st.error("summary.json missing for " + selected)
    st.stop()

try:
    summary = json.loads(summary_file.read_text())
except Exception as e:
    st.error("Failed to parse summary: " + str(e))
    st.stop()

st.divider()

# ============== RUN SUMMARY ==============
st.header("Run Summary")

overall = summary.get("overall", "?")
passed = summary.get("passed_devices", 0)
total = summary.get("total_devices", 0)

m1, m2, m3, m4 = st.columns(4)
with m1:
    delta = "PASS" if overall == "PASS" else "FAIL"
    st.metric("Overall Result", overall)
with m2:
    st.metric("Devices Passed", str(passed) + "/" + str(total))
with m3:
    st.metric("Devices Failed", str(total - passed))
with m4:
    st.metric("Total Time", str(summary.get("total_time_sec", 0)) + "s")

st.info("**Task:** " + summary.get("task", "?"))

with st.expander("View AI Agent Plan"):
    plan = summary.get("agent_plan", {})
    st.write("**Chosen emulator:** `" + str(plan.get("chosen_emulator", "?")) + "`")
    st.write("**Reasoning:** " + str(plan.get("reasoning", "")))
    st.write("**Planned actions:**")
    for idx, a in enumerate(plan.get("actions", []), 1):
        extra = a.get("target") or a.get("text") or a.get("app_name") or a.get("url", "")
        st.write("  " + str(idx) + ". `" + a.get("action", "?") + "`  " + str(extra))

st.divider()

# ============== ALL EMULATORS OVERVIEW ==============
devices = summary.get("devices", [])
if not devices:
    st.info("No device results in this run.")
    st.stop()

st.header("All Emulator Results - Quick Grid")
st.caption("At-a-glance status for every emulator in this run")

# Grid of cards
num_devs = len(devices)
cols_per_row = min(num_devs, 3)
for row_start in range(0, num_devs, cols_per_row):
    row_devices = devices[row_start:row_start + cols_per_row]
    grid_cols = st.columns(len(row_devices))
    for c_idx, dev in enumerate(row_devices):
        with grid_cols[c_idx]:
            status = dev.get("overall", "?")
            cls = "emu-pass" if status == "PASS" else "emu-fail"
            html = "<div class='" + cls + "'>"
            html += "<h4>" + dev.get("avd_name", "?") + "</h4>"
            html += "<b>Device:</b> " + dev.get("device", "?") + "<br>"
            html += "<b>Status:</b> <b>" + status + "</b><br>"
            html += "<b>AI Steps:</b> " + str(dev.get("passed_steps", 0)) + "/" + str(dev.get("total_steps", 0)) + "<br>"
            html += "<b>Robot:</b> " + str(dev.get("robot_status", "N/A")) + "<br>"
            html += "<b>Time:</b> " + str(dev.get("total_time_sec", 0)) + "s<br>"
            html += "<b>RAM:</b> " + str(dev.get("ram_mb", 0) // 1024) + "GB &nbsp;"
            html += "<b>Port:</b> " + str(dev.get("port", "?"))
            html += "</div>"
            st.markdown(html, unsafe_allow_html=True)

st.divider()

# ============== DETAILED PER-DEVICE TABS ==============
st.header("Detailed Reports per Emulator")

dev_tab_names = []
for d in devices:
    suffix = " ✓" if d.get("overall") == "PASS" else " ✗"
    dev_tab_names.append(d.get("avd_name", "?") + suffix)

tabs = st.tabs(dev_tab_names)

for tab, dev in zip(tabs, devices):
    with tab:
        st.subheader(dev.get("avd_name", "?") + " Details")
        
        # Header metrics
        c1, c2, c3, c4 = st.columns(4)
        with c1:
            st.metric("Device", dev.get("device", "?"))
        with c2:
            st.metric("RAM", str(dev.get("ram_mb", 0) // 1024) + " GB")
        with c3:
            st.metric("Port", str(dev.get("port", "?")))
        with c4:
            st.metric("Time", str(dev.get("total_time_sec", 0)) + "s")
        
        # AI status
        ai_status = dev.get("overall", "?")
        if ai_status == "PASS":
            st.success("AI Automation: PASS - " + str(dev.get("passed_steps", 0)) + "/" + str(dev.get("total_steps", 0)) + " steps")
        else:
            st.error("AI Automation: FAIL - " + str(dev.get("passed_steps", 0)) + "/" + str(dev.get("total_steps", 0)) + " steps")
        
        # ============ ROBOT FRAMEWORK SECTION ============
        st.markdown("### Robot Framework Execution")
        robot_status = dev.get("robot_status", "N/A")
        robot_report_path = dev.get("robot_report")
        robot_log_path = dev.get("robot_log")
        robot_script_path = dev.get("robot_script")
        
        rb1, rb2, rb3 = st.columns(3)
        with rb1:
            if robot_status == "PASS":
                st.success("Robot Test: PASS")
            elif robot_status == "FAIL":
                st.error("Robot Test: FAIL")
            elif robot_status == "SKIPPED":
                st.warning("Robot: SKIPPED (not installed)")
            elif robot_status == "N/A":
                st.info("Robot: Not executed")
            else:
                st.info("Robot: " + str(robot_status))
        with rb2:
            if robot_report_path and Path(robot_report_path).exists():
                try:
                    with open(robot_report_path, "rb") as f:
                        st.download_button("Download report.html", data=f.read(),
                            file_name="robot_report_" + dev.get("avd_name", "test") + ".html",
                            mime="text/html", key="rr_" + dev.get("avd_name", "x") + "_" + selected)
                except Exception as e:
                    st.caption("Report error: " + str(e)[:60])
            else:
                st.caption("No report.html")
        with rb3:
            if robot_log_path and Path(robot_log_path).exists():
                try:
                    with open(robot_log_path, "rb") as f:
                        st.download_button("Download log.html", data=f.read(),
                            file_name="robot_log_" + dev.get("avd_name", "test") + ".html",
                            mime="text/html", key="rl_" + dev.get("avd_name", "x") + "_" + selected)
                except Exception as e:
                    st.caption("Log error: " + str(e)[:60])
            else:
                st.caption("No log.html")
        
        # Show Robot report inline via iframe
        if robot_report_path and Path(robot_report_path).exists():
            with st.expander("View Robot HTML Report inline (may not render fully)"):
                try:
                    html_content = Path(robot_report_path).read_text()
                    st.components.v1.html(html_content, height=600, scrolling=True)
                except Exception as e:
                    st.warning("Could not render inline: " + str(e)[:100])
        
        # ============ AI EXECUTION STEPS ============
        dev_dir = Path(dev.get("device_dir", ""))
        report_json = dev_dir / "report.json"
        if report_json.exists():
            try:
                r = json.loads(report_json.read_text())
                with st.expander("AI Execution Steps (" + str(len(r.get("execution", []))) + ")", expanded=False):
                    for step in r.get("execution", []):
                        st_s = step.get("status", "?")
                        act = step.get("action", "?")
                        detail = str(step.get("detail", ""))[:300]
                        cls = "step-ok" if st_s == "PASS" else "step-err"
                        icon = "OK" if st_s == "PASS" else "FAIL"
                        html = "<div class='" + cls + "'>" + icon + " <b>Step " + str(step.get("step")) + "</b> " + act + "<br><small>" + detail + "</small></div>"
                        st.markdown(html, unsafe_allow_html=True)
            except Exception as e:
                st.warning("Could not load report.json: " + str(e))
        
        # ============ SCREENSHOTS ============
        shots_dir = Path(dev.get("screenshots_dir", ""))
        if shots_dir.exists():
            shots = sorted(shots_dir.glob("*.png"))
            if shots:
                with st.expander("Screenshots (" + str(len(shots)) + ")", expanded=False):
                    n_cols = min(len(shots), 3)
                    cols_img = st.columns(n_cols)
                    for idx, shot in enumerate(shots):
                        with cols_img[idx % n_cols]:
                            try:
                                st.image(str(shot), caption=shot.name)
                            except Exception:
                                st.text(shot.name)
        
        # ============ GENERATED .ROBOT SCRIPT ============
        if robot_script_path and Path(robot_script_path).exists():
            with st.expander("Generated Robot Framework Script (.robot)", expanded=False):
                content = Path(robot_script_path).read_text()
                st.code(content, language="robotframework")
                st.download_button("Download .robot script", data=content,
                    file_name=dev.get("avd_name", "test") + ".robot",
                    mime="text/plain",
                    key="rs_" + dev.get("avd_name", "x") + "_" + selected)

st.divider()

# ============== FULL RUN DOWNLOADS ==============
st.header("Downloads")
d1, d2, d3 = st.columns(3)
with d1:
    st.download_button("Full JSON summary",
        data=json.dumps(summary, indent=2),
        file_name="summary_" + selected + ".json",
        mime="application/json",
        use_container_width=True)
with d2:
    st.info("Run folder path:  \n`" + str(run_dir.absolute()) + "`")
with d3:
    st.info("Individual reports and screenshots  \ncan be downloaded from each device tab above.")
