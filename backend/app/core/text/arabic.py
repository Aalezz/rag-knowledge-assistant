"""Arabic-aware text normalisation and tokenisation for lexical search.

Arabic words carry their article, conjunctions and pronouns as attached
prefixes and suffixes, so "العامل", "للعامل" and "وعامل" never match as raw
strings. `tokenize` folds spelling variants and strips the common affixes with
the light10 rules (Larkey, Ballesteros & Connell, 2007).
"""
import re

_DIACRITICS = re.compile(r"[\u0610-\u061A\u064B-\u065F\u0670\u06D6-\u06ED\u0640]")
_TANWEEN_ALEF = re.compile(r"\u064B\u0627|\u0627\u064B")  # the ending of "تأمينًا", which is "تأمين" plus case
_TOKEN = re.compile(r"[^\W_]+", re.UNICODE)
_ARABIC = re.compile(r"[\u0621-\u064A]")
_FOLD = str.maketrans(
    {"أ": "ا", "إ": "ا", "آ": "ا", "ٱ": "ا", "ى": "ي", "ة": "ه", "ؤ": "و", "ئ": "ي"}
    | {chr(0x0660 + i): str(i) for i in range(10)}
    | {chr(0x06F0 + i): str(i) for i in range(10)}
)
_PREFIXES = ("وال", "بال", "كال", "فال", "ال", "لل")
_SUFFIXES = ("ها", "ان", "ات", "ون", "ين", "يه", "ه", "ي")

STOPWORDS = frozenset(
    "في من الي على علي عن ان او ما هو هي هذا هذه ذلك تلك التي الذي الذين كل قد لا لم لن ثم اذا بين "
    "مع كان كانت يكون تكون هل متي كيف ماذا اي ايه وفق خلال عند بعد قبل "
    "the a an of to in on for and or is are was be by with what which who when how does do".split()
)


def normalize(text: str) -> str:
    """Remove diacritics and fold letter and digit variants."""
    return _DIACRITICS.sub("", _TANWEEN_ALEF.sub("", text)).translate(_FOLD).lower()


def light_stem(token: str) -> str:
    """Strip Arabic affixes; leaves non-Arabic tokens unchanged."""
    if not _ARABIC.search(token):
        return token
    if token.startswith("و") and len(token) >= 4:
        token = token[1:]
    for prefix in _PREFIXES:
        if token.startswith(prefix) and len(token) - len(prefix) >= 2:
            token = token[len(prefix):]
            break
    for suffix in _SUFFIXES:
        if token.endswith(suffix) and len(token) - len(suffix) >= 2:
            token = token[: -len(suffix)]
    return token


def tokenize(text: str, stem: bool = True) -> list[str]:
    tokens = [t for t in _TOKEN.findall(normalize(text)) if t not in STOPWORDS]
    return [light_stem(t) for t in tokens] if stem else tokens
