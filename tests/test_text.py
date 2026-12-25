from api.text import (
    contains_all_tokens,
    content_words,
    date_tokens,
    normalize_text,
    split_clauses,
    stem,
    words_match,
)


def test_normalize_removes_punctuation():
    assert normalize_text("Аня, Борис — проверить форму!") == "аня борис проверить форму"


def test_normalize_yo():
    assert normalize_text("счёт") == "счет"


def test_stem_cases():
    assert stem("пятницу") == "пятниц"
    assert stem("пятницы") == "пятниц"
    assert stem("декабря") == "декабр"


def test_words_match_cases():
    assert words_match("сценарий", "сценария")
    assert words_match("подготовит", "подготовлю")


def test_words_match_months():
    for a, b in [("июль", "июля"), ("июнь", "июня"), ("май", "мая"), ("декабрь", "декабря")]:
        assert words_match(a, b)


def test_words_match_short_different():
    assert not words_match("макет", "маркет")


def test_date_tokens():
    assert "26" in date_tokens("до 26 декабря")
    assert "декабр" in date_tokens("до 26 декабря")
    assert "пятниц" in date_tokens("до пятницы")
    assert date_tokens("подготовить макет") == []


def test_contains_all_tokens():
    assert contains_all_tokens("готовим сценарий к пятнице", ["пятниц"])
    assert not contains_all_tokens("готовим сценарий к пятнице", ["вторник"])


def test_split_clauses():
    clauses = split_clauses("[00:00] Анна: Давайте начнём. План такой.\n[00:05] Игорь: Я обновлю документацию.")
    assert len(clauses) == 3
    assert "Давайте начнём" in clauses[0]
    assert "Игорь" in clauses[2]


def test_content_words():
    assert content_words("Подготовить макет") == ["подготовить", "макет"]
