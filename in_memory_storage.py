from subdomains import SubdomainAssignment


class InMemoryStorage:
    """In-memory storage for tests and development."""

    def __init__(self, assignments=None, tokens=None, students=None, domain_suffix=None):
        self._assignments = list(assignments or [])
        # tokens are stored in clear text for tests, keyed by username
        self._tokens = dict(tokens or {})
        self._students = set(students or [])
        self._domain_suffix = domain_suffix or "moraviancs.click"

    def add_student(self, name):
        if name:
            self._students.add(name)

    def add_assignment(self, *, student, subdomain, ip_address=None, last_modified_at=None):
        self.add_student(student)
        self._assignments.append(
            SubdomainAssignment(
                student=student,
                subdomain=subdomain,
                ip_address=ip_address,
                last_modified_at=last_modified_at,
            )
        )

    def add_token(self, *, name, token):
        self._tokens[name] = token
        self.add_student(name)

    def fetch_subdomains(self):
        return list(self._assignments)

    def clear(self):
        self._assignments.clear()
        self._tokens.clear()
        self._students.clear()

    def validate_student_token(self, name, token):
        expected = self._tokens.get(name)
        return expected is not None and expected == token

    def get_students(self):
        return sorted(self._students)

    def set_ip(self, student_username, label, ip_address, last_modified_at):
        """Set or update the IP address for a student's subdomain label."""
        self.add_student(student_username)
        # Construct the full subdomain
        suffix = f".{self._domain_suffix}"
        subdomain = f"{student_username}{label}{suffix}"
        # Remove any existing assignment with the same student and label
        self._assignments = [
            a for a in self._assignments
            if not (a.student == student_username and a.subdomain == subdomain)
        ]
        # Add the new assignment
        self.add_assignment(
            student=student_username,
            subdomain=subdomain,
            ip_address=ip_address,
            last_modified_at=last_modified_at,
        )
