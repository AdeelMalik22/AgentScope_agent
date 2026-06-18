# AgentScope Gmail + Calculator Agent

A conversational AI agent built with [AgentScope](https://github.com/modelscope/agentscope) that can perform arithmetic operations and manage Gmail — read, search, send, save drafts, and delete emails — all via natural language.

---

## Features

- **Calculator** — add, subtract, multiply, divide
- **Gmail Read** — fetch latest emails from inbox
- **Gmail Search** — search by sender or subject
- **Gmail Send** — send emails via SMTP
- **Gmail Draft** — save emails as drafts
- **Gmail Delete** — delete from inbox or drafts by subject

---

## Tech Stack

- [AgentScope](https://github.com/modelscope/agentscope) — agent framework
- **Qwen (qwen-plus)** — LLM via Alibaba Cloud Model Studio
- **DashScope API** — model serving backend
- Python `imaplib` + `smtplib` — Gmail integration

---

## Getting the API Key & Base URL

The model is served through **Alibaba Cloud Model Studio** using a DashScope-compatible endpoint.

### Steps

1. Go to [Alibaba Cloud](https://www.alibabacloud.com) and create an account
2. Navigate to **Model Studio** from the console
3. Click the **Settings icon** (top right area)
4. Go to **API Keys** and click **Create API Key**
5. Copy your API key — you'll only see it once
6. Your **Base URL** is shown on the same page or in the SDK setup guide — it looks like:
   ```
   https://ws-<your-workspace-id>.<region>.maas.aliyuncs.com/compatible-mode/v1
   ```

> The base URL is workspace-specific. It is found in **Model Studio → Settings → SDK Access** or displayed when you create the API key.

---

## Project Structure

```
AgentScope/
├── main.py         # Agent setup and conversation loop
├── tools.py        # All tool definitions (calculator + Gmail)
├── .env            # Your credentials (never commit this)
└── README.md
```

---

## Setup

### 1. Clone & create virtual environment

```bash
git clone <your-repo-url>
cd AgentScope
python -m venv .venv
source .venv/bin/activate
```

### 2. Install dependencies

```bash
pip install agentscope python-dotenv
```

### 3. Configure credentials

Create a `.env` file in the project root:

```env
GMAIL_ADDRESS=your_gmail@gmail.com
GMAIL_APP_PASSWORD=your_gmail_app_password
```

> **Gmail App Password:** Go to your Google Account → Security → 2-Step Verification → App Passwords. Generate one for "Mail".

### 4. Set your API key and base URL in `main.py`

```python
credential = DashScopeCredential(
    api_key="your_dashscope_api_key",
    base_url="https://ws-<workspace-id>.<region>.maas.aliyuncs.com/compatible-mode/v1"
)
```

---

## Usage

```bash
python main.py
```

### Example prompts

```
You: add 5 and 3
You: multiply 4 by 7 and divide by 2
You: read my last 3 emails
You: search emails from noreply@github.com
You: send an email to someone@example.com with subject "Hello" and body "How are you?"
You: save a draft to boss@company.com subject "Report" body "Please find attached..."
You: delete inbox email with subject "Newsletter"
You: delete draft with subject "Report"
```

---

## How It Works

AgentScope's `Agent` manages the conversation and decides when to call tools. Since tools require external execution confirmation by default, the agent uses a custom `AutoAllowTool` wrapper that auto-approves all tool calls:

```python
class AutoAllowTool(FunctionTool):
    async def check_permissions(self, *args, **kwargs) -> PermissionDecision:
        return PermissionDecision(behavior=PermissionBehavior.ALLOW, message="Auto-allowed")
```

The main loop uses `agent._reply()` directly (instead of `agent.reply()`) to intercept `RequireExternalExecutionEvent`, execute the tool calls locally, and feed results back via `ExternalExecutionResultEvent`.

---

## Notes

- This agent does **not** persist conversation history across restarts
- Gmail deletion via IMAP `expunge()` is **permanent** for Drafts; for Inbox it moves to Trash depending on Gmail settings
- Keep your `.env` and API key out of version control — add `.env` to `.gitignore`