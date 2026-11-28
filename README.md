# Лабораторная работа №3 — вариант 3

Веб-приложение на Flask изменяет яркость загруженного изображения и показывает исходную/обработанную картинки вместе с RGB-гистограммами.

## Функциональность
- загрузка PNG, JPG, JPEG, WEBP или BMP (до 8 МБ);
- коэффициент яркости от 0 до 2: 0 — чёрный, 1 — исходная яркость, 2 — увеличение вдвое;
- проверка простой арифметической CAPTCHA;
- вывод двух изображений и двух RGB-гистограмм;
- история обработки в SQLite: дата и время, имя файла и коэффициент яркости (последние 50 записей);
- базовые автоматические тесты и GitHub Actions CI;
- конфигурация деплоя на Render.

> CAPTCHA здесь учебная и локальная: арифметический пример хранится в серверной сессии. Для публичного сервиса следует использовать полноценную CAPTCHA с серверной проверкой токена.

## Запуск локально (Windows / PowerShell)

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
$env:SECRET_KEY = "replace-with-a-random-secret"
python app.py
```

Откройте http://127.0.0.1:5000

Для Linux/macOS активация окружения:
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
export SECRET_KEY="replace-with-a-random-secret"
python app.py
```

## Тестирование

```bash
pytest -q
```

## GitHub и CI

1. Создайте пустой репозиторий на GitHub.
2. Распакуйте проект, откройте терминал в папке проекта.
3. Выполните команды:

```bash
git init
git add .
git commit -m "Lab 3: brightness web app"
git branch -M main
git remote add origin https://github.com/YOUR_NAME/YOUR_REPOSITORY.git
git push -u origin main
```

После push откройте вкладку **Actions**: workflow `CI` установит зависимости и запустит тесты на каждый push и pull request.

## Деплой на Render

1. Войдите в Render и создайте **New + → Blueprint**.
2. Подключите созданный GitHub-репозиторий.
3. Render прочитает `render.yaml`, установит зависимости и запустит Gunicorn.
4. После успешного деплоя откройте выданный Render URL. Проверка `/health` должна вернуть `{"status":"ok"}`.

Для отдельного Web Service можно указать:
- Build command: `pip install -r requirements.txt`
- Start command: `gunicorn app:app`
- Environment variable: `SECRET_KEY` — случайная длинная строка.

## Структура проекта

```text
lab3_brightness/
├── app.py
├── instance/             # база history.db создаётся автоматически
├── requirements.txt
├── Procfile
├── render.yaml
├── templates/
│   ├── index.html
│   └── result.html
├── static/
│   └── styles.css
├── tests/
│   └── test_app.py
└── .github/
    └── workflows/
        └── ci.yml
```

## Кратко об алгоритме

1. Flask получает файл и коэффициент яркости из HTML-формы.
2. Сервер проверяет CAPTCHA, формат, размер файла и диапазон коэффициента.
3. Pillow применяет `ImageEnhance.Brightness`.
4. Matplotlib строит гистограммы значений каналов R, G и B (0–255).
5. Результат и графики выводятся на странице.
6. Дата, имя файла и коэффициент яркости сохраняются в SQLite и отображаются в таблице истории на главной странице.

## Что приложить к отчёту

- скриншот формы с выбранным файлом и коэффициентом;
- скриншот страницы результата с двумя изображениями и двумя гистограммами;
- скриншот успешного запуска `pytest -q`;
- скриншот успешного workflow в GitHub Actions;
- скриншот опубликованного приложения на Render;
- листинг `app.py`, шаблонов и workflow;
- описание структуры проекта и команд запуска/деплоя.

Скриншоты GitHub Actions и Render нужно сделать после публикации проекта в собственных аккаунтах.
