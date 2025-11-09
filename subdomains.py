from collections import namedtuple

SubdomainAssignment = namedtuple(
    "SubdomainAssignment",
    ["subdomain", "ip_address", "last_modified_at"],
)


class Subdomains:
    """Application service for managing class subdomain assignments."""

    def __init__(self, storage):
        self._storage = storage

    def list_subdomains(self):
        """Return the current subdomain assignments as SubdomainAssignment tuples."""
        return list(self._storage.fetch_subdomains())

    def validate_student_token(self, course, name, token):
        return self._storage.validate_student_token(course, name, token)
