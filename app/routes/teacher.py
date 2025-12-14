from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from app import db
from app.models import Teacher, Schedule, Grade, Student, Subject, Group, User
from sqlalchemy import func
import sqlalchemy as sa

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

        # Валидация оценки
        if value < 1 or value > 5:
            flash('Оценка должна быть от 1 до 5', 'danger')
            return redirect(url_for('teacher.grade', schedule_id=schedule_id))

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


@teacher_bp.route('/grades')
@login_required
@role_required('teacher')
def grades():
    teacher = Teacher.query.filter_by(user_id=current_user.id).first()
    if not teacher:
        flash('Профиль учителя не найден', 'warning')
        return redirect(url_for('auth.logout'))

    # Получаем все группы, где учитель ведет предметы
    groups = db.session.query(Group).distinct() \
        .join(Schedule, Schedule.group_id == Group.id) \
        .join(Subject, Subject.id == Schedule.subject_id) \
        .filter(Subject.teacher_id == teacher.id) \
        .order_by(Group.group_name) \
        .all()

    group_id = request.args.get('group_id', type=int)

    students_grades = []
    selected_group = None

    if group_id:
        selected_group = Group.query.get(group_id)
        if selected_group:
            # Получаем всех студентов группы
            students = Student.query.filter_by(group_id=group_id).all()
            
            # Для каждого студента получаем средний балл по каждому предмету учителя
            for student in students:
                subject_avg = db.session.query(
                    Subject.name.label('subject'),
                    func.avg(Grade.value).label('avg')
                ).join(Schedule, Schedule.id == Grade.schedule_id) \
                 .join(Subject, Subject.id == Schedule.subject_id) \
                 .filter(
                     Grade.student_id == student.id,
                     Subject.teacher_id == teacher.id
                 ) \
                 .group_by(Subject.name) \
                 .order_by(Subject.name) \
                 .all()
                
                students_grades.append({
                    'student': student,
                    'subjects': subject_avg
                })

    return render_template(
        'teacher/grades.html',
        groups=groups,
        selected_group=selected_group,
        students_grades=students_grades
    )


@teacher_bp.route('/stats')
@login_required
@role_required('teacher')
def stats():
    teacher = Teacher.query.filter_by(user_id=current_user.id).first()
    if not teacher:
        flash('Профиль учителя не найден', 'warning')
        return redirect(url_for('auth.logout'))

    # Получаем все группы, где учитель ведет предметы
    groups = db.session.query(Group).distinct() \
        .join(Schedule, Schedule.group_id == Group.id) \
        .join(Subject, Subject.id == Schedule.subject_id) \
        .filter(Subject.teacher_id == teacher.id) \
        .order_by(Group.group_name) \
        .all()

    group_id = request.args.get('group_id', type=int)
    subject_id = request.args.get('subject_id', type=int)
    grade_type = request.args.get('grade_type', type=str)
    month = request.args.get('month', type=str)
    date_start = request.args.get('date_start', type=str)
    date_end = request.args.get('date_end', type=str)

    selected_group = None
    subjects = []
    students_avg = []
    all_grades = []
    months_list = []

    if group_id:
        selected_group = Group.query.get(group_id)
        if selected_group:
            # Получаем все предметы учителя в этой группе
            subjects = db.session.query(Subject).distinct() \
                .join(Schedule, Schedule.subject_id == Subject.id) \
                .filter(
                    Schedule.group_id == group_id,
                    Subject.teacher_id == teacher.id
                ) \
                .order_by(Subject.name) \
                .all()

    if group_id and subject_id:
        # Получаем средний балл каждого ученика по выбранному предмету
        students = Student.query.filter_by(group_id=group_id).all()

        # Формируем базовый запрос для оценок
        query = db.session.query(Grade, Schedule, Student, User) \
            .join(Schedule, Schedule.id == Grade.schedule_id) \
            .join(Student, Student.id == Grade.student_id) \
            .join(User, User.id == Student.user_id) \
            .filter(
                Schedule.subject_id == subject_id,
                Schedule.group_id == group_id
            )

        # Фильтр по типу оценки
        if grade_type:
            query = query.filter(Grade.grade_type == grade_type)

        # Фильтр по месяцу
        if month:
            year, month_num = map(int, month.split('-'))
            query = query.filter(
                sa.extract('year', Schedule.date) == year,
                sa.extract('month', Schedule.date) == month_num
            )

        # Фильтр по периоду
        if date_start:
            query = query.filter(Schedule.date >= date_start)
        if date_end:
            query = query.filter(Schedule.date <= date_end)

        # Получаем все оценки с фильтрами
        all_grades = query.order_by(Schedule.date.desc(), User.full_name).all()

        # Вычисляем средний балл для каждого студента с учетом фильтров
        for student in students:
            avg_query = db.session.query(
                func.avg(Grade.value).label('avg')
            ).join(Schedule, Schedule.id == Grade.schedule_id) \
             .filter(
                 Grade.student_id == student.id,
                 Schedule.subject_id == subject_id,
                 Schedule.group_id == group_id
             )

            if grade_type:
                avg_query = avg_query.filter(Grade.grade_type == grade_type)
            if month:
                year, month_num = map(int, month.split('-'))
                avg_query = avg_query.filter(
                    sa.extract('year', Schedule.date) == year,
                    sa.extract('month', Schedule.date) == month_num
                )
            if date_start:
                avg_query = avg_query.filter(Schedule.date >= date_start)
            if date_end:
                avg_query = avg_query.filter(Schedule.date <= date_end)

            avg_value = avg_query.scalar()

            students_avg.append({
                'student': student,
                'avg': float(avg_value) if avg_value is not None else None
            })

        # Получаем список месяцев для выпадающего списка
        months_data = db.session.query(
            sa.extract('year', Schedule.date).label('year'),
            sa.extract('month', Schedule.date).label('month')
        ).join(Grade, Grade.schedule_id == Schedule.id) \
         .filter(
             Schedule.subject_id == subject_id,
             Schedule.group_id == group_id
         ).distinct().order_by(
             sa.extract('year', Schedule.date).desc(),
             sa.extract('month', Schedule.date).desc()
         ).all()

        for year, month_num in months_data:
            month_str = f"{int(year)}-{int(month_num):02d}"
            months_list.append({
                'value': month_str,
                'label': f"{int(month_num):02d}.{int(year)}"
            })

    return render_template(
        'teacher/stats.html',
        groups=groups,
        selected_group=selected_group,
        subjects=subjects,
        students_avg=students_avg,
        all_grades=all_grades,
        months_list=months_list,
        selected_subject_id=subject_id,
        selected_grade_type=grade_type,
        selected_month=month,
        selected_date_start=date_start,
        selected_date_end=date_end
    )
