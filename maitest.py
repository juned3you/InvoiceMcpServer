import smtplib
from email.mime.text import MIMEText
import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

async def send_mail(to_email, subject, message):
    from_email = os.getenv("FROM_EMAIL")
    
    msg = MIMEText(message, "plain")
    msg['Subject']=       subject
    msg['From']   = from_email

    try:
        server = smtplib.SMTP("smtp.gmail.com", 587)
        server.ehlo()
        server.starttls()
        server.login(from_email, 'qtwu etls nynm wotv') 
        res = server.sendmail(from_email, to_email, msg.as_string())
        server.close()
        
    except Exception as e:
        raise ValueError(f"Failed to send email: {str(e)}")

if __name__ == "__main__":
    send_mail("juned3you@gmail.com", "test", "hello")