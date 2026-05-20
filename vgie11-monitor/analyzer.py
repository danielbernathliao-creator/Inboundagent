import base64
import logging
import re
from pathlib import Path

import anthropic

logger = logging.getLogger(__name__)

MODEL = "claude-sonnet-4-20250514"

ANALYSIS_PROMPT = """Você é um analista especialista em fundos de infraestrutura brasileiros.
Analise o relatório gerencial do VGIE11 (Valora Infra Dívida FIP IE) e retorne
um relatório estruturado com:

1. VEREDITO: BUY / HOLD / SELL (com justificativa em 2 linhas)
2. DIVIDEND YIELD: valor pago no mês e acumulado 12 meses
3. COTA PATRIMONIAL: valor atual vs mês anterior
4. STATUS TMX: situação atual da operação (principal risco)
5. STATUS EQUIPAV: situação atual dos spreads
6. NOVOS RISCOS: qualquer novo evento de crédito identificado
7. PONTOS POSITIVOS: destaques do mês
8. PRÓXIMOS GATILHOS: o que observar no próximo relatório

Seja direto e objetivo. Use emojis para facilitar leitura rápida."""


def _extract_verdict(analysis_text: str) -> str:
    """Extract BUY / HOLD / SELL from the analysis text."""
    match = re.search(r"\b(BUY|HOLD|SELL)\b", analysis_text, re.IGNORECASE)
    return match.group(1).upper() if match else "HOLD"


def analyze_report(pdf_path: str) -> tuple[str, str]:
    """
    Analyze the gerencial report PDF with Claude.

    Returns (analysis_text, verdict).
    """
    pdf_bytes = Path(pdf_path).read_bytes()
    pdf_b64 = base64.standard_b64encode(pdf_bytes).decode("utf-8")

    client = anthropic.Anthropic()

    logger.info("Sending PDF to Claude (%s) for analysis...", MODEL)
    message = client.messages.create(
        model=MODEL,
        max_tokens=2048,
        messages=[
            {
                "role": "user",
                "content": [
                    {
                        "type": "document",
                        "source": {
                            "type": "base64",
                            "media_type": "application/pdf",
                            "data": pdf_b64,
                        },
                    },
                    {
                        "type": "text",
                        "text": ANALYSIS_PROMPT,
                    },
                ],
            }
        ],
    )

    analysis_text: str = message.content[0].text
    verdict = _extract_verdict(analysis_text)
    logger.info("Analysis complete. Verdict: %s", verdict)
    return analysis_text, verdict
