"""Constants and options for the UI."""

DEVICE_PROFILES = [
    "pixel_5", "pixel_6", "pixel_6_pro", "pixel_7", "pixel_7_pro",
    "pixel_8", "pixel_8_pro", "pixel_4", "pixel_3", "pixel_2",
    "Nexus 6", "Nexus 5", "Nexus 10", "Nexus 7 2013",
    "medium_phone", "medium_tablet", "small_phone",
]

RAM_OPTIONS = [1024, 2048, 3072, 4096, 6144, 8192, 12288, 16384]

STORAGE_OPTIONS = [2048, 4096, 8192, 12288, 16384, 25600, 51200]

SAMPLE_PROMPTS = {
    "-- Custom --": "",
    "Settings > Network": "launch settings app and navigate to Network and internet and verify Wi-Fi text is on page",
    "Settings > Display": "launch settings app and tap on Display and verify Brightness text is on page",
    "Settings > About phone": "launch settings app and tap on About and verify Android version text is on page",
    "Settings > Storage": "launch settings app and tap on Storage and verify GB text is on page",
    "Calculator: 5 + 3 = 8": "launch calculator app and tap 5 then plus then 3 then equals and verify 8 is on screen",
    "Chrome > Google": "launch chrome browser and navigate to google.com and verify Google text is on page",
    "Chrome > Wikipedia": "launch chrome browser and navigate to en.wikipedia.org and verify Wikipedia text is on page",
    "Clock > Timer": "launch clock app and tap Timer tab and verify Start or timer text is on page",
}

DEFAULT_DEVICES_PER_INDEX = ["pixel_5", "pixel_7", "pixel_7_pro", "pixel_6", "pixel_6_pro",
                             "pixel_8", "pixel_8_pro", "pixel_4"]
DEFAULT_RAM_PER_INDEX = [2048, 4096, 6144, 4096, 6144, 8192, 8192, 4096]
DEFAULT_STORAGE_PER_INDEX = [4096, 8192, 12288, 8192, 12288, 16384, 16384, 8192]
