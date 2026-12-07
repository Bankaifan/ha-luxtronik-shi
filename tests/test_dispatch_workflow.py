"""dispatch.yml must stay a valid workflow: a bad expression or context makes GitHub end the run in startup_failure."""
import re
from pathlib import Path

import yaml

PATH = Path(__file__).resolve().parent.parent / ".github" / "workflows" / "dispatch.yml"
WF = yaml.safe_load(PATH.read_text(encoding="utf-8"))
JOB = WF["jobs"]["dispatch"]
RUN_NAME_CONTEXTS = {"github", "inputs", "vars"}
JOB_IF_CONTEXTS = {"github", "inputs", "vars", "needs"}
FUNCTIONS = {"format", "contains", "fromJSON", "toJSON", "startsWith", "endsWith", "join", "success", "failure", "always", "cancelled"}


def expressions(value):
    return re.findall(r"\$\{\{(.*?)\}\}", value, re.S)


def contexts(expr):
    stripped = re.sub(r"'(?:[^']|'')*'", "''", expr)
    names = set(re.findall(r"(?<![\w.])([A-Za-z_]\w*)(?=\s*[.\[])", stripped))
    return names - FUNCTIONS


def test_workflow_parses_with_the_needed_keys():
    assert {"name", "run-name", "permissions", "jobs"} <= set(WF)
    assert True in WF or "on" in WF
    assert JOB["runs-on"] and JOB["steps"]


def test_run_name_expression_is_closed_and_uses_allowed_contexts_only():
    value = WF["run-name"]
    assert value.count("${{") == value.count("}}") == 1
    assert contexts(expressions(value)[0]) <= RUN_NAME_CONTEXTS


def test_job_if_is_a_bare_expression_with_allowed_contexts_only():
    cond = JOB["if"]
    assert isinstance(cond, str) and "${{" not in cond
    assert cond.count("(") == cond.count(")")
    assert contexts(cond) <= JOB_IF_CONTEXTS


def test_job_if_gates_on_the_dispatch_variable_and_skips_unmerged_pull_requests():
    cond = " ".join(JOB["if"].split())
    assert cond.startswith("vars.DISPATCH == 'on' &&")
    assert "github.event.pull_request.merged == true" in cond


def test_every_step_expression_is_closed():
    for step in JOB["steps"]:
        for text in [step.get("run", ""), *map(str, step.get("env", {}).values()), *map(str, step.get("with", {}).values())]:
            assert text.count("${{") == text.count("}}"), step
