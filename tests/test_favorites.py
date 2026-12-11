def test_favorites_requires_login(client):
    resp = client.get('/favorites')
    assert resp.status_code == 302


def test_toggle_favorite_json(auth_client, sample_song):
    resp = auth_client.post(
        f'/favorites/toggle/{sample_song}',
        headers={'X-Requested-With': 'XMLHttpRequest'},
    )
    assert resp.status_code == 200
    data = resp.get_json()
    assert data['success'] is True
    assert data['is_favorite'] is True

    resp = auth_client.post(
        f'/favorites/toggle/{sample_song}',
        headers={'X-Requested-With': 'XMLHttpRequest'},
    )
    assert resp.get_json()['is_favorite'] is False


def test_toggle_favorite_redirect(auth_client, sample_song):
    resp = auth_client.post(f'/favorites/toggle/{sample_song}')
    assert resp.status_code == 302


def test_toggle_unknown_song(auth_client):
    resp = auth_client.post('/favorites/toggle/99999',
                            headers={'X-Requested-With': 'XMLHttpRequest'})
    assert resp.status_code == 404


def test_favorites_page_lists_saved(auth_client, sample_song):
    auth_client.post(f'/favorites/toggle/{sample_song}',
                     headers={'X-Requested-With': 'XMLHttpRequest'})
    resp = auth_client.get('/favorites')
    assert resp.status_code == 200
    assert b'Test Track' in resp.data