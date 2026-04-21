import logging

from openai import AsyncOpenAI

from backend.agents.ingestion import EmailMessage
from backend.agents.parser import ParsedEmail
from backend.config import Settings, get_settings

logger = logging.getLogger(__name__)


class ResponderAgent:
    def __init__(self, settings: Settings | None = None, use_mock: bool | None = None) -> None:
        self.settings = settings or get_settings()
        self.use_mock = self.settings.use_mock_llm if use_mock is None else use_mock
        self.client = AsyncOpenAI(api_key=self.settings.openai_api_key) if self.settings.openai_api_key else None

    async def generate_reply(self, email: EmailMessage, parsed: ParsedEmail) -> str:
        logger.info("Generating suggested reply", extra={"message_id": email.message_id, "use_mock": self.use_mock})
        if self.use_mock:
            return self._mock_reply(email, parsed)
        try:
            return await self._llm_reply(email, parsed)
        except Exception:
            logger.exception("LLM reply generation failed; using mock reply", extra={"message_id": email.message_id})
            return self._mock_reply(email, parsed)

    async def _llm_reply(self, email: EmailMessage, parsed: ParsedEmail) -> str:
        if self.client is None:
            return self._mock_reply(email, parsed)

        response = await self.client.chat.completions.create(
            model=self.settings.openai_model,
            temperature=0.4,
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You draft concise, professional email replies for an inbound operations platform. "
                        "Base the response on the sender's intent, urgency, and context. Ask for the next relevant detail or propose a meeting when appropriate. "
                        "For spam or low-value marketing, generate a brief decline or unsubscribe-style response."
                    ),
                },
                {
                    "role": "user",
                    "content": (
                        f"Original sender: {email.sender_name} <{email.from_email}>\n"
                        f"Subject: {email.subject}\n"
                        f"Detected intent: {parsed.intent}\n"
                        f"Priority: {parsed.priority}\n"
                        f"Summary: {parsed.key_information}\n\n"
                        f"Original body:\n{email.body}\n\n"
                        "Draft a reply email body only."
                    ),
                },
            ],
        )
        return (response.choices[0].message.content or "").strip() or self._mock_reply(email, parsed)

    def _mock_reply(self, email: EmailMessage, parsed: ParsedEmail) -> str:
        name = parsed.sender_name or email.sender_name or "there"
        if parsed.intent == "lead":
            return (
                f"Hi {name},\n\n"
                "Thanks for reaching out and for the interest in our inbound email automation platform. "
                "We'd be happy to share pricing guidance, deployment options, and a recommended pilot scope based on your expected volume. "
                "If you can send over your current inbox count, monthly email volume, and preferred timeline, we can follow up with a tailored overview and next steps.\n\n"
                "Best,\nInboundagent Team"
            )
        if parsed.intent == "recruiting":
            return (
                f"Hi {name},\n\n"
                "I appreciate you reaching out. The opportunity sounds interesting, especially given the focus on backend systems and AI-driven messaging workflows. "
                "Please send along the role brief, team structure, and interview timeline, and we can confirm whether it makes sense to schedule an introductory conversation.\n\n"
                "Best,\nInboundagent Team"
            )
        if parsed.intent == "spam":
            return (
                f"Hi {name},\n\n"
                "Thank you for the note. This is not a fit for us at the moment, and we do not wish to receive additional promotional outreach. Please remove us from future campaigns.\n\n"
                "Regards,\nInboundagent Team"
            )
        if parsed.intent == "inquiry":
            return (
                f"Hi {name},\n\n"
                "Thanks for getting in touch. Your note is relevant to what we're building, and we'd be glad to learn more about your use case and goals. "
                "If you can share a bit more context on timeline, expected workflow, and the main outcome you're trying to improve, we'll propose the best next step from our side.\n\n"
                "Best,\nInboundagent Team"
            )
        return (
            f"Hi {name},\n\n"
            "Thanks for reaching out. We've reviewed your message and will follow up after we gather a bit more context internally. "
            "If there's any deadline or supporting information we should know about, feel free to reply with those details.\n\n"
            "Best,\nInboundagent Team"
        )
