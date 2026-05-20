import logging
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

logger = logging.getLogger(__name__)

VERDICT_COLORS = {
    "BUY": "#22c55e",
    "HOLD": "#f59e0b",
    "SELL": "#ef4444",
}
VERDICT_EMOJIS = {
    "BUY": "🟢",
    "HOLD": "🟡",
    "SELL": "🔴",
}


def _build_html(
    month_year: str,
    verdict: str,
    analysis_text: str,
    pdf_url: str,
) -> str:
    color = VERDICT_COLORS.get(verdict, "#6b7280")
    emoji = VERDICT_EMOJIS.get(verdict, "⚪")

    paragraphs = "".join(
        f"<p style='margin:6px 0;'>{line}</p>"
        for line in analysis_text.splitlines()
        if line.strip()
    )

    return f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
</head>
<body style="font-family:Arial,sans-serif;background:#f3f4f6;margin:0;padding:24px;">
  <div style="max-width:680px;margin:0 auto;background:#fff;border-radius:12px;
              box-shadow:0 2px 8px rgba(0,0,0,.08);overflow:hidden;">

    <!-- Header -->
    <div style="background:#1e293b;padding:28px 32px;">
      <h1 style="color:#fff;margin:0;font-size:22px;">📊 VGIE11 — Análise Mensal</h1>
      <p style="color:#94a3b8;margin:6px 0 0;font-size:14px;">{month_year}</p>
    </div>

    <!-- Verdict banner -->
    <div style="background:{color};padding:16px 32px;display:flex;align-items:center;gap:12px;">
      <span style="font-size:32px;">{emoji}</span>
      <div>
        <p style="color:#fff;margin:0;font-size:11px;text-transform:uppercase;
                  letter-spacing:1px;">Veredito</p>
        <p style="color:#fff;margin:0;font-size:28px;font-weight:700;">{verdict}</p>
      </div>
    </div>

    <!-- Analysis body -->
    <div style="padding:28px 32px;color:#374151;font-size:15px;line-height:1.7;">
      {paragraphs}
    </div>

    <!-- Footer -->
    <div style="background:#f8fafc;border-top:1px solid #e2e8f0;
                padding:18px 32px;text-align:center;">
      <a href="{pdf_url}"
         style="display:inline-block;background:#1e293b;color:#fff;
                text-decoration:none;padding:10px 24px;border-radius:8px;
                font-size:14px;">
        📄 Abrir Relatório Completo (PDF)
      </a>
      <p style="margin:12px 0 0;color:#94a3b8;font-size:12px;">
        Gerado automaticamente pelo VGIE11 Monitor · Não é recomendação de investimento.
      </p>
    </div>
  </div>
</body>
</html>"""


def send_analysis_email(
    *,
    sender: str,
    password: str,
    recipient: str,
    month_year: str,
    verdict: str,
    analysis_text: str,
    pdf_url: str,
    smtp_host: str = "smtp.gmail.com",
    smtp_port: int = 587,
) -> None:
    subject = f"📊 VGIE11 - Análise Mensal - {month_year} - {verdict}"
    html_body = _build_html(month_year, verdict, analysis_text, pdf_url)

    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = sender
    msg["To"] = recipient
    msg.attach(MIMEText(html_body, "html", "utf-8"))

    logger.info("Sending analysis email to %s via %s:%d", recipient, smtp_host, smtp_port)
    with smtplib.SMTP(smtp_host, smtp_port) as server:
        server.ehlo()
        server.starttls()
        server.login(sender, password)
        server.sendmail(sender, recipient, msg.as_string())
    logger.info("Email sent successfully.")


def send_no_new_report_email(
    *,
    sender: str,
    password: str,
    recipient: str,
    smtp_host: str = "smtp.gmail.com",
    smtp_port: int = 587,
) -> None:
    subject = "📊 VGIE11 Monitor - Nenhum relatório novo encontrado"
    body = (
        "<p>O monitoramento mensal do VGIE11 foi executado e <strong>nenhum novo "
        "relatório gerencial</strong> foi detectado no site da Valora Investimentos.</p>"
        "<p>A próxima verificação ocorrerá no mês seguinte.</p>"
    )

    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = sender
    msg["To"] = recipient
    msg.attach(MIMEText(body, "html", "utf-8"))

    with smtplib.SMTP(smtp_host, smtp_port) as server:
        server.ehlo()
        server.starttls()
        server.login(sender, password)
        server.sendmail(sender, recipient, msg.as_string())
    logger.info("'No new report' notification sent.")
