import structlog
from typing import Optional
import random

logger = structlog.get_logger()


class PatternMatcher:

    PATTERNS = {
        "привет|здравствуй|hello": [
            "Привет! Как дела с учёбой?",
            "Здравствуйте! Чем могу помочь?",
            "Привет! Расскажи, что нужно сделать?",
        ],
        "как дела|как ты": [
            "У меня всё отлично! Готов помогать с домашними заданиями.",
            "Спасибо, хорошо! А как твои успехи в школе?",
        ],
        "спасибо|благодарю": [
            "Пожалуйста! Обращайся, если нужна помощь.",
            "Всегда рад помочь!",
        ],
        "помощь|help": [
            "Я могу помочь с математикой, русским языком, физикой и другими школьными предметами. Просто задай вопрос!",
        ],
        "кто ты|ты кто": [
            "Я Kis-Kis — твой персональный помощник в учёбе!",
        ],
        "уравнение|решить уравнение": [
            "Давай решим уравнение вместе! Покажи, что ты уже пробовал сделать.",
        ],
        "домашнее задание|дз": [
            "Расскажи, какое задание нужно выполнить, и мы разберём его вместе!",
        ],
    }

    @classmethod
    def match(cls, message: str) -> Optional[str]:
        import re

        message_lower = message.lower()

        for pattern, responses in cls.PATTERNS.items():
            if re.search(pattern, message_lower):
                response = random.choice(responses)
                logger.debug("Pattern matched", pattern=pattern)
                return response

        return None


class EducationalFallback:

    PROMPTS = [
        "Отличный вопрос! Давай подумаем вместе. Что ты знаешь по этой теме?",
        "Интересно! А что ты думаешь по этому поводу? Твои рассуждения очень важны.",
        "Хороший вопрос! Давай разберём его по шагам. С чего бы ты начал?",
        "Это важная тема. Какие у тебя есть идеи по этому вопросу?",
        "Давай поищем ответ вместе. В учебнике или интернете можно найти полезную информацию.",
    ]

    SUBJECT_PROMPTS = {
        "математик": "В математике важно понимать правила. С какого правила мы начнём?",
        "русск": "В русском языке много интересных правил. Какое правило тебя интересует?",
        "физик": "Физика объясняет, как устроен мир. Что именно тебе непонятно?",
        "истори": "История — это увлекательное путешествие. Какой период тебя интересует?",
        "англ": "Английский язык открывает много возможностей. Какое задание нужно выполнить?",
    }

    @classmethod
    def get_response(cls, message: str, child_name: str) -> str:
        message_lower = message.lower()

        for subject, prompt in cls.SUBJECT_PROMPTS.items():
            if subject in message_lower:
                return f"{prompt}"

        return random.choice(cls.PROMPTS)


_pattern_matcher = PatternMatcher()
_educational_fallback = EducationalFallback()


def get_fallback_response(message: str, child_name: str) -> str:
    pattern_response = _pattern_matcher.match(message)
    if pattern_response:
        return pattern_response

    return _educational_fallback.get_response(message, child_name)
