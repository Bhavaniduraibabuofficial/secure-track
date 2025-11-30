# config.py
import os

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY','change_this_secret')
    MYSQL_HOST = '127.0.0.1'
    MYSQL_USER = ''
    MYSQL_PASSWORD = ''  
    MYSQL_DB = 'securetrack_db'

    # Email (Gmail example)
    MAIL_SERVER = 'smtp.gmail.com'
    MAIL_PORT = 587
    MAIL_USERNAME = ''
    MAIL_PASSWORD = 'poke ogkb cfbi weuu'  # use app password in Gmail
    MAIL_USE_TLS = True

    # Twilio (for SMS) - optional
    TWILIO_ACCOUNT_SID = os.environ.get('TWILIO_SID', '')
    TWILIO_AUTH_TOKEN = os.environ.get('TWILIO_TOKEN', '')
    TWILIO_FROM_NUMBER = os.environ.get('TWILIO_FROM', '')  # Twilio phone number
    TWILIO_WHATSAPP_FROM = "whatsapp:"  # Sandbox Number
