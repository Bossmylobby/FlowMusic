def test_play_returns_file(client, sample_song):
    resp = client.get(f'/play/{sample_song}')
    assert resp.status_code == 200
    assert resp.mimetype in ('audio/mpeg', 'application/octet-stream')


def test_play_missing_file(client, app, song_factory):
    sid = song_factory(write_file=False)
    resp = client.get(f'/play/{sid}')
    assert resp.status_code == 404


def test_play_unknown_song(client):
    assert client.get('/play/99999').status_code == 404


def test_count_play_increments(client, sample_song, app):
    from models import Song
    with app.app_context():
        before = Song.query.get(sample_song).plays
    resp = client.post(f'/api/songs/{sample_song}/play')
    assert resp.status_code == 200
    assert resp.get_json()['plays'] == before + 1


def test_count_play_unknown(client):
    assert client.post('/api/songs/99999/play').status_code == 404