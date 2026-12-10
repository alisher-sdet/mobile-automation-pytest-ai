"""Cross-platform Appium 4 capabilities and binary resolution for Android and iOS."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Final, Literal

from appium.options.android import UiAutomator2Options
from appium.options.ios import XCUITestOptions

Platform = Literal["android", "ios"]

PROJECT_ROOT: Final[Path] = Path(__file__).resolve().parents[2]
PORTFOLIO_ROOT: Final[Path] = PROJECT_ROOT.parent
DEFAULT_APPIUM_SERVER_URL: Final[str] = "http://127.0.0.1:4723"

APP_IDS: Final[dict[Platform, str]] = {
    "android": "com.wdiodemoapp",
    "ios": "org.wdiodemoapp",
}

DEFAULT_APP_CANDIDATES: Final[dict[Platform, tuple[Path, ...]]] = {
    "android": (
        PORTFOLIO_ROOT / "mobile-automation-wdio-ai" / "apps" / "android" / "wdio-demo.apk",
        Path.home() / "Documents" / "05_Portfolio" / "mobile-automation-wdio-ai" / "apps" / "android" / "wdio-demo.apk",
    ),
    "ios": (
        PORTFOLIO_ROOT / "mobile-automation-wdio-ai" / "apps" / "ios" / "wdio-demo.app",
        Path.home() / "Documents" / "05_Portfolio" / "mobile-automation-wdio-ai" / "apps" / "ios" / "wdio-demo.app",
    ),
}


def get_appium_server_url(override_url: str | None = None) -> str:
    """Return configured Appium 4 server URL."""
    return override_url or os.getenv("APPIUM_SERVER_URL", DEFAULT_APPIUM_SERVER_URL)


def get_app_id(platform: Platform) -> str:
    """Return Android package name or iOS bundle identifier."""
    return APP_IDS[platform]


def resolve_app_path(platform: Platform, app_path_override: str | None = None) -> Path:
    """Resolve target .apk or .app path from CLI/env override or shared portfolio apps dir."""
    raw_path = app_path_override or os.getenv("APP_PATH")
    if raw_path:
        candidate = Path(raw_path).expanduser().resolve()
        if not candidate.exists():
            raise FileNotFoundError(
                f"Target {platform} application artifact not found at '{candidate}'. "
                "Set APP_PATH or pass --app-path."
            )
        return candidate

    candidates = DEFAULT_APP_CANDIDATES[platform]
    for candidate in candidates:
        if candidate.exists():
            return candidate

    checked = ", ".join(str(path) for path in candidates)
    raise FileNotFoundError(
        f"Target {platform} application artifact not found in [{checked}]. "
        "Set APP_PATH or pass --app-path."
    )


def build_driver_options(
    platform: Platform,
    app_path_override: str | None = None,
) -> UiAutomator2Options | XCUITestOptions:
    """Build Appium-Python-Client options for UiAutomator2 (Android) or XCUITest (iOS)."""
    app_path = resolve_app_path(platform, app_path_override=app_path_override)

    if platform == "android":
        options = UiAutomator2Options()
        options.platform_name = "Android"
        options.automation_name = "UiAutomator2"
        options.device_name = os.getenv("ANDROID_DEVICE_NAME", "Pixel_8")
        options.platform_version = os.getenv("ANDROID_PLATFORM_VERSION", "14")
        options.app = str(app_path)
        options.app_wait_activity = "com.wdiodemoapp.MainActivity"
        options.auto_grant_permissions = True
        options.no_reset = False
        options.new_command_timeout = 120
        return options

    options_ios = XCUITestOptions()
    options_ios.platform_name = "iOS"
    options_ios.automation_name = "XCUITest"
    options_ios.device_name = os.getenv("IOS_DEVICE_NAME", "iPhone 16")
    options_ios.platform_version = os.getenv("IOS_PLATFORM_VERSION", "18.6")
    options_ios.app = str(app_path)
    options_ios.no_reset = False
    options_ios.new_command_timeout = 120
    options_ios.wda_launch_timeout = 120000
    return options_ios
