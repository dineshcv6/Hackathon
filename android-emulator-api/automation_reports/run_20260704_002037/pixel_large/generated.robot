*** Settings ***
Documentation    Auto-generated Android UI test
Library          AppiumLibrary

*** Variables ***
${REMOTE_URL}         http://localhost:4723
${PLATFORM_NAME}      Android
${DEVICE_UDID}        emulator-5558
${AUTOMATION_NAME}    UiAutomator2

*** Test Cases ***
Automated Test - open youtube.com in chrome browser wait 5 seconds then tap the search icon and t
    Open Application    ${REMOTE_URL}
    ...    platformName=${PLATFORM_NAME}
    ...    udid=${DEVICE_UDID}
    ...    automationName=${AUTOMATION_NAME}
    ...    noReset=true
    Click Element    id=com.android.chrome:id/url_bar
    Input Text    id=com.android.chrome:id/url_bar    https://www.youtube.com
    Press Keycode    66
    Sleep    5s
    Click Element    xpath=//*[contains(@text,"Search")]
    Sleep    2s
    Log    Type: daily news
    Sleep    2s
    Press Keycode    66
    Sleep    3s
    Page Should Contain Text    daily news
    Log    VERIFIED
    [Teardown]    Close Application
