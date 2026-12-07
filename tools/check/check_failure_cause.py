"""Name the cause of a failed agent run from its log (issue #321).

Agent runs that end with "Reached maximum number of turns (N)" stopped at their --max-turns cap without a result.
Usage: python3 tools/check/check_failure_cause.py <log file>   (the log of tools/run_log.py, ci-failure.log)
Prints the cause and exits 0 when a known cause is found, 1 otherwise.
"""
import re
import sys

_TURN_CAP = re.compile(r"Reached maximum number of turns \((\d+)\)")


def cause(text):
    m = _TURN_CAP.search(text)
    return f"max-turns cap {m.group(1)} reached before the result" if m else None


def main(argv):
    if len(argv) != 1:
        raise SystemExit("usage: check_failure_cause.py <log file>")
    with open(argv[0], encoding="utf-8") as f:
        found = cause(f.read())
    if found is None:
        print("check_failure_cause: no known cause")
        return 1
    print(f"check_failure_cause: {found}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
