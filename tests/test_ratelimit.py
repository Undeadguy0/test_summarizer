import time

from starlette.requests import Request

from api.rate_limit import check_rate_limit, client_ip


def make_request(headers: dict[str, str]) -> Request:
    return Request({
        "type": "http",
        "method": "POST",
        "path": "/api/summarize",
        "headers": [(k.encode(), v.encode()) for k, v in headers.items()],
        "client": ("198.51.100.1", 1234),
    })


def test_allows_until_limit():
    for _ in range(3):
        assert check_rate_limit("1.2.3.4", 3, 60_000).allowed


def test_blocks_after_limit():
    check_rate_limit("1.2.3.4", 2, 60_000)
    check_rate_limit("1.2.3.4", 2, 60_000)
    result = check_rate_limit("1.2.3.4", 2, 60_000)
    assert not result.allowed
    assert result.retry_after_seconds > 0


def test_ips_are_independent():
    check_rate_limit("1.2.3.4", 1, 60_000)
    assert check_rate_limit("1.2.3.5", 1, 60_000).allowed


def test_window_expires():
    check_rate_limit("1.2.3.4", 1, 10)
    assert not check_rate_limit("1.2.3.4", 1, 10).allowed
    time.sleep(0.02)
    assert check_rate_limit("1.2.3.4", 1, 10).allowed


def test_prefers_real_ip():
    req = make_request({"x-real-ip": "203.0.113.9", "x-forwarded-for": "203.0.113.7, 10.0.0.1"})
    assert client_ip(req) == "203.0.113.9"


def test_forwarded_for_client_is_first():
    req = make_request({"x-forwarded-for": "203.0.113.7, 10.0.0.1"})
    assert client_ip(req) == "203.0.113.7"


def test_falls_back_to_connection():
    assert client_ip(make_request({})) == "198.51.100.1"
