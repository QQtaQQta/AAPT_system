import os
from flask import Flask, flash, redirect, url_for
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager

db = SQLAlchemy()
login_manager = LoginManager()

def create_app():
    app = Flask(__name__, template_folder="templates", static_folder="static")

    # Secret key
    secret = os.environ.get('SECRET_KEY')
    if not secret:
        secret = 'dev_secret_change_me'
    app.config['SECRET_KEY'] = secret

    # Database
    app.config['SQLALCHEMY_DATABASE_URI'] = (
        f"postgresql://{os.environ.get('DATABASE_USERNAME')}:{os.environ.get('DATABASE_PASSWORD')}"
        f"@{os.environ.get('DATABASE_HOST')}:{os.environ.get('DATABASE_PORT')}/{os.environ.get('DATABASE_NAME')}"
    )
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

    # Init extensions
    db.init_app(app)
    login_manager.init_app(app)
    login_manager.login_view = 'auth.login'

    # ВАЖНО: кастомное сообщение, вместо "Please log in to access this page."
    @login_manager.unauthorized_handler
    def unauthorized():
        flash("Пожалуйста, авторизуйтесь, чтобы продолжить", "warning")
        return redirect(url_for("auth.login"))

    # Load blueprints
    from app.routes.auth import auth_bp
    from app.routes.student import student_bp
    from app.routes.teacher import teacher_bp
    from app.routes.admin import admin_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(student_bp, url_prefix='/student')
    app.register_blueprint(teacher_bp, url_prefix='/teacher')
    app.register_blueprint(admin_bp, url_prefix='/admin')

    # Load models and create tables (if needed)
    with app.app_context():
        from app import models
        try:
            db.create_all()
        except Exception:
            # Не поднимаем исключение, чтобы приложение могло запуститься
            # Таблицы должны быть созданы через SQL скрипты при инициализации БД
            pass

    return app
