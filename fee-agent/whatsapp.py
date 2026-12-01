# import os
# from twilio.rest import Client
# from sheets import get_due_reminders

# def send_whatsapp_message(to_number, message, dry_run=True):
#     """Send a WhatsApp message via Twilio. Returns (sid, status)."""
#     account_sid = os.getenv("TWILIO_ACCOUNT_SID")
#     auth_token = os.getenv("TWILIO_AUTH_TOKEN")
#     from_number = os.getenv("TWILIO_WHATSAPP_FROM")

#     if dry_run:
#         print(f"[DRY RUN] Would send to {to_number}: {message[:80]}...")
#         return None, "dry_run"

#     if not all([account_sid, auth_token, from_number]):
#         raise ValueError("Twilio credentials not configured in .env")

#     client = Client(account_sid, auth_token)
#     message = client.messages.create(
#         body=message,
#         from_=from_number,
#         to=f"whatsapp:{to_number}"
#     )
#     return message.sid, message.status

# def test_send():
#     """Send a test WhatsApp message to verify connection."""
#     import gspread
#     from google.oauth2.service_account import Credentials

#     creds = Credentials.from_service_account_file(
#         'fee-agent/service_account.json',
#         scopes=['https://www.googleapis.com/auth/spreadsheets']
#     )
#     client = gspread.authorize(creds)
#     sheet = client.open('Fee_Recovery_Demo').worksheet('Fees')
#     rows = sheet.get_all_records()
#     yes_rows = [r for r in rows if r.get('send_now', '') == 'YES']

#     if yes_rows:
#         row = yes_rows[0]
#         to = row['parent_whatsapp']
#         msg = row['message']
#     else:
#         to = ""
#         msg = "Test message - no due rows"

#     sid, status = send_whatsapp_message(to, msg, dry_run=False)
#     print(f"SID: {sid}")
#     print(f"Status: {status}")
#     return sid, status

# if __name__ == "__main__":
#     print("Testing WhatsApp connection...")
#     test_send()


import os
from pathlib import Path

import requests
from dotenv import load_dotenv

load_dotenv(Path(__file__).with_name(".env"))

API_VERSION = os.getenv("WHATSAPP_API_VERSION", "v21.0")
TEMPLATE_NAME = os.getenv("WHATSAPP_TEMPLATE_NAME", "hello_world")
TEMPLATE_LANG = os.getenv("WHATSAPP_TEMPLATE_LANG", "en_US")
DEMO_TO_NUMBER = os.getenv("DEMO_TO_NUMBER", "").strip()


def _clean_phone(phone) -> str:
    digits = "".join(ch for ch in str(phone) if ch.isdigit())
    if digits.startswith("0"):          # 0300... -> 92300...
        digits = "92" + digits[1:]
    return digits


def send_fee_reminder(to, student_name, balance, stage, message=None) -> str:
    token = os.environ["WHATSAPP_ACCESS_TOKEN"]
    phone_id = os.environ["WHATSAPP_PHONE_NUMBER_ID"]

    # Demo mein hamesha client ke number par jayega
    recipient = _clean_phone(DEMO_TO_NUMBER or to)
    if not (recipient.startswith("92") and len(recipient) == 12):
        raise ValueError(f"Invalid phone number: {recipient!r}")

    template = {"name": TEMPLATE_NAME, "language": {"code": TEMPLATE_LANG}}

    # hello_world mein variables nahin hote, apne template mein hote hain
    if TEMPLATE_NAME != "hello_world":
        template["components"] = [{
            "type": "body",
            "parameters": [
                {"type": "text", "text": str(student_name)},
                {"type": "text", "text": str(stage)},
                {"type": "text", "text": str(balance)},
            ],
        }]

    resp = requests.post(
        f"https://graph.facebook.com/{API_VERSION}/{phone_id}/messages",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "messaging_product": "whatsapp",
            "to": recipient,
            "type": "template",
            "template": template,
        },
        timeout=15,
    )
    if not resp.ok:
        raise RuntimeError(resp.text)
    return resp.json()["messages"][0]["id"]


if __name__ == "__main__":
    print(send_fee_reminder(
        to=DEMO_TO_NUMBER,
        student_name="Test Student",
        balance="5000",
        stage="Stage 1",
    ))