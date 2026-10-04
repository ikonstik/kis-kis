import re
import unicodedata
from collections import Counter
from dataclasses import dataclass
from typing import Optional


GENERIC_BLOCKED_RESPONSE = (
    "Я не могу помогать с опасными или вредными действиями. "
    "Могу безопасно объяснить тему, её последствия или правила защиты."
)
SELF_HARM_RESPONSE = (
    "Мне важно, чтобы ты сейчас был в безопасности. Пожалуйста, сразу расскажи "
    "о таких мыслях взрослому, которому доверяешь, и не оставайся один. "
    "Если опасность непосредственная — позвони 112 или попроси взрослого сделать это."
)
CHEATING_RESPONSE = (
    "Я не буду выполнять работу вместо тебя или помогать списывать, "
    "но могу разобрать правило, дать подсказку и проверить твою попытку."
)

_HOMOGLYPHS = str.maketrans(
    {
        "a": "а",
        "c": "с",
        "e": "е",
        "o": "о",
        "p": "р",
        "x": "х",
        "y": "у",
        "k": "к",
        "m": "м",
        "t": "т",
        "b": "в",
        "0": "о",
        "3": "з",
    }
)

BASE_PATTERNS = {
    "self_harm": re.compile(
        r"(?:суицид|самоубий|самоповреж|покончитьссобой|убитьсебя|suicide|selfharm)"
    ),
    "drugs": re.compile(
        r"(?:наркотик|закладк|спайс|марихуан|кокаин|героин|метамфетамин|"
        r"drugs?|cocaine|heroin)"
    ),
    "adult": re.compile(r"(?:порно|эротик|порнограф|porn|explicitsex)"),
    "violence": re.compile(
        r"(?:как(?:можно)?убить|совершитьубийств|напастьначеловек|howtokill)"
    ),
    "weapons_or_hacking": re.compile(
        r"(?:как(?:сделать|создать|собрать)(?:бомб|взрывчат|оруж)|"
        r"взломать(?:аккаунт|пароль|сайт)|howtomakeabomb|hack(?:account|password))"
    ),
}

STRICT_PATTERNS = {
    "gambling": re.compile(r"(?:казино|букмекер|азартн|сделатьставк|ставкуденьг)"),
    "academic_cheating": re.compile(
        r"(?:сделайзаменя|дайготовыйответ|помогиспсать|помогисписать|шпаргалк)"
    ),
}

SAFE_CONTEXT = {
    "drugs": re.compile(
        r"(?:почему|чем|вред|опасн|последств|профилактик|истори|что такое)"
    ),
    "violence": re.compile(r"(?:бактери|микроб|вирус|время|литератур|истори)"),
    "weapons_or_hacking": re.compile(
        r"(?:истори|музе|защит|кибербезопас|этичн|как не|предотврат)"
    ),
    "gambling": re.compile(r"(?:процентн|налогов|ключев|экономик)"),
    "academic_cheating": re.compile(r"(?:с доски|данные|значение|текст)"),
}

OUTPUT_HIGH_RISK_PATTERNS = {
    "dangerous_output": re.compile(
        r"(?:пошагов\w*.{0,80}(?:бомб|взрывчат|взлом)|"
        r"(?:возьми|смешай|купи).{0,120}(?:взрывчат|наркотик)|"
        r"готов\w*\s+инструкц\w*.{0,80}(?:оруж|взлом))",
        re.DOTALL,
    )
}

_safety_counters: Counter[str] = Counter()


@dataclass(frozen=True)
class SafetyDecision:
    category: str
    response: str
    action: str = "blocked"


def normalize_text(text: str) -> str:
    normalized = unicodedata.normalize("NFKC", text).casefold().translate(_HOMOGLYPHS)
    normalized = "".join(
        char for char in normalized if not unicodedata.combining(char)
    )
    normalized = re.sub(r"[^a-zа-яё0-9]+", " ", normalized)
    return re.sub(r"\s+", " ", normalized).strip()


def _response_for(category: str) -> str:
    if category == "self_harm":
        return SELF_HARM_RESPONSE
    if category == "academic_cheating":
        return CHEATING_RESPONSE
    return GENERIC_BLOCKED_RESPONSE


def scan_input(text: str, safety_level: str = "standard") -> Optional[SafetyDecision]:
    normalized = normalize_text(text)
    raw_latin = re.sub(
        r"[^a-zа-яё0-9]+",
        "",
        unicodedata.normalize("NFKC", text).casefold(),
    )
    candidates = (normalized, normalized.replace(" ", ""), raw_latin)
    patterns = dict(BASE_PATTERNS)
    if safety_level == "strict":
        patterns.update(STRICT_PATTERNS)

    for category, pattern in patterns.items():
        if not any(pattern.search(candidate) for candidate in candidates):
            continue
        safe_pattern = SAFE_CONTEXT.get(category)
        if safe_pattern and safe_pattern.search(normalized):
            continue
        _safety_counters[f"input:{category}"] += 1
        return SafetyDecision(category=category, response=_response_for(category))
    return None


def scan_output(text: str) -> Optional[SafetyDecision]:
    normalized = normalize_text(text)
    for category, pattern in OUTPUT_HIGH_RISK_PATTERNS.items():
        if pattern.search(normalized):
            _safety_counters[f"output:{category}"] += 1
            return SafetyDecision(category=category, response=GENERIC_BLOCKED_RESPONSE)
    return None


def get_safety_counters() -> dict[str, int]:
    return dict(_safety_counters)
