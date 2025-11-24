from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from app import db
from app.models import User, Teacher, Student, Group, Subject, Schedule, Grade
from datetime import date, time
from sqlalchemy import func

admin_bp = Blueprint('admin', __name__, template_folder='../templates', static_folder='../static')

def role_required(role):
    def decorator(f):
        from functools import wraps
        @wraps(f)
        def wrapped(*args, **kwargs):
            if not current_user.is_authenticated or current_user.role != role:
                flash('Доступ запрещён', 'danger')
                return redirect(url_for('auth.login'))
            return f(*args, **kwargs)
        return wrapped
    return decorator


@admin_bp.route('/dashboard')
@login_required
@role_required('admin')
def dashboard():
    groups = Group.query.order_by(Group.group_name).all()
    teachers = Teacher.query.join(User).all()
    subjects = Subject.query.order_by(Subject.name).all()
    return render_template('admin/dashboard.html', groups=groups, teachers=teachers, subjects=subjects)


# ---------- СОЗДАНИЕ УЧИТЕЛЯ ----------
@admin_bp.route('/create_teacher', methods=['GET', 'POST'])
@login_required
@role_required('admin')
def create_teacher():
    if request.method == 'POST':
        username = request.form.get('username')
        full_name = request.form.get('full_name')
        password = request.form.get('password')

        if User.query.filter_by(username=username).first():
            flash('Пользователь с таким логином уже существует', 'danger')
            return redirect(url_for('admin.dashboard'))

        user = User(username=username, full_name=full_name, role='teacher', password_hash='')
        user.set_password(password)
        db.session.add(user)
        db.session.commit()

        teacher = Teacher(user_id=user.id)
        db.session.add(teacher)
        db.session.commit()

        flash('Учитель создан', 'success')
        return redirect(url_for('admin.dashboard'))

    return render_template('admin/create_teacher.html')


# ---------- СОЗДАНИЕ СТУДЕНТА ----------
@admin_bp.route('/create_student', methods=['POST'])
@login_required
@role_required('admin')
def create_student():
    username = request.form.get('username')
    full_name = request.form.get('full_name')
    password = request.form.get('password')
    group_id = request.form.get('group_id')

    if not username or not full_name or not password or not group_id:
        flash('Все поля обязательны', 'danger')
        return redirect(url_for('admin.dashboard'))

    if User.query.filter_by(username=username).first():
        flash('Студент с таким логином уже существует', 'danger')
        return redirect(url_for('admin.dashboard'))

    user = User(username=username, full_name=full_name, role='student', password_hash='')
    user.set_password(password)
    db.session.add(user)
    db.session.commit()

    student = Student(user_id=user.id, group_id=int(group_id))
    db.session.add(student)
    db.session.commit()

    flash('Студент создан', 'success')
    return redirect(url_for('admin.dashboard'))


# ---------- СОЗДАНИЕ ГРУППЫ ----------
@admin_bp.route('/create_group', methods=['POST'])
@login_required
@role_required('admin')
def create_group():
    name = request.form.get('name')
    if not name:
        flash('Название группы обязательно', 'danger')
        return redirect(url_for('admin.dashboard'))

    if Group.query.filter_by(group_name=name).first():
        flash('Группа с таким именем уже существует', 'danger')
        return redirect(url_for('admin.dashboard'))

    g = Group(group_name=name)
    db.session.add(g)
    db.session.commit()

    flash('Группа создана', 'success')
    return redirect(url_for('admin.dashboard'))


# ---------- СОЗДАНИЕ ПРЕДМЕТА ----------
@admin_bp.route('/create_subject', methods=['POST'])
@login_required
@role_required('admin')
def create_subject():
    name = request.form.get('name')
    teacher_id = request.form.get('teacher_id') or None

    if not name:
        flash('Название предмета обязательно', 'danger')
        return redirect(url_for('admin.dashboard'))

    subject = Subject(name=name, teacher_id=int(teacher_id) if teacher_id else None)
    db.session.add(subject)
    db.session.commit()

    flash('Предмет создан', 'success')
    return redirect(url_for('admin.dashboard'))


# ---------- ПРОСМОТР РАСПИСАНИЯ ----------
@admin_bp.route('/schedule', methods=['GET'])
@login_required
@role_required('admin')
def schedule():
    groups = Group.query.order_by(Group.group_name).all()
    group_id = request.args.get('group_id', type=int)

    schedules = []
    selected_group = None

    if group_id:
        selected_group = Group.query.get(group_id)
        if selected_group:
            schedules = (
                Schedule.query.filter_by(group_id=group_id)
                .join(Subject)
                .order_by(Schedule.date, Schedule.time_start)
                .all()
            )

    return render_template(
        'admin/schedule.html',
        groups=groups,
        selected_group=selected_group,
        schedules=schedules
    )


# ---------- СОЗДАНИЕ ЗАПИСИ РАСПИСАНИЯ ----------
@admin_bp.route('/create_schedule', methods=['GET','POST'])
@login_required
@role_required('admin')
def create_schedule():
    if request.method == 'POST':
        subject_id = int(request.form.get('subject_id'))
        group_id = int(request.form.get('group_id'))
        date_str = request.form.get('date')
        time_start_str = request.form.get('time_start')
        time_end_str = request.form.get('time_end')

        dt_date = date.fromisoformat(date_str)
        t_start = time.fromisoformat(time_start_str)
        t_end = time.fromisoformat(time_end_str)

        sch = Schedule(
            subject_id=subject_id,
            group_id=group_id,
            date=dt_date,
            time_start=t_start,
            time_end=t_end
        )
        db.session.add(sch)
        db.session.commit()

        flash('Запись расписания создана', 'success')
        return redirect(url_for('admin.dashboard'))

    groups = Group.query.order_by(Group.group_name).all()
    subjects = Subject.query.order_by(Subject.name).all()
    return render_template('admin/create_schedule.html', groups=groups, subjects=subjects)


# ---------- СТАТИСТИКА ----------
@admin_bp.route('/stats')
@login_required
@role_required('admin')
def stats():
    stats = []
    groups = Group.query.order_by(Group.group_name).all()

    for g in groups:
        students = Student.query.filter_by(group_id=g.id).all()
        count_students = len(students)
        avg = None

        if count_students > 0:
            avg_value = (
                db.session.query(func.avg(Grade.value))
                .join(Schedule, Grade.schedule_id == Schedule.id)
                .join(Student, Grade.student_id == Student.id)
                .filter(Student.group_id == g.id)
                .scalar()
            )
            avg = float(avg_value) if avg_value is not None else None

        stats.append({
            'group': g,
            'count': count_students,
            'avg': avg
        })

    return render_template('admin/stats.html', stats=stats)
