# MusicFlow

Минималистичная аудиоплатформа на Flask — загружай, слушай и делись музыкой.

## Возможности

- Загрузка треков (MP3, WAV, OGG до 50 МБ)
- Единый широкий плеер, закреплённый внизу всех страниц, с очередью, перемешиванием и повтором
- Личные плейлисты и избранное для зарегистрированных пользователей: очередь загруженных треков, следующий/предыдущий, перемешивание, повтор, перемотка и громкость
- Громкость плеера сохраняется в браузере
- Главная и каталог используют один общий плеер без дублирующих аудиоэлементов
- - Регистрация / вход / профиль
- CSRF, rate-limit по IP, security headers
- REST API + статистика
- Адаптивный тёмный UI

## Быстрый старт

```bash
# 1. Распакуй архив и перейди в папку
cd musicflow

# 2. Виртуальное окружение
python -m venv venv

# Windows:
venv\Scripts\activate

# Mac/Linux:
source venv/bin/activate

# 3. Зависимости
pip install -r requirements.txt

# 4. Окружение
cp .env.example .env
# Открой .env и задай SECRET_KEY:
#   python -c "import secrets; print(secrets.token_hex(32))"
# Опционально: DISCOGS_TOKEN с https://www.discogs.com/settings/developers

# 5. Запуск
python app.py
```

Открой: **http://127.0.0.1:5000**

### Аккаунт

Создай собственный аккаунт через страницу регистрации. Приложение не создаёт пользователя с общим демо-паролем автоматически.

## Структура

```
musicflow/
├── app.py              # Маршруты и API
├── models.py           # Users, Song + relationship
├── forms.py            # WTForms
├── requirements.txt
├── Procfile            # для Render / Heroku
├── .env.example
├── .gitignore
├── README.md
├── instance/           # SQLite (создаётся сама)
├── static/
│   ├── css/
│   └── music/          # загруженные файлы
└── templates/
    ├── base.html
    ├── index.html
    ├── music.html
    ├── login.html
    ├── register.html
    ├── profile.html
    ├── playlists.html
    ├── playlist_detail.html
    └── favorites.html
    └── upload.html
```

## API

| URL | Описание |
|-----|----------|
| GET /api/songs | Список (?search=&genre=&sort=&order=&limit=&offset=) |
| GET /api/songs/top | Топ по plays |
| GET /api/songs/new | Новые |
| GET /api/stats | Статистика |
| GET /api/genres | Жанры |
| GET/POST /playlists | Управление плейлистами |
| GET /favorites | Избранные треки |
| GET /play/<id> | Стрим файла |

## Важно

1. Не коммить venv/ — только requirements.txt
2. Не коммить .env — только .env.example
3. Токен Discogs и SECRET_KEY только в переменных окружения

## Лицензия

MIT
