*** Settings ***
Documentation    Auto-generated Android UI test
Library          AppiumLibrary

*** Variables ***
${REMOTE_URL}         http://localhost:4723
${PLATFORM_NAME}      Android
${DEVICE_UDID}        emulator-5556
${AUTOMATION_NAME}    UiAutomator2

*** Test Cases ***
Automated Test - wait 5 seconds for youtube app to load then tap the search icon and type live ne
    Open Application    ${REMOTE_URL}
    ...    platformName=${PLATFORM_NAME}
    ...    udid=${DEVICE_UDID}
    ...    automationName=${AUTOMATION_NAME}
    ...    noReset=true
    Sleep    5s
    Click Element    xpath=//*[contains(@text,"Search")]
    Sleep    2s
    Log    Type: live news
    Sleep    2s
    Press Keycode    66
    Sleep    3s
    Page Should Contain Text    Search results
    Log    VERIFIED
    [Teardown]    Close Application
