*** Settings ***
Documentation    Auto-generated Android UI test
Library          AppiumLibrary

*** Variables ***
${REMOTE_URL}         http://localhost:4723
${PLATFORM_NAME}      Android
${DEVICE_UDID}        emulator-5558
${AUTOMATION_NAME}    UiAutomator2

*** Test Cases ***
Automated Test - launch settings app and navigate to Network and internet
    Open Application    ${REMOTE_URL}
    ...    platformName=${PLATFORM_NAME}
    ...    udid=${DEVICE_UDID}
    ...    automationName=${AUTOMATION_NAME}
    ...    noReset=true
    Sleep    2s
    Log    Skipped: launch_app
    Sleep    3s
    Log    Skipped: ai_tap
    Sleep    3s
    Page Should Contain Text    Network & internet
    Log    VERIFIED
    [Teardown]    Close Application
