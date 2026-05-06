"""
Vérification de la cohérence email ↔ domaine du site web.
"""
import re
from dataclasses import dataclass


@dataclass
class EmailCheckResult:
    email: str
    email_domain: str | None
    site_domain: str | None
    is_matching: bool
    detail: str


def extract_email_domain(email: str) -> str | None:
    """Extrait le domaine depuis une adresse email."""
    if not email or not isinstance(email, str):
        return None
    email = email.strip().lower()
    match = re.match(r"[^@\s]+@([^@\s]+\.[^@\s]+)", email)
    if match:
        domain = match.group(1)
        # Supprime www. si présent
        domain = re.sub(r"^www\.", "", domain)
        return domain
    return None


def normalize_domain(domain: str | None) -> str:
    """Normalise un domaine pour comparaison."""
    if not domain:
        return ""
    return re.sub(r"^www\.", "", domain.strip().lower())


def check_email_domain(email: str, site_domain: str | None) -> EmailCheckResult:
    """
    Vérifie si le domaine de l'email correspond au domaine du site web.
    
    Cas gérés :
    - email vide ou invalide
    - site_domain absent
    - correspondance exacte
    - sous-domaine (mail.entreprise.fr vs entreprise.fr)
    """
    email_domain = extract_email_domain(email)
    norm_email = normalize_domain(email_domain)
    norm_site = normalize_domain(site_domain)

    if not email_domain:
        return EmailCheckResult(
            email=email, email_domain=None,
            site_domain=site_domain, is_matching=False,
            detail="Email vide ou invalide"
        )

    if not norm_site:
        return EmailCheckResult(
            email=email, email_domain=email_domain,
            site_domain=site_domain, is_matching=False,
            detail="Domaine du site inconnu"
        )

    # Correspondance exacte
    if norm_email == norm_site:
        return EmailCheckResult(
            email=email, email_domain=email_domain,
            site_domain=site_domain, is_matching=True,
            detail="Domaine identique"
        )

    # Sous-domaine (ex: contact@mail.patrimoniale.fr → patrimoniale.fr)
    if norm_email.endswith("." + norm_site) or norm_site.endswith("." + norm_email):
        return EmailCheckResult(
            email=email, email_domain=email_domain,
            site_domain=site_domain, is_matching=True,
            detail="Sous-domaine cohérent"
        )

    return EmailCheckResult(
        email=email, email_domain=email_domain,
        site_domain=site_domain, is_matching=False,
        detail=f"Domaines différents ({norm_email} ≠ {norm_site})"
    )
