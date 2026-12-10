"""Cross-platform Login Screen Object for Android and iOS."""

from __future__ import annotations

from appium.webdriver.common.appiumby import AppiumBy

from src.screens.base_screen import BaseScreen, Locator


class LoginScreen(BaseScreen):
    """Screen Object encapsulating authentication flow and native alert dialogs."""

    screen_locator: Locator = (AppiumBy.ACCESSIBILITY_ID, "Login-screen")
    _email_input: Locator = (AppiumBy.ACCESSIBILITY_ID, "input-email")
    _password_input: Locator = (AppiumBy.ACCESSIBILITY_ID, "input-password")
    _login_button: Locator = (AppiumBy.ACCESSIBILITY_ID, "button-LOGIN")

    @property
    def _alert_title_locator(self) -> Locator:
        if self.is_android:
            return (AppiumBy.ID, "com.wdiodemoapp:id/alert_title")
        return (
            AppiumBy.IOS_PREDICATE,
            'type == "XCUIElementTypeStaticText" AND name == "Success"',
        )

    @property
    def _alert_message_locator(self) -> Locator:
        if self.is_android:
            return (AppiumBy.ID, "android:id/message")
        return (
            AppiumBy.IOS_PREDICATE,
            'type == "XCUIElementTypeStaticText" AND name == "You are logged in!"',
        )

    @property
    def _alert_ok_button_locator(self) -> Locator:
        if self.is_android:
            return (AppiumBy.ID, "android:id/button1")
        return (AppiumBy.ACCESSIBILITY_ID, "OK")

    def login(self, email: str, password: str) -> None:
        """Fill credentials using DLP-protected input wrapper and tap LOGIN."""
        self.send_keys(self._email_input, email, is_sensitive=False)
        self.send_keys(self._password_input, password, is_sensitive=True)
        self.tap(self._login_button)

    def get_alert_title(self) -> str:
        """Read native confirmation alert title."""
        return self.get_text(self._alert_title_locator)

    def get_alert_message(self) -> str:
        """Read native confirmation alert message."""
        return self.get_text(self._alert_message_locator)

    def close_alert(self) -> None:
        """Dismiss native confirmation alert and normalize iOS focus state."""
        self.tap(self._alert_ok_button_locator)
        if self.is_ios:
            headers = self.driver.find_elements(
                AppiumBy.IOS_PREDICATE,
                'type == "XCUIElementTypeStaticText" AND name == "Login / Sign up Form"',
            )
            if headers:
                headers[0].click()
