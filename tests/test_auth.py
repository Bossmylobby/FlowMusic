def test_register_success(client, app):
    resp = client.post('/register', data={
        'username': 'newuser',
        'email': 'new@example.com',
        'password': 'Passw0rd!',
        'confirm_password': 'Passw0rd!',
    }, follow_redirects=False)
    assert resp.status_code == 302
    assert resp.headers['Location'].endswith('/')


def test_register_duplicate_username(client, user_factory):
    user_factory(username='dup', email='a@example.com')
    resp = client.post('/register', data={
        'username': 'dup',
        'email': 'b@example.com',
        'password': 'Passw0rd!',
        'confirm_password': 'Passw0rd!',
    })
    assert resp.status_code == 200
    assert 'уже занято'.encode() in resp.data


def test_register_password_mismatch(client):
    resp = client.post('/register', data={
        'username': 'mismatch',
        'email': 'm@example.com',
        'password': 'Passw0rd!',
        'confirm_password': 'Different1!',
    })
    assert resp.status_code == 200
    assert 'не совпадают'.encode() in resp.data


def test_register_weak_password(client):
    resp = client.post('/register', data={
        'username': 'weakpwd',
        'email': 'w@example.com',
        'password': 'abcdefgh',
        'confirm_password': 'abcdefgh',
    })
    assert resp.status_code == 200
    assert 'цифру или спецсимвол'.encode() in resp.data


def test_login_success(client, user_factory):
    user_factory(username='bob', email='bob@example.com', password='Passw0rd!')
    resp = client.post('/login', data={
        'username': 'bob', 'password': 'Passw0rd!',
    }, follow_redirects=False)
    assert resp.status_code == 302


def test_login_wrong_password(client, user_factory):
    user_factory(username='bob', email='bob@example.com', password='Passw0rd!')
    resp = client.post('/login', data={
        'username': 'bob', 'password': 'wrong',
    })
    assert resp.status_code == 200
    assert 'Неверное имя пользователя или пароль'.encode() in resp.data


def test_login_rate_limit_blocks_after_5_attempts(client, user_factory):
    user_factory(username='bob', email='bob@example.com', password='Passw0rd!')
    for _ in range(5):
        client.post('/login', data={'username': 'bob', 'password': 'bad'})
    resp = client.post('/login', data={'username': 'bob', 'password': 'Passw0rd!'})
    assert 'Слишком много неудачных попыток'.encode() in resp.data


def test_logout_requires_post(client, auth_client):
    resp = auth_client.get('/logout')
    assert resp.status_code == 405
    resp = auth_client.post('/logout')
    assert resp.status_code == 302


def test_profile_requires_login(client):
    resp = client.get('/profile')
    assert resp.status_code == 302
    assert '/login' in resp.headers['Location']