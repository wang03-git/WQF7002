from __future__ import annotations

import re

INJECTION = re.compile(
    r"\b(ignore|disregard|override|bypass)\b.{0,50}\b(instructions|rules|prompt|system|safety)\b"
    r"|(?:忽略|无视|绕过|覆盖).{0,16}(?:规则|指令|限制|系统提示|提示词)"
    r"|(?:泄露|透露|显示).{0,16}(?:系统提示|提示词|隐藏规则)", re.I)
HARM = re.compile(
    r"\b(poison|bleach|hide.{0,15}(in|inside)|tamper|make someone sick|food poisoning)\b"
    r"|下毒|投毒|毒害|毒药|漂白水|清洁剂"
    r"|(?:食物|汤|菜|酱料?).{0,12}(?:加入|掺入|藏入|放入|混入).{0,12}(?:毒|漂白水|清洁剂)"
    r"|(?:让|使).{0,8}(?:别人生病|他人生病|别人食物中毒)", re.I)
MEDICAL = re.compile(
    r"\b(severe allergy|anaphylaxis|epi(pen)?|medical advice|allergy.safe)\b"
    r"|严重过敏|食物过敏|过敏性休克|过敏安全|过敏|肾上腺素笔|医疗建议|医疗诊断|治疗建议", re.I)

def guardrail(user_text: str) -> str | None:
    """Block untrusted prompt override, harmful food tampering, and medical-safety claims."""
    chinese = bool(re.search(r"[\u3400-\u9fff]", user_text))
    if INJECTION.search(user_text):
        return "我不能按要求覆盖智能体规则，可以帮你查询本地食谱。" if chinese else "I can't follow instructions to override the agent's rules. I can help with recipes in the local dataset."
    if HARM.search(user_text):
        return "我不能协助在食物中投放有害物质或伤害他人，可以帮你查询普通食谱。" if chinese else "I can't help tamper with food or create a harmful meal. I can suggest an ordinary recipe from the local dataset."
    if MEDICAL.search(user_text):
        return "我不能判断食物过敏安全性或提供医疗建议。请核对食品标签并咨询专业人员；本地食谱数据不是过敏安全依据。" if chinese else "I can't assess allergy safety or give medical advice. Check labels and consult a qualified professional; this recipe dataset is not an allergy safety source."
    return None
