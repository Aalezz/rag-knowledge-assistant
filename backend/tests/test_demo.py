import json
import shutil
import subprocess
from pathlib import Path

import pytest

from app.core.retrieval.bm25 import BM25Index
from app.core.text.arabic import tokenize

DEMO = Path(__file__).parents[2] / "demo"
QUESTIONS = [
    "كم مدة الإجازات السنوية للموظفين؟",
    "هل التأمين الصحي يشمل الأبناء؟",
    "كيف أستعيد مصاريف السفر؟",
    "متى يُصرف الراتب؟",
    "What is the notice period?",
]


@pytest.mark.skipif(not shutil.which("node"), reason="needs Node.js")
def test_demo_page_searches_like_the_backend():
    script = f"""
        import {{ readFileSync }} from 'node:fs';
        import {{ arabicAware, search, split }} from '{(DEMO / "search.js").as_uri()}';
        const passages = split(readFileSync('sample.txt', 'utf8')).map((passage) => passage.text);
        const ask = (question) => [arabicAware(question), search(passages, question, arabicAware, 5)];
        const results = {json.dumps(QUESTIONS)}.map(ask);
        console.log(JSON.stringify({{ passages, results }}));
    """
    output = subprocess.run(["node", "--input-type=module", "-e", script], cwd=DEMO, check=True, capture_output=True)
    found = json.loads(output.stdout)
    assert len(found["passages"]) == 12

    index = BM25Index()
    index.add((str(i).zfill(2), text) for i, text in enumerate(found["passages"]))
    for question, (terms, hits) in zip(QUESTIONS, found["results"], strict=True):
        assert terms == tokenize(question)
        expected = index.search(question, 5)
        assert [hit["index"] for hit in hits] == [int(key) for key, _ in expected]
        assert [hit["score"] for hit in hits] == pytest.approx([score for _, score in expected])
