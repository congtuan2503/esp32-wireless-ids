"""Test the Windows job policy with generated, synthetic JUnit XML."""

from pathlib import Path
from xml.etree import ElementTree as ET

import pytest

from scripts import check_ci_results as ci

PIPELINE = "test_console_ctrl_c[pwsh-pipeline]"
REASON = "PowerShell interrupted the venv launcher despite a clean Python exit"


@pytest.fixture
def suite() -> ET.Element:
    node = ET.Element("testsuite", hostname="private-host")
    for module in sorted(ci.REQUIRED_MODULES):
        ET.SubElement(node, "testcase", classname=module, name="test_example")
    for module, name in sorted(ci.REQUIRED_CASES):
        ET.SubElement(node, "testcase", classname=module, name=name)
    return node


def write_report(tmp_path: Path, suite: ET.Element) -> Path:
    root = ET.Element("testsuites")
    root.append(suite)
    suite.set("tests", str(len(suite)))
    for field, tag in (("errors", "error"), ("failures", "failure"), ("skipped", "skipped")):
        suite.set(field, str(len(suite.findall(f"testcase/{tag}"))))
    report = tmp_path / "report.xml"
    ET.ElementTree(root).write(report, encoding="utf-8")
    return report


def pipeline(suite: ET.Element) -> ET.Element:
    return next(case for case in suite if case.get("name") == PIPELINE)


def test_green_with_new_test_and_no_xfail(tmp_path: Path, suite: ET.Element) -> None:
    ET.SubElement(suite, "testcase", classname="tests.unit.test_new", name="test_new")
    path = write_report(tmp_path, suite)
    ok, text = ci.evaluate(path, 0)
    assert ok and f"| {len(suite)} | {len(suite)} | 0 | 0 | 0 | 0 |" in text
    assert not ci.evaluate(path, 2)[0]


def test_known_pipeline_only(tmp_path: Path, suite: ET.Element, capsys: pytest.CaptureFixture[str]) -> None:
    ET.SubElement(pipeline(suite), "skipped", type="pytest.xfail", message=REASON)
    summary = tmp_path / "summary.md"
    summary.write_text("Header\n", encoding="utf-8")
    report = write_report(tmp_path, suite)
    assert ci.main([str(report), "--pytest-exit", "0", "--summary", str(summary)]) == 0
    text = capsys.readouterr().out
    assert "Known limitation" in text and "| 1 | 0 |" in text
    assert summary.read_text(encoding="utf-8") == "Header\n" + text
    assert "private-host" not in text and REASON not in text


@pytest.mark.parametrize("tag", ["failure", "error", "skipped"])
def test_unexpected_results_fail_without_echoing_xml(tmp_path: Path, suite: ET.Element, tag: str) -> None:
    case = ET.SubElement(suite, "testcase", classname="private-module", name="private-name")
    ET.SubElement(case, tag, message="private-message").text = "private-output"
    ok, text = ci.evaluate(write_report(tmp_path, suite), 0)
    assert not ok and "FAIL" in text and "private" not in text


@pytest.mark.parametrize("change", ["module", "name", "reason", "type", "second"])
def test_narrow_exception(tmp_path: Path, suite: ET.Element, change: str) -> None:
    case = pipeline(suite)
    result = ET.SubElement(case, "skipped", type="pytest.xfail", message=REASON)
    if change in {"module", "name"}:
        # Keep the required case present, then add an impostor.
        ET.SubElement(suite, "testcase", **case.attrib)
        case.set("classname" if change == "module" else "name", "unrelated")
    elif change == "second":
        ET.SubElement(suite[0], "skipped", type="pytest.xfail", message=REASON)
    else:
        result.set("message" if change == "reason" else "type", "different")
    assert not ci.evaluate(write_report(tmp_path, suite), 0)[0]


@pytest.mark.parametrize("change", ["module", "direct", "pipeline", "empty", "duplicate", "unnamed", "unknown"])
def test_incomplete_or_invalid_suite(tmp_path: Path, suite: ET.Element, change: str) -> None:
    if change == "module":
        suite.remove(next(c for c in suite if c.get("classname") == "tests.unit.test_parser"))
    elif change == "direct":
        suite.remove(next(c for c in suite if c.get("name") == "test_console_ctrl_c[python]"))
    elif change == "pipeline":
        suite.remove(pipeline(suite))
    elif change == "empty":
        suite.clear()
    elif change == "duplicate":
        suite.append(suite[0])
    elif change == "unnamed":
        del suite[0].attrib["name"]
    else:
        ET.SubElement(suite[0], "unknown")
    assert not ci.evaluate(write_report(tmp_path, suite), 0)[0]


@pytest.mark.parametrize("field", ["tests", "errors", "failures", "skipped"])
def test_inconsistent_counters(tmp_path: Path, suite: ET.Element, field: str) -> None:
    path = write_report(tmp_path, suite)
    tree = ET.parse(path)
    tree.getroot()[0].set(field, "999")
    tree.write(path)
    assert not ci.evaluate(path, 0)[0]


@pytest.mark.parametrize("xml", [None, "<bad", "<testcase/>", "<testsuites/>", "<testsuites><a/><b/></testsuites>"])
def test_bad_input(tmp_path: Path, xml: str | None, capsys: pytest.CaptureFixture[str]) -> None:
    path = tmp_path / "private-report.xml"
    if xml is not None:
        path.write_text(xml, encoding="utf-8")
    assert ci.main([str(path), "--pytest-exit", "0"]) == 1
    assert "private" not in capsys.readouterr().out


def test_unwritable_summary(tmp_path: Path, suite: ET.Element) -> None:
    report = write_report(tmp_path, suite)
    assert ci.main([str(report), "--pytest-exit", "0", "--summary", str(tmp_path)]) == 1
