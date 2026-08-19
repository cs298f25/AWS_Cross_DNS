from botocore.exceptions import ClientError, NoCredentialsError

RECORD_TTL = 300


class NullDns:
    """Used in unit tests that do not exercise Route53."""

    def upsert(self, fqdn, ip_address):
        return None

    def delete(self, fqdn, ip_address):
        return None


class DnsZone:
    def __init__(self, client, domain_suffix, hosted_zone_id=None):
        self._client = client
        self._domain_suffix = domain_suffix.rstrip(".")
        self._hosted_zone_id = hosted_zone_id or self._lookup_hosted_zone_id()

    def _lookup_hosted_zone_id(self):
        domain_name = f"{self._domain_suffix}."
        try:
            response = self._client.list_hosted_zones_by_name(DNSName=domain_name)
        except NoCredentialsError as exc:
            raise ValueError("AWS credentials are not configured.") from exc
        except ClientError as exc:
            raise ValueError("Could not look up the Route53 hosted zone.") from exc
        for zone in response.get("HostedZones", []):
            if zone["Name"] == domain_name:
                return zone["Id"].split("/")[-1]
        raise ValueError(f"No hosted zone found for domain: {self._domain_suffix}")

    def _record_name(self, fqdn):
        name = fqdn.rstrip(".")
        return f"{name}."

    def _assert_safe(self, fqdn):
        app_host = f"awsdns.{self._domain_suffix}"
        if fqdn.rstrip(".").lower() == app_host:
            raise ValueError("Refusing to change the application hostname.")

    def upsert(self, fqdn, ip_address):
        self._assert_safe(fqdn)
        self._change("UPSERT", fqdn, ip_address)

    def delete(self, fqdn, ip_address):
        self._assert_safe(fqdn)
        try:
            self._change("DELETE", fqdn, ip_address)
        except ClientError as exc:
            code = exc.response.get("Error", {}).get("Code", "")
            message = exc.response.get("Error", {}).get("Message", "")
            missing = "not found" in message.lower() or "found none" in message.lower()
            if code in ("InvalidChangeBatch", "InvalidInput") and missing:
                return
            raise ValueError("Could not update DNS. Try again.") from exc

    def _change(self, action, fqdn, ip_address):
        try:
            self._client.change_resource_record_sets(
                HostedZoneId=self._hosted_zone_id,
                ChangeBatch={
                    "Changes": [
                        {
                            "Action": action,
                            "ResourceRecordSet": {
                                "Name": self._record_name(fqdn),
                                "Type": "A",
                                "TTL": RECORD_TTL,
                                "ResourceRecords": [{"Value": ip_address}],
                            },
                        }
                    ]
                },
            )
        except ValueError:
            raise
        except ClientError as exc:
            if action == "DELETE":
                raise
            raise ValueError("Could not update DNS. Try again.") from exc
