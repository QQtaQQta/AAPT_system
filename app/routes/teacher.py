from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from app import db
from app.models import Teacher, Schedule, Grade, Student, Subject, Group
from sqlalchemy import func

teacher_bp = Blueprint('teacher', __name__, template_folder='../templates', static_folder='../static')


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


@teacher_bp.route('/dashboard')
@login_required
@role_required('teacher')
def dashboard():
    teacher = Teacher.query.filter_by(user_id=current_user.id).first()

    schedules = Schedule.query \
        .join(Subject) \
        .filter(Subject.teacher_id == teacher.id) \
        .order_by(Schedule.date, Schedule.time_start) \
        .all()

    # --- Средний балл по предметам в разрезе групп ---
    avg_by_group = db.session.query(
        Subject.name.label('subject'),
        Group.group_name.label('group'),
        func.avg(Grade.value).label('avg')
    ).join(Schedule, Schedule.subject_id == Subject.id) \
        .join(Group, Group.id == Schedule.group_id) \
        .join(Grade, Grade.schedule_id == Schedule.id) \
        .filter(Subject.teacher_id == teacher.id) \
        .group_by(Subject.name, Group.group_name) \
        .order_by(Subject.name, Group.group_name) \
        .all()

    # --- Общий средний балл по предметам ---
    avg_overall = db.session.query(
        Subject.name.label('subject'),
        func.avg(Grade.value).label('avg')
    ).join(Schedule, Schedule.subject_id == Subject.id) \
        .join(Grade, Grade.schedule_id == Schedule.id) \
        .filter(Subject.teacher_id == teacher.id) \
        .group_by(Subject.name) \
        .order_by(Subject.name) \
        .all()

    # --- Средний балл по экзаменам ---
    avg_exams = db.session.query(
        Subject.name.label('subject'),
        func.avg(Grade.value).label('avg')
    ).join(Schedule, Schedule.subject_id == Subject.id) \
        .join(Grade, Grade.schedule_id == Schedule.id) \
        .filter(Subject.teacher_id == teacher.id, Grade.grade_type == 'exam') \
        .group_by(Subject.name) \
        .order_by(Subject.name) \
        .all()

    # --- Средний балл по экзаменам, в разрезе групп ---
    avg_exams_by_group = db.session.query(
        Subject.name.label('subject'),
        Group.group_name.label('group'),
        func.avg(Grade.value).label('avg')
    ).join(Schedule, Schedule.subject_id == Subject.id) \
        .join(Group, Group.id == Schedule.group_id) \
        .join(Grade, Grade.schedule_id == Schedule.id) \
        .filter(Subject.teacher_id == teacher.id, Grade.grade_type == 'exam') \
        .group_by(Subject.name, Group.group_name) \
        .order_by(Subject.name, Group.group_name) \
        .all()

    return render_template(
        'teacher/dashboard.html',
        teacher=teacher,
        schedules=schedules,
        avg_by_group=avg_by_group,
        avg_overall=avg_overall,
        avg_exams=avg_exams,
        avg_exams_by_group=avg_exams_by_group
    )


@teacher_bp.route('/schedule')
@login_required
@role_required('teacher')
def schedule():
    teacher = Teacher.query.filter_by(user_id=current_user.id).first()
    schedules = Schedule.query \
        .join(Subject) \
        .filter(Subject.teacher_id == teacher.id) \
        .order_by(Schedule.date, Schedule.time_start) \
        .all()

    return render_template('teacher/schedule.html', schedules=schedules)


@teacher_bp.route('/grade/<int:schedule_id>', methods=['GET', 'POST'])
@login_required
@role_required('teacher')
def grade(schedule_id):
    teacher = Teacher.query.filter_by(user_id=current_user.id).first()
    sch = Schedule.query.get(schedule_id)

    if not sch or not sch.subject or sch.subject.teacher_id != teacher.id:
        flash('Запись расписания не найдена или доступ запрещён', 'danger')
        return redirect(url_for('teacher.dashboard'))

    students = Student.query.filter_by(group_id=sch.group_id).all()

    if request.method == 'POST':
        student_id = int(request.form.get('student_id'))
        value = int(request.form.get('value'))
        grade_type = request.form.get('grade_type')

        st = Student.query.get(student_id)
        if not st or st.group_id != sch.group_id:
            flash('Неверный студент', 'danger')
            return redirect(url_for('teacher.grade', schedule_id=schedule_id))

        g = Grade(
            student_id=st.id,
            schedule_id=sch.id,
            value=value,
            grade_type=grade_type
        )

        db.session.add(g)
        db.session.commit()

        flash('Оценка сохранена', 'success')
        return redirect(url_for('teacher.dashboard'))

    return render_template('teacher/grade_form.html', schedule=sch, students=students)
