# Как обновить архивы ML Gym

## macOS

В [ML Gym for macOS](https://github.com/RepairTheSystem/ml-gym/actions/workflows/macos.yml) выбери Run workflow на ветке main. По умолчанию обе версии останутся временными артефактами. Флажок Publish запускает выпуск на GitHub Releases после проверок на обеих архитектурах.

На каждом Mac сборщик проверяет SHA256 [интерпретатора Astral](https://github.com/astral-sh/python-build-standalone/releases/tag/20261211), устанавливает библиотеки в него и пакует файлы из разрешённого списка. На Intel используются NumPy 1.26.4 и [PyTorch 2.2.2](https://pypi.org/project/torch/2.2.2/), на Apple Silicon — версии из `requirements-lite.txt`. После распаковки в другую папку тесты запускают сервер, проверяют изоляцию профиля, эталонные ответы, редактор и работу в браузере. Проверка Gatekeeper при скачивании через Finder в CI не выполняется.

## Windows и Lite

Выполняй команды из корня `ml-gym` в PowerShell, используя Python 3.11–3.13. Если менялся интерфейс, сначала выполни `pnpm run build`. При смене его зависимостей актуализируй `distribution/FRONTEND-NOTICES.txt`.

## Повторный выпуск

Когда дистрибутивы уже есть в `build/win64`, достаточно одной команды.

```powershell
python distribution/build_release.py
```

Она создаёт два ZIP и `release/SHA256SUMS.txt`. Скрипт проверяет контрольные суммы CPython и всех wheel, целостность ZIP и имена файлов в архиве. Приложение упаковывается по списку `FILES`, его нужно обновить при добавлении модулей. Скопируй друзьям только нужный ZIP.

## Как заполнить пустой кэш

Для переносимой версии используются [официальный встраиваемый Python 3.13.17](https://www.python.org/downloads/release/python-31317/) и зафиксированные в `distribution/wheels.json` пакеты. Нужен интернет.

```powershell
New-Item -ItemType Directory -Force -Path build/win64/wheels | Out-Null
Invoke-WebRequest -Uri https://www.python.org/ftp/python/3.13.17/python-3.13.17-embed-amd64.zip -OutFile build/win64/cpython.zip
$manifest = Get-Content -Raw -Path distribution/wheels.json | ConvertFrom-Json
$manifest.PSObject.Properties | ForEach-Object {
    $parts = $_.Name.Split('-')
    "$($parts[0])==$($parts[1]) --hash=sha256:$($_.Value)"
} | Set-Content -Encoding ascii -Path build/win64/locked.txt
python -m pip --isolated download --no-deps --require-hashes --only-binary=:all: --platform win_amd64 --implementation cp --python-version 3.13 --abi cp313 --dest build/win64/wheels --index-url https://pypi.org/simple -r build/win64/locked.txt
python distribution/build_release.py
```

## Проверка получившегося ZIP

Выбери новую папку. Для проверки интерфейса нужны установленные зависимости разработки, Chrome и свободный порт 8775. Скрипт использует одноразовый профиль приложения и запускает его без GPT.

```powershell
$qa = Join-Path 'build' ('check-' + [guid]::NewGuid().ToString('N'))
python -m zipfile -e release/ML-Gym-Windows-x64.zip $qa
$env:GYM_BUNDLE_ROOT = (Resolve-Path (Join-Path $qa ML-Gym)).Path
try {
    & (Join-Path $env:GYM_BUNDLE_ROOT START.cmd) --prepare-only
    python distribution/check_bundle.py $env:GYM_BUNDLE_ROOT --full
    node tests/browser.cjs
} finally {
    Remove-Item Env:GYM_BUNDLE_ROOT
}
```

Для Lite используй другой каталог, подставь `ML-Gym-Lite.zip` и пропусти `check_bundle.py`. Этот скрипт проверяет изоляцию встроенного интерпретатора и рассчитан именно на Windows x64. Проверка браузером работает для обеих версий на Windows.
