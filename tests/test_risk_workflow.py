"""Guards for the risk workflow (issue #201): an invalid context or expression ends the run as startup_failure."""

import re
from pathlib import Path

import yaml

PATH = Path(__file__).resolve().parent.parent / ".github" / "workflows" / "risk.yml"
WF = yaml.safe_load(PATH.read_text(encoding="utf-8"))
JOB = WF["jobs"]["classify"]
RUNS_ON_CONTEXTS = {"github", "needs", "strategy", "matrix", "vars", "inputs"}
CONCURRENCY_CONTEXTS = {"github", "needs", "strategy", "matrix", "vars", "inputs"}
FORBIDDEN = r"\b(secrets|steps|env|job|runner)\."
PERMISSION_LEVELS = {"read", "write", "none"}
PERMISSION_SCOPES = {"contents", "issues", "pull-requests", "checks", "statuses"}


def expressions(value):
    return re.findall(r"\$\{\{(.*?)\}\}", str(value), re.S)


def contexts(expr):
    stripped = re.sub(r"'(?:[^']|'')*'", "''", expr)
    return set(re.findall(r"(?<![\w.])([A-Za-z_]\w*)(?=\s*\.)", stripped))


def test_workflow_parses_with_the_needed_keys():
    assert {"name", "permissions", "jobs"} <= set(WF)
    triggers = WF.get("on", WF.get(True))
    assert set(triggers) == {"pull_request_target", "pull_request_review"}
    assert JOB["runs-on"] and JOB["steps"]


def test_job_level_expressions_are_closed_and_use_allowed_contexts():
    for key, allowed in (("runs-on", RUNS_ON_CONTEXTS),):
        exprs = expressions(JOB[key])
        assert str(JOB[key]).count("${{") == str(JOB[key]).count("}}") == len(exprs)
        for expr in exprs:
            assert contexts(expr) <= allowed
    group = JOB["concurrency"]["group"]
    assert group.count("${{") == group.count("}}") == len(expressions(group))
    for expr in expressions(group):
        assert contexts(expr) <= CONCURRENCY_CONTEXTS


def test_job_level_has_no_secrets_steps_env_or_job_context():
    for key in ("runs-on", "concurrency", "timeout-minutes", "permissions"):
        assert not re.search(FORBIDDEN, str(JOB.get(key, "")))


def test_permissions_are_valid_scopes_and_levels():
    for block in (WF["permissions"], JOB["permissions"]):
        assert set(block) <= PERMISSION_SCOPES
        assert set(block.values()) <= PERMISSION_LEVELS


def test_every_step_expression_is_closed():
    for step in JOB["steps"]:
        for text in [step.get("run", ""), *map(str, step.get("env", {}).values()), *map(str, step.get("with", {}).values())]:
            assert text.count("${{") == text.count("}}"), step
