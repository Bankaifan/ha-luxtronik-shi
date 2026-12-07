"""Guards for the strip-attribution workflow (issue #311): contexts must be valid where they are used."""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TEXT = (ROOT / ".github" / "workflows" / "strip-attribution.yml").read_text(encoding="utf-8")
FORBIDDEN = r"\b(secrets|steps|env|job|runner)\."


def test_job_level_expressions_use_only_allowed_contexts():
    """A context not allowed at job level (secrets, steps, env, job, runner) ends the run as startup_failure."""
    head = TEXT.split("\n    steps:\n", 1)[0]
    head = re.sub(r"\n    env:\n(?:      .*\n)+", "\n", head + "\n")
    refs = re.findall(r"\$\{\{(.*?)\}\}", head, re.DOTALL)
    assert refs
    for ref in refs:
        assert not re.search(FORBIDDEN, ref), ref
    cond = re.search(r"\n    if: (.*)\n", head).group(1)
    assert not re.search(FORBIDDEN, cond)


def test_secret_stays_at_step_level():
    head, steps = TEXT.split("\n    steps:\n", 1)
    assert "secrets." not in head
    assert "private-key: ${{ secrets.AUTHOR_APP_KEY }}" in steps
    assert steps.count("secrets.") == 1


def test_token_output_only_in_step_env():
    assert TEXT.count("steps.author.outputs.token") == 1
    assert "GH_TOKEN: ${{ steps.author.outputs.token }}" in TEXT
