import io


def _file_bytes():
    return io.BytesIO(b'ID3\x03\x00\x00\x00\x00\x00\x00')


def test_upload_requires_login(client):
    resp = client.get('/upload')
    assert resp.status_code == 302
    assert '/login' in resp.headers['Location']


def test_upload_valid_track(auth_client, app):
    resp = auth_client.post('/upload', data={
        'title': 'My Song',
        'artist': 'Me',
        'genre': 'Pop',
        'duration': '3:45',
        'file': (_file_bytes(), 'song.mp3'),
    }, content_type='multipart/form-data', follow_redirects=False)
    assert resp.status_code == 302
    assert resp.headers['Location'].endswith('/music')


def test_upload_rejects_bad_extension(auth_client):
    resp = auth_client.post('/upload', data={
        'title': 'Bad', 'artist': 'X', 'genre': 'Pop', 'duration': '1:00',
        'file': (io.BytesIO(b'hello'), 'song.txt'),
    }, content_type='multipart/form-data')
    assert resp.status_code == 200
    assert 'Только mp3, wav, ogg'.encode() in resp.data


def test_upload_rejects_bad_duration(auth_client):
    resp = auth_client.post('/upload', data={
        'title': 'Bad', 'artist': 'X', 'genre': 'Pop', 'duration': '3:75',
        'file': (_file_bytes(), 'song.mp3'),
    }, content_type='multipart/form-data')
    assert resp.status_code == 200
    assert 'Секунды должны быть от 00 до 59'.encode() in resp.data


def test_upload_missing_file(auth_client):
    resp = auth_client.post('/upload', data={
        'title': 'NoFile', 'artist': 'X', 'genre': 'Pop', 'duration': '1:00',
    }, content_type='multipart/form-data')
    assert resp.status_code == 200
    assert 'Выберите файл'.encode() in resp.data
import io
from models import Song

def test_upload_rejects_bad_extension(auth_client, app):
    resp = auth_client.post('/upload', data={
        'title': 'Bad', 'artist': 'X', 'genre': 'Pop', 'duration': '1:00',
        'file': (io.BytesIO(b'hello'), 'song.txt'),
    }, content_type='multipart/form-data')
    assert resp.status_code == 200
    # Проверяем, что трек не создался (база пуста)
    with app.app_context():
        assert Song.query.count() == 0

def test_upload_rejects_bad_duration(auth_client, app):
    resp = auth_client.post('/upload', data={
        'title': 'Bad', 'artist': 'X', 'genre': 'Pop', 'duration': '3:75',
        'file': (io.BytesIO(b'ID3\x03\x00\x00\x00\x00\x00\x00'), 'song.mp3'),
    }, content_type='multipart/form-data')
    assert resp.status_code == 200
    with app.app_context():
        assert Song.query.count() == 0

def test_upload_missing_file(auth_client, app):
    resp = auth_client.post('/upload', data={
        'title': 'NoFile', 'artist': 'X', 'genre': 'Pop', 'duration': '1:00',
    }, content_type='multipart/form-data')
    assert resp.status_code == 200
    with app.app_context():
        assert Song.query.count() == 0