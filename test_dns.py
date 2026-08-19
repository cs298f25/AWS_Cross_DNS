import boto3
from moto import mock_aws

from dns import DnsZone, RECORD_TTL


def _zone_client():
    client = boto3.client("route53", region_name="us-east-1")
    created = client.create_hosted_zone(
        Name="moraviancs.click.",
        CallerReference="test",
    )
    zone_id = created["HostedZone"]["Id"].split("/")[-1]
    return client, zone_id


def _a_records(client, zone_id):
    records = {}
    paginator = client.get_paginator("list_resource_record_sets")
    for page in paginator.paginate(HostedZoneId=zone_id):
        for item in page["ResourceRecordSets"]:
            if item["Type"] == "A":
                name = item["Name"].rstrip(".")
                records[name] = item["ResourceRecords"][0]["Value"]
    return records


@mock_aws
def test_upsert_then_delete_a_record():
    client, zone_id = _zone_client()
    dns = DnsZone(client, "moraviancs.click", hosted_zone_id=zone_id)
    dns.upsert("colemanb.moraviancs.click", "192.0.2.10")
    assert _a_records(client, zone_id)["colemanb.moraviancs.click"] == "192.0.2.10"

    dns.upsert("colemanb.moraviancs.click", "192.0.2.99")
    assert _a_records(client, zone_id)["colemanb.moraviancs.click"] == "192.0.2.99"

    dns.delete("colemanb.moraviancs.click", "192.0.2.99")
    assert "colemanb.moraviancs.click" not in _a_records(client, zone_id)


@mock_aws
def test_delete_missing_record_is_ok():
    client, zone_id = _zone_client()
    dns = DnsZone(client, "moraviancs.click", hosted_zone_id=zone_id)
    dns.delete("nobody.moraviancs.click", "192.0.2.10")


@mock_aws
def test_refuses_to_change_app_hostname():
    client, zone_id = _zone_client()
    dns = DnsZone(client, "moraviancs.click", hosted_zone_id=zone_id)
    try:
        dns.upsert("awsdns.moraviancs.click", "192.0.2.10")
        assert False, "expected ValueError"
    except ValueError as exc:
        assert "application hostname" in str(exc)


@mock_aws
def test_lookup_hosted_zone_by_suffix():
    client, zone_id = _zone_client()
    dns = DnsZone(client, "moraviancs.click")
    assert dns._hosted_zone_id == zone_id
    assert RECORD_TTL == 300
