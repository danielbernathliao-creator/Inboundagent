import logging
import re
import time
from dataclasses import dataclass

import requests
from bs4 import BeautifulSoup

logger = logging.getLogger(__name__)

VALORA_URL = "https://valorainvest.com.br/fundo/vgie/"
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    )
}
PDF_KEYWORD_PATTERNS = [
    r"relat.rio.gerencial",
    r"relat.rio.mensal",
    r"informe.mensal",
    r"vgie",
]


@dataclass
class Report:
    url: str
    title: str
    filename: str


def _is_report_link(text: str, href: str) -> bool:
    combined = (text + " " + href).lower()
    return any(re.search(p, combined) for p in PDF_KEYWORD_PATTERNS)


def fetch_report_links(retries: int = 3, retry_interval: int = 3600) -> list[Report]:
    """Fetch all gerencial report PDF links from the Valora page."""
    last_error: Exception | None = None
    for attempt in range(1, retries + 1):
        try:
            logger.info("Fetching %s (attempt %d/%d)", VALORA_URL, attempt, retries)
            response = requests.get(VALORA_URL, headers=HEADERS, timeout=30)
            response.raise_for_status()
            return _parse_reports(response.text)
        except requests.RequestException as exc:
            last_error = exc
            logger.warning("Fetch failed: %s", exc)
            if attempt < retries:
                logger.info("Retrying in %ds...", retry_interval)
                time.sleep(retry_interval)

    raise RuntimeError(
        f"Failed to fetch Valora page after {retries} attempts"
    ) from last_error


def _parse_reports(html: str) -> list[Report]:
    soup = BeautifulSoup(html, "html.parser")
    reports: list[Report] = []

    for tag in soup.find_all("a", href=True):
        href: str = tag["href"].strip()
        text: str = tag.get_text(strip=True)

        if not href.lower().endswith(".pdf"):
            continue
        if not _is_report_link(text, href):
            continue

        if not href.startswith("http"):
            href = "https://valorainvest.com.br" + href

        filename = href.split("/")[-1]
        reports.append(Report(url=href, title=text or filename, filename=filename))

    logger.info("Found %d report link(s)", len(reports))
    return reports


def download_pdf(url: str, dest_path: str) -> None:
    """Download a PDF from *url* to *dest_path*."""
    logger.info("Downloading PDF: %s", url)
    response = requests.get(url, headers=HEADERS, timeout=60, stream=True)
    response.raise_for_status()
    with open(dest_path, "wb") as fh:
        for chunk in response.iter_content(chunk_size=8192):
            fh.write(chunk)
    logger.info("PDF saved to %s", dest_path)
