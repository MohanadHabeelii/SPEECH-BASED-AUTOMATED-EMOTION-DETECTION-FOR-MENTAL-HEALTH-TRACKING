import os

# path to your project root
BASEDIR = os.path.abspath(os.path.dirname(os.path.dirname(__file__)))

class Config:
    # Flask core
    SECRET_KEY = os.environ.get('SECRET_KEY', 'dev-secret-key')
    DEBUG      = os.environ.get('FLASK_DEBUG', '1') == '1'

    # SQLite in instance folder
    SQLALCHEMY_DATABASE_URI = (
        os.environ.get('DATABASE_URL')
        or 'sqlite:///' + os.path.join(BASEDIR, 'instance', 'speech_emotion.db')
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # Flask-Mail (for forgot-password)
    MAIL_SERVER   = os.environ.get('MAIL_SERVER', 'smtp.gmail.com')
    MAIL_PORT     = int(os.environ.get('MAIL_PORT', 587))
    MAIL_USE_TLS  = os.environ.get('MAIL_USE_TLS', 'true').lower() in ('true','1','yes')
    MAIL_USERNAME = os.environ.get('MAIL_USERNAME')      # set in .env
    MAIL_PASSWORD = os.environ.get('MAIL_PASSWORD')      # set in .env
    MAIL_DEFAULT_SENDER = os.environ.get('MAIL_DEFAULT_SENDER', MAIL_USERNAME)
