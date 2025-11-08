INSERT INTO classes (code) VALUES
    ('101'),
    ('201');

INSERT INTO students (username) VALUES
    ('studenta'),
    ('studentb'),
    ('studentc');

-- studenta in 101 with an active IP assignment
INSERT INTO subdomains (class_code, student_id, ip_address, last_modified_at) VALUES
    ('101', 1, '192.0.2.10', CURRENT_TIMESTAMP);

-- studentb in 101 with no assignment ever (timestamp remains NULL)
INSERT INTO subdomains (class_code, student_id) VALUES
    ('101', 2);

-- studenta in 201 had an assignment but removed it (timestamp recorded)
INSERT INTO subdomains (class_code, student_id, ip_address, last_modified_at) VALUES
    ('201', 1, NULL, CURRENT_TIMESTAMP);

-- studentc in 201 with an active assignment
INSERT INTO subdomains (class_code, student_id, ip_address, last_modified_at) VALUES
    ('201', 3, '198.51.100.7', CURRENT_TIMESTAMP);
