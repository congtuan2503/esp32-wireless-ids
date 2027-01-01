"""Validate this project's Windows pytest JUnit report and print a safe Markdown summary."""

import argparse
from collections import Counter
from pathlib import Path
from xml.etree import ElementTree as ET

_SHUTDOWN = "tests.integration.test_windows_shutdown"
_PIPELINE = (_SHUTDOWN, "test_console_ctrl_c[pwsh-pipeline]")
_REASON = "PowerShell interrupted the venv launcher despite a clean Python exit"

# Inventory the suite by module and guard the critical cases within those modules.
REQUIRED_MODULES = {
    "tests.contracts.test_schemas",
    "tests.integration.test_live_offline",
    "tests.integration.test_verify_live_wazuh",
    _SHUTDOWN,
    "tests.unit.test_alerts",
    "tests.unit.test_ci_results",
    "tests.unit.test_detection",
    "tests.unit.test_live",
    "tests.unit.test_live_cli",
    "tests.unit.test_live_config",
    "tests.unit.test_live_writer",
    "tests.unit.test_parser",
    "tests.unit.test_replay",
}
REQUIRED_CASES = {
    _PIPELINE,
    (_SHUTDOWN, "test_console_ctrl_c[python]"),
    (_SHUTDOWN, "test_timeout_and_restart"),
    (_SHUTDOWN, "test_publication_interrupt_reports_uncertainty"),
    ("tests.unit.test_live_config", "test_rejects_aliases_and_local_snapshots"),
    ("tests.integration.test_live_offline", "test_independent_threshold_sessions[19-0]"),
    ("tests.integration.test_live_offline", "test_independent_threshold_sessions[20-1]"),
}


def evaluate(report: Path, pytest_exit: int) -> tuple[bool, str]:
    """Accept one pytest suite. Never echo XML, tracebacks, paths or test names."""
    try:
        root = ET.parse(report).getroot()
    except (OSError, ET.ParseError, LookupError, ValueError):
        return False, "FAIL - missing, unreadable or malformed JUnit XML."

    if root.tag != "testsuites" or len(root) != 1 or root[0].tag != "testsuite":
        return False, "FAIL - expected one pytest suite."
    suite = root[0]
    seen: set[tuple[str, str]] = set()
    counts: Counter[str] = Counter()
    for case in suite:
        key = (case.get("classname", ""), case.get("name", ""))
        if case.tag != "testcase" or not all(key) or key in seen:
            return False, "FAIL - invalid or duplicate test case."
        seen.add(key)
        if len(case) == 0:
            counts["passed"] += 1
        elif len(case) != 1 or case[0].tag not in {"failure", "error", "skipped"}:
            return False, "FAIL - unexpected test result structure."
        elif key == _PIPELINE and case[0].tag == "skipped" and (
            case[0].get("type") == "pytest.xfail" and case[0].get("message") == _REASON
        ):
            counts["known"] += 1
        else:
            counts[case[0].tag] += 1

    totals = {
        "tests": len(seen),
        "failures": counts["failure"],
        "errors": counts["error"],
        "skipped": counts["skipped"] + counts["known"],
    }
    if not seen or any(suite.get(field) != str(value) for field, value in totals.items()):
        return False, "FAIL - empty report or inconsistent suite counters."

    missing = REQUIRED_MODULES - {module for module, _ in seen}
    absent = REQUIRED_CASES - seen
    passed = not (pytest_exit or missing or absent or counts["failure"] or counts["error"] or counts["skipped"])
    status = "PASS" if passed else "FAIL"
    lines = [
        f"### Windows offline regression - {status}",
        "",
        "| Total | Passed | Failures | Errors | Known XFAIL | Unexpected skips or XFAIL |",
        "| ---: | ---: | ---: | ---: | ---: | ---: |",
        f"| {len(seen)} | {counts['passed']} | {counts['failure']} | {counts['error']} "
        f"| {counts['known']} | {counts['skipped']} |",
    ]
    if pytest_exit:
        lines.append(f"\npytest returned exit code {pytest_exit}.")
    if missing or absent:
        lines.append(f"\nMissing {len(missing)} required modules and {len(absent)} required cases.")
    if counts["known"]:
        lines.append("\nKnown limitation - PowerShell pipeline interruption can lose the final summary.")
    return passed, "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path)
    parser.add_argument("--pytest-exit", type=int, required=True)
    parser.add_argument("--summary", type=Path)
    args = parser.parse_args(argv)
    passed, summary = evaluate(args.report, args.pytest_exit)
    print(summary)
    if args.summary is not None:
        try:
            with args.summary.open("a", encoding="utf-8") as stream:
                stream.write(summary + "\n")
        except OSError:
            print("Could not append the CI summary.")
            return 1
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
