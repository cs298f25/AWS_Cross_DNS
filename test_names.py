from names import DOMAIN_CAP, fqdn_for, is_reserved_label, is_valid_prefix, normalize_prefix, parse_ipv4


def test_domain_cap_is_five():
    assert DOMAIN_CAP == 5


def test_fqdn_primary_and_prefixed():
    assert fqdn_for("colemanb", "", "moraviancs.click") == "colemanb.moraviancs.click"
    assert (
        fqdn_for("colemanb", "db", "moraviancs.click")
        == "db.colemanb.moraviancs.click"
    )


def test_empty_prefix_is_valid():
    assert is_valid_prefix("")


def test_prefix_must_be_a_single_lowercase_label():
    assert is_valid_prefix("db")
    assert is_valid_prefix("web-2")
    assert not is_valid_prefix("DB")
    assert not is_valid_prefix("db.web")
    assert not is_valid_prefix("-db")
    assert not is_valid_prefix("db-")


def test_reserved_labels():
    assert is_reserved_label("awsdns")
    assert is_reserved_label("www")
    assert not is_valid_prefix("awsdns")
    assert not is_valid_prefix("www")
    assert is_valid_prefix("myapp")


def test_normalize_prefix_and_parse_ipv4():
    assert normalize_prefix(" DB ") == "db"
    assert parse_ipv4("192.0.2.10") == "192.0.2.10"
    assert parse_ipv4("999.0.0.1") is None
    assert parse_ipv4("2001:db8::1") is None
