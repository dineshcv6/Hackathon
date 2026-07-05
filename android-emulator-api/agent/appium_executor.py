"""Appium executor."""
import os
import time
import subprocess
import requests
from appium import webdriver
from appium.options.android import UiAutomator2Options
from appium.webdriver.common.appiumby import AppiumBy
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

APPIUM_URL = os.getenv("APPIUM_HOST", "http://localhost:4723")


def _ensure_appium_running():
    try:
        r = requests.get(APPIUM_URL + "/status", timeout=2)
        if r.status_code == 200:
            return True
    except Exception:
        pass
    lf = open("/tmp/appium.log", "w")
    subprocess.Popen(["appium", "--base-path", "/"], stdout=lf, stderr=lf, start_new_session=True)
    for _ in range(30):
        time.sleep(1)
        try:
            r = requests.get(APPIUM_URL + "/status", timeout=2)
            if r.status_code == 200:
                return True
        except Exception:
            continue
    return False


def _create_driver(serial):
    o = UiAutomator2Options()
    o.platform_name = "Android"
    o.udid = serial
    o.automation_name = "UiAutomator2"
    o.no_reset = True
    o.new_command_timeout = 300
    d = webdriver.Remote(APPIUM_URL, options=o)
    d.implicitly_wait(10)
    return d


def _dismiss_chrome_first_run(driver):
    ids = ["com.android.chrome:id/terms_accept",
           "com.android.chrome:id/negative_button"]
    for id_ in ids:
        try:
            btn = driver.find_element(AppiumBy.ID, id_)
            btn.click()
            time.sleep(2)
        except Exception:
            pass


def execute_actions(serial, actions, screenshots_dir):
    os.makedirs(screenshots_dir, exist_ok=True)
    if not _ensure_appium_running():
        raise RuntimeError("Appium failed to start")
    driver = _create_driver(serial)
    results = []
    try:
        for i, action in enumerate(actions, 1):
            act = action.get("action")
            step = {"step": i, "action": act, "input": action}
            try:
                if act == "wait":
                    time.sleep(action.get("seconds", 2))
                    step["status"] = "PASS"
                    step["detail"] = "waited"
                elif act == "type_url":
                    _dismiss_chrome_first_run(driver)
                    url = action["url"]
                    try:
                        ub = WebDriverWait(driver, 10).until(
                            EC.presence_of_element_located(
                                (AppiumBy.ID, "com.android.chrome:id/url_bar")))
                    except Exception:
                        s = driver.find_element(AppiumBy.ID, "com.android.chrome:id/search_box_text")
                        s.click()
                        ub = driver.find_element(AppiumBy.ID, "com.android.chrome:id/url_bar")
                    ub.clear()
                    ub.send_keys(url)
                    driver.press_keycode(66)
                    time.sleep(3)
                    step["status"] = "PASS"
                    step["detail"] = "nav to " + url
                elif act == "type_text":
                    driver.execute_script("mobile: type", {"text": action["text"]})
                    step["status"] = "PASS"
                    step["detail"] = "typed " + action["text"]
                elif act == "tap_text":
                    text = action["text"]
                    sel = 'new UiSelector().textContains("' + text + '")'
                    el = WebDriverWait(driver, 15).until(
                        EC.element_to_be_clickable((AppiumBy.ANDROID_UIAUTOMATOR, sel)))
                    el.click()
                    time.sleep(2)
                    step["status"] = "PASS"
                    step["detail"] = "tapped " + text
                elif act == "tap_id":
                    rid = action["resource_id"]
                    el = WebDriverWait(driver, 15).until(
                        EC.element_to_be_clickable((AppiumBy.ID, rid)))
                    el.click()
                    time.sleep(2)
                    step["status"] = "PASS"
                    step["detail"] = "tapped id " + rid
                elif act == "tap_desc":
                    desc = action["desc"]
                    sel = 'new UiSelector().description("' + desc + '")'
                    el = WebDriverWait(driver, 15).until(
                        EC.element_to_be_clickable((AppiumBy.ANDROID_UIAUTOMATOR, sel)))
                    el.click()
                    time.sleep(2)
                    step["status"] = "PASS"
                    step["detail"] = "tapped desc " + desc
                elif act == "tap_xpath":
                    el = WebDriverWait(driver, 15).until(
                        EC.element_to_be_clickable((AppiumBy.XPATH, action["xpath"])))
                    el.click()
                    time.sleep(2)
                    step["status"] = "PASS"
                    step["detail"] = "tapped xpath"
                elif act == "press_enter":
                    driver.press_keycode(66)
                    step["status"] = "PASS"
                    step["detail"] = "Enter"
                elif act == "press_back":
                    driver.press_keycode(4)
                    step["status"] = "PASS"
                    step["detail"] = "Back"
                elif act == "swipe_up":
                    sz = driver.get_window_size()
                    driver.swipe(sz["width"] // 2, int(sz["height"] * 0.75),
                                 sz["width"] // 2, int(sz["height"] * 0.25), 500)
                    step["status"] = "PASS"
                    step["detail"] = "swipe up"
                elif act == "swipe_down":
                    sz = driver.get_window_size()
                    driver.swipe(sz["width"] // 2, int(sz["height"] * 0.25),
                                 sz["width"] // 2, int(sz["height"] * 0.75), 500)
                    step["status"] = "PASS"
                    step["detail"] = "swipe down"
                elif act == "verify_text_present":
                    text = action["text"]
                    if text.lower() in driver.page_source.lower():
                        step["status"] = "PASS"
                        step["detail"] = "VERIFIED " + text
                    else:
                        step["status"] = "FAIL"
                        step["detail"] = text + " NOT found"
                elif act == "launch_app":
                    pkg_input = action.get("package_name") or action.get("app_name") or action.get("name") or ""
                    friendly_map = {
                        "youtube": "com.google.android.youtube",
                        "chrome": "com.android.chrome",
                        "browser": "com.android.chrome",
                        "gmail": "com.google.android.gm",
                        "maps": "com.google.android.apps.maps",
                        "calculator": "com.google.android.calculator",
                        "settings": "com.android.settings",
                        "photos": "com.google.android.apps.photos",
                        "search": "com.google.android.googlequicksearchbox",
                        "clock": "com.google.android.deskclock",
                        "camera": "com.android.camera2",
                        "phone": "com.google.android.dialer",
                        "messages": "com.google.android.apps.messaging",
                    }
                    if "." in pkg_input:
                        pkg = pkg_input
                    else:
                        pkg = friendly_map.get(pkg_input.lower().strip().replace(" ", "_"), pkg_input)
                    adb_path = os.path.expanduser("~/Android/Sdk/platform-tools/adb")
                    subprocess.run(
                        [adb_path, "-s", serial, "shell", "monkey",
                         "-p", pkg, "-c", "android.intent.category.LAUNCHER", "1"],
                        capture_output=True, timeout=30,
                    )
                    time.sleep(3)
                    step["status"] = "PASS"
                    step["detail"] = "launched " + pkg
                elif act == "ai_tap":
                    from agent.ui_resolver import find_element_xpath
                    target = action.get("target") or action.get("text") or action.get("description")
                    if not target:
                        step["status"] = "FAIL"
                        step["detail"] = "ai_tap needs target field"
                    else:
                        print("========= AI_TAP START =========", flush=True)
                        print("Target: " + target, flush=True)
                        print("Serial: " + serial, flush=True)

                        # Pre-check: dismiss any ANR/system dialogs BEFORE dumping UI
                        adb_path_check = os.path.expanduser("~/Android/Sdk/platform-tools/adb")
                        try:
                            subprocess.run([adb_path_check, "-s", serial, "shell",
                                            "am", "broadcast", "-a", "android.intent.action.CLOSE_SYSTEM_DIALOGS"],
                                           capture_output=True, timeout=30)
                        except Exception:
                            pass
                        # Quick check: is there an ANR dialog?
                        try:
                            ui_check = subprocess.run(
                                [adb_path_check, "-s", serial, "shell",
                                 "uiautomator", "dump", "/dev/tty"],
                                capture_output=True, text=True, timeout=8)
                            if "isn\'t responding" in ui_check.stdout or "not responding" in ui_check.stdout.lower():
                                print("Detected ANR dialog before ai_tap - dismissing", flush=True)
                                subprocess.run([adb_path_check, "-s", serial, "shell",
                                                "input", "keyevent", "KEYCODE_BACK"],
                                               capture_output=True, timeout=30)
                                time.sleep(2)
                        except Exception:
                            pass

                        # Try METHOD 1: driver.page_source (Appium)
                        ui_xml = ""
                        try:
                            ui_xml = driver.page_source
                            print("Method 1 (page_source): " + str(len(ui_xml)) + " chars", flush=True)
                        except Exception as e:
                            print("Method 1 FAILED: " + str(e)[:150], flush=True)

                        # Try METHOD 2: adb uiautomator dump if page_source is empty/small
                        if not ui_xml or len(ui_xml) < 1000:
                            print("page_source too small, trying uiautomator dump", flush=True)
                            adb_path = os.path.expanduser("~/Android/Sdk/platform-tools/adb")
                            try:
                                subprocess.run(
                                    [adb_path, "-s", serial, "shell", "uiautomator", "dump", "/sdcard/dump.xml"],
                                    capture_output=True, timeout=45)
                                result = subprocess.run(
                                    [adb_path, "-s", serial, "shell", "cat", "/sdcard/dump.xml"],
                                    capture_output=True, text=True, timeout=15)
                                if result.stdout and len(result.stdout) > 100:
                                    ui_xml = result.stdout
                                    print("Method 2 (uiautomator): " + str(len(ui_xml)) + " chars", flush=True)
                                else:
                                    print("Method 2 FAILED: cat returned " + str(len(result.stdout)) + " chars", flush=True)
                                    print("stderr: " + str(result.stderr)[:200], flush=True)
                            except Exception as e:
                                print("Method 2 EXCEPTION: " + str(e)[:150], flush=True)

                        print("FINAL UI_XML size: " + str(len(ui_xml)) + " chars", flush=True)
                        if ui_xml:
                            # Print a snippet showing all text attributes
                            import re as _re
                            texts = _re.findall(r'text="([^"]+)"', ui_xml)
                            descs = _re.findall(r'content-desc="([^"]+)"', ui_xml)
                            print("Texts found in UI: " + str(texts[:20]), flush=True)
                            print("Descriptions found: " + str([d for d in descs if d][:10]), flush=True)

                        if not ui_xml or len(ui_xml) < 100:
                            step["status"] = "FAIL"
                            step["detail"] = "Could not dump UI XML - both methods failed. Size=" + str(len(ui_xml))
                            print("========= AI_TAP FAIL: NO UI =========", flush=True)
                        else:
                            resolved = find_element_xpath(target, ui_xml)
                            xpath = resolved.get("xpath", "")
                            matched = resolved.get("matched_text", "")
                            confidence = resolved.get("confidence", "none")
                            reason = resolved.get("reason", "")
                            print("AI response: xpath=" + xpath[:100], flush=True)
                            print("AI response: matched=" + matched, flush=True)
                            print("AI response: confidence=" + confidence, flush=True)
                            print("AI response: reason=" + reason[:200], flush=True)

                            if not xpath:
                                step["status"] = "FAIL"
                                step["detail"] = ("AI could not find [" + target + "]. Reason: " + reason +
                                                  ". UI had " + str(len(ui_xml)) + " chars")
                                print("========= AI_TAP FAIL: NO MATCH =========", flush=True)
                            else:
                                try:
                                    el = WebDriverWait(driver, 10).until(
                                        EC.element_to_be_clickable((AppiumBy.XPATH, xpath)))
                                    el.click()
                                    time.sleep(2)
                                    step["status"] = "PASS"
                                    step["detail"] = ("AI tapped [" + matched + "] target=[" + target +
                                                      "] confidence=" + confidence)
                                    print("========= AI_TAP SUCCESS =========", flush=True)
                                except Exception as e:
                                    err_msg = str(e)[:200]
                                    print("Primary xpath failed, trying fallbacks...", flush=True)
                                    # Build fallback xpaths using the matched text
                                    fallback_xpaths = []
                                    if matched:
                                        fallback_xpaths.append('//*[@text="' + matched + '"]')
                                        fallback_xpaths.append('//*[contains(@text,"' + matched + '")]')
                                        fallback_xpaths.append('//*[@content-desc="' + matched + '"]')
                                        # Try clicking parent of TextView
                                        fallback_xpaths.append('//*[@text="' + matched + '"]/parent::*[@clickable="true"]')
                                        fallback_xpaths.append('//*[@text="' + matched + '"]/..')
                                        # Also try just the first word if space-separated
                                        first_word = matched.split()[0] if matched.split() else matched
                                        if first_word != matched:
                                            fallback_xpaths.append('//*[contains(@text,"' + first_word + '")]')
                                    tapped = False
                                    for fbx in fallback_xpaths:
                                        try:
                                            print("Trying fallback: " + fbx[:80], flush=True)
                                            el = WebDriverWait(driver, 3).until(
                                                EC.element_to_be_clickable((AppiumBy.XPATH, fbx)))
                                            el.click()
                                            time.sleep(2)
                                            step["status"] = "PASS"
                                            step["detail"] = "AI tapped [" + matched + "] via fallback xpath"
                                            print("========= AI_TAP SUCCESS (fallback) =========", flush=True)
                                            tapped = True
                                            break
                                        except Exception:
                                            continue
                                    if not tapped:
                                        step["status"] = "FAIL"
                                        step["detail"] = ("All xpaths failed. Primary: " + xpath[:60] +
                                                          " fallbacks tried: " + str(len(fallback_xpaths)))
                                        print("========= AI_TAP FAIL: ALL XPATHS =========", flush=True)
                elif act == "screenshot":
                    step["status"] = "PASS"
                    step["detail"] = "captured"
                else:
                    step["status"] = "FAIL"
                    step["detail"] = "Unknown " + str(act)
            except Exception as e:
                step["status"] = "FAIL"
                step["detail"] = "Ex " + str(e)[:300]
            shot = os.path.join(screenshots_dir, "step_" + str(i) + ".png")
            try:
                driver.save_screenshot(shot)
                step["screenshot"] = shot
            except Exception:
                step["screenshot"] = None
            results.append(step)
            if step["status"] == "FAIL":
                break
    finally:
        try:
            driver.quit()
        except Exception:
            pass
    return results
