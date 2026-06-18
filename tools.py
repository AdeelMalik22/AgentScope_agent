import load_dotenv
from agentscope.tool import FunctionTool
from agentscope.tool._base import PermissionDecision, PermissionBehavior
import os
import smtplib
import imaplib
import email
import requests
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from dotenv import load_dotenv  # not: import load_dotenv

load_dotenv()

GMAIL_ADDRESS = os.getenv("GMAIL_ADDRESS")
GMAIL_APP_PASSWORD = os.getenv("GMAIL_APP_PASSWORD")

class AutoAllowTool(FunctionTool):
    async def check_permissions(self, *args, **kwargs) -> PermissionDecision:
        return PermissionDecision(behavior=PermissionBehavior.ALLOW, message="Auto-allowed")


def add(a: float, b: float) -> float:
    """Add two numbers."""
    return a + b

def subtract(a: float, b: float) -> float:
    """Subtract b from a."""
    return a - b

def multiply(a: float, b: float) -> float:
    """Multiply two numbers."""
    return a * b

def divide(a: float, b: float) -> float:
    """Divide a by b."""
    if b == 0:
        return "Cannot divide by zero"
    return a / b



def get_mail():
    """
    Create and return an authenticated Gmail IMAP connection.
    """
    if not GMAIL_ADDRESS or not GMAIL_APP_PASSWORD:
        raise ValueError(
            "GMAIL_ADDRESS and GMAIL_APP_PASSWORD must be set in .env"
        )

    mail = imaplib.IMAP4_SSL("imap.gmail.com")
    mail.login(GMAIL_ADDRESS, GMAIL_APP_PASSWORD)
    return mail



def gmail_read(limit: int = 5) -> str:
    """
    Read the latest emails from Gmail inbox.
    """

    try:
        mail = get_mail()
        mail.select("INBOX")

        status, data = mail.search(None, "ALL")

        if status != "OK":
            return "Failed to read inbox."

        email_ids = data[0].split()

        if not email_ids:
            return "Inbox is empty."

        email_ids = email_ids[-limit:]

        results = []

        for eid in reversed(email_ids):
            _, msg_data = mail.fetch(eid, "(RFC822)")

            msg = email.message_from_bytes(msg_data[0][1])

            results.append(
                f"From: {msg.get('From')}\n"
                f"Subject: {msg.get('Subject')}\n"
                f"Date: {msg.get('Date')}"
            )

        mail.logout()

        return "\n\n-----------------\n\n".join(results)

    except Exception as e:
        return f"Error: {e}"


def gmail_search(
    keyword: str,
    search_by: str = "sender",
    limit: int = 5
) -> str:
    """
    Search Gmail emails.

    search_by:
    - sender
    - subject
    """

    try:
        mail = get_mail()
        mail.select("INBOX")

        if search_by.lower() == "sender":
            query = f'(FROM "{keyword}")'

        elif search_by.lower() == "subject":
            query = f'(SUBJECT "{keyword}")'

        else:
            return "search_by must be 'sender' or 'subject'"

        status, data = mail.search(None, query)

        if status != "OK":
            return "Search failed."

        email_ids = data[0].split()

        if not email_ids:
            return "No matching emails found."

        email_ids = email_ids[-limit:]

        results = []

        for eid in reversed(email_ids):
            _, msg_data = mail.fetch(eid, "(RFC822)")

            msg = email.message_from_bytes(msg_data[0][1])

            results.append(
                f"From: {msg.get('From')}\n"
                f"Subject: {msg.get('Subject')}\n"
                f"Date: {msg.get('Date')}"
            )

        mail.logout()

        return "\n\n-----------------\n\n".join(results)

    except Exception as e:
        return f"Error: {e}"


def gmail_save_draft(
    to: str,
    subject: str,
    body: str
) -> str:
    """
    Save an email as a Gmail draft.
    Does NOT send the email.
    """

    try:
        msg = MIMEMultipart()

        msg["From"] = GMAIL_ADDRESS
        msg["To"] = to
        msg["Subject"] = subject

        msg.attach(MIMEText(body, "plain"))

        mail = get_mail()

        status, _ = mail.append(
            '"[Gmail]/Drafts"',
            "\\Draft",
            None,
            msg.as_bytes()
        )

        mail.logout()

        if status == "OK":
            return (
                f"Draft saved successfully.\n"
                f"To: {to}\n"
                f"Subject: {subject}"
            )

        return "Failed to save draft."

    except Exception as e:
        return f"Error: {e}"

def gmail_delete_draft(subject: str) -> str:
    """
    Delete a draft email from Gmail Drafts folder by subject.
    """
    try:
        mail = get_mail()
        mail.select('"[Gmail]/Drafts"')

        status, data = mail.search(None, f'(SUBJECT "{subject}")')
        if status != "OK" or not data[0].split():
            mail.logout()
            return f"No draft found with subject: {subject}"

        for eid in data[0].split():
            mail.store(eid, "+FLAGS", "\\Deleted")

        mail.expunge()
        mail.logout()
        return f"Draft(s) with subject '{subject}' deleted successfully."

    except Exception as e:
        return f"Error: {e}"


def gmail_delete_inbox(subject: str) -> str:
    """
    Delete an email from Gmail Inbox by subject (moves to Trash).
    """
    try:
        mail = get_mail()
        mail.select("INBOX")

        status, data = mail.search(None, f'(SUBJECT "{subject}")')
        if status != "OK" or not data[0].split():
            mail.logout()
            return f"No inbox email found with subject: {subject}"

        for eid in data[0].split():
            mail.store(eid, "+FLAGS", "\\Deleted")

        mail.expunge()
        mail.logout()
        return f"Inbox email(s) with subject '{subject}' deleted successfully."

    except Exception as e:
        return f"Error: {e}"

def gmail_send(to: str, subject: str, body: str) -> str:
    """
    Send an email via Gmail SMTP.
    """
    try:
        msg = MIMEMultipart()
        msg["From"] = GMAIL_ADDRESS
        msg["To"] = to
        msg["Subject"] = subject
        msg.attach(MIMEText(body, "plain"))

        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
            server.login(GMAIL_ADDRESS, GMAIL_APP_PASSWORD)
            server.sendmail(GMAIL_ADDRESS, to, msg.as_string())

        return f"Email sent successfully.\nTo: {to}\nSubject: {subject}"

    except Exception as e:
        return f"Error: {e}"

def gmail_send_draft(subject: str) -> str:
    """
    Find a draft by subject and send it.
    """
    try:
        mail = get_mail()
        mail.select('"[Gmail]/Drafts"')

        status, data = mail.search(None, f'(SUBJECT "{subject}")')

        if status != "OK" or not data[0].split():
            mail.logout()
            return f"No draft found with subject: {subject}"

        # Use the most recent matching draft
        email_id = data[0].split()[-1]

        _, msg_data = mail.fetch(email_id, "(RFC822)")
        msg = email.message_from_bytes(msg_data[0][1])

        to = msg.get("To")
        draft_subject = msg.get("Subject")

        body = ""

        if msg.is_multipart():
            for part in msg.walk():
                if part.get_content_type() == "text/plain":
                    payload = part.get_payload(decode=True)
                    if payload:
                        body = payload.decode(
                            part.get_content_charset() or "utf-8",
                            errors="ignore"
                        )
                        break
        else:
            payload = msg.get_payload(decode=True)
            if payload:
                body = payload.decode(
                    msg.get_content_charset() or "utf-8",
                    errors="ignore"
                )

        mail.logout()

        if not to:
            return "Draft does not contain a recipient email address."

        # Send email
        send_msg = MIMEMultipart()
        send_msg["From"] = GMAIL_ADDRESS
        send_msg["To"] = to
        send_msg["Subject"] = draft_subject
        send_msg.attach(MIMEText(body, "plain"))

        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
            server.login(GMAIL_ADDRESS, GMAIL_APP_PASSWORD)
            server.sendmail(
                GMAIL_ADDRESS,
                to,
                send_msg.as_string()
            )

        return (
            f"Draft sent successfully.\n"
            f"To: {to}\n"
            f"Subject: {draft_subject}"
        )

    except Exception as e:
        return f"Error: {e}"



add_tool      = AutoAllowTool(add)
subtract_tool = AutoAllowTool(subtract)
multiply_tool = AutoAllowTool(multiply)
divide_tool   = AutoAllowTool(divide)
gmail_read_tool        = AutoAllowTool(gmail_read)
gmail_search_tool      = AutoAllowTool(gmail_search)
gmail_save_draft_tool  = AutoAllowTool(gmail_save_draft)
gmail_delete_draft_tool = AutoAllowTool(gmail_delete_draft)
gmail_delete_inbox_tool = AutoAllowTool(gmail_delete_inbox)
gmail_send_tool = AutoAllowTool(gmail_send)
gmail_send_draft_tool = AutoAllowTool(gmail_send_draft)