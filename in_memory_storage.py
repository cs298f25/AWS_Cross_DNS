from subdomains import SubdomainAssignment


class InMemoryStorage:
    """In-memory storage for tests and development."""

    def __init__(self, assignments=None, tokens=None):
        self._assignments = list(assignments or [])
        # tokens are stored in clear text for tests, keyed by username
        self._tokens = dict(tokens or {})

    def add_assignment(self, *, subdomain, ip_address=None, last_modified_at=None):
        self._assignments.append(
            SubdomainAssignment(
                subdomain=subdomain,
                ip_address=ip_address,
                last_modified_at=last_modified_at,
            )
        )

    def add_token(self, *, name, token):
        self._tokens[name] = token

    def fetch_subdomains(self):
        return list(self._assignments)

    def clear(self):
        self._assignments.clear()
        self._tokens.clear()

    def validate_student_token(self, name, token):
        expected = self._tokens.get(name)
        return expected is not None and expected == token
