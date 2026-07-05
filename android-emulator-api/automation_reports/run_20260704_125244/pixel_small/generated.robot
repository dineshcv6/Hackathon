*** Settings ***
Documentation    Auto-generated Android UI test
Library          AppiumLibrary

*** Variables ***
${REMOTE_URL}         http://localhost:4723
${PLATFORM_NAME}      Android
${DEVICE_UDID}        emulator-5554
${AUTOMATION_NAME}    UiAutomator2

*** Test Cases ***
Automated Test - launch settings app and navigate to Network and internet and verify Wi-Fi text i
    Open Application    ${REMOTE_URL}
    ...    platformName=${PLATFORM_NAME}
    ...    udid=${DEVICE_UDID}
    ...    automationName=${AUTOMATION_NAME}
    ...    noReset=true
    Log    Skipped: launch_app
    Sleep    2s
    Click Element    xpath=//*[contains(@text,"Network and internet")]
    Sleep    3s
    Page Should Contain Text    Wi-Fi
    Log    VERIFIED
    [Teardown]    Close Application
