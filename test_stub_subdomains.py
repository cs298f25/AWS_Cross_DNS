class StubSubdomains:
    """Stub implementation of Subdomains for HTTP layer testing."""

    def __init__(self):
        self.list_subdomains_called = False
        self.validate_student_token_called = False
        self.set_ip_called = False
        self.set_ip_args = None

    def list_subdomains(self):
        self.list_subdomains_called = True
        return {}

    def validate_student_token(self, name, token):
        self.validate_student_token_called = True
        return True

    def set_ip(self, student_username, label, ip_address):
        self.set_ip_called = True
        self.set_ip_args = (student_username, label, ip_address)
        return None

