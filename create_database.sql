create table users
(
    id            serial
        primary key,
    username      varchar(120) not null
        unique,
    password_hash varchar(256) not null,
    role          varchar(20)  not null,
    full_name     varchar(200) not null
);

alter table users
    owner to flask_user;

create table groups
(
    id         serial
        primary key,
    group_name varchar(120) not null
        unique
);

alter table groups
    owner to flask_user;

create table students
(
    id       serial
        primary key,
    user_id  integer not null
        unique
        references users
            on delete cascade,
    group_id integer
        references groups
);

alter table students
    owner to flask_user;

create table teachers
(
    id      serial
        primary key,
    user_id integer not null
        unique
        references users
            on delete cascade
);

alter table teachers
    owner to flask_user;

create table subjects
(
    id         serial
        primary key,
    name       varchar(200) not null,
    teacher_id integer
        references teachers
);

alter table subjects
    owner to flask_user;

create table schedule
(
    id         serial
        primary key,
    group_id   integer not null
        references groups,
    subject_id integer not null
        references subjects,
    date       date    not null,
    time_start time    not null,
    time_end   time    not null
);

alter table schedule
    owner to flask_user;

create table grades
(
    id          serial
        primary key,
    student_id  integer     not null
        references students,
    schedule_id integer     not null
        references schedule,
    value       integer     not null,
    grade_type  varchar(50) not null
);

alter table grades
    owner to flask_user;
