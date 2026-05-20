# VGIE11 Monitor 📊

Automação que monitora mensalmente o site da **Valora Investimentos**, detecta
quando um novo relatório gerencial do **VGIE11 (FIP IE)** é publicado, analisa o
PDF com a API da Anthropic (Claude) e envia um email com o veredito de investimento.

---

## Estrutura

```
vgie11-monitor/
├── main.py          # Orquestrador principal
├── scraper.py       # Scraping e download do PDF
├── analyzer.py      # Análise com Claude (Anthropic)
├── emailer.py       # Envio de email via Gmail SMTP
├── state.json       # Estado da última execução (rastreamento de relatório)
├── requirements.txt
├── .env.example     # Template de variáveis de ambiente
└── .github/
    └── workflows/
        └── vgie11_monitor.yml  # GitHub Actions (cron + manual)
```

---

## Pré-requisitos

| Requisito | Versão mínima |
|-----------|---------------|
| Python | 3.12 |
| Conta Gmail | — |
| Chave API Anthropic | — |

---

## Setup local

### 1. Clone e entre na pasta

```bash
git clone <repo-url>
cd vgie11-monitor
```

### 2. Instale as dependências

```bash
pip install -r requirements.txt
```

### 3. Configure as variáveis de ambiente

Copie o template e preencha os valores:

```bash
cp .env.example .env
```

Edite `.env`:

```env
ANTHROPIC_API_KEY=sk-ant-...       # Chave da API Anthropic
EMAIL_SENDER=seu@gmail.com         # Remetente Gmail
EMAIL_PASS=xxxx xxxx xxxx xxxx     # Senha de App do Gmail (veja abaixo)
EMAIL_DEST=destinatario@email.com  # Quem recebe o relatório
```

#### Como gerar uma Senha de App do Gmail

1. Acesse [myaccount.google.com/apppasswords](https://myaccount.google.com/apppasswords)
2. Faça login com autenticação em 2 fatores ativa
3. Em **"Selecionar app"** escolha *Email* e **"Selecionar dispositivo"** escolha *Outro*
4. Digite `VGIE11 Monitor` e clique em **Gerar**
5. Copie a senha de 16 caracteres para `EMAIL_PASS`

### 4. Execute manualmente

```bash
python main.py
```

A execução registra logs em `vgie11_monitor.log` e atualiza `state.json` após
processar um relatório novo.

---

## GitHub Actions

### Configurar Secrets

No repositório GitHub, acesse **Settings → Secrets and variables → Actions** e
adicione os seguintes secrets:

| Secret | Descrição |
|--------|-----------|
| `ANTHROPIC_API_KEY` | Chave da API Anthropic |
| `EMAIL_SENDER` | Email Gmail remetente |
| `EMAIL_PASS` | Senha de App do Gmail |
| `EMAIL_DEST` | Email destinatário do relatório |

### Agendamento

O workflow roda automaticamente **todo dia 10 de cada mês às 10h (horário de
Brasília)** via cron `0 13 10 * *` (13h UTC = 10h BRT).

### Execução manual

1. No GitHub, acesse **Actions → VGIE11 Monitor**
2. Clique em **Run workflow**
3. Opcionalmente marque `force_reprocess = true` para forçar reprocessamento

### Artefatos de log

Após cada execução, o log completo é salvo como artefato (`vgie11-monitor-log-<run_id>`)
e fica disponível por 30 dias na aba **Actions**.

---

## Fluxo de execução

```
main.py
  │
  ├─ scraper.fetch_report_links()   # scraping do site Valora (retry 3x)
  │    └─ Retorna lista de PDFs de relatório gerencial
  │
  ├─ Compara com state.json
  │    ├─ Sem relatório novo → email de notificação simples → FIM
  │    └─ Relatório novo detectado ↓
  │
  ├─ scraper.download_pdf()         # Baixa o PDF
  │
  ├─ analyzer.analyze_report()      # Envia para Claude e extrai veredito
  │
  ├─ emailer.send_analysis_email()  # Email HTML com análise + link PDF
  │
  └─ state.json atualizado          # Salva filename para evitar reprocessamento
```

---

## Email de saída

**Assunto:** `📊 VGIE11 - Análise Mensal - MAIO/2025 - BUY`

O corpo HTML inclui:

- Banner colorido com o veredito (**🟢 BUY** / **🟡 HOLD** / **🔴 SELL**)
- Análise completa estruturada (DY, cota patrimonial, TMX, Equipav, riscos, pontos
  positivos, próximos gatilhos)
- Botão de link para o PDF original

---

## Tratamento de erros

| Situação | Comportamento |
|----------|---------------|
| Site fora do ar | Retry 3× com intervalo de 1h |
| Sem relatório novo | Email simples de notificação |
| Erro de autenticação SMTP | Exceção propagada e logada |
| Falha na API Anthropic | Exceção propagada e logada |

---

## Aviso legal

Este projeto é para fins educacionais e informativos.
**Não constitui recomendação de investimento.**
