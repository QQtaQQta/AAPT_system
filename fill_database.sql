-- Очистка всех таблиц и сброс последовательностей
BEGIN;
TRUNCATE TABLE grades, schedule, students, teachers, subjects, groups, users RESTART IDENTITY CASCADE;

-- Вставка пользователей (username, password_hash, role, full_name)
INSERT INTO users (username, password_hash, role, full_name) VALUES
  ('admin', 'scrypt:32768:8:1$ML96v5dv36JrN2UK$5b2e6cbb7d1a2538e2601aa00df9f3fdbeb8483cf88463334d166c9609e5cddb3636cf7f02ca57817a2a11979e8a933714812dd6e20d3cb239447a710a93a99e', 'admin', 'Администратор'),
  ('teacher_ivan', 'scrypt:32768:8:1$ML96v5dv36JrN2UK$5b2e6cbb7d1a2538e2601aa00df9f3fdbeb8483cf88463334d166c9609e5cddb3636cf7f02ca57817a2a11979e8a933714812dd6e20d3cb239447a710a93a99e', 'teacher', 'Иван Петров'),
  ('teacher_mariya', 'scrypt:32768:8:1$ML96v5dv36JrN2UK$5b2e6cbb7d1a2538e2601aa00df9f3fdbeb8483cf88463334d166c9609e5cddb3636cf7f02ca57817a2a11979e8a933714812dd6e20d3cb239447a710a93a99e', 'teacher', 'Мария Иванова'),
  ('student_alice', 'scrypt:32768:8:1$ML96v5dv36JrN2UK$5b2e6cbb7d1a2538e2601aa00df9f3fdbeb8483cf88463334d166c9609e5cddb3636cf7f02ca57817a2a11979e8a933714812dd6e20d3cb239447a710a93a99e', 'student', 'Алиса Смирнова'),
  ('student_boris', 'scrypt:32768:8:1$ML96v5dv36JrN2UK$5b2e6cbb7d1a2538e2601aa00df9f3fdbeb8483cf88463334d166c9609e5cddb3636cf7f02ca57817a2a11979e8a933714812dd6e20d3cb239447a710a93a99e', 'student', 'Борис Козлов'),
  ('student_karina', 'scrypt:32768:8:1$ML96v5dv36JrN2UK$5b2e6cbb7d1a2538e2601aa00df9f3fdbeb8483cf88463334d166c9609e5cddb3636cf7f02ca57817a2a11979e8a933714812dd6e20d3cb239447a710a93a99e', 'student', 'Карина Лебедева');

-- Вставка групп
INSERT INTO groups (group_name) VALUES
  ('Группа A'),
  ('Группа B');

-- Вставка учителей
INSERT INTO teachers (user_id)
SELECT id FROM users WHERE username IN ('teacher_ivan','teacher_mariya');

-- Вставка студентов и распределение по группам
INSERT INTO students (user_id, group_id) VALUES
  ((SELECT id FROM users WHERE username='student_alice'), (SELECT id FROM groups WHERE group_name='Группа A')),
  ((SELECT id FROM users WHERE username='student_boris'), (SELECT id FROM groups WHERE group_name='Группа A')),
  ((SELECT id FROM users WHERE username='student_karina'), (SELECT id FROM groups WHERE group_name='Группа B'));

-- Вставка предметов и привязка к учителям
INSERT INTO subjects (name, teacher_id) VALUES
  ('Математика', (SELECT t.id FROM teachers t JOIN users u ON t.user_id=u.id WHERE u.username='teacher_ivan')),
  ('Физика', (SELECT t.id FROM teachers t JOIN users u ON t.user_id=u.id WHERE u.username='teacher_mariya')),
  ('История', (SELECT t.id FROM teachers t JOIN users u ON t.user_id=u.id WHERE u.username='teacher_ivan'));

-- Вставка расписания
INSERT INTO schedule (group_id, subject_id, date, time_start, time_end) VALUES
  ((SELECT id FROM groups WHERE group_name='Группа A'), (SELECT id FROM subjects WHERE name='Математика'), '2025-11-25', '09:00', '10:30'),
  ((SELECT id FROM groups WHERE group_name='Группа A'), (SELECT id FROM subjects WHERE name='Физика'), '2025-11-25', '11:00', '12:30'),
  ((SELECT id FROM groups WHERE group_name='Группа B'), (SELECT id FROM subjects WHERE name='История'), '2025-11-26', '10:00', '11:30');

-- Вставка оценок
INSERT INTO grades (student_id, schedule_id, value, grade_type) VALUES
  ((SELECT id FROM students WHERE user_id=(SELECT id FROM users WHERE username='student_alice')),
   (SELECT id FROM schedule WHERE subject_id=(SELECT id FROM subjects WHERE name='Математика') AND group_id=(SELECT id FROM groups WHERE group_name='Группа A') LIMIT 1), 85, 'exam'),
  ((SELECT id FROM students WHERE user_id=(SELECT id FROM users WHERE username='student_boris')),
   (SELECT id FROM schedule WHERE subject_id=(SELECT id FROM subjects WHERE name='Физика') AND group_id=(SELECT id FROM groups WHERE group_name='Группа A') LIMIT 1), 78, 'test'),
  ((SELECT id FROM students WHERE user_id=(SELECT id FROM users WHERE username='student_karina')),
   (SELECT id FROM schedule WHERE subject_id=(SELECT id FROM subjects WHERE name='История') AND group_id=(SELECT id FROM groups WHERE group_name='Группа B') LIMIT 1), 92, 'exam');

COMMIT;
