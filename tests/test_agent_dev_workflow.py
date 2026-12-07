"""Guards for the agent-dev workflow (issue #325): a context not allowed at job level ends the run as startup_failure."""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TEXT = (ROOT / ".github" / "workflows" / "agent-dev.yml").read_text(encoding="utf-8")
JOB_KEYS = ("if", "concurrency", "runs-on", "timeout-minutes", "needs")
FORBIDDEN = r"\b(secrets|steps|env|job|runner)\."
JOBS = ("dev-on-pr", "route", "dev")


def job_head(name):
    body = TEXT.split(f"\n  {name}:\n", 1)[1]
    body = re.split(r"\n  [A-Za-z0-9_-]+:\n", body, maxsplit=1)[0]
    return "\n" + body.split("\n    steps:\n", 1)[0]


def test_every_job_is_present():
    for name in JOBS:
        assert job_head(name)


def test_job_level_keys_use_only_allowed_contexts():
    for name in JOBS:
        head = job_head(name)
        head = re.sub(r"\n    (env|outputs):\n(?:      .*\n)+", "\n", head + "\n")
        refs = re.findall(r"\$\{\{(.*?)\}\}", head, re.DOTALL)
        assert refs, name
        for ref in refs:
            assert not re.search(FORBIDDEN, ref), (name, ref)
        cond = re.search(r"\n    if: (.*(?:\n      .*)*)", head)
        assert cond, name
        assert not re.search(FORBIDDEN, cond.group(1)), name


def test_job_env_has_no_step_or_env_context():
    head = job_head("dev")
    block = re.search(r"\n    env:\n((?:      .*\n)+)", head + "\n").group(1)
    assert not re.search(FORBIDDEN, block)
    assert "github.event.issue.number" in block


def test_secrets_stay_at_step_level():
    for name in JOBS:
        assert "secrets." not in job_head(name)
    assert TEXT.count("secrets.GUARD_KEY") == 1
    assert "GUARD_KEY" not in TEXT.split("anthropics/claude-code-action", 1)[0]


def test_dev_depends_on_route_output_only():
    head = job_head("dev")
    assert "needs: route" in head
    assert "needs.route.outputs.skip" in head
    assert "outputs:\n      skip: ${{ steps.route.outputs.skip }}" in job_head("route")
