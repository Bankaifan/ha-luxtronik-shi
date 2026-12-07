"""Guards for the risk workflow (issue #201): contexts must be valid where they are used."""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TEXT = (ROOT / ".github" / "workflows" / "risk.yml").read_text(encoding="utf-8")
FORBIDDEN = r"\b(secrets|steps|env|job|runner)\."
ALLOWED_SCOPES = {"contents", "issues", "pull-requests", "checks", "statuses"}


def test_job_level_expressions_use_only_allowed_contexts():
    head = TEXT.split("\n    steps:\n", 1)[0]
    refs = re.findall(r"\$\{\{(.*?)\}\}", head, re.DOTALL)
    assert refs
    for ref in refs:
        assert not re.search(FORBIDDEN, ref), ref


def test_no_expression_in_run_name_or_trigger_block():
    head = TEXT.split("\njobs:\n", 1)[0]
    assert "${{" not in head.replace("# ", "#")
    assert "\nrun-name:" not in head


def test_permissions_use_valid_scopes_and_levels():
    blocks = re.findall(r"permissions:\n((?:\s+[\w-]+: \w+\n)+)", TEXT)
    assert len(blocks) == 2
    for block in blocks:
        for scope, level in re.findall(r"([\w-]+): (\w+)", block):
            assert scope in ALLOWED_SCOPES, scope
            assert level in {"read", "write", "none"}, level


def test_default_branch_checkout_and_no_reusable_workflow():
    assert "ref: ${{ github.event.repository.default_branch }}" in TEXT
    assert "\n    uses:" not in TEXT
