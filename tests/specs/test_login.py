"""Cross-platform Mobile E2E tests for Authentication Flow & DLP Observability."""

from __future__ import annotations

import allure
import pytest
from appium.webdriver.common.appiumby import AppiumBy
from appium.webdriver.webdriver import WebDriver

from src.screens.login_screen import LoginScreen
from src.screens.tab_bar import TabBar
from src.utils.artifact_collector import ArtifactCollector


@allure.epic("Mobile Banking E2E")
@allure.feature("Authentication Flow (wdio-demo)")
class TestLoginFlow:
    """Reference E2E suite mirroring enterprise mobile fintech QA architecture."""

    @pytest.mark.smoke
    @allure.story("Successful Login")
    @allure.title("Verify user can authenticate with valid credentials on Android/iOS")
    def test_successful_login(
        self,
        isolated_app: WebDriver,
        artifact_collector: ArtifactCollector,
    ) -> None:
        tab_bar = TabBar(isolated_app, collector=artifact_collector)
        login_screen = LoginScreen(isolated_app, collector=artifact_collector)

        with allure.step("Navigate to Login tab"):
            assert tab_bar.wait_for_is_shown()
            tab_bar.open_login()
            assert login_screen.wait_for_is_shown()

        with allure.step("Submit valid credentials via DLP-safe send_keys wrapper"):
            login_screen.login("senior.sdet@bank.local", "SuperSecret123!")

        with allure.step("Verify native confirmation alert and dismiss"):
            assert login_screen.get_alert_title() == "Success"
            assert login_screen.get_alert_message() == "You are logged in!"
            login_screen.close_alert()

    @pytest.mark.dlp
    @allure.story("DLP Observability on Failure")
    @allure.title("Verify failure artifacts (.log, .xml, .png) are sanitized before Allure/AI triage")
    def test_capture_sanitized_artifacts_on_failure(
        self,
        isolated_app: WebDriver,
        artifact_collector: ArtifactCollector,
    ) -> None:
        tab_bar = TabBar(isolated_app, collector=artifact_collector)
        login_screen = LoginScreen(isolated_app, collector=artifact_collector)

        with allure.step("Navigate to Login tab and enter sensitive credentials"):
            assert tab_bar.wait_for_is_shown()
            tab_bar.open_login()
            assert login_screen.wait_for_is_shown()
            login_screen.login("qa.lead@bank.local", "MySensitivePass999")

        with allure.step("Trigger intentional selector timeout to validate DLP failure capture"):
            login_screen.wait_for_element(
                (AppiumBy.ACCESSIBILITY_ID, "button-BIOMETRIC-LOGIN-NON-EXISTENT"),
                timeout=3.0,
            )
