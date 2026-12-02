"""Application factory untuk School Student Attendance Management System."""

from flask import Flask

from app.config import Config


def create_app(config_object: type = Config) -> Flask:
    """Membuat dan mengonfigurasi instance Flask.

    Parameter ``config_object`` memungkinkan test mengganti konfigurasi
    (misalnya ``TestConfig``) tanpa menyentuh database pengembang.
    """
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_object(config_object)

    from app import database, errors

    database.init_app(app)
    errors.register_error_handlers(app)

    # Blueprint halaman dan API didaftarkan bertahap pada phase berikutnya.
    from app.routes.health import bp as health_bp

    app.register_blueprint(health_bp)

    return app
