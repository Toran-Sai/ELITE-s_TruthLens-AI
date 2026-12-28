from truthlens.security import domain_authority, is_safe_public_url, safe_eval_math

def test_safe_eval_math():
    assert safe_eval_math("24 * 60") == 1440.0
    assert safe_eval_math("3.14159 * 100") == 314.159
    assert safe_eval_math("__import__('os').system('echo hi')") is None


def test_ssrf_url_guard():
    assert is_safe_public_url("http://127.0.0.1:8000") is False
    assert is_safe_public_url("http://localhost/admin") is False
    assert is_safe_public_url("ftp://example.com") is False
    assert is_safe_public_url("https://www.nasa.gov") is True


def test_domain_authority():
    assert domain_authority("https://www.nasa.gov/mission") == 1.0
    assert domain_authority("https://randomblog.example.org/post") == 0.6
