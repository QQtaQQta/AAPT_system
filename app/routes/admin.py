from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from app import db
from app.models import User, Teacher, Student, Group, Subject, Schedule, Grade
from datetime import date, time
from sqlalchemy import func
import sqlalchemy as sa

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
    teachers = Teacher.query.join(User).order_by(User.full_name).all()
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
    groups = Group.query.order_by(Group.group_name).all()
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
            # Получаем все предметы, которые есть в расписании этой группы
            subjects = db.session.query(Subject).distinct() \
                .join(Schedule, Schedule.subject_id == Subject.id) \
                .filter(Schedule.group_id == group_id) \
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
        'admin/stats.html',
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


# ---------- УДАЛЕНИЕ СТУДЕНТА ----------
@admin_bp.route('/delete_student/<int:student_id>', methods=['POST'])
@login_required
@role_required('admin')
def delete_student(student_id):
    student = Student.query.get_or_404(student_id)
    user = student.user
    
    # Удаляем все оценки студента
    Grade.query.filter_by(student_id=student.id).delete()
    
    # Удаляем студента и пользователя (каскадное удаление должно сработать)
    db.session.delete(student)
    db.session.delete(user)
    db.session.commit()
    
    flash('Студент успешно удален', 'success')
    return redirect(url_for('admin.dashboard'))


# ---------- УДАЛЕНИЕ УЧИТЕЛЯ ----------
@admin_bp.route('/delete_teacher/<int:teacher_id>', methods=['POST'])
@login_required
@role_required('admin')
def delete_teacher(teacher_id):
    teacher = Teacher.query.get_or_404(teacher_id)
    user = teacher.user
    
    # Отвязываем предметы от учителя
    Subject.query.filter_by(teacher_id=teacher.id).update({'teacher_id': None})
    
    # Удаляем учителя и пользователя
    db.session.delete(teacher)
    db.session.delete(user)
    db.session.commit()
    
    flash('Учитель успешно удален', 'success')
    return redirect(url_for('admin.dashboard'))


# ---------- УДАЛЕНИЕ ГРУППЫ ----------
@admin_bp.route('/delete_group/<int:group_id>', methods=['POST'])
@login_required
@role_required('admin')
def delete_group(group_id):
    group = Group.query.get_or_404(group_id)
    
    # Проверяем, есть ли студенты в группе
    students_count = Student.query.filter_by(group_id=group_id).count()
    if students_count > 0:
        flash('Невозможно удалить группу: в ней есть студенты', 'danger')
        return redirect(url_for('admin.dashboard'))
    
    # Удаляем расписание группы
    Schedule.query.filter_by(group_id=group_id).delete()
    
    db.session.delete(group)
    db.session.commit()
    
    flash('Группа успешно удалена', 'success')
    return redirect(url_for('admin.dashboard'))


# ---------- УДАЛЕНИЕ ПРЕДМЕТА ----------
@admin_bp.route('/delete_subject/<int:subject_id>', methods=['POST'])
@login_required
@role_required('admin')
def delete_subject(subject_id):
    subject = Subject.query.get_or_404(subject_id)
    
    # Удаляем все расписания и оценки по этому предмету
    schedules = Schedule.query.filter_by(subject_id=subject_id).all()
    for schedule in schedules:
        Grade.query.filter_by(schedule_id=schedule.id).delete()
        db.session.delete(schedule)
    
    db.session.delete(subject)
    db.session.commit()
    
    flash('Предмет успешно удален', 'success')
    return redirect(url_for('admin.dashboard'))


# ---------- УДАЛЕНИЕ РАСПИСАНИЯ ----------
@admin_bp.route('/delete_schedule/<int:schedule_id>', methods=['POST'])
@login_required
@role_required('admin')
def delete_schedule(schedule_id):
    schedule = Schedule.query.get_or_404(schedule_id)
    group_id = schedule.group_id
    
    # Удаляем все оценки по этому расписанию
    Grade.query.filter_by(schedule_id=schedule_id).delete()
    
    db.session.delete(schedule)
    db.session.commit()
    
    flash('Занятие успешно удалено', 'success')
    return redirect(url_for('admin.schedule', group_id=group_id))
