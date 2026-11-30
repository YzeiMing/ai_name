"""settings 包的入口。

alembic/env.py 里写的是 `import settings` + `settings.DB_URI`，
所以必须把 config 里的配置项提升到包这一层，否则运行 alembic 会报
AttributeError: module 'settings' has no attribute 'DB_URI'。

项目里也有 `from settings import config` 的写法，那种用法仍然可用。
"""

from . import config  # noqa: F401  `from settings import config` 依赖这一行
from .config import (
    DB_URI,
    MAIL_USERNAME,
    MAIL_PASSWORD,
    MAIL_FROM,
    MAIL_PORT,
    MAIL_SERVER,
    MAIL_FROM_NAME,
    MAIL_STARTTLS,
    MAIL_SSL_TLS,
    JWT_SECRET_KEY,
    JWT_ACCESS_TOKEN_EXPIRES,
    JWT_REFRESH_TOKEN_EXPIRES,
)
