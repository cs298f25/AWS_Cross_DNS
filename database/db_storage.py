import hashlib
import sqlite3

from subdomains import SubdomainAssignment


class DatabaseStorage:
    """SQLite-backed storage for subdomain assignments and token validation."""

    def __init__(self, database_path, domain_suffix):
        if not domain_suffix:
            raise ValueError("domain_suffix is required")
        self._database_path = str(database_path)
        self._domain_suffix = domain_suffix

    def fetch_subdomains(self):
        suffix = f".{self._domain_suffix}"
        query = """
            SELECT students.username AS student,
                   students.username || subdomains.label || ? AS subdomain,
                   subdomains.ip_address,
                   subdomains.last_modified_at
            FROM subdomains
            INNER JOIN students ON students.id = subdomains.student_id
            ORDER BY students.username ASC, subdomains.label ASC
        """
        with sqlite3.connect(self._database_path) as connection:
            connection.row_factory = sqlite3.Row
            rows = connection.execute(query, (suffix,)).fetchall()

        return [
            SubdomainAssignment(
                student=row["student"],
                subdomain=row["subdomain"],
                ip_address=row["ip_address"],
                last_modified_at=row["last_modified_at"],
            )
            for row in rows
        ]

    def validate_student_token(self, student_username, token):
        token_hash = hashlib.sha256(token.encode()).hexdigest()
        query = """
            SELECT 1
            FROM students
            INNER JOIN student_tokens ON student_tokens.student_id = students.id
            WHERE students.username = ?
              AND student_tokens.token_hash = ?
            LIMIT 1
        """
        with sqlite3.connect(self._database_path) as connection:
            row = connection.execute(query, (student_username, token_hash)).fetchone()
        return row is not None

    def get_students(self):
        query = "SELECT username FROM students ORDER BY username ASC"
        with sqlite3.connect(self._database_path) as connection:
            connection.row_factory = sqlite3.Row
            rows = connection.execute(query).fetchall()
        return [row["username"] for row in rows]

    def set_ip(self, student_username, label, ip_address, last_modified_at):
        """Set or update the IP address for a student's subdomain label."""
        with sqlite3.connect(self._database_path) as connection:
            # Get or create the student
            student_query = "SELECT id FROM students WHERE username = ?"
            student_row = connection.execute(student_query, (student_username,)).fetchone()
            if not student_row:
                connection.execute("INSERT INTO students (username) VALUES (?)", (student_username,))
                student_id = connection.lastrowid
            else:
                student_id = student_row[0]

            # Insert or replace the subdomain record
            insert_query = """
                INSERT INTO subdomains (label, student_id, ip_address, last_modified_at)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(student_id, label) DO UPDATE SET
                    ip_address = excluded.ip_address,
                    last_modified_at = excluded.last_modified_at
            """
            connection.execute(insert_query, (label, student_id, ip_address, last_modified_at))
            connection.commit()
