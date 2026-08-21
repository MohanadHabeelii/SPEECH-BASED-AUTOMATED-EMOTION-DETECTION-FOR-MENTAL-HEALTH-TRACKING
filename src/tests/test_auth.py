import pytest
from app import create_app
from app.extensions import db as _db
from app.models import User

@pytest.fixture
def app():
    # Create a Flask app configured for testing
    app = create_app()
    app.config.update({
        'TESTING': True,
        'SQLALCHEMY_DATABASE_URI': 'sqlite:///:memory:',
        'WTF_CSRF_ENABLED': False,  # disable CSRF for testing forms
    })
    with app.app_context():
        _db.create_all()
        yield app
        _db.session.remove()
        _db.drop_all()

@pytest.fixture
def client(app):
    return app.test_client()

def register(client, username, email, password):
    return client.post('/auth/register', data={
        'username': username,
        'email': email,
        'password': password,
        'confirm_password': password
    }, follow_redirects=True)

def login(client, username, password):
    return client.post('/auth/login', data={
        'username': username,
        'password': password
    }, follow_redirects=True)

def test_register_login_logout(client):
    # Register a new user
    rv = register(client, 'testuser', 'test@example.com', 'Password123')
    assert b'Account created! You can now log in.' in rv.data

    # Attempt duplicate registration
    rv = register(client, 'testuser', 'test@example.com', 'Password123')
    assert b'That username is already taken' in rv.data or b'That email is already registered' in rv.data

    # Login with correct credentials
    rv = login(client, 'testuser', 'Password123')
    assert b'Logout' in rv.data  # navbar should show Logout

    # Logout
    rv = client.get('/auth/logout', follow_redirects=True)
    assert b'Login' in rv.data and b'Register' in rv.data
