# AI 智能取名助手（FastAPI + uni-app）

输入姓氏、性别和字数要求，调用 DeepSeek 生成 5 个带典籍出处和寓意解释的名字。后端 FastAPI + MySQL，前端 uni-app，注册登录走邮箱验证码 + JWT。

## 效果示例

一次实测请求（姓「李」、男、两字）返回：

```json
{"name": [
  {"name": "李景行", "reference": "《诗经·小雅·车舝》：「高山仰止，景行行止。」", "moral": "「景」为光明、广大，「行」为德行、践行；合指德行光明磊落、行止有度。"},
  {"name": "李修远", "reference": "《楚辞·离骚》：「路漫漫其修远兮，吾将上下而求索。」", "moral": "「修」为修身、修长，「远」为志向高远；寓意修身立己、志存高远。"}
]}
```

固定返回 5 个，全部以输入姓氏开头，字数严格等于「姓 + 2 字」。

## 能做什么

- 邮箱验证码注册 / 登录：验证码 4 位、10 分钟有效、校验后不可复用
- 取名：姓氏、性别（男 / 女 / 不限）、字数（单字 / 两字 / 不限）、其他要求、需要排除的名字
- 每个结果带 `reference`（典籍出处）和 `moral`（字义拆解与寓意）
- 结果硬校验：不以输入姓氏开头、字数不符、数量不是 5 个，自动让模型重生成，最多重试 2 轮
- 密码用 `pwdlib[argon2]` 哈希；登录签发 JWT，access token 有效 72 小时（`AuthHandler` 另有 refresh token 逻辑，有效期 7 天）
- Alembic 管理表结构，`user` 和 `email_code` 两张表

## 技术栈

- Web：FastAPI + Uvicorn，Python 3.10
- 数据库：MySQL 8，SQLAlchemy 2.0 异步 + aiomysql
- 大模型：LangChain + langchain-deepseek 的 `ChatDeepSeek`，模型 `deepseek-chat`，temperature 0.3
- 认证：PyJWT（HS256）
- 邮件：fastapi-mail + aiosmtplib，QQ 邮箱 SMTP
- 迁移：Alembic
- 前端：uni-app（Vue 3），HBuilderX 运行

## 跑起来

前置条件：Python 3.10（实测 3.10.4）、MySQL 8 已启动且建好 `ai_name` 库、一个可用的 DeepSeek API Key。

依赖装在上层目录 `E:\CS\pyFastApi\study\.venv`，项目本身没有 requirements.txt：

```powershell
cd E:\CS\pyFastApi\study
.\.venv\Scripts\Activate.ps1
# 换机器时按这行重新装依赖
pip install fastapi uvicorn sqlalchemy aiomysql alembic fastapi-mail aiosmtplib pyjwt "pwdlib[argon2]" python-dotenv email-validator langchain langchain-deepseek

cd ai_name
alembic upgrade head                            # 建表 / 升到最新版本
python -m uvicorn main:app --reload --port 8000
```

必须在 `ai_name` 目录下启动，`from settings import config` 依赖这个工作目录。启动后接口文档在 `http://127.0.0.1:8000/docs`。

前端 `front/` 用 HBuilderX 打开运行，先把 `front/http/http.js` 里的接口地址改成后端地址。`main.py` 已经加了 CORS 放行，H5 在浏览器里跑（localhost:8080 调 8000）不会被跨域拦住；正式部署时把 `allow_origins` 改成自己的域名。

### 启动后验证

PyCharm 里打开 `test_main.http` 按顺序点即可，等价于：

1. `GET /auth/code?email=你的邮箱` —— 收到 4 位验证码
2. `POST /auth/register` —— 注册成功返回 `{"result":"success"}`
3. `POST /auth/login` —— 返回 `{"user":{...},"token":"eyJ..."}`
4. `POST /name/`，Header 带上 `Authorization: Bearer <token>` —— 返回 5 个名字

## 接口

| 方法 | 路径 | 说明 | 鉴权 |
|---|---|---|---|
| GET | `/auth/code?email=` | 发送注册验证码 | 否 |
| POST | `/auth/register` | 注册，body：email / username / password / confirm_password / code | 否 |
| POST | `/auth/login` | 登录，body：email / password，返回 `token` | 否 |
| POST | `/name/` | 取名，body：surname / gender / length / other / exclude | Bearer |
| GET | `/`、`/hello/{name}` | 连通性测试 | 否 |
| GET | `/mail/test?email=` | 邮件发送自测 | 否 |

`gender` 取值 `男` / `女` / `不限`，`length` 取值 `单字` / `两字` / `不限`。

## 目录结构

```
ai_name/
├── main.py                入口，挂载 auth / name 路由
├── dependencies.py        get_session、get_mail 依赖
├── core/
│   ├── agent.py           提示词、取名链路、结果校验与重试
│   ├── auth.py            JWT 签发 / 解析
│   └── mail.py            FastMail 实例
├── router/                auth_router、name_router
├── schemas/               pydantic 请求与响应模型
├── repository/            数据库读写（用户、验证码）
├── models/                SQLAlchemy 模型、异步 session 工厂
├── settings/              config.py 读 .env；__init__.py 统一导出
├── alembic/               迁移脚本
├── front/                 uni-app 前端：注册 / 登录 / 取名三页
└── test_main.http         接口自测用例
```

## 配置项（`.env`）

| 键 | 说明 |
|---|---|
| `DB_URI` | MySQL 连接串，`mysql+aiomysql://user:pass@host:3306/ai_name?charset=utf8mb4` |
| `JWT_SECRET_KEY` | 签名密钥，至少 32 字节，建议 64 位十六进制 |
| `DEEPSEEK_API_KEY` | DeepSeek 密钥，缺失时启动取名接口会直接报错 |
| `MAIL_SERVER`、`MAIL_PORT` | 默认 smtp.qq.com / 587 |
| `MAIL_USERNAME`、`MAIL_PASSWORD` | QQ 邮箱账号和 SMTP 授权码（不是登录密码） |
| `MAIL_FROM`、`MAIL_FROM_NAME` | 发件地址、发件人显示名 |
| `MAIL_STARTTLS`、`MAIL_SSL_TLS` | 587 端口用 STARTTLS，465 端口用 SSL |

`.env` 已写进 `.gitignore`，不会提交到仓库。

## 踩过的坑

- `create_agent(system_prompt=...)` 收到的是普通字符串，不会自动填充 `{surname}` 这类占位符，必须自己 `.format()` 注入，否则每次生成的都是同一个姓。
- 状态字典的键是 `messages`（复数），写成 `message` 模型收不到用户输入。
- PyJWT 要求 `iss` 是字符串，传 int 的 user_id 会直接抛异常。
- 验证码校验是 async 方法，漏写 `await` 会拿到一个恒真的协程，任意验证码都能注册成功。
