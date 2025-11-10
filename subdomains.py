from collections import namedtuple

SubdomainAssignment = namedtuple(
    "SubdomainAssignment",
    ["student", "subdomain", "ip_address", "last_modified_at"],
)


def group_assignments(assignments):
    grouped = {}
    for assignment in assignments:
        grouped.setdefault(assignment.student, []).append(assignment)
    return grouped


class Subdomains:
    """Application service for managing class subdomain assignments."""

    def __init__(self, storage):
        self._storage = storage

    def list_subdomains(self):
        """Return current subdomain assignments grouped by student."""
        assignments = list(self._storage.fetch_subdomains())
        return self._group_assignments(assignments)

    def validate_student_token(self, name, token):
        return self._storage.validate_student_token(name, token)

    def _group_assignments(self, assignments):
        grouped = {student: [] for student in self._storage.get_students()}
        for assignment in assignments:
            grouped.setdefault(assignment.student, []).append(assignment)
        return grouped
