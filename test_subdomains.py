import pytest
from moto import mock_aws
import boto3

from subdomains import Subdomains
from in_memory_storage import InMemoryStorage


@mock_aws
def test_set_ip_creates_route53_record_and_updates_storage():
    # Create a hosted zone
    route53_client = boto3.client("route53", region_name="us-east-1")
    hosted_zone = route53_client.create_hosted_zone(
        Name="moraviancs.click.",
        CallerReference="test-ref-123",
    )
    hosted_zone_id = hosted_zone["HostedZone"]["Id"].split("/")[-1]

    # Create empty memory storage
    memory_storage = InMemoryStorage(domain_suffix="moraviancs.click")

    # Create Subdomains service - it will look up the hosted zone automatically
    # @mock_aws decorator ensures boto3.client("route53") uses the mocked client
    subdomain_service = Subdomains(
        memory_storage,
        "moraviancs.click",
    )

    # Call set_ip
    subdomain_service.set_ip("studenta", "web", "192.0.2.10")

    # Verify Route53 record was created
    records = route53_client.list_resource_record_sets(HostedZoneId=hosted_zone_id)
    a_records = [
        r for r in records["ResourceRecordSets"]
        if r["Type"] == "A" and r["Name"] == "studentaweb.moraviancs.click."
    ]
    assert len(a_records) == 1
    assert a_records[0]["ResourceRecords"][0]["Value"] == "192.0.2.10"
    assert a_records[0]["TTL"] == 300

    # Verify storage was updated
    assignments = memory_storage.fetch_subdomains()
    assert len(assignments) == 1
    assert assignments[0].student == "studenta"
    assert assignments[0].subdomain == "studentaweb.moraviancs.click"
    assert assignments[0].ip_address == "192.0.2.10"
    assert assignments[0].last_modified_at is not None
    assert assignments[0].last_modified_at.endswith("Z")


def test_set_ip_raises_error_when_hosted_zone_not_found():
    from unittest.mock import Mock, patch
    memory_storage = InMemoryStorage(domain_suffix="nonexistent.click")
    mock_route53 = Mock()
    mock_route53.list_hosted_zones_by_name.return_value = {"HostedZones": []}
    
    with patch('subdomains.boto3.client', return_value=mock_route53):
        with pytest.raises(ValueError, match="No hosted zone found for domain"):
            Subdomains(memory_storage, "nonexistent.click")

