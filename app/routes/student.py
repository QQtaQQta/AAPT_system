from flask import Blueprint, render_template, redirect, url_for, flash
from flask_login import login_required, current_user
from app.models import Student, Schedule, Grade, Subject
from app import db
from sqlalchemy import func

student_bp = Blueprint('student', __name__, template_folder='../templates', static_folder='../static')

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


@student_bp.route('/dashboard')
@login_required
@role_required('student')
def dashboard():
    student = Student.query.filter_by(user_id=current_user.id).first()
    if not student:
        flash('Профиль студента не найден', 'warning')
        return redirect(url_for('auth.logout'))

    # Расписание студента
    schedules = Schedule.query.filter_by(group_id=student.group_id).order_by(Schedule.date, Schedule.time_start).all()

    # Средний балл по предметам (Общий)
    avg_overall = db.session.query(
        Subject.name.label('subject'),
        func.avg(Grade.value).label('avg')
    ).join(Schedule, Schedule.id == Grade.schedule_id) \
     .join(Subject, Subject.id == Schedule.subject_id) \
     .filter(Grade.student_id == student.id) \
     .group_by(Subject.name) \
     .order_by(Subject.name) \
     .all()

    # Средний балл по экзаменам
    avg_exams = db.session.query(
        Subject.name.label('subject'),
        func.avg(Grade.value).label('avg')
    ).join(Schedule, Schedule.id == Grade.schedule_id) \
     .join(Subject, Subject.id == Schedule.subject_id) \
     .filter(Grade.student_id == student.id, Grade.grade_type == 'exam') \
     .group_by(Subject.name) \
     .order_by(Subject.name) \
     .all()

    # Все оценки для детальной таблицы
    grades = Grade.query.filter_by(student_id=student.id).order_by(Grade.id.desc()).all()

    return render_template(
        'student/dashboard.html',
        student=student,
        schedules=schedules,
        avg_overall=avg_overall,
        avg_exams=avg_exams,
        grades=grades
    )


@student_bp.route('/schedule')
@login_required
@role_required('student')
def schedule():
    student = Student.query.filter_by(user_id=current_user.id).first()
    schedules = Schedule.query.filter_by(group_id=student.group_id).order_by(Schedule.date, Schedule.time_start).all()
    return render_template('student/schedule.html', schedules=schedules, student=student)


@student_bp.route('/grades')
@login_required
@role_required('student')
def grades():
    return stats()


@student_bp.route('/stats')
@login_required
@role_required('student')
def stats():
    student = Student.query.filter_by(user_id=current_user.id).first()
    if not student:
        flash('Профиль студента не найден', 'warning')
        return redirect(url_for('auth.logout'))

    # Средний балл по каждому предмету
    avg_by_subject = db.session.query(
        Subject.name.label('subject'),
        func.avg(Grade.value).label('avg')
    ).join(Schedule, Schedule.id == Grade.schedule_id) \
     .join(Subject, Subject.id == Schedule.subject_id) \
     .filter(Grade.student_id == student.id) \
     .group_by(Subject.name) \
     .order_by(Subject.name) \
     .all()

    # Средний балл по экзаменам
    avg_exams = db.session.query(
        Subject.name.label('subject'),
        func.avg(Grade.value).label('avg')
    ).join(Schedule, Schedule.id == Grade.schedule_id) \
     .join(Subject, Subject.id == Schedule.subject_id) \
     .filter(Grade.student_id == student.id, Grade.grade_type == 'exam') \
     .group_by(Subject.name) \
     .order_by(Subject.name) \
     .all()

    # Все оценки
    grades = Grade.query.filter_by(student_id=student.id).order_by(Grade.id.desc()).all()
    
    return render_template(
        'student/stats.html',
        grades=grades,
        avg_by_subject=avg_by_subject,
        avg_exams=avg_exams
    )
