import asyncio
import base64
import json
import logging
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
from typing import Any
from uuid import uuid4

from backend.config import Settings, get_settings

logger = logging.getLogger(__name__)
GMAIL_SCOPES = ["https://www.googleapis.com/auth/gmail.readonly"]


@dataclass(slots=True)
class EmailMessage:
    message_id: str
    from_email: str
    sender_name: str
    subject: str
    body: str
    headers: dict[str, Any]
    received_at: datetime


class IngestionAgent:
    def __init__(self, settings: Settings | None = None, use_mock: bool | None = None) -> None:
        self.settings = settings or get_settings()
        self.use_mock = self.settings.use_mock_email if use_mock is None else use_mock

    async def fetch_emails(self, max_results: int = 10) -> list[EmailMessage]:
        logger.info("Fetching inbound emails", extra={"max_results": max_results, "use_mock": self.use_mock})
        if self.use_mock:
            return self._get_mock_emails()[:max_results]
        return await self._fetch_from_gmail(max_results)

    async def _fetch_from_gmail(self, max_results: int) -> list[EmailMessage]:
        try:
            from google.oauth2.credentials import Credentials
            from googleapiclient.discovery import build
        except ImportError as exc:
            logger.exception("Gmail dependencies are not installed; falling back to mock emails")
            raise RuntimeError("Gmail dependencies missing") from exc

        credentials_raw = self.settings.gmail_credentials_json.strip()
        if not credentials_raw:
            logger.info("No Gmail credentials configured; falling back to mock emails")
            return self._get_mock_emails()[:max_results]

        credentials_info = self._load_credentials_info(credentials_raw)
        creds = Credentials.from_authorized_user_info(credentials_info, scopes=GMAIL_SCOPES)

        def _fetch() -> list[EmailMessage]:
            service = build("gmail", "v1", credentials=creds, cache_discovery=False)
            response = service.users().messages().list(userId="me", maxResults=max_results, labelIds=["INBOX"]).execute()
            messages = response.get("messages", [])
            parsed_messages: list[EmailMessage] = []
            for message in messages:
                full = service.users().messages().get(userId="me", id=message["id"], format="full").execute()
                parsed_messages.append(self._gmail_message_to_email(full))
            return parsed_messages

        logger.info("Fetching emails from Gmail API")
        return await asyncio.to_thread(_fetch)

    def _load_credentials_info(self, credentials_raw: str) -> dict[str, Any]:
        if credentials_raw.lstrip().startswith("{"):
            return json.loads(credentials_raw)
        possible_path = Path(credentials_raw)
        return json.loads(possible_path.read_text(encoding="utf-8"))

    def _gmail_message_to_email(self, payload: dict[str, Any]) -> EmailMessage:
        headers_list = payload.get("payload", {}).get("headers", [])
        headers = {item.get("name", ""): item.get("value", "") for item in headers_list}
        sender = headers.get("From", "Unknown Sender <unknown@example.com>")
        sender_name, from_email = self._parse_sender(sender)
        subject = headers.get("Subject", "(No subject)")
        internal_date = payload.get("internalDate")
        if internal_date:
            received_at = datetime.fromtimestamp(int(internal_date) / 1000, tz=timezone.utc)
        else:
            received_at = self._parse_received_at(headers.get("Date"))
        body = self._extract_gmail_body(payload.get("payload", {}))
        message_id = headers.get("Message-ID") or payload.get("id") or str(uuid4())
        return EmailMessage(
            message_id=message_id,
            from_email=from_email,
            sender_name=sender_name,
            subject=subject,
            body=body,
            headers=headers,
            received_at=received_at,
        )

    def _extract_gmail_body(self, payload: dict[str, Any]) -> str:
        if body_data := payload.get("body", {}).get("data"):
            return self._decode_base64(body_data)
        for part in payload.get("parts", []) or []:
            mime_type = part.get("mimeType", "")
            if mime_type == "text/plain" and part.get("body", {}).get("data"):
                return self._decode_base64(part["body"]["data"])
            nested = self._extract_gmail_body(part)
            if nested:
                return nested
        return ""

    def _decode_base64(self, data: str) -> str:
        padding = "=" * (-len(data) % 4)
        return base64.urlsafe_b64decode(f"{data}{padding}").decode("utf-8", errors="ignore")

    def _parse_sender(self, sender: str) -> tuple[str, str]:
        if "<" in sender and ">" in sender:
            name = sender.split("<", 1)[0].strip().strip('"')
            email = sender.split("<", 1)[1].split(">", 1)[0].strip()
            return name or email.split("@", 1)[0], email
        return sender.split("@", 1)[0], sender.strip()

    def _parse_received_at(self, raw_date: str | None) -> datetime:
        if not raw_date:
            return datetime.now(timezone.utc)
        try:
            dt = parsedate_to_datetime(raw_date)
            if dt.tzinfo is None:
                return dt.replace(tzinfo=timezone.utc)
            return dt.astimezone(timezone.utc)
        except (TypeError, ValueError):
            return datetime.now(timezone.utc)

    def _get_mock_emails(self) -> list[EmailMessage]:
        base_time = datetime.now(timezone.utc)
        emails: list[dict[str, str]] = [
            {
                "from": 'Maya Chen <maya.chen@northstarlogistics.com>',
                "subject": 'Exploring an AI triage workflow for inbound ops email',
                "body": "Hi team,\n\nI lead operations at Northstar Logistics and we're evaluating tools to automatically triage inbound customer and carrier emails. We're handling about 1,200 messages per week across support, billing, and shipment exception requests. Could we schedule a 30-minute demo this week to understand your implementation timeline and expected pricing range?\n\nBest,\nMaya",
            },
            {
                "from": 'Jordan Patel <jordan@acmegrowth.io>',
                "subject": 'Pricing questions for your inbound automation platform',
                "body": "Hello,\n\nWe're comparing a few vendors for our portfolio companies and need ballpark pricing for 25 shared inboxes and roughly 50k messages per month. Do you have a startup package or annual discount? If possible, please send over a pricing sheet and outline onboarding support.\n\nThanks,\nJordan",
            },
            {
                "from": 'Sophie Ramirez <sophie.ramirez@talentloop.co>',
                "subject": 'Senior backend role at Atlas Grid',
                "body": "Hi Daniel,\n\nI'm recruiting for Atlas Grid, a Series B infrastructure company. Your background in async Python and agentic workflows stood out. Would you be open to a brief call about a senior backend engineering role leading AI-powered messaging systems? Compensation is in the $220k-$260k range plus equity.\n\nRegards,\nSophie",
            },
            {
                "from": 'Lead Booster Pro <offers@blastgrowth.biz>',
                "subject": '10,000 guaranteed leads by Friday',
                "body": "Grow your pipeline instantly with our AI super-scraper. No setup required. Reply BUY NOW for 10,000 targeted contacts and an exclusive crypto webinar invite. To unsubscribe, click here. Limited time offer!",
            },
            {
                "from": 'Ethan Wu <ethan@brightforge.studio>',
                "subject": 'Potential product partnership for Q3 launch',
                "body": "Hi there,\n\nBrightForge Studio is launching a CRM extension for support teams and we'd love to explore a joint webinar or integration partnership. We think your email intelligence workflow would resonate with our customer base. Are you available next Tuesday to discuss co-marketing options?\n\nBest,\nEthan",
            },
            {
                "from": 'Priya Shah <priya@oakandpinecommerce.com>',
                "subject": 'Urgent help needed with duplicate order confirmations',
                "body": "Hello support,\n\nSince yesterday our shared inbox has been generating duplicate order confirmation messages for customers, and we're already seeing complaints. Can someone advise on likely causes and whether your system can help route these alerts differently? This is affecting live orders today.\n\nThank you,\nPriya",
            },
            {
                "from": 'Marcus Lee <marcus@horizonpeak.vc>',
                "subject": 'Intro request from Horizon Peak Ventures',
                "body": "Hi Daniel,\n\nI'm a partner at Horizon Peak Ventures and we invest in workflow automation infrastructure. A founder we back mentioned your inbound email processing work. If you're fundraising this year, I'd enjoy learning more about the product and your go-to-market motion. Let me know if you have time next week.\n\nBest,\nMarcus",
            },
            {
                "from": 'Nina Kessler <nina@cloudsummit.events>',
                "subject": 'Invitation to speak at Cloud Summit 2026',
                "body": "Hi,\n\nI'm curating the AI operations track for Cloud Summit 2026 in Austin. We'd love to invite someone from your team to give a 20-minute talk on productionizing LLM-powered inbox workflows. Speaker honorarium is available and we'd need confirmation by May 3.\n\nWarm regards,\nNina",
            },
            {
                "from": 'Product Updates <no-reply@saasweekly.io>',
                "subject": 'Your weekly SaaS metrics digest is ready',
                "body": "This is an automated notification that your weekly SaaS metrics digest has been generated. Sign in to review MRR, churn, and pipeline changes. Manage notification preferences in your account settings.",
            },
            {
                "from": 'Leo Grant <leo@vectorstack.ai>',
                "subject": 'Vendor proposal: managed labeling for email classification',
                "body": "Hi team,\n\nVectorStack provides managed data labeling and evaluation services for AI products. We noticed you may be working on inbound message classification and can support training set curation, annotation QA, and multilingual edge-case review. Interested in a quick intro call?\n\nBest,\nLeo",
            },
            {
                "from": 'Caroline Brooks <caroline@clearpathhealth.com>',
                "subject": 'Question about HIPAA-ready email workflows',
                "body": "Hello,\n\nWe're building a patient intake workflow and need to understand whether your platform supports secure routing, audit logs, and redaction rules. This would likely be for an initial pilot with two clinics. Could you share what a compliant deployment would look like?\n\nRegards,\nCaroline",
            },
            {
                "from": 'Andre Silva <andre@elevatecapitalpartners.com>',
                "subject": 'Following up on enterprise expansion opportunity',
                "body": "Hi,\n\nOne of our operating partners suggested I reach out. Several portfolio companies are evaluating inbound automation to reduce response times and manual triage. If you have enterprise case studies or pilot pricing, I'd love to review them this week.\n\nBest,\nAndre",
            },
        ]
        mock_messages: list[EmailMessage] = []
        for index, item in enumerate(emails, start=1):
            sender_name, from_email = self._parse_sender(item["from"])
            received_at = base_time - timedelta(minutes=index * 9)
            headers = {
                "Message-ID": f"<mock-{index}-{uuid4().hex[:8]}@{from_email.split('@', 1)[1]}>",
                "From": item["from"],
                "To": "hello@inboundagent.local",
                "Subject": item["subject"],
                "Date": received_at.strftime("%a, %d %b %Y %H:%M:%S +0000"),
                "Reply-To": from_email,
                "X-Mailer": "MockSMTP/1.0",
            }
            mock_messages.append(
                EmailMessage(
                    message_id=headers["Message-ID"],
                    from_email=from_email,
                    sender_name=sender_name,
                    subject=item["subject"],
                    body=item["body"],
                    headers=headers,
                    received_at=received_at,
                )
            )
        logger.info("Returning mock emails", extra={"count": len(mock_messages)})
        return mock_messages
