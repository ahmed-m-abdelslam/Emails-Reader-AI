# gmail_to_sqlite.py
import os
import pickle
import sqlite3
import base64
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from datetime import datetime

# ----- CONFIG -----
SCOPES = ['https://www.googleapis.com/auth/gmail.modify']
CREDENTIALS_FILE = 'credentials.json'
TOKEN_FILE = 'token.pkl'
DB_FILE = 'emails_ai.db'
MAX_EMAILS = 10  # أول 10 رسائل للتجربة

# ----- DB SETUP -----
conn = sqlite3.connect(DB_FILE)
cur = conn.cursor()
cur.execute("""
CREATE TABLE IF NOT EXISTS emails (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    sender_name TEXT,
    sender_email TEXT,
    subject TEXT,
    body TEXT,
    date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
)
""")
conn.commit()

# ----- GMAIL AUTH -----
def get_gmail_service():
    creds = None
    if os.path.exists(TOKEN_FILE):
        with open(TOKEN_FILE, 'rb') as token_file:
            creds = pickle.load(token_file)
    if not creds or not creds.valid:
        flow = InstalledAppFlow.from_client_secrets_file(CREDENTIALS_FILE, SCOPES)
        creds = flow.run_local_server(port=0, access_type='offline', prompt='consent')
        with open(TOKEN_FILE, 'wb') as token_file:
            pickle.dump(creds, token_file)
    service = build('gmail', 'v1', credentials=creds)
    return service

# ----- FETCH EMAILS -----
def list_messages(service, max_results=MAX_EMAILS):
    results = service.users().messages().list(userId='me', maxResults=max_results).execute()
    messages = results.get('messages', [])
    return messages

# ----- READ SINGLE EMAIL -----
def read_message(service, msg_id):
    message = service.users().messages().get(userId='me', id=msg_id, format='full').execute()
    headers = message['payload']['headers']
    subject = next((h['value'] for h in headers if h['name']=='Subject'), "")
    sender = next((h['value'] for h in headers if h['name']=='From'), "")

    # Body extraction
    body = ""
    parts = message['payload'].get('parts')
    if parts:
        body_data = parts[0]['body'].get('data')
        if body_data:
            body = base64.urlsafe_b64decode(body_data).decode()
    else:
        body_data = message['payload']['body'].get('data')
        if body_data:
            body = base64.urlsafe_b64decode(body_data).decode()
    return {"subject": subject, "sender": sender, "body": body}

# ----- SAVE TO DB -----
def save_email(sender_name, sender_email, subject, body):
    cur.execute("""
        INSERT INTO emails (sender_name, sender_email, subject, body, date)
        VALUES (?, ?, ?, ?, ?)
    """, (sender_name, sender_email, subject, body, datetime.now()))
    conn.commit()

# ----- MAIN -----
if __name__ == "__main__":
    service = get_gmail_service()
    messages = list_messages(service)
    for msg in messages:
        email_data = read_message(service, msg['id'])
        # فصل الاسم والايميل لو موجود
        if "<" in email_data['sender']:
            name = email_data['sender'].split("<")[0].strip()
            email_addr = email_data['sender'].split("<")[1].replace(">", "").strip()
        else:
            name = email_data['sender']
            email_addr = email_data['sender']
        save_email(name, email_addr, email_data['subject'], email_data['body'])
        print(f"Saved email from {name} ({email_addr}) - Subject: {email_data['subject']}")
    
    print("Done! All emails saved to SQLite DB.")