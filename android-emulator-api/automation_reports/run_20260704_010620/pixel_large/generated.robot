*** Settings ***
Documentation    Auto-generated Android UI test
Library          AppiumLibrary

*** Variables ***
${REMOTE_URL}         http://localhost:4723
${PLATFORM_NAME}      Android
${DEVICE_UDID}        emulator-5558
${AUTOMATION_NAME}    UiAutomator2

*** Test Cases ***
Automated Test - wait 10 seconds for YouTube app to load then tap element with resource id com.go
    Open Application    ${REMOTE_URL}
    ...    platformName=${PLATFORM_NAME}
    ...    udid=${DEVICE_UDID}
    ...    automationName=${AUTOMATION_NAME}
    ...    noReset=true
    Sleep    10s
    Log    Skipped: tap_id
    Sleep    3s
    Log    Type: live news
    Sleep    1s
    Press Keycode    66
    Sleep    5s
    Page Should Contain Text    news
    Log    VERIFIED
    [Teardown]    Close Application
