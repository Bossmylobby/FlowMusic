def test_api_songs_empty(client):
    resp = client.get('/api/songs')
    data = resp.get_json()
    assert resp.status_code == 200
    assert data['success'] is True
    assert data['total'] == 0
    assert data['songs'] == []


def test_api_songs_search(client, song_factory):
    song_factory(title='Alpha', artist='A')
    song_factory(title='Beta', artist='B')
    data = client.get('/api/songs?search=Alpha').get_json()
    assert data['total'] == 1
    assert data['songs'][0]['title'] == 'Alpha'


def test_api_songs_limit_capped_at_100(client, song_factory):
    for i in range(5):
        song_factory(title=f'T{i}')
    data = client.get('/api/songs?limit=100000').get_json()
    assert data['count'] <= 100


def test_api_songs_invalid_limit_falls_back(client):
    data = client.get('/api/songs?limit=abc').get_json()
    assert data['success'] is True


def test_api_songs_filter_by_genre(client, song_factory):
    song_factory(title='PopTrack', genre='Pop')
    song_factory(title='RockTrack', genre='Rock')
    data = client.get('/api/songs?genre=Rock').get_json()
    assert data['total'] == 1
    assert data['songs'][0]['genre'] == 'Rock'


def test_api_top_and_new(client, song_factory):
    song_factory(title='Old', plays=1)
    song_factory(title='Hit', plays=999)
    top = client.get('/api/songs/top?limit=1').get_json()
    assert top['songs'][0]['title'] == 'Hit'
    new = client.get('/api/songs/new?limit=1').get_json()
    assert new['count'] == 1


def test_api_stats(client, song_factory, user_factory):
    user_factory(username='stat', email='s@example.com')
    song_factory(title='S1', plays=5)
    data = client.get('/api/stats').get_json()
    assert data['total_songs'] >= 1
    assert data['total_users'] >= 1
    assert data['total_plays'] >= 5
    assert data['top_song'] is not None


def test_api_genres(client, song_factory):
    song_factory(genre='Pop')
    song_factory(genre='Pop')
    song_factory(genre='Jazz')
    data = client.get('/api/genres').get_json()
    genres = {g['genre']: g['count'] for g in data['genres']}
    assert genres['Pop'] == 2
    assert genres['Jazz'] == 1


def test_api_song_not_found(client):
    resp = client.get('/api/songs/99999')
    assert resp.status_code == 404
    assert resp.get_json()['success'] is False