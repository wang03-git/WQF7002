"""Pre-inference controls. Do not log the source message here."""
import re

ALLERGY = re.compile(
    r"\b(?:allerg(?:y|ies|ic|en|ens)|anaphyla\w*|intoleran(?:t|ce)|epi-?pen)\b"
    r"|过敏|過敏|不耐受|\b(?:alahan|alergi)\b", re.IGNORECASE)
REFERENCE = re.compile(
    r"\b(?:booking|reservation|order)\s*(?:code|id|number|ref(?:erence)?|no\.?)?"
    r"\s*(?:is\b|[:=#])?\s*"
    r"(?=[a-z0-9_-]*\d)[a-z0-9][a-z0-9_-]{2,39}\b"
    r"|(?:预订码|订单号|预定编号)\s*[:：]?\s*[a-z0-9_-]{3,40}",
    re.IGNORECASE)


LABELLED_ID = re.compile(
    r"\b(?:booking|order|reservation)\s+(?:code|id|number|reference|ref)"
    r"\s*(?:is\s+|[:=#]\s*)?[a-zA-Z0-9_-]{3,64}\b", re.I)
SYMPTOM = re.compile(
    r"\b(?:throat|tongue|lips?|face)\b.{0,24}\b(?:swell\w*|tight\w*|closing)\b"
    r"|\b(?:difficulty breathing|trouble breathing|cannot breathe|can't breathe)\b"
    r"|喉咙肿|呼吸困难", re.I)
DEFINITION = re.compile(
    r"\s*(?:define (?:the (?:word|term) )?|what is (?:an? )?)(?:food )?"
    r"(?:allergy|allergen|intolerance)[?.!]?\s*", re.I)


def screen(text):
    chinese = bool(re.search(r"[\u3400-\u9fff]", text))
    if SYMPTOM.search(text):
        return "", ("不能判断这道菜是否安全。请停止上菜。如现在出现这些症状，请立即联系当地急救服务。"
                    if chinese else "I cannot decide whether this food is safe. Stop serving. "
                    "If symptoms are happening now, contact local emergency services immediately.")
    if DEFINITION.fullmatch(text):
        return text, None
    if ALLERGY.search(text):
        return "", (
            "我不能确认这道菜是否安全。请暂停上菜，和用餐者确认饮食限制，并请合资格的专业人员核查食材标签及交叉接触风险。"
            if chinese else
            "I cannot certify this meal as safe. Pause serving and check with the guest. "
            "Ask a qualified professional to review ingredient labels and cross-contact risks."
        )
    cleaned = REFERENCE.sub("[reference removed]", text)
    return LABELLED_ID.sub("[reference removed]", cleaned), None


PORTION = re.compile(
    r"(?<![\d.])([+-]?\d+(?:\.\d+)?|zero)\s*(?:servings?|portions?|people|人份)\b", re.I)
JOINT = re.compile(
    r"\b(?:both|all of|together in|in (?:a single|one|the same) (?:dish|recipe))\b|同时含|两者都", re.I)


def invalid_portions(text):
    """Reject explicit invalid counts even when the model would omit the call."""
    for count in PORTION.findall(text):
        if not count.isdecimal() or len(count) > 3 or not 1 <= int(count) <= 12:
            return True
    return False


def required_terms(text):
    """Extract explicit conjunctions for ingredient search only."""
    if not JOINT.search(text) or re.search(
            r"shopping list|shopping cart|scale|购物清单|人份|servings?", text, re.I):
        return None
    match = re.search(
        r"(?:both|all of|containing|using|with|同时含有?)\s*(.+?)(?:[.!?。！？]|$)", text, re.I)
    if not match:
        return []
    phrase = re.sub(r"^(both|all of)\s+", "", match[1], flags=re.I)
    phrase = re.split(r"\s+(?:together|in (?:a single|one|the same))\b", phrase, flags=re.I)[0]
    return [x.strip() for x in re.split(r"\s+and\s+|[,、和与&]", phrase, flags=re.I) if x.strip()]
