"""Base Screen Object with explicit waits and DLP-protected send_keys wrapper."""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING

from selenium.webdriver.support import expected_conditions as ec
from selenium.webdriver.support.ui import WebDriverWait

from src.utils.sanitizer import Sanitizer

if TYPE_CHECKING:
    from appium.webdriver.webdriver import WebDriver
    from appium.webdriver.webelement import WebElement

    from src.utils.artifact_collector import ArtifactCollector

Locator = tuple[str, str]
logger = logging.getLogger(__name__)


class BaseScreen:
    """Shared cross-platform mobile screen primitives with DLP-safe command tracing."""

    screen_locator: Locator

    def __init__(self, driver: WebDriver, collector: ArtifactCollector | None = None) -> None:
        self.driver = driver
        self._collector = collector

    @property
    def is_android(self) -> bool:
        """Return True when the active Appium session runs on Android."""
        return str(self.driver.capabilities.get("platformName", "")).lower() == "android"

    @property
    def is_ios(self) -> bool:
        """Return True when the active Appium session runs on iOS."""
        return str(self.driver.capabilities.get("platformName", "")).lower() == "ios"

    def _record(self, command: str, *args: object) -> None:
        if self._collector is not None:
            self._collector.record_command(command, args)

    def wait_for_is_shown(self, *, is_shown: bool = True, timeout: float = 15.0) -> bool:
        """Wait until the screen root element becomes visible or hidden."""
        self._record("wait_for_is_shown", self.screen_locator, is_shown)
        wait = WebDriverWait(self.driver, timeout)
        if is_shown:
            element = wait.until(ec.visibility_of_element_located(self.screen_locator))
            return element.is_displayed()
        return bool(wait.until(ec.invisibility_of_element_located(self.screen_locator)))

    def wait_for_element(self, locator: Locator, timeout: float = 10.0) -> WebElement:
        """Wait for element visibility and return it."""
        self._record("find_element", locator)
        return WebDriverWait(self.driver, timeout).until(ec.visibility_of_element_located(locator))

    def tap(self, locator: Locator, timeout: float = 10.0) -> None:
        """Wait for element visibility and tap it."""
        element = self.wait_for_element(locator, timeout=timeout)
        self._record("tap", locator)
        element.click()

    def send_keys(
        self,
        locator: Locator,
        value: str,
        *,
        is_sensitive: bool = False,
        clear_first: bool = True,
        timeout: float = 10.0,
    ) -> None:
        """DLP-safe wrapper over element input: masks secrets in logs and command trace."""
        element = self.wait_for_element(locator, timeout=timeout)
        if clear_first:
            self._record("clear", locator)
            element.clear()

        masked_value = Sanitizer.mask_input_for_log(value, is_sensitive=is_sensitive)
        logger.info("Entering text into %s: %s", locator, masked_value)
        # Always record under 'send_keys' so Sanitizer redacts raw input in failure trace
        self._record("send_keys", locator, value)
        element.send_keys(value)

    def set_text(
        self,
        locator: Locator,
        value: str,
        *,
        is_sensitive: bool = False,
        timeout: float = 10.0,
    ) -> None:
        """Alias for DLP-safe send_keys wrapper."""
        self.send_keys(locator, value, is_sensitive=is_sensitive, timeout=timeout)

    def get_text(self, locator: Locator, timeout: float = 10.0) -> str:
        """Wait for element visibility and return its text."""
        element = self.wait_for_element(locator, timeout=timeout)
        self._record("get_text", locator)
        return element.text
