import os
from app import create_app
from app.extensions   import db
from app.models       import User
from werkzeug.security import generate_password_hash

# Optionally override the config via environment variable, e.g. "production"
config_name = os.environ.get('FLASK_CONFIG', None)
app = create_app()

# ─── Seed / Overwrite Admin Account ──────────────────────────────────────────
with app.app_context():
    admin = User.query.filter_by(username='admin').first()
    if not admin:
        # no admin user yet → create one
        admin = User(
            username='admin',
            email='admin@example.com',        # change if you want a different email
            password_hash=generate_password_hash('12345'),
            role='admin'
        )
        db.session.add(admin)
    else:
        # admin already exists → reset password & role
        admin.password_hash = generate_password_hash('12345')
        admin.role          = 'admin'
    db.session.commit()
# ─────────────────────────────────────────────────────────────────────────────

if __name__ == '__main__':
    # Determine host/port from env or use defaults
    host  = os.environ.get('FLASK_RUN_HOST', '0.0.0.0')
    port  = int(os.environ.get('FLASK_RUN_PORT', 5000))
    debug = app.config.get('DEBUG', False)
    app.run(host=host, port=port, debug=debug)
