import os
from datetime import timedelta
from dotenv import load_dotenv

load_dotenv()


def _env_str(name: str, default: str | None = None) -> str | None:
    """读取字符串型配置；空字符串按"未配置"处理。"""
    raw = os.getenv(name)
    if raw is None:
        return default
    raw = raw.strip()
    return raw or default


def _env_int(name: str, default: int) -> int:
    raw = _env_str(name)
    if raw is None:
        return default
    try:
        return int(raw)
    except ValueError as exc:
        raise ValueError(f"环境变量 {name} 必须是整数，当前值：{raw!r}") from exc


def _env_bool(name: str, default: bool) -> bool:
    """把 true/false、1/0、yes/no、on/off 统一转成 bool。"""
    raw = _env_str(name)
    if raw is None:
        return default
    value = raw.lower()
    if value in {"1", "true", "yes", "on"}:
        return True
    if value in {"0", "false", "no", "off"}:
        return False
    raise ValueError(f"环境变量 {name} 必须是布尔值（true/false），当前值：{raw!r}")


# 数据库连接串优先读 .env 的 DB_URI，没配时才回退到本地默认值
DB_URI = _env_str(
    "DB_URI",
    "mysql+aiomysql://root:123456@127.0.0.1:3306/ai_name?charset=utf8mb4",
)

# 邮件配置全部走 .env
MAIL_USERNAME = _env_str("MAIL_USERNAME")
MAIL_PASSWORD = _env_str("MAIL_PASSWORD")
MAIL_FROM = _env_str("MAIL_FROM")
MAIL_SERVER = _env_str("MAIL_SERVER")
MAIL_PORT = _env_int("MAIL_PORT", 587)
MAIL_FROM_NAME = _env_str("MAIL_FROM_NAME", MAIL_USERNAME)
MAIL_STARTTLS = _env_bool("MAIL_STARTTLS", True)
MAIL_SSL_TLS = _env_bool("MAIL_SSL_TLS", False)

# JWT 配置
JWT_SECRET_KEY = _env_str("JWT_SECRET_KEY")
JWT_ACCESS_TOKEN_EXPIRES = timedelta(hours=72)
JWT_REFRESH_TOKEN_EXPIRES = timedelta(days=7)
