def test_create_playlist(auth_client):
    resp = auth_client.post('/playlists', data={'name': 'My Mix', 'description': 'test'},
                            follow_redirects=False)
    assert resp.status_code == 302
    assert '/playlists/' in resp.headers['Location']


def test_create_playlist_requires_name(auth_client):
    resp = auth_client.post('/playlists', data={'name': '', 'description': ''})
    assert resp.status_code == 200
    assert 'Укажи название плейлиста'.encode() in resp.data


def test_add_track_to_playlist(auth_client, sample_song, app):
    from models import Playlist
    auth_client.post('/playlists', data={'name': 'Mix'}, follow_redirects=False)
    with app.app_context():
        playlist = Playlist.query.first()
    resp = auth_client.post(f'/playlists/{playlist.id}/add',
                            data={'song_id': sample_song}, follow_redirects=False)
    assert resp.status_code == 302


def test_add_duplicate_track(auth_client, sample_song, app):
    
    from models import Playlist
    auth_client.post('/playlists', data={'name': 'Mix'})
    with app.app_context():
        playlist = Playlist.query.first()
    auth_client.post(f'/playlists/{playlist.id}/add', data={'song_id': sample_song})
    resp = auth_client.post(
        f'/playlists/{playlist.id}/add', 
        data={'song_id': sample_song},
        follow_redirects=True
    )
    assert 'уже есть в плейлисте'.encode() in resp.data
    


def test_foreign_playlist_returns_404(auth_client, app, user_factory):
    from models import Playlist
    other_id, _, _ = user_factory(username='other', email='o@example.com')
    with app.app_context():
        playlist = Playlist(name='Secret', user_id=other_id)
        app.extensions['sqlalchemy'].session.add(playlist)
        app.extensions['sqlalchemy'].session.commit()
        pid = playlist.id
    resp = auth_client.get(f'/playlists/{pid}')
    assert resp.status_code == 404


def test_delete_playlist(auth_client, app):
    from models import Playlist
    auth_client.post('/playlists', data={'name': 'ToDelete'})
    with app.app_context():
        playlist = Playlist.query.first()
    resp = auth_client.post(f'/playlists/{playlist.id}/delete', follow_redirects=False)
    assert resp.status_code == 302
    with app.app_context():
        assert Playlist.query.count() == 0