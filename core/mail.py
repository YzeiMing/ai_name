from fastapi_mail import FastMail, ConnectionConfig
from pydantic import SecretStr
from settings import config

def create_mail_instance() -> FastMail:
    """创建 FastMail 实例（每次调用返回新实例，线程/协程安全）"""
    # 缺配置时给出明确提示，而不是让 pydantic 抛一堆校验错误
    missing = [
        name
        for name, value in (
            ("MAIL_USERNAME", config.MAIL_USERNAME),
            ("MAIL_PASSWORD", config.MAIL_PASSWORD),
            ("MAIL_FROM", config.MAIL_FROM),
            ("MAIL_SERVER", config.MAIL_SERVER),
        )
        if not value
    ]
    if missing:
        raise RuntimeError(f"邮件配置缺失：{', '.join(missing)}，请在 ai_name/.env 中补全后重启服务")

    mail_config = ConnectionConfig(
        MAIL_USERNAME=config.MAIL_USERNAME,
        MAIL_PASSWORD=SecretStr(config.MAIL_PASSWORD),
        MAIL_FROM=config.MAIL_FROM,
        MAIL_PORT=config.MAIL_PORT,
        MAIL_SERVER=config.MAIL_SERVER,
        MAIL_FROM_NAME=config.MAIL_FROM_NAME,
        MAIL_STARTTLS=config.MAIL_STARTTLS,
        MAIL_SSL_TLS=config.MAIL_SSL_TLS,
        USE_CREDENTIALS=True,
        VALIDATE_CERTS=True,
    )
    return FastMail(mail_config)