"""Bottom navigation TabBar Screen Object for wdio-demo app."""

from __future__ import annotations

from appium.webdriver.common.appiumby import AppiumBy

from src.screens.base_screen import BaseScreen, Locator


class TabBar(BaseScreen):
    """Cross-platform navigation bar shared across Android and iOS."""

    screen_locator: Locator = (AppiumBy.ACCESSIBILITY_ID, "Home")
    _login_tab: Locator = (AppiumBy.ACCESSIBILITY_ID, "Login")
    _forms_tab: Locator = (AppiumBy.ACCESSIBILITY_ID, "Forms")

    def open_login(self) -> None:
        """Navigate to the Login tab."""
        self.tap(self._login_tab)

    def open_forms(self) -> None:
        """Navigate to the Forms tab."""
        self.tap(self._forms_tab)
