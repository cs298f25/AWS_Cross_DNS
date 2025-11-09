INSERT INTO classes (code) VALUES
    ('101'),
    ('201');

INSERT INTO students (username) VALUES
    ('studenta'),
    ('studentb'),
    ('studentc');

-- Token hashes correspond to:
-- studenta (ID 1): studenta-test-token
-- studentb (ID 2): studentb-test-token
-- studentc (ID 3): studentc-test-token
INSERT INTO student_tokens (student_id, token_hash) VALUES
    (1, '15ffb1f162254cb23ba43037f7a408c496f98dd94bae766ea31c361a61facbdd'),
    (2, '5d0d809013a4d8ed490142a66d3d87ddf8f8e2553d5672079751fb2cb44d4734'),
    (3, 'd7f8d17597d279363d5162ea6b07bf7ff3ea9a16aeb7429dd78cb529b24fc59c');

-- studenta in 101 with an active IP assignment
INSERT INTO subdomains (class_code, student_id, ip_address, last_modified_at) VALUES
    ('101', 1, '192.0.2.10', CURRENT_TIMESTAMP);

-- studentb in 101 with no assignment ever (timestamp remains NULL)
INSERT INTO subdomains (class_code, student_id, ip_address, last_modified_at) VALUES
    ('101', 2, NULL, CURRENT_TIMESTAMP);

-- studenta in 201 had an assignment but removed it (timestamp recorded)
INSERT INTO subdomains (class_code, student_id, ip_address, last_modified_at) VALUES
    ('201', 1, NULL, CURRENT_TIMESTAMP);

-- studentc in 201 with an active assignment
INSERT INTO subdomains (class_code, student_id, ip_address, last_modified_at) VALUES
    ('201', 3, '198.51.100.7', CURRENT_TIMESTAMP);
