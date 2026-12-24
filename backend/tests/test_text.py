from app.core.retrieval.bm25 import BM25Index
from app.core.text.arabic import normalize, tokenize


def test_normalize_folds_spelling_variants():
    assert normalize("إجازةُ الأُمومةِ ١٢") == normalize("اجازه الامومه 12")


def test_attached_articles_and_conjunctions_match():
    assert tokenize("العامل") == tokenize("والعامل") == tokenize("بالعامل") == tokenize("للعامل") == tokenize("عامل")


def test_accusative_ending_does_not_hide_a_word():
    assert tokenize("تأمينًا صحيًا") == tokenize("تأميناً صحياً") == tokenize("التأمين الصحي")


def test_english_is_left_alone():
    assert tokenize("Annual Leave") == ["annual", "leave"]


def test_bm25_finds_inflected_form_and_forgets_removed_chunks():
    index = BM25Index()
    index.add([("a", "يستحق العامل إجازة سنوية"), ("b", "يدفع صاحب العمل الأجور شهريًا")])
    assert index.search("إجازات العامل")[0][0] == "a"
    index.remove(["a"])
    assert len(index) == 1
    assert "a" not in [i for i, _ in index.search("إجازة العامل السنوية")]
    assert BM25Index().search("أي شيء") == []
