import os
from datetime import timedelta
from dotenv import load_dotenv

load_dotenv()

DB_URI = "mysql+aiomysql://root:123456@127.0.0.1:3306/ai_name?charset=utf8mb4"

MAIL_USERNAME=os.getenv("MAIL_USERNAME")
MAIL_PASSWORD=os.getenv("MAIL_PASSWORD")
MAIL_FROM=os.getenv("MAIL_FROM")
MAIL_PORT=587
MAIL_SERVER=os.getenv("MAIL_SERVER")
MAIL_FROM_NAME=os.getenv("MAIL_USERNAME")
MAIL_STARTTLS=True
MAIL_SSL_TLS=False

JWT_SECRET_KEY=os.getenv("JWT_SECRET_KEY")
JWT_ACCESS_TOKEN_EXPIRES=timedelta(hours=72)
JWT_REFRESH_TOKEN_EXPIRES=timedelta(days=7)