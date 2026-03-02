import psycopg2
from psycopg2 import sql

# ----- Connect -----
conn = psycopg2.connect(
    host="localhost",
    database="gmail_ai",
    user="postgres",          # غيره حسب setup
    password="yourpassword"   # غيره حسب setup
)
cur = conn.cursor()

# ----- Create Table -----
cur.execute("""
CREATE TABLE IF NOT EXISTS emails (
    id SERIAL PRIMARY KEY,
    sender_name TEXT,
    sender_email TEXT,
    subject TEXT,
    body TEXT,
    date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
)
""")

conn.commit()
cur.close()
conn.close()

print("PostgreSQL database table created successfully!")