from collections import namedtuple
from datetime import datetime, timezone

import boto3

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

    def __init__(self, storage, domain_suffix):
        self._storage = storage
        self._domain_suffix = domain_suffix
        self._route53_client = boto3.client("route53")
        self._hosted_zone_id = self._lookup_hosted_zone_id()

    def _lookup_hosted_zone_id(self):
        """Look up the hosted zone ID for the domain suffix."""
        # Route53 requires the domain name to end with a dot
        domain_name = f"{self._domain_suffix}."
        
        # List hosted zones by name (returns zones sorted by name, exact match first)
        response = self._route53_client.list_hosted_zones_by_name(DNSName=domain_name)
        
        # Find exact match
        for zone in response.get("HostedZones", []):
            if zone["Name"] == domain_name:
                # Extract zone ID (format is "/hostedzone/Z123456789")
                return zone["Id"].split("/")[-1]
        
        raise ValueError(f"No hosted zone found for domain: {self._domain_suffix}")

    def list_subdomains(self):
        """Return current subdomain assignments grouped by student."""
        assignments = list(self._storage.fetch_subdomains())
        return self._group_assignments(assignments)

    def validate_student_token(self, name, token):
        return self._storage.validate_student_token(name, token)

    def set_ip(self, student_username, label, ip_address):
        """Set or update the IP address for a student's subdomain label."""
        # Construct the subdomain name
        subdomain = f"{student_username}{label}.{self._domain_suffix}"

        # Generate current timestamp in ISO 8601 UTC format
        timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

        # Update Route53 record
        self._route53_client.change_resource_record_sets(
            HostedZoneId=self._hosted_zone_id,
            ChangeBatch={
                "Changes": [
                    {
                        "Action": "UPSERT",
                        "ResourceRecordSet": {
                            "Name": subdomain,
                            "Type": "A",
                            "TTL": 300,
                            "ResourceRecords": [{"Value": ip_address}],
                        },
                    }
                ]
            },
        )

        # Update storage
        self._storage.set_ip(student_username, label, ip_address, timestamp)

    def _group_assignments(self, assignments):
        grouped = {student: [] for student in self._storage.get_students()}
        for assignment in assignments:
            grouped.setdefault(assignment.student, []).append(assignment)
        return grouped
