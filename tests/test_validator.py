"""
Tests unitaires — Company Validator
Lancement : python -m pytest tests/ -v
"""
import pytest
from app.services.email_checker import check_email_domain, extract_email_domain
from app.services.site_checker import extract_domain, normalize_url


# ─── normalize_url ───────────────────────────────────────────────────────────

class TestNormalizeUrl:
    def test_adds_https(self):
        assert normalize_url("patrimoniale.fr") == "https://patrimoniale.fr"

    def test_keeps_https(self):
        assert normalize_url("https://example.com") == "https://example.com"

    def test_keeps_http(self):
        assert normalize_url("http://example.com") == "http://example.com"

    def test_strips_trailing_slash(self):
        assert normalize_url("https://example.com/") == "https://example.com"

    def test_empty_string(self):
        assert normalize_url("") == ""

    def test_none(self):
        assert normalize_url(None) == ""  # type: ignore[arg-type]


# ─── extract_domain ──────────────────────────────────────────────────────────

class TestExtractDomain:
    def test_basic(self):
        assert extract_domain("https://patrimoniale.fr") == "patrimoniale.fr"

    def test_strips_www(self):
        assert extract_domain("https://www.example.com") == "example.com"

    def test_no_scheme(self):
        assert extract_domain("patrimoniale.fr") == "patrimoniale.fr"

    def test_subdomain(self):
        assert extract_domain("https://mail.example.com") == "mail.example.com"

    def test_empty(self):
        assert extract_domain("") is None


# ─── extract_email_domain ────────────────────────────────────────────────────

class TestExtractEmailDomain:
    def test_basic(self):
        assert extract_email_domain("contact@patrimoniale.fr") == "patrimoniale.fr"

    def test_subdomain(self):
        assert extract_email_domain("user@mail.example.com") == "mail.example.com"

    def test_uppercase(self):
        assert extract_email_domain("USER@EXAMPLE.COM") == "example.com"

    def test_invalid(self):
        assert extract_email_domain("notanemail") is None

    def test_empty(self):
        assert extract_email_domain("") is None


# ─── check_email_domain ──────────────────────────────────────────────────────

class TestCheckEmailDomain:
    def test_exact_match(self):
        r = check_email_domain("contact@patrimoniale.fr", "patrimoniale.fr")
        assert r.is_matching is True
        assert "identique" in r.detail

    def test_www_site_domain(self):
        r = check_email_domain("contact@example.com", "www.example.com")
        assert r.is_matching is True

    def test_subdomain_email(self):
        r = check_email_domain("user@mail.example.com", "example.com")
        assert r.is_matching is True
        assert "sous-domaine" in r.detail.lower()

    def test_different_domains(self):
        r = check_email_domain("contact@other.fr", "patrimoniale.fr")
        assert r.is_matching is False
        assert "différent" in r.detail.lower()

    def test_invalid_email(self):
        r = check_email_domain("notanemail", "patrimoniale.fr")
        assert r.is_matching is False

    def test_empty_site(self):
        r = check_email_domain("contact@example.com", None)
        assert r.is_matching is False

    def test_empty_email(self):
        r = check_email_domain("", "example.com")
        assert r.is_matching is False

    def test_case_insensitive(self):
        r = check_email_domain("CONTACT@PATRIMONIALE.FR", "patrimoniale.fr")
        assert r.is_matching is True


# ─── Logique métier ──────────────────────────────────────────────────────────

class TestBusinessLogic:
    """Tests de la logique VALID / SUSPECT."""

    def test_valid_scenario(self):
        """Site OK + Email cohérent → VALID"""
        from app.services.validator import ValidationResult, CompanyRecord
        from app.services.site_checker import SiteCheckResult
        from app.services.email_checker import EmailCheckResult

        rec = CompanyRecord(row_index=0, nom_entreprise="Test", site_web="https://test.fr", email="x@test.fr")
        result = ValidationResult(record=rec)
        result.site_result = SiteCheckResult(url="https://test.fr", is_accessible=True, status_code=200, domain="test.fr", error=None)
        result.email_result = EmailCheckResult(email="x@test.fr", email_domain="test.fr", site_domain="test.fr", is_matching=True, detail="OK")
        result.compute_verdict()

        assert result.verdict == "VALID"

    def test_suspect_site_down(self):
        """Site KO → SUSPECT"""
        from app.services.validator import ValidationResult, CompanyRecord
        from app.services.site_checker import SiteCheckResult
        from app.services.email_checker import EmailCheckResult

        rec = CompanyRecord(row_index=0)
        result = ValidationResult(record=rec)
        result.site_result = SiteCheckResult(url="https://down.fr", is_accessible=False, status_code=None, domain="down.fr", error="Timeout")
        result.email_result = EmailCheckResult(email="x@down.fr", email_domain="down.fr", site_domain="down.fr", is_matching=True, detail="OK")
        result.compute_verdict()

        assert result.verdict == "SUSPECT"

    def test_suspect_email_mismatch(self):
        """Email ≠ domaine → SUSPECT"""
        from app.services.validator import ValidationResult, CompanyRecord
        from app.services.site_checker import SiteCheckResult
        from app.services.email_checker import EmailCheckResult

        rec = CompanyRecord(row_index=0)
        result = ValidationResult(record=rec)
        result.site_result = SiteCheckResult(url="https://site.fr", is_accessible=True, status_code=200, domain="site.fr", error=None)
        result.email_result = EmailCheckResult(email="x@other.fr", email_domain="other.fr", site_domain="site.fr", is_matching=False, detail="différents")
        result.compute_verdict()

        assert result.verdict == "SUSPECT"
