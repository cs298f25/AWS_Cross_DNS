import sqlite3

from subdomains import SubdomainAssignment


class DatabaseStorage:
    """SQLite-backed storage for subdomain assignments."""

    def __init__(self, database_path, domain_suffix):
        self._database_path = database_path
        self._domain_suffix = domain_suffix

    def fetch_subdomains(self):
        suffix = f".{self._domain_suffix}"
        query = (
            """
            SELECT students.username || subdomains.class_code || ? AS subdomain,
                   subdomains.ip_address,
                   subdomains.last_modified_at
            FROM subdomains
            INNER JOIN students ON students.id = subdomains.student_id
            ORDER BY subdomains.class_code ASC, students.username ASC
            """
        )
        with sqlite3.connect(self._database_path) as connection:
            connection.row_factory = sqlite3.Row
            rows = connection.execute(query, (suffix,)).fetchall()

        return [
            SubdomainAssignment(
                subdomain=row["subdomain"],
                ip_address=row["ip_address"],
                last_modified_at=row["last_modified_at"],
            )
            for row in rows
        ]
