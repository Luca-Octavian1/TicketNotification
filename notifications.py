import os
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from dotenv import load_dotenv

load_dotenv()

def trimite_mail_notificare(nr_tren, destinatar):
    expeditor = os.getenv("EMAIL_USER")
    parola = os.getenv("EMAIL_PASS")
    
    msg = MIMEMultipart()
    msg['From'] = expeditor
    msg['To'] = destinatar
    msg['Subject'] = "loc liber clasa 2"
    
    text = f"S-a eliberat un loc la clasa 2 pentru trenul {nr_tren}"
    msg.attach(MIMEText(text, 'plain'))
    
    try:
        with smtplib.SMTP_SSL('smtp.gmail.com', 465) as server:
            server.login(expeditor, parola)
            server.send_message(msg)
    except Exception as e:
        print(f"Eroare la trimitere: {e}")