from subdomains import SubdomainAssignment


class InMemoryStorage:
    """In-memory storage for tests and development."""

    def __init__(self, assignments=None):
        self._assignments = list(assignments or [])

    def add_assignment(self, *, subdomain, ip_address=None, last_modified_at=None):
        self._assignments.append(
            SubdomainAssignment(
                subdomain=subdomain,
                ip_address=ip_address,
                last_modified_at=last_modified_at,
            )
        )

    def fetch_subdomains(self):
        return list(self._assignments)

    def clear(self):
        self._assignments.clear()
