# Cross-Platform Mobile E2E Framework (Python 3.14 + Pytest + Appium 4 + Local AI Triage)

Фреймворк кросс-платформенной мобильной E2E-автоматизации (**Android + iOS**) на базе **Python 3.14 + Pytest + Appium-Python-Client (Appium 4)** с двухэтапной **Defense-in-Depth DLP-защитой**, отчётами **Allure**, локальной AI-диагностикой падений (**Ollama `qwen2.5-coder:latest`**, режим **Zero Cloud Egress**) и **Zero-Leak Telegram-алертингом** для банковского и финтех-контура.

Поддерживает запуск как через **GitHub Actions Self-Hosted Mac Runner** (`.github/workflows/mobile-pytest-ai.yml` с выбором платформы `android` / `ios` / `both`), так и в закрытом контуре **GitLab Self-Managed** (`.gitlab-ci.yml`).

## Связанная экосистема (Zero-Egress QA Portfolio)

- **[`ai-test-failure-analyzer`](https://github.com)** — централизованный CLI-движок локальной AI-диагностики падений на базе Ollama с двусторонним DLP-фильтром (Pre-LLM и Post-LLM Gate).
- **[`mobile-automation-wdio-ai`](https://github.com)** — эталонный мобильный E2E-фреймворк на TypeScript / WebdriverIO v10 / Appium 4 с аналогичной Zero-Leak архитектурой.
- **[`mobile-automation-pytest-ai`](https://github.com)** *(текущий репозиторий)* — Python 3.14 / Pytest / Appium 4 реализация под enterprise-стандарты финтеха.

## Архитектура решения

```mermaid
flowchart TD
    A["GitHub / GitLab<br/>Repository"] -->|Manual Dispatch / CI| B["Self-Hosted Runner<br/>macOS Apple Silicon"]
    B --> C1["Appium 4 + UiAutomator2<br/>Android Emulator (Pixel_8)"]
    B --> C2["Appium 4 + XCUITest<br/>iOS Simulator (iPhone 16)"]
    C1 & C2 -->|send_keys + conftest.py| D["Sanitizer + ArtifactCollector<br/>DLP Masking (Stage 1)"]
    D --> E["artifacts/failures/<br/>*.log + *.xml + *.png"]
    E -->|Allure Report| R["allure-pytest<br/>Sanitized Attachments Only"]
    E -->|if: failure| F["ai-test-failure-analyzer<br/>cli.py --dir artifacts/failures/"]
    F -->|Zero Cloud Egress| G["Local Ollama<br/>qwen2.5-coder:latest"]
    G -->|Sanitized Verdict Only| I["Telegram Bot API<br/>Zero-Leak Alerting (Stage 2)"]
```

## Ключевые инженерные особенности

1. **Cross-Platform Screen Object Model (`Android` & `iOS`):**
   - Единый тестовый набор (`tests/specs/test_login.py`) и Screen Objects (`TabBar`, `LoginScreen`, `BaseScreen`) запускаются на обеих платформах через `--platform=android` или `--platform=ios`.
   - Платформозависимые локаторы системных алертов, фокус клавиатуры iOS и изоляция сессий (`terminate_app` / `activate_app`) инкапсулированы в `BaseScreen` / `LoginScreen` / `conftest.py`.
2. **Двухэтапная DLP-защита (Defense-in-Depth):**
   - **Этап 1 — обёртка ввода и фикстуры (`src/utils/sanitizer.py`, `src/screens/base_screen.py`, `tests/conftest.py`):**
     - Метод `BaseScreen.send_keys(..., is_sensitive=...)` маскирует чувствительный ввод до попадания в `logging` и трассировку команд.
     - `Sanitizer` редактирует карты (Uzcard `8600`, Humo `9860`, Visa, Mastercard), телефоны `+998`, 14-значный ПИНФЛ в XML-атрибутах (`text`, `value`, `label`, `content-desc`), JWT/Bearer-токены, пароли, OTP, CVV и email.
     - `ArtifactCollector` сохраняет очищенные `.log`, `.xml` и `.png`, а `conftest.py` прикрепляет к `allure-pytest` строго санитизированные файлы до перезапуска приложения.
   - **Этап 2 — локальный AI-разбор и фильтрация периметра (`ai-test-failure-analyzer`):**
     - На шаге анализа падений вызывается `ai-test-failure-analyzer/cli.py --dir artifacts/failures/` в строгом режиме **Zero Cloud Egress** (`GEMINI_API_KEY=""`, только локальная Ollama `http://localhost:11434/v1`).
     - В Telegram и GitHub Step Summary передаётся только очищенный структурированный диагноз без сырых логов, скриншотов и XML-дампов.
3. **Наблюдаемость и контроль DLP в CI/CD (`-m smoke` vs полный прогон):**
   - `test_successful_login` (`@pytest.mark.smoke`) — проверяет целевой пользовательский сценарий авторизации с маскированием чувствительных полей.
   - `test_capture_sanitized_artifacts_on_failure` (`@pytest.mark.dlp`) — контрольный negative-тест наблюдаемости: намеренно обращается к несуществующему локатору `button-BIOMETRIC-LOGIN-NON-EXISTENT`, чтобы подтвердить DLP-маскирование `.log`/`.xml` и работу локального AI Triage в CI.
4. **Управляемый жизненный цикл ресурсов CI/CD:**
   - На шагах `if: always()` гарантированно останавливаются процесс Appium 4, Android Emulator (`adb emu kill`) и iOS Simulator (`xcrun simctl shutdown all`).

## Пример результата AI Failure Triage (GitHub Step Summary)

При падении теста локальная LLM (`qwen2.5-coder:latest`) автоматически классифицирует сбой и публикует отчёт в сводке CI-прогона без отправки данных во внешние облака:

```text
=== AI ОТЧЁТ О ПАДЕНИИ ТЕСТА ===
Тест:         capture_sanitized_artifacts_on_failure
Модель/режим: Ollama Local Zero-Egress (qwen2.5-coder:latest)
Категория:    LOCATOR_CHANGED (уверенность: 95%)
Flaky-тест:   Нет
Причина:      Элемент с accessibility id 'button-BIOMETRIC-LOGIN-NON-EXISTENT' не найден на экране
Что делать:   Обновите локатор элемента 'button-BIOMETRIC-LOGIN-NON-EXISTENT' в тестах
```

## Структура проекта

```text
mobile-automation-pytest-ai/
├── .github/workflows/
│   └── mobile-pytest-ai.yml      # GitHub Actions (Self-Hosted Mac, Android/iOS, Ollama, Telegram)
├── .gitlab-ci.yml                # GitLab CI/CD pipeline (On-Premise Shell Runner)
├── pytest.ini                    # Конфигурация Pytest, маркеры и allure-results
├── requirements.txt              # Зависимости Python 3.14 (Appium-Python-Client, pytest, allure-pytest, ruff)
├── src/
│   ├── config/
│   │   └── capabilities.py       # UiAutomator2Options / XCUITestOptions и разрешение путей к .apk/.app
│   ├── screens/
│   │   ├── base_screen.py        # Базовый Screen Object, ожидания и DLP-обёртка send_keys
│   │   ├── tab_bar.py            # Навигация TabBar
│   │   └── login_screen.py       # Экран авторизации и нативные алерты Android/iOS
│   └── utils/
│       ├── sanitizer.py          # Регулярные DLP-правила и редактирование команд
│       └── artifact_collector.py # Буфер трассировки и запись .log/.xml/.png
├── tests/
│   ├── conftest.py               # --platform, Appium session, capture_failure, Allure, terminate/activate
│   ├── specs/
│   │   └── test_login.py         # Эталонные тесты (test_successful_login + DLP observability test)
│   └── unit/                     # Быстрые offline unit-тесты (без запуска Appium)
└── docs/                         # Локальная эксплуатационная документация (.gitignore)
```

## Локальный запуск

```bash
# 1. Создание и активация виртуального окружения (Python 3.14+)
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# 2. Линтинг и быстрые offline unit-тесты DLP-слоя
ruff check src tests
pytest tests/unit -m unit

# 3. Запуск Appium 4 в отдельном терминале
appium --address 127.0.0.1 --port 4723 --relaxed-security

# 4. Запуск Android E2E-тестов (полный набор или только smoke)
pytest tests/specs --platform=android
pytest tests/specs --platform=android -m smoke

# 5. Запуск iOS E2E-тестов (полный набор или только smoke)
pytest tests/specs --platform=ios
pytest tests/specs --platform=ios -m smoke

# 6. Локальный AI-разбор падений (Zero Cloud Egress)
LLM_MODEL="qwen2.5-coder:latest" \
  ~/Documents/05_Portfolio/ai-test-failure-analyzer/.venv/bin/python \
  ~/Documents/05_Portfolio/ai-test-failure-analyzer/cli.py --dir artifacts/failures/
```
