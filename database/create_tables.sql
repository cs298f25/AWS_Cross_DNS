PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS classes (
    code TEXT PRIMARY KEY
);

CREATE TABLE IF NOT EXISTS students (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS subdomains (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    class_code TEXT NOT NULL,
    student_id INTEGER NOT NULL,
    ip_address TEXT,
    last_modified_at DATETIME DEFAULT NULL,
    FOREIGN KEY (class_code) REFERENCES classes(code) ON DELETE CASCADE,
    FOREIGN KEY (student_id) REFERENCES students(id) ON DELETE CASCADE,
    UNIQUE (class_code, student_id)
);
