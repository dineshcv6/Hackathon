*** Settings ***
Documentation    Auto-generated Android UI test
Library          AppiumLibrary

*** Variables ***
${REMOTE_URL}         http://localhost:4723
${PLATFORM_NAME}      Android
${DEVICE_UDID}        emulator-5554
${AUTOMATION_NAME}    UiAutomator2

*** Test Cases ***
Automated Test - go to w3schools website and click on Java link and verify Java is on page
    Open Application    ${REMOTE_URL}
    ...    platformName=${PLATFORM_NAME}
    ...    udid=${DEVICE_UDID}
    ...    automationName=${AUTOMATION_NAME}
    ...    noReset=true
    Sleep    2s
    Click Element    id=com.android.chrome:id/url_bar
    Input Text    id=com.android.chrome:id/url_bar    https://www.w3schools.com
    Press Keycode    66
    Sleep    3s
    Click Element    xpath=//*[contains(@text,"Java")]
    Sleep    3s
    Page Should Contain Text    Java Tutorial
    Log    VERIFIED
    [Teardown]    Close Application
