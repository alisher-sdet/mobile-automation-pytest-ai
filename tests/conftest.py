"""Pytest fixtures, CLI options, DLP failure capture, and Appium session isolation."""

from __future__ import annotations

from collections.abc import Generator
from pathlib import Path
from typing import cast

import allure
import pytest
from appium import webdriver
from appium.webdriver.webdriver import WebDriver
from dotenv import load_dotenv

from src.config.capabilities import (
    Platform,
    build_driver_options,
    get_app_id,
    get_appium_server_url,
)
from src.utils.artifact_collector import ArtifactCollector

load_dotenv()


def pytest_addoption(parser: pytest.Parser) -> None:
    """Register CLI flags for cross-platform mobile execution."""
    parser.addoption(
        "--platform",
        action="store",
        default="android",
        choices=("android", "ios"),
        help="Target mobile platform: android or ios (default: android)",
    )
    parser.addoption(
        "--app-path",
        action="store",
        default=None,
        help="Optional override path to .apk or .app binary",
    )
    parser.addoption(
        "--appium-url",
        action="store",
        default=None,
        help="Optional override URL for Appium 4 server",
    )


@pytest.hookimpl(tryfirst=True, hookwrapper=True)
def pytest_runtest_makereport(
    item: pytest.Item, call: pytest.CallInfo[None]
) -> Generator[None, pytest.TestReport, None]:
    """Attach phase execution report (setup/call/teardown) to each pytest Item."""
    outcome = yield
    report = outcome.get_result()
    setattr(item, f"rep_{report.when}", report)


@pytest.fixture(scope="session")
def platform(request: pytest.FixtureRequest) -> Platform:
    """Return active mobile platform selected via --platform CLI flag."""
    return cast(Platform, request.config.getoption("--platform"))


@pytest.fixture(scope="session")
def artifact_collector() -> ArtifactCollector:
    """Provide shared ArtifactCollector writing DLP-sanitized artifacts."""
    return ArtifactCollector(failures_dir=Path("artifacts/failures"))


@pytest.fixture(scope="session")
def driver(request: pytest.FixtureRequest, platform: Platform) -> Generator[WebDriver, None, None]:
    """Create and tear down the Appium 4 WebDriver session."""
    app_path = request.config.getoption("--app-path")
    server_url = get_appium_server_url(request.config.getoption("--appium-url"))
    options = build_driver_options(platform, app_path_override=app_path)

    appium_driver = webdriver.Remote(command_executor=server_url, options=options)
    try:
        yield appium_driver
    finally:
        appium_driver.quit()


@pytest.fixture
def isolated_app(
    driver: WebDriver,
    platform: Platform,
    artifact_collector: ArtifactCollector,
    request: pytest.FixtureRequest,
) -> Generator[WebDriver, None, None]:
    """Reset command history, capture sanitized failure artifacts, and isolate app state."""
    artifact_collector.reset_history()
    try:
        yield driver
    finally:
        rep_call = getattr(request.node, "rep_call", None)
        rep_setup = getattr(request.node, "rep_setup", None)
        failed_report = next(
            (rep for rep in (rep_setup, rep_call) if rep is not None and rep.failed),
            None,
        )

        if failed_report is not None:
            suite_name = request.node.parent.name if request.node.parent else "pytest"
            error_text = str(getattr(failed_report, "longreprtext", "") or failed_report.longrepr)
            artifacts = artifact_collector.capture_failure(
                suite_name=suite_name,
                test_name=request.node.name,
                error_text=error_text,
                driver=driver,
            )

            if artifacts.png_path and artifacts.png_path.exists():
                allure.attach.file(
                    str(artifacts.png_path),
                    name="Failure Screenshot",
                    attachment_type=allure.attachment_type.PNG,
                )
            if artifacts.xml_path.exists():
                allure.attach.file(
                    str(artifacts.xml_path),
                    name="Sanitized Page Source (XML)",
                    attachment_type=allure.attachment_type.XML,
                )
            if artifacts.log_path.exists():
                allure.attach.file(
                    str(artifacts.log_path),
                    name="Sanitized Command Trace (LOG)",
                    attachment_type=allure.attachment_type.TEXT,
                )

        app_id = get_app_id(platform)
        driver.terminate_app(app_id)
        driver.activate_app(app_id)
