"""
Vérification asynchrone de l'accessibilité des sites web.
"""
import asyncio
import re
from dataclasses import dataclass
from urllib.parse import urlparse

import aiohttp

from app.core.config import HTTP_TIMEOUT
from app.core.logger import logger


@dataclass
class SiteCheckResult:
    url: str
    is_accessible: bool
    status_code: int | None
    domain: str | None
    error: str | None


def normalize_url(raw: str) -> str:
    """Ajoute https:// si absent et nettoie l'URL."""
    if not raw or not isinstance(raw, str):
        return ""
    raw = raw.strip().rstrip("/")
    if not raw:
        return ""
    if not re.match(r"^https?://", raw, re.IGNORECASE):
        raw = "https://" + raw
    return raw


def extract_domain(url: str) -> str | None:
    """Extrait le domaine principal depuis une URL."""
    try:
        parsed = urlparse(normalize_url(url))
        host = parsed.hostname or ""
        # Supprime www.
        host = re.sub(r"^www\.", "", host.lower())
        return host if host else None
    except Exception:
        return None


async def check_site(
    session: aiohttp.ClientSession,
    raw_url: str,
) -> SiteCheckResult:
    """Vérifie l'accessibilité d'un site web de manière asynchrone."""
    url = normalize_url(raw_url)
    domain = extract_domain(url)

    if not url:
        return SiteCheckResult(
            url=raw_url, is_accessible=False,
            status_code=None, domain=None,
            error="URL vide ou invalide"
        )

    try:
        async with session.get(
            url,
            timeout=aiohttp.ClientTimeout(total=HTTP_TIMEOUT),
            allow_redirects=True,
            ssl=False,
        ) as resp:
            is_ok = resp.status < 400
            logger.debug(f"[SITE] {url} → HTTP {resp.status}")
            return SiteCheckResult(
                url=url, is_accessible=is_ok,
                status_code=resp.status, domain=domain, error=None
            )

    except aiohttp.ClientConnectorError as e:
        # Tente HTTP si HTTPS échoue
        if url.startswith("https://"):
            http_url = "http://" + url[8:]
            try:
                async with session.get(
                    http_url,
                    timeout=aiohttp.ClientTimeout(total=HTTP_TIMEOUT),
                    allow_redirects=True,
                    ssl=False,
                ) as resp:
                    is_ok = resp.status < 400
                    logger.debug(f"[SITE] Fallback HTTP {http_url} → {resp.status}")
                    return SiteCheckResult(
                        url=http_url, is_accessible=is_ok,
                        status_code=resp.status, domain=domain, error=None
                    )
            except Exception:
                pass
        error_msg = f"Connexion échouée: {type(e).__name__}"
        logger.warning(f"[SITE] {url} → {error_msg}")
        return SiteCheckResult(
            url=url, is_accessible=False,
            status_code=None, domain=domain, error=error_msg
        )

    except asyncio.TimeoutError:
        logger.warning(f"[SITE] {url} → Timeout ({HTTP_TIMEOUT}s)")
        return SiteCheckResult(
            url=url, is_accessible=False,
            status_code=None, domain=domain, error=f"Timeout ({HTTP_TIMEOUT}s)"
        )

    except Exception as e:
        logger.warning(f"[SITE] {url} → Erreur: {e}")
        return SiteCheckResult(
            url=url, is_accessible=False,
            status_code=None, domain=domain, error=str(e)[:120]
        )
