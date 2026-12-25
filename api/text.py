"""
Текстовые утилиты: нормализация, стемминг и разбивка на фразы.

Они нужны серверной «страховке» (см. api/grounding.py): ответ модели
проверяется по транскрипту, а не принимается на веру.
"""

from __future__ import annotations

import re


def normalize_text(text: str) -> str:
    """Приводит текст к сравнимому виду: нижний регистр, ё→е, без пунктуации."""
    text = text.lower().replace("ё", "е")
    text = re.sub(r"[“”„«»]", " ", text)
    text = re.sub(r"[–—−]", "-", text)
    # Всё, что не буква и не цифра, считаем разделителем.
    text = "".join(ch if ch.isalnum() else " " for ch in text)
    return re.sub(r"\s+", " ", text).strip()


def tokenize(text: str) -> list[str]:
    """Слова нормализованного текста."""
    normalized = normalize_text(text)
    return normalized.split(" ") if normalized else []


_ENDINGS = [
    "иями", "ями", "ами", "ыми", "ими", "его", "ому", "ему",
    "ая", "яя", "ое", "ее", "ые", "ие", "ый", "ий", "ов", "ев",
    "ью", "ия", "ам", "ям", "ах", "ях", "ом", "ем", "ум",
    "ю", "я", "у", "ы", "и", "а", "о", "е", "ь",
]


def stem(word: str) -> str:
    """Грубый стемминг русских слов: нужно, чтобы «пятницу» и «пятница» совпали."""
    if len(word) <= 4:
        return word
    for ending in _ENDINGS:
        if word.endswith(ending) and len(word) - len(ending) >= 3:
            return word[: -len(ending)]
    return word


# Месяцы — исключение: их формы короче 5 букв, и общий стемминг их не склеивает
# («июль» ≠ «июля»). Поэтому у каждого месяца есть канонический корень.
_MONTH_ROOTS = [
    "январ", "феврал", "март", "апрел", "май", "июн", "июл",
    "август", "сентябр", "октябр", "ноябр", "декабр",
]

# Формы, у которых корень не совпадает с началом слова («май» → «мая»).
_MONTH_FORMS = {"май": "май", "мая": "май", "маю": "май", "мае": "май", "маем": "май"}


def canonical(word: str) -> str:
    """Каноническая форма слова: месяцы — по справочнику, остальные — стеммингом."""
    if word in _MONTH_FORMS:
        return _MONTH_FORMS[word]
    for root in _MONTH_ROOTS:
        if word.startswith(root):
            return root
    return stem(word)


def _common_prefix(a: str, b: str) -> int:
    n = 0
    while n < len(a) and n < len(b) and a[n] == b[n]:
        n += 1
    return n


def words_match(a: str, b: str) -> bool:
    """Размытое сравнение слов: «сценарий» ≈ «сценария», «подготовит» ≈ «подготовлю»."""
    if a == b:
        return True
    sa, sb = canonical(a), canonical(b)
    if sa == sb:
        return True
    prefix = _common_prefix(sa, sb)
    # JS-строки считают длину в UTF-16, для кириллицы это то же число символов.
    return prefix >= 4 and prefix >= min(len(sa), len(sb)) - 2


def contains_all_tokens(text: str, tokens: list[str]) -> bool:
    """Все ли токены встречаются в тексте (с учётом размытого сравнения)."""
    if not tokens:
        return False
    haystack = tokenize(text)
    return all(any(words_match(candidate, token) for candidate in haystack) for token in tokens)


# Слова, которые похожи на дату: число, месяц, день недели, «завтра» и т. п.
_DATE_WORDS = {
    "январ", "феврал", "март", "апрел", "май", "июн", "июл",
    "август", "сентябр", "октябр", "ноябр", "декабр",
    "понедельник", "вторник", "сред", "четверг", "пятниц", "суббот", "воскресень",
    "завтр", "послезавтр", "сегодн", "вчер", "недел", "месяц", "квартал", "спринт",
    "час", "дн", "день", "дня", "дней",
}


def date_tokens(text: str) -> list[str]:
    """Извлекает «даты» из срока: числа, месяцы, дни недели, относительные обозначения."""
    tokens: list[str] = []
    for word in tokenize(text):
        stemmed = canonical(word)
        is_date = (
            re.fullmatch(r"\d{1,4}", word) is not None
            or word in _DATE_WORDS
            or stemmed in _DATE_WORDS
            or stemmed[:-1] in _DATE_WORDS
        )
        if is_date:
            tokens.append(stemmed)
    return tokens


_STOP_WORDS = set(
    """
    и в во не что он на я с со как а то
    все она так его но да ты к у же вы за
    бы по только ее мне было вот от меня еще
    нет о из ему теперь когда даже ну вдруг ли
    если уже или ни быть был него до вас нибудь
    опять уж вам ведь там потом себя ничего ей
    может они тут где есть надо ней для мы тебя
    их чем была сам чтоб без будто чего раз тоже
    себе под будет ж тогда кто этот того потому
    этого какой совсем ним здесь этом один почти
    мой тем чтобы нее неё были куда зачем всех
    никогда можно при наконец два об другой хоть
    после над больше тот через эти нас про всего
    них какая много разве три эту моя впрочем свою
    этой перед иногда лучше чуть том нельзя такой
    им более всегда конечно всю между
    """.split()
)


def content_words(text: str) -> list[str]:
    """Значимые слова задачи: существительные и глаголы, без стоп-слов."""
    return [w for w in tokenize(text) if len(w) > 2 and w not in _STOP_WORDS]


_CLAUSE_SPLIT = re.compile(r"(?<=[.!?…])\s+|\r?\n+")


def split_clauses(text: str) -> list[str]:
    """
    Разбивает текст на фразы/реплики: по строкам и по знакам конца предложения.
    Реплики разных участников встречи считаются разными фразами.
    """
    return [part.strip() for part in _CLAUSE_SPLIT.split(text) if part.strip()]
