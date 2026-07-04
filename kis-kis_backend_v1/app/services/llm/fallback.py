import structlog
import hashlib
from typing import Dict, Optional, Tuple
from datetime import datetime, timedelta
from collections import OrderedDict
from app.config import settings
import random

logger = structlog.get_logger()


class SimpleCache:
    """In-memory cache for LLM responses."""

    def __init__(self, max_size: int = 200, ttl_seconds: int = 300):
        self._cache: OrderedDict = OrderedDict()
        self._expiry: Dict[str, datetime] = {}
        self._max_size = settings.fallback_cache_max_size
        self._ttl_seconds = settings.fallback_cache_ttl

    def _make_key(self, message: str, child_name: str, grade: Optional[int]) -> str:
        """Create cache key from message and context."""
        key_string = f"{child_name}_{grade}_{message}".lower()
        return hashlib.md5(key_string.encode()).hexdigest()

    def get(self, message: str, child_name: str, grade: Optional[int]) -> Optional[str]:
        """Get cached response if exists and not expired."""
        key = self._make_key(message, child_name, grade)

        if key in self._expiry and datetime.now() > self._expiry[key]:
            self._cache.pop(key, None)
            self._expiry.pop(key, None)
            return None

        response = self._cache.get(key)
        if response:
            logger.debug("Cache hit", key=key[:8])
            return response

        return None

    def set(self, message: str, child_name: str, grade: Optional[int], response: str):
        key = self._make_key(message, child_name, grade)

        if len(self._cache) >= self._max_size:
            oldest_key = next(iter(self._cache))
            self._cache.pop(oldest_key)
            self._expiry.pop(oldest_key, None)

        self._cache[key] = response
        self._expiry[key] = datetime.now() + timedelta(seconds=self._ttl_seconds)
        logger.debug("Cached response", key=key[:8])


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


_cache = SimpleCache()
_pattern_matcher = PatternMatcher()
_educational_fallback = EducationalFallback()


def get_fallback_response(
    message: str,
    child_name: str,
    grade: Optional[int],
) -> Tuple[str, bool]:
    cached = _cache.get(message, child_name, grade)
    if cached:
        return cached, True

    pattern_response = _pattern_matcher.match(message)
    if pattern_response:
        return pattern_response, False

    response = _educational_fallback.get_response(message, child_name)
    return response, False


def cache_response(
    message: str,
    child_name: str,
    grade: Optional[int],
    response: str,
):
    _cache.set(message, child_name, grade, response)


def clear_cache():
    global _cache
    _cache = SimpleCache()
