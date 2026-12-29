import re

_STOP = (
    "a an and are as at be been by can could do does for from had has have how i if in into is it its may me much many my "
    "of on or our should so than that the their there they this to up was we what when where which who will with would you your"
)
STOP = set(_STOP.split())
NEGATION = {"not", "no", "never", "cannot", "without", "none"}
WORD = re.compile(r"\d[\d,]*(?:\.\d+)?|[a-z]+(?:'t)?")


def tokens(text: str) -> list[str]:
    return WORD.findall(text.lower().replace("\u2019", "'"))


def stem(word: str) -> str:
    """A deliberately small stemmer: enough to match cancel/cancels/cancelled."""
    for suffix in ("ation", "able", "ing", "ed", "es", "s", "e"):
        if word.endswith(suffix) and len(word) - len(suffix) >= 4:
            word = word[: -len(suffix)]
            break
    return word[:-1] if len(word) > 4 and word[-1] == word[-2] else word


def terms(text: str) -> list[str]:
    """Content words, stemmed, without numbers, stop words or negations."""
    return [stem(t) for t in tokens(text) if not t[0].isdigit() and t not in STOP and not negates(t)]


# Words that carry a value the way a number does. Swapping one changes the fact.
_VALUES = (
    "monday tuesday wednesday thursday friday saturday sunday full half partial double daily weekly monthly yearly "
    "january february march april june july august september october november december"
)
VALUES = set(_VALUES.split())


def values(text: str) -> set[str]:
    return {t for t in tokens(text) if t in VALUES}


def ranges(text: str) -> set[tuple[str, str]]:
    """`from 7 to 10` -> ("7", "10"), so a reversed range is noticed."""
    return set(re.findall(r"\b(\d+) to (\d+)\b", text.lower().replace(",", "")))


def numbers(text: str) -> set[str]:
    return {t.replace(",", "") for t in tokens(text) if t[0].isdigit()}


def negates(token: str) -> bool:
    return token in NEGATION or token.endswith("n't")


def is_negative(text: str) -> bool:
    return any(negates(t) for t in tokens(text))
