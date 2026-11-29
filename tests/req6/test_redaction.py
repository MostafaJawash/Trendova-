import pytest
from app.core.logging_json import redact
pytestmark=pytest.mark.req6
def test_recursive_redaction_and_masking():
    value=redact({"password":"sentinel-pass","nested":{"authorization":"Bearer abc.def"},"url":"mysql://user:pw@db/x","email":"customer@example.com"})
    text=str(value);assert "sentinel-pass" not in text and "Bearer" not in text and ":pw@" not in text and "customer@example.com" not in text
    assert value["password"]=="[REDACTED]"
