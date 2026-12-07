import importlib.util
import pathlib

_path = pathlib.Path(__file__).parent.parent.parent / "tools" / "check" / "check_failure_cause.py"
_spec = importlib.util.spec_from_file_location("check_failure_cause", _path)
mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(mod)

DEV_RUN = """\
Execution failed: Reached maximum number of turns (60)
Action failed with error: Claude execution failed: Reached maximum number of turns (60)
Process completed with exit code 1.
"""

REVIEW_RUN = """\
##[error]Execution failed: Reached maximum number of turns (17)
##[error]Action failed with error: Claude execution failed: Reached maximum number of turns (17)
"""


def test_dev_run_at_turn_cap_is_named_with_its_cap():
    assert mod.cause(DEV_RUN) == "max-turns cap 60 reached before the result"


def test_security_review_run_at_turn_cap_is_named_with_its_cap():
    assert mod.cause(REVIEW_RUN) == "max-turns cap 17 reached before the result"


def test_other_failure_has_no_known_cause():
    assert mod.cause("##[error]Process completed with exit code 1.\n") is None


def test_cli_prints_cause_and_exits_zero(tmp_path, capsys):
    log = tmp_path / "ci-failure.log"
    log.write_text(DEV_RUN, encoding="utf-8")
    assert mod.main([str(log)]) == 0
    assert "check_failure_cause: max-turns cap 60 reached before the result" in capsys.readouterr().out


def test_cli_exits_one_without_known_cause(tmp_path, capsys):
    log = tmp_path / "ci-failure.log"
    log.write_text("exit code 1\n", encoding="utf-8")
    assert mod.main([str(log)]) == 1
    assert "check_failure_cause: no known cause" in capsys.readouterr().out
