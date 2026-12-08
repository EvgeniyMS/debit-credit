# Debit Credit

Учёт личных финансов: Django + PostgreSQL.

## Запуск

1. Клонировать репозиторий.
2. `python3 -m venv venv && source venv/bin/activate`
3. `pip install -r requirements.txt`
4. Скопировать `.env.example` → `.env`, заполнить пароль БД.
5. `python manage.py migrate`
6. `python manage.py runserver`

## Структура

- `debit_credit/` — настройки Django-проекта.
- `finance/` — приложение: модели, админка, dashboard.
