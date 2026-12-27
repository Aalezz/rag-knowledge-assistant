"""The labour law assistant in demo/ runs in the browser, so these tests run its code in Node.js."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

DEMO = Path(__file__).parents[2] / "demo"
pytestmark = pytest.mark.skipif(not shutil.which("node"), reason="needs Node.js")


def node(script: str):
    output = subprocess.run(["node", "--input-type=module", "-e", script], cwd=DEMO, check=True, capture_output=True)
    return json.loads(output.stdout)


def test_the_law_is_complete():
    law = json.loads((DEMO / "law.json").read_text())
    assert [a["n"] for a in law if "مكرر" not in a["n"]] == [str(n) for n in range(1, 246)]
    assert sum("مكرر" in a["n"] for a in law) == 4
    assert all(a["lines"] and a["topic"] for a in law)


def test_right_article_comes_first_for_most_test_questions():
    subprocess.run(["node", "eval/run.mjs", "--min", "0.9"], cwd=DEMO, check=True, capture_output=True)


def test_end_of_service_award():
    cases = [
        ({"wage": 9000, "years": 4, "reason": "ended"}, 18000),
        ({"wage": 9000, "years": 4, "reason": "resign"}, 6000),  # a third, from two to five years
        ({"wage": 10000, "years": 5, "reason": "resign"}, 25000 / 3),
        ({"wage": 10000, "years": 7, "reason": "resign"}, 30000),  # two thirds, up to ten years
        ({"wage": 10000, "years": 12, "reason": "resign"}, 95000),  # in full from ten years
        ({"wage": 10000, "years": 1, "months": 11, "reason": "resign"}, 0),
        ({"wage": 10000, "years": 3, "reason": "special"}, 15000),
        ({"wage": 8000, "years": 3, "reason": "article80"}, 0),
    ]
    totals = node(f"""
        import {{ award }} from './eos.js';
        console.log(JSON.stringify({json.dumps([c for c, _ in cases])}.map((c) => award(c).total)));
    """)
    assert totals == pytest.approx([expected for _, expected in cases])
