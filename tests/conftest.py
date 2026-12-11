import os
import io
import sys
import pytest

# До импорта app.py выставляем окружение, иначе приложение упадёт на SECRET_KEY
os.environ.setdefault('SECRET_KEY', 'test-secret-key-' + 'x' * 32)
os.environ.setdefault('FLASK_DEBUG', '0')

from app import app as flask_app, db, login_attempts  # noqa: E402
from models import Users, Song, Playlist, PlaylistTrack, Favorite  # noqa: E402


@pytest.fixture()
def app(tmp_path):
    upload_dir = tmp_path / 'music'
    upload_dir.mkdir()

    flask_app.config.update(
        TESTING=True,
        WTF_CSRF_ENABLED=False,
        # База только в оперативной памяти
        SQLALCHEMY_DATABASE_URI='sqlite:///:memory:',
        UPLOAD_FOLDER=str(upload_dir),
        SERVER_NAME='localhost',
    )

    # Проверка, что мы точно не используем music.db
    uri = flask_app.config.get('SQLALCHEMY_DATABASE_URI', '')
    assert 'music.db' not in uri, "КРИТИЧЕСКАЯ ОШИБКА: Тесты используют реальную базу!"

    with flask_app.app_context():
        db.drop_all()   # Очищает только виртуальную память
        db.create_all() # Создает таблицы в виртуальной памяти
        login_attempts.clear()
        yield flask_app
        db.session.remove()
        db.drop_all()
        login_attempts.clear()


@pytest.fixture()
def client(app):
    return app.test_client()


@pytest.fixture()
def db_session(app):
    return db.session


@pytest.fixture()
def user_factory(app):
    def _create(username='alice', email='alice@example.com', password='Passw0rd!'):
        with app.app_context():
            user = Users(username=username, email=email)
            user.set_password(password)
            db.session.add(user)
            db.session.commit()
            return user.id, username, password
    return _create


@pytest.fixture()
def auth_client(client, user_factory):
    user_id, username, password = user_factory()
    with client.session_transaction() as sess:
        sess['_user_id'] = str(user_id)
        sess['_fresh'] = True
    return client


@pytest.fixture()
def song_factory(app, user_factory):
    """Создаёт трек и реальный файл в UPLOAD_FOLDER."""
    def _create(title='Track', artist='Artist', genre='Pop',
                duration='3:45', plays=0, user_id=None, write_file=True):
        if user_id is None:
            user_id, _, _ = user_factory(
                username=f'u{os.urandom(4).hex()}',
                email=f'{os.urandom(4).hex()}@example.com',
            )
        filename = f'{os.urandom(6).hex()}.mp3'
        if write_file:
            path = os.path.join(flask_app.config['UPLOAD_FOLDER'], filename)
            with open(path, 'wb') as f:
                f.write(b'ID3\x03\x00\x00\x00\x00\x00\x00')
        with app.app_context():
            song = Song(
                title=title, artist=artist, genre=genre, duration=duration,
                filename=filename, plays=plays, user_id=user_id,
            )
            db.session.add(song)
            db.session.commit()
            return song.id
    return _create


@pytest.fixture()
def sample_song(song_factory):
    return song_factory(title='Test Track', artist='Tester', genre='Pop')