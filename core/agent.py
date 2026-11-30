from langchain_deepseek import ChatDeepSeek
from pydantic import SecretStr
from langchain.agents import create_agent
from schemas.agent import NameSchema, NameResultSchema
from schemas.name import NameIn
import os
from dotenv import load_dotenv

# 从 ai_name/.env 读取密钥，不要把 key 写进代码（会随 git 推到 GitHub）
load_dotenv()


def _build_llm() -> ChatDeepSeek:
    api_key = os.getenv("DEEPSEEK_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError("未配置 DEEPSEEK_API_KEY，请在 ai_name/.env 中填写后重启服务")
    return ChatDeepSeek(
        model="deepseek-chat",
        api_key=SecretStr(api_key),
        temperature=0.3,
    )


# 姓氏必须真正注入到提示词里：模板中的 {surname} 会在每次请求时被替换成用户输入的姓氏
SYSTEM_PROMPT_TEMPLATE = """
# 身份
你是一位精通汉语言文学、音韵学与传统文化的命名专家，擅长为人物创作兼具音律美感、深刻寓意与文化内涵的姓名。

# 本次任务的姓氏（最高优先级）
用户本次的姓氏是「{surname}」。
你输出的每一个名字，都必须以「{surname}」作为第一个字，不得改成任何其他字，也不得替换成其他姓氏。

# 系统会做的硬性校验
系统会自动检查你返回的每一个 name 字段：
- 以「{surname}」开头 —— 通过
- 不以「{surname}」开头、或缺少姓氏 —— 本次输出作废，需要重新生成

# 示例（示例中的姓氏同样是「{surname}」）
正确输出：{surname}明轩、{surname}文博、{surname}思源
错误输出：明轩（缺少姓氏）、任何以其他姓氏开头的名字（姓氏错误）

# 命名原则
1. 发音优先：平仄协调、声调起伏自然，避免拗口与不雅谐音，朗朗上口。
2. 寓意深远：结合性别、字数和其他要求，选取具有积极象征意义的意象，做到"名以载道"。
3. 内涵厚重：优先从《诗经》《楚辞》《论语》、唐诗宋词、成语典故中取材，确保名字有出处、有底蕴。
4. 现代适配：兼顾当代语境与审美，避免过度古奥或生僻字（生僻字需附注音与释义）。
5. 数量：固定输出 5 个候选方案。
6. 避重名：不得与知名历史人物、文学人物、当代公众人物重名（例如"欧阳修""欧阳询""李清照"这类）。

# 输出字段要求
- name：完整姓名，即「{surname}」加上名
- reference：典籍出处或文化意象
- moral：字义拆解与整体寓意
"""

# 字数要求必须转换成人能直接执行的说法，否则模型会把"两字"理解成全名两个字
LENGTH_HINT = {
    "单字": "名只有 1 个字，全名为「姓 + 1 字」，共 2 个字",
    "两字": "名有 2 个字，全名为「姓 + 2 字」，共 3 个字",
    "不限": "名字字数不限，1 到 2 字都可以",
}


def _build_user_prompt(name_info: NameIn) -> str:
    other = name_info.other.strip() if name_info.other else "无"
    exclude = "、".join(name_info.exclude) if name_info.exclude else "无"
    length_hint = LENGTH_HINT.get(name_info.length, "不限")
    return (
        f"姓氏：{name_info.surname}\n"
        f"性别：{name_info.gender}\n"
        f"字数要求：{length_hint}\n"
        f"其他要求：{other}\n"
        f"需要排除的名字：{exclude}\n"
        f"请生成 5 个以「{name_info.surname}」开头的完整姓名。"
    )


def _expected_name_length(surname: str, length: str) -> int | None:
    """返回全名应有的总字数；不限字数时返回 None。"""
    if length == "单字":
        return len(surname) + 1
    if length == "两字":
        return len(surname) + 2
    return None


def _collect_problems(result: NameResultSchema, surname: str, expected_len: int | None) -> list[str]:
    """把不合格项收集成给模型看的文字说明。"""
    problems: list[str] = []

    wrong_surname = [item.name for item in result.name if not item.name.startswith(surname)]
    if wrong_surname:
        problems.append(f"这些名字没有以「{surname}」开头：{'、'.join(wrong_surname)}")

    if expected_len:
        wrong_len = [item.name for item in result.name if len(item.name) != expected_len]
        if wrong_len:
            problems.append(f"这些名字总字数不是 {expected_len} 个字：{'、'.join(wrong_len)}")

    if len(result.name) != 5:
        problems.append(f"数量是 {len(result.name)} 个，应该是 5 个")

    return problems


#这个->是不是相当于response_model？
async def generate_names(name_info: NameIn) -> NameResultSchema:
    surname = name_info.surname.strip()
    if not surname:
        raise ValueError("姓氏不能为空")

    # 提示词依赖本次姓氏，所以按请求构建 agent；重复调用同一个姓氏时可以复用同一个 agent
    agent = create_agent(
        model=_build_llm(),
        system_prompt=SYSTEM_PROMPT_TEMPLATE.format(surname=surname),
        response_format=NameResultSchema,
    )

    user_prompt = _build_user_prompt(name_info)
    expected_len = _expected_name_length(surname, name_info.length)

    # 模型偶尔仍会跟着示例走或无视字数，这里做一层结果校验，不合格就带着纠正说明重试
    result: NameResultSchema | None = None
    for attempt in range(2):
        # 注意状态键是 messages（复数），写成 message 会导致用户提问没有真正传进模型
        output = await agent.ainvoke({
            "messages": [{"role": "user", "content": user_prompt}]
        })
        #格式化后的结果存储的structured_response
        result = output["structured_response"]

        problems = _collect_problems(result, surname, expected_len)
        if not problems:
            break

        user_prompt += (
            f"\n\n上一次输出存在以下问题：{'；'.join(problems)}。"
            f"请重新生成 5 个名字，全部以「{surname}」开头"
            + (f"，且每个名字总长度必须为 {expected_len} 个字" if expected_len else "")
            + "，不要与知名人物重名。"
        )

    return result
