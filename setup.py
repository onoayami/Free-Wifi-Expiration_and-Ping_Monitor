"""Wi-Fi Monitor.app をビルドする: python setup.py py2app"""
from setuptools import setup

setup(
    app=["FreeWifi Connection Checker.py"],
    name="Wi-Fi Monitor",
    options={"py2app": {
        "iconfile": "assets/icon.icns",
        "packages": ["rumps"],
        "includes": ["CoreWLAN", "CoreLocation"],
        "plist": {
            "CFBundleIdentifier": "com.onoayami.wifimonitor",
            "CFBundleShortVersionString": "1.0.0",
            "CFBundleVersion": "1.0.0",
            "LSMinimumSystemVersion": "11.0",
            "LSUIElement": True,  # Dockにアイコンを表示しない
            "LSEnvironment": {"LANG": "ja_JP.UTF-8"},
            "NSLocationUsageDescription": "接続中のWi-Fi名を取得するために使用します。",
            "NSLocationWhenInUseUsageDescription": "接続中のWi-Fi名を取得するために使用します。",
            "NSAppleEventsUsageDescription": "アラームの設定画面と警告を表示するために使用します。",
        },
    }},
)
