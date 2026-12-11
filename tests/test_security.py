def test_security_headers(client):
    resp = client.get('/')
    assert resp.headers['X-Frame-Options'] == 'SAMEORIGIN'
    assert resp.headers['X-Content-Type-Options'] == 'nosniff'


def test_csrf_blocks_post_without_token(client):
    # Включаем CSRF только для этого теста
    client.application.config['WTF_CSRF_ENABLED'] = True
    try:
        resp = client.post('/register', data={
            'username': 'csrf', 'email': 'c@example.com',
            'password': 'Passw0rd!', 'confirm_password': 'Passw0rd!',
        })
        assert resp.status_code == 400
    finally:
        client.application.config['WTF_CSRF_ENABLED'] = False


def test_open_redirect_protected(client, user_factory):
    user_factory(username='redir', email='r@example.com', password='Passw0rd!')
    resp = client.post('/login?next=//evil.com', data={
        'username': 'redir', 'password': 'Passw0rd!',
    }, follow_redirects=False)
    assert resp.status_code == 302
    assert 'evil.com' not in resp.headers['Location']