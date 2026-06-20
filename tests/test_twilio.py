import json
import os
from twilio.rest import Client

# Load credentials from secrets.json
SECRETS_FILE = "secrets.json"

def load_secrets():
    if os.path.exists(SECRETS_FILE):
        with open(SECRETS_FILE, "r") as f:
            return json.load(f)
    return {}

secrets = load_secrets()
account_sid = ""
auth_token = ""
from_number = secrets.get("TWILIO_FROM_NUMBER", "")
# Target number for testing
# (You can change this to your own number for testing)
to_number = secrets.get("TWILIO_TO_NUMBER", "+919921292686")

print(f"--- Twilio Connection Test ---")
print(f"Account SID: {account_sid}")
print(f"From Number: {from_number}")
print(f"To Number:   {to_number}")

try:
    client = Client(account_sid, auth_token)
    
    # Send a test SMS
    print("\nSending test SMS...")
    # Ensure numbers start with + for E.164 format
    clean_to = to_number if to_number.startswith('+') else f"+{to_number}"
    clean_from = from_number if from_number.startswith('+') else f"+{from_number}"

    message = client.messages.create(
        body="Hello! This is a test message from your Drowsiness Detection System.",
        from_=clean_from,
        to=clean_to
    )
    print(f"✅ SMS Sent successfully! SID: {message.sid}")

    # Send a test WhatsApp (Optional, requires WhatsApp sandbox setup)
    # print("\nSending test WhatsApp...")
    # wa_message = client.messages.create(
    #     body="Hello! This is a test WhatsApp message from your Drowsiness Detection System.",
    #     from_=f"whatsapp:{from_number}",
    #     to=f"whatsapp:{to_number}"
    # )
    # print(f"✅ WhatsApp Sent successfully! SID: {wa_message.sid}")

except Exception as e:
    print(f"❌ Error occurred: {e}")
