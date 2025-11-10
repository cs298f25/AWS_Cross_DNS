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

-- studenta has two subdomains: web with an IP and db with a removed IP
INSERT INTO subdomains (label, student_id, ip_address, last_modified_at) VALUES
    ('web', 1, '192.0.2.10', '2025-11-08T20:43:42Z');

INSERT INTO subdomains (label, student_id, ip_address, last_modified_at) VALUES
    ('db', 1, NULL, '2025-11-08T20:43:42Z');

-- studentb created a label but never assigned an IP (timestamp is NULL)
INSERT INTO subdomains (label, student_id, ip_address, last_modified_at) VALUES
    ('web', 2, NULL, NULL);

-- studentc currently has an IP assigned
INSERT INTO subdomains (label, student_id, ip_address, last_modified_at) VALUES
    ('app', 3, '198.51.100.7', '2025-11-08T20:43:42Z');
