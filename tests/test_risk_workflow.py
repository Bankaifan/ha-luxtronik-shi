"""Guards for the risk workflow (issue #201): contexts must be valid where they are used."""

import re
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
TEXT = (ROOT / ".github" / "workflows" / "risk.yml").read_text(encoding="utf-8")
DOC = yaml.safe_load(TEXT)
JOBS = DOC["jobs"]
FORBIDDEN = r"\b(secrets|steps|env|job|runner)\."
ALLOWED_SCOPES = {"contents", "issues", "pull-requests", "checks", "statuses"}
LEVELS = {"read", "write", "none"}


def _strings(node):
    if isinstance(node, str):
        yield node
    elif isinstance(node, dict):
        for value in node.values():
            yield from _strings(value)
    elif isinstance(node, list):
        for value in node:
            yield from _strings(value)


def test_job_level_expressions_use_only_allowed_contexts():
    refs = []
    for job in JOBS.values():
        job_level = {k: v for k, v in job.items() if k != "steps"}
        for text in _strings(job_level):
            refs += re.findall(r"\$\{\{(.*?)\}\}", text, re.DOTALL)
    assert refs
    for ref in refs:
        assert not re.search(FORBIDDEN, ref), ref


def test_no_expression_in_run_name_or_trigger_block():
    assert "run-name" not in DOC
    top = {k: v for k, v in DOC.items() if k != "jobs"}
    assert not any("${{" in text for text in _strings(top))


def test_permissions_use_valid_scopes_and_levels():
    blocks = [DOC.get("permissions")] + [job.get("permissions") for job in JOBS.values()]
    assert all(isinstance(block, dict) for block in blocks)
    for block in blocks:
        for scope, level in block.items():
            assert scope in ALLOWED_SCOPES, scope
            assert level in LEVELS, level


def test_default_branch_checkout_and_no_reusable_workflow():
    refs = [
        step.get("with", {}).get("ref")
        for job in JOBS.values()
        for step in job["steps"]
        if str(step.get("uses", "")).startswith("actions/checkout@")
    ]
    assert refs == ["${{ github.event.repository.default_branch }}"]
    assert not any("uses" in job for job in JOBS.values())
