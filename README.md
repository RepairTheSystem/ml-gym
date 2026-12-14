# ML Gym

Практикум для ML-собеседований. В браузере можно написать решение на Python или SQL, посмотреть таблицу или график, пройти проверку на новых данных и вернуться к ошибкам. В банке 96 задач.

[![Открыть в GitHub Codespaces](https://github.com/codespaces/badge.svg)](https://codespaces.new/RepairTheSystem/ml-gym?quickstart=1)
[![Проверки](https://github.com/RepairTheSystem/ml-gym/actions/workflows/ci.yml/badge.svg)](https://github.com/RepairTheSystem/ml-gym/actions/workflows/ci.yml)

## Первая тренировка без установки

1. [Открой ML Gym в GitHub Codespaces](https://codespaces.new/RepairTheSystem/ml-gym?quickstart=1) и войди в свой GitHub. Создай личный Codespace или возобнови существующий.
2. При первом запуске дождись установки библиотек. Если тренажёр не открылся автоматически, выбери в редакторе вкладку **Ports** и нажми значок глобуса **Open in Browser** у порта **8765 · ML Gym**. Открой отдельную вкладку браузера.
3. Оставь «Все библиотеки» и 35 минут, нажми **Начать тренировку**. В первой задаче на NumPy нужно получить по одному среднему баллу на каждый документ.
4. Допиши функцию `solve`. **Запустить** покажет открытый пример, **Проверить** прогонит дополнительные тесты. Таблицы можно вывести через `display(df)`. Для графика верни объект Figure. В SQL достаточно одного запроса.

### Как продолжить завтра

Останови среду через **Stop codespace** на [странице Codespaces](https://github.com/codespaces). Для продолжения открой ту же среду. Прогресс хранится в `data/gym.sqlite3` внутри неё. Новая среда начинает с чистого журнала. При удалении Codespace его данные пропадут. Для резервной копии останови приложение и сохрани файл БД отдельно.

У каждого участника своя среда со своей [квотой GitHub](https://docs.github.com/en/billing/concepts/product-billing/github-codespaces). Код выполняется с правами пользователя внутри этой среды. **Оставь порт приватным**, запускай только свой код и не добавляй ключи и рабочие данные. Друзьям отправляй ссылку на создание Codespace из этого README. В облачном режиме доступны локальный подбор и три уровня подсказок, обращения к GPT отключены.

Если порта нет, в терминале Codespaces выполни `bash .devcontainer/start.sh`. При ошибке проверь вывод и `data/ml-gym.log`.

## Автономная версия для Mac

В [GitHub Releases](https://github.com/RepairTheSystem/ml-gym/releases) выбери ZIP для **Apple Silicon** (чип серии M) или **Intel**. Распакуй его целиком и открой `START.command`. Python и библиотеки входят в архив. Код и журнал остаются на Mac. Для работы с собственным входом в Codex CLI предусмотрен `START-Codex.command`.

У архивов нет подписи Apple Developer ID и нотариальной проверки Apple. Если macOS заблокирует запуск, воспользуйся ссылкой на Codespaces выше.

## Что внутри

- **Тренировка** подбирает задачи по истории попыток и срокам повторения. Основные библиотеки — NumPy, pandas, PyTorch, Matplotlib и Seaborn.
- **Кейс недели** посвящён поиску для RAG, сравнению ответов двух моделей или работе с эмбеддингами.
- **Собеседование** ограничено таймером на 30, 35 или 40 минут. Помощь доступна после завершения.
- **Практикумы по выбору** включают SQL на SQLite, классический ML и рекомендательные системы.
- **История и прогресс** показывают решения, подсказки, самостоятельные ответы и темы для повторения.

[Карта навыков](docs/skills.md) · [Как подбираются задания](docs/personalization.md) · [Подсказки и самостоятельность](docs/tutor-evidence.md)

## Локальный запуск и разработка

Нужны Python 3.12, Node.js 24 и pnpm 11. Создай виртуальное окружение командой `python -m venv .venv`. Активируй его через `source .venv/bin/activate` в Bash или `.\.venv\Scripts\Activate.ps1` в PowerShell.

```sh
python -m pip install -r requirements.txt
pnpm install --frozen-lockfile
pnpm run build
python start.py --offline
```

Откроется [локальный тренажёр](http://127.0.0.1:8765/). Для остановки нажми Ctrl+C. Локально Python работает с правами твоей учётной записи. Не публикуй сервер в сеть.

Для необязательного разбора через GPT установи Codex CLI, войди под своей учётной записью и запусти `python start.py` без флага `--offline`. Модель может получать условие, решение, результат проверки, вопросы и сводку попыток. Запросы расходуют твой лимит. Для оценки правильности используются тесты.

## Проверки

[GitHub Actions](https://github.com/RepairTheSystem/ml-gym/actions) проверяет сборку и запуск контейнера, тесты API, все эталонные решения и работу в браузере при push в main и при pull request.

```sh
python -m unittest discover -s tests -p "test_*.py"
python scripts/verify_catalog.py
node tests/browser.cjs
```

Для последнего шага нужен Chrome. Инструкции по выпуску архивов находятся в [distribution/BUILD.md](distribution/BUILD.md).
