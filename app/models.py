from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from app import db, login_manager

class User(db.Model, UserMixin):
    __tablename__ = 'users'
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    role = db.Column(db.String(20), nullable=False)
    full_name = db.Column(db.String(200), nullable=False)

    student = db.relationship('Student', back_populates='user', uselist=False)
    teacher = db.relationship('Teacher', back_populates='user', uselist=False)

    def set_password(self, password: str):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password: str) -> bool:
        return check_password_hash(self.password_hash, password)

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

class Group(db.Model):
    __tablename__ = 'groups'
    id = db.Column(db.Integer, primary_key=True)
    group_name = db.Column(db.String(120), unique=True, nullable=False)

    students = db.relationship('Student', back_populates='group')
    schedules = db.relationship('Schedule', back_populates='group')

class Student(db.Model):
    __tablename__ = 'students'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), nullable=False, unique=True)
    group_id = db.Column(db.Integer, db.ForeignKey('groups.id'), nullable=True)

    user = db.relationship('User', back_populates='student')
    group = db.relationship('Group', back_populates='students')
    grades = db.relationship('Grade', back_populates='student')

class Teacher(db.Model):
    __tablename__ = 'teachers'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), nullable=False, unique=True)

    user = db.relationship('User', back_populates='teacher')
    subjects = db.relationship('Subject', back_populates='teacher')

class Subject(db.Model):
    __tablename__ = 'subjects'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), nullable=False)
    teacher_id = db.Column(db.Integer, db.ForeignKey('teachers.id'), nullable=True)

    teacher = db.relationship('Teacher', back_populates='subjects')
    schedules = db.relationship('Schedule', back_populates='subject')

class Schedule(db.Model):
    __tablename__ = 'schedule'  # у вас таблица называется singular 'schedule'
    id = db.Column(db.Integer, primary_key=True)
    group_id = db.Column(db.Integer, db.ForeignKey('groups.id'), nullable=False)
    subject_id = db.Column(db.Integer, db.ForeignKey('subjects.id'), nullable=False)
    date = db.Column(db.Date, nullable=False)
    time_start = db.Column(db.Time, nullable=False)
    time_end = db.Column(db.Time, nullable=False)

    group = db.relationship('Group', back_populates='schedules')
    subject = db.relationship('Subject', back_populates='schedules')
    grades = db.relationship('Grade', back_populates='schedule')

    @property
    def teacher(self):
        return self.subject.teacher if self.subject else None

class Grade(db.Model):
    __tablename__ = 'grades'
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('students.id'), nullable=False)
    schedule_id = db.Column(db.Integer, db.ForeignKey('schedule.id'), nullable=False)
    value = db.Column(db.Integer, nullable=False)
    grade_type = db.Column(db.String(50), nullable=False)

    student = db.relationship('Student', back_populates='grades')
    schedule = db.relationship('Schedule', back_populates='grades')

    @property
    def subject(self):
        return self.schedule.subject if self.schedule else None

    @property
    def teacher(self):
        return self.schedule.teacher if self.schedule else None
