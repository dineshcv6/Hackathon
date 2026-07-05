# Android Emulator Automation API (Ubuntu)

Run the entire Android emulator + APK install + launch + validation flow
using ONLY REST calls.

## Quick start
```
./setup.sh
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt && ./run.sh
```

## One-call end-to-end demo
```
curl -X POST http://localhost:8000/run_full_flow \
  -H "Content-Type: application/json" \
  -d '{
    "avd_name": "test_avd",
    "apk_url": "https://f-droid.org/F-Droid.apk",
    "package_name": "org.fdroid.fdroid"
  }'
```

Returns PASS/FAIL for 10 steps: SDK check, AVD create, emulator start,
health check, APK download, install, package registered, launch, foreground
verified, screenshot.

## Public APK URLs (for testing)

| App | URL | package_name |
|-----|-----|--------------|
| F-Droid | `https://f-droid.org/F-Droid.apk` | `org.fdroid.fdroid` |
| VLC | `https://get.videolan.org/vlc-android/last/VLC-Android.apk` | `org.videolan.vlc` |

## About YouTube
YouTube APK is not available via public URL. Either host it yourself
(`python3 -m http.server 9000 --directory ~/apks`) or use apps above.

## Endpoints
- GET  /                       health + SDK check
- POST /create_emulator        create AVD
- POST /start_emulator         boot headless
- POST /validate_emulator      health check
- POST /download_apk           download APK from URL
- POST /install_apk            adb install
- POST /launch_apk             launch app
- GET  /foreground_app         which package is on top
- GET  /screenshot             save PNG
- DELETE /delete_emulator/{name}
- GET  /list_emulators
- GET  /list_devices
- POST /run_full_flow          THE ONE-CALL DEMO
