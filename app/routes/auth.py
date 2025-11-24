from flask import Blueprint, render_template, redirect, url_for, request, flash
from flask_login import login_user, logout_user, login_required, current_user
from app.models import User

auth_bp = Blueprint('auth', __name__, template_folder='../templates', static_folder='../static')

# удобная функция для редиректа по роли
def redirect_by_role(user):
    if user.role == 'student':
        return redirect(url_for('student.dashboard'))
    if user.role == 'teacher':
        return redirect(url_for('teacher.dashboard'))
    if user.role == 'admin':
        return redirect(url_for('admin.dashboard'))
    return redirect(url_for('auth.index'))  # fallback

@auth_bp.route('/')
def index():
    return render_template('index.html')

@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    # Если уже вошёл — отправляем в кабинет
    if current_user.is_authenticated:
        return redirect_by_role(current_user)

    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')

        user = User.query.filter_by(username=username).first()

        if not user:
            flash("Пользователь с таким логином не найден.", "danger")
            return render_template('login.html')

        if not user.check_password(password):
            flash("Пароль неверный. Попробуйте ещё раз ❤️", "danger")
            return render_template('login.html')

        # Всё ок — логиним
        login_user(user)
        flash("Добро пожаловать!", "success")
        return redirect_by_role(user)

    return render_template('login.html')

@auth_bp.route('/logout')
@login_required
def logout():
    logout_user()
    flash("Вы успешно вышли из аккаунта.", "info")
    return redirect(url_for('auth.login'))
