#!/usr/bin/env python3
"""
VGIE11 Monitor — main entry point.

Checks for new gerencial reports on Valora Investimentos, analyses the PDF
with Claude, and emails the verdict to the configured recipient.
"""
import json
import logging
import os
import sys
import tempfile
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from dotenv import load_dotenv

from analyzer import analyze_report
from emailer import send_analysis_email, send_no_new_report_email
from scraper import Report, download_pdf, fetch_report_links

load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s — %(message)s",
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler("vgie11_monitor.log", encoding="utf-8"),
    ],
)
logger = logging.getLogger(__name__)

STATE_FILE = Path(__file__).parent / "state.json"
BRASILIA_TZ = ZoneInfo("America/Sao_Paulo")

# How many hours to wait between retries when the site is down
RETRY_INTERVAL_HOURS = 1
RETRY_COUNT = 3


def _load_state() -> dict:
    if STATE_FILE.exists():
        return json.loads(STATE_FILE.read_text(encoding="utf-8"))
    return {"last_report_filename": None, "processed_at": None}


def _save_state(filename: str) -> None:
    state = {
        "last_report_filename": filename,
        "processed_at": datetime.now(BRASILIA_TZ).isoformat(),
    }
    STATE_FILE.write_text(json.dumps(state, indent=2, ensure_ascii=False), encoding="utf-8")
    logger.info("State saved: %s", state)


def _get_env(key: str) -> str:
    value = os.getenv(key)
    if not value:
        raise EnvironmentError(f"Required environment variable '{key}' is not set.")
    return value


def _select_new_report(reports: list[Report], last_filename: str | None) -> Report | None:
    """Return the most recent report that hasn't been processed yet."""
    if not reports:
        return None
    # Sort by filename descending (filenames usually contain dates)
    sorted_reports = sorted(reports, key=lambda r: r.filename, reverse=True)
    latest = sorted_reports[0]
    if latest.filename == last_filename:
        logger.info("Latest report already processed: %s", latest.filename)
        return None
    return latest


def _month_year_label() -> str:
    return datetime.now(BRASILIA_TZ).strftime("%B/%Y").upper()


def run() -> None:
    logger.info("=== VGIE11 Monitor started ===")

    email_sender = _get_env("EMAIL_SENDER")
    email_password = _get_env("EMAIL_PASS")
    email_dest = _get_env("EMAIL_DEST")

    state = _load_state()
    last_filename: str | None = state.get("last_report_filename")
    logger.info("Last processed report: %s", last_filename or "none")

    # --- Fetch reports (with retry) ---
    retry_seconds = RETRY_INTERVAL_HOURS * 3600
    try:
        reports = fetch_report_links(retries=RETRY_COUNT, retry_interval=retry_seconds)
    except RuntimeError as exc:
        logger.error("Could not fetch reports: %s", exc)
        sys.exit(1)

    new_report = _select_new_report(reports, last_filename)

    if new_report is None:
        logger.info("No new report found. Sending notification email.")
        send_no_new_report_email(
            sender=email_sender,
            password=email_password,
            recipient=email_dest,
        )
        logger.info("=== VGIE11 Monitor finished (no new report) ===")
        return

    logger.info("New report detected: %s", new_report.filename)

    # --- Download PDF ---
    with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as tmp:
        tmp_path = tmp.name

    try:
        download_pdf(new_report.url, tmp_path)

        # --- Analyse with Claude ---
        analysis_text, verdict = analyze_report(tmp_path)

        # --- Send email ---
        send_analysis_email(
            sender=email_sender,
            password=email_password,
            recipient=email_dest,
            month_year=_month_year_label(),
            verdict=verdict,
            analysis_text=analysis_text,
            pdf_url=new_report.url,
        )

        # --- Persist state ---
        _save_state(new_report.filename)

    finally:
        Path(tmp_path).unlink(missing_ok=True)

    logger.info("=== VGIE11 Monitor finished successfully ===")


if __name__ == "__main__":
    run()
