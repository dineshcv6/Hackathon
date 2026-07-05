"""Robot Framework generator."""
import os


HEADER_TEMPLATE = """*** Settings ***
Documentation    Auto-generated Android UI test
Library          AppiumLibrary

*** Variables ***
${REMOTE_URL}         http://localhost:4723
${PLATFORM_NAME}      Android
${DEVICE_UDID}        SERIAL_PLACEHOLDER
${AUTOMATION_NAME}    UiAutomator2

*** Test Cases ***
Automated Test - TASK_PLACEHOLDER
    Open Application    ${REMOTE_URL}
    ...    platformName=${PLATFORM_NAME}
    ...    udid=${DEVICE_UDID}
    ...    automationName=${AUTOMATION_NAME}
    ...    noReset=true
"""

FOOTER = "    [Teardown]    Close Application\n"


def _to_robot(action):
    act = action.get("action")
    ind = "    "
    if act == "wait":
        return ind + "Sleep    " + str(action.get("seconds", 2)) + "s"
    if act == "type_url":
        url = action["url"]
        return (ind + "Click Element    id=com.android.chrome:id/url_bar\n" +
                ind + "Input Text    id=com.android.chrome:id/url_bar    " + url + "\n" +
                ind + "Press Keycode    66")
    if act == "type_text":
        return ind + "Log    Type: " + action["text"]
    if act == "tap_text":
        return ind + 'Click Element    xpath=//*[contains(@text,"' + action["text"] + '")]'
    if act == "tap_xpath":
        return ind + "Click Element    xpath=" + action["xpath"]
    if act == "press_enter":
        return ind + "Press Keycode    66"
    if act == "press_back":
        return ind + "Press Keycode    4"
    if act == "swipe_up":
        return ind + "Swipe    500    1500    500    500    500"
    if act == "swipe_down":
        return ind + "Swipe    500    500    500    1500    500"
    if act == "verify_text_present":
        return (ind + "Page Should Contain Text    " + action["text"] + "\n" +
                ind + "Log    VERIFIED")
    if act == "screenshot":
        return ind + "Capture Page Screenshot    " + action.get("name", "step") + ".png"
    return ind + "Log    Skipped: " + str(act)


def generate_robot_script(actions, serial, task_name, output_path):
    lines = [_to_robot(a) for a in actions]
    steps = "\n".join(lines)
    safe_task = task_name.replace('"', "").replace("'", "")[:80]
    header = HEADER_TEMPLATE.replace("SERIAL_PLACEHOLDER", serial)
    header = header.replace("TASK_PLACEHOLDER", safe_task)
    content = header + steps + "\n" + FOOTER
    dir_ = os.path.dirname(output_path)
    if dir_:
        os.makedirs(dir_, exist_ok=True)
    with open(output_path, "w") as f:
        f.write(content)
    return output_path
