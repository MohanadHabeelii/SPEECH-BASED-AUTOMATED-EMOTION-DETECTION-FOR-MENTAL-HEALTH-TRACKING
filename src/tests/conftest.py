import pytest
from app import create_app, db
from app.models import User
from werkzeug.security import generate_password_hash

@pytest.fixture(scope="session")
def app():
    """Flask application for tests (uses SQLite in-memory)."""
    app = create_app()
    app.config.update(
        TESTING=True,
        SQLALCHEMY_DATABASE_URI="sqlite:///:memory:",
        WTF_CSRF_ENABLED=False
    )

    with app.app_context():
        db.create_all()
        yield app
        db.drop_all()

@pytest.fixture(scope="function")
def client(app):
    return app.test_client()

@pytest.fixture(scope="function")
def runner(app):
    return app.test_cli_runner()

@pytest.fixture(scope="session")
def _seed_users(app):
    """Create one normal user and one doctor."""
    with app.app_context():
        user   = User(
            username="alice",
            email="alice@test.com",
            role="user",
            password_hash=generate_password_hash("alice123")
        )
        doctor = User(
            username="dr_house",
            email="house@test.com",
            role="doctor",
            password_hash=generate_password_hash("house123")
        )
        db.session.add_all([user, doctor])
        db.session.commit()

@pytest.fixture
def login_user(client, _seed_users):
    """Log in as 'alice' – returns logged-in client."""
    resp = client.post("/auth/login", data={
        "username": "alice",
        "password": "alice123"
    }, follow_redirects=True)
    assert resp.status_code == 200
    return client

@pytest.fixture
def login_doctor(client, _seed_users):
    """Log in as 'dr_house' – returns logged-in client."""
    resp = client.post("/auth/login", data={
        "username": "dr_house",
        "password": "house123"
    }, follow_redirects=True)
    assert resp.status_code == 200
    return client
