"""Verify Live shutdown in a private Windows console, using temporary logs only."""

import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

import pytest

from collector import live_cli
from collector.live_config import LiveConfig
from schemas import validator_for

ROOT = Path(__file__).resolve().parents[2]
RUNNER = [sys.executable, "-B", "-u", "-m", "scripts.verify_live_wazuh"]
PREFIX = b'{"existing":true}\n'


@pytest.fixture
def config(tmp_path: Path) -> Path:
    path = tmp_path / "live.toml"
    log = tmp_path / "offline.jsonl"
    log.write_bytes(PREFIX)
    template = (ROOT / "configs/live.example.toml").read_text(encoding="utf-8")
    text = template.replace("CHANGE_ME", "COM97").replace("logs/security-alerts.jsonl", log.as_posix())
    path.write_text(text, encoding="utf-8")
    assert LiveConfig.from_toml(path).output_path == log
    return path


def check_alert(path: Path, prefix: bytes) -> None:
    data = path.read_bytes()
    assert data.startswith(prefix) and data.endswith(b"\n")
    delta = data[len(prefix):]
    assert delta.count(b"\n") == 1
    alert = json.loads(delta)
    validator_for("security-alert").validate(alert)
    assert alert["evidence"]["bssid"] is None and alert["evidence"]["event_count"] == 20


def test_timeout_and_restart(config: Path) -> None:
    log = config.with_name("offline.jsonl")
    for scenario in ("positive", "benign", "positive"):
        before = log.read_bytes()
        result = subprocess.run(
            [*RUNNER, "--config", str(config), "--scenario", scenario, "--timeout", "1"],
            cwd=ROOT, capture_output=True, timeout=30, check=True,
        )
        assert b"Local verification passed" in result.stdout
        if scenario == "positive":
            assert b"Observation window elapsed" in result.stdout
            check_alert(log, before)
        else:
            assert log.read_bytes() == before


def test_publication_interrupt_reports_uncertainty(
    config: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    from scripts import verify_live_wazuh as lab

    def interrupt(*args: object) -> None:
        raise KeyboardInterrupt

    monkeypatch.setattr(live_cli.LiveAlertWriter, "write", interrupt)
    assert lab.main(["--config", str(config), "--scenario", "positive"]) == 1
    assert "publication interrupted" in capsys.readouterr().err
    assert config.with_name("offline.jsonl").read_bytes() == PREFIX


# CTRL_C_EVENT targets an entire console. Use a fresh hidden console and refuse
# to signal anything if the controller is not its only initial member.
_CONTROLLER = """
import ctypes, json, os, signal, subprocess, sys, time
from ctypes import wintypes
from pathlib import Path

kernel = ctypes.WinDLL('kernel32', use_last_error=True)
members = (wintypes.DWORD * 16)()
if kernel.GetConsoleProcessList(members, 2) != 1 or members[0] != os.getpid():
    raise RuntimeError('Console isolation failed')
output = Path(sys.argv[1])
with output.open('wb') as sink:
    child = subprocess.Popen(sys.argv[2:], stdout=sink, stderr=subprocess.STDOUT)
    try:
        signal.signal(signal.SIGINT, signal.SIG_IGN)
        deadline = time.monotonic() + 20
        while b'Live open for correlation' not in output.read_bytes():
            if child.poll() is not None or time.monotonic() >= deadline:
                raise RuntimeError(output.read_bytes())
            time.sleep(0.05)
        kernel.OpenProcess.restype = wintypes.HANDLE
        count = kernel.GetConsoleProcessList(members, len(members))
        if not 2 <= count <= len(members):
            raise RuntimeError('Unexpected console membership')
        handles = []
        for pid in members[:count]:
            if pid not in (os.getpid(), child.pid):
                handle = kernel.OpenProcess(0x100000 | 0x1000, False, pid)
                if not handle:
                    raise ctypes.WinError(ctypes.get_last_error())
                handle = wintypes.HANDLE(handle)
                path = ctypes.create_unicode_buffer(32768)
                size = wintypes.DWORD(len(path))
                if not kernel.QueryFullProcessImageNameW(handle, 0, path, ctypes.byref(size)):
                    raise ctypes.WinError(ctypes.get_last_error())
                role = 'interpreter' if Path(path.value) == Path(sys.executable) else 'launcher'
                if role == 'launcher' and Path(path.value) != Path(os.environ['LAB_PYTHON']):
                    raise RuntimeError('Unexpected console descendant')
                handles.append((role, handle))
        if not kernel.GenerateConsoleCtrlEvent(0, 0):
            raise ctypes.WinError(ctypes.get_last_error())
        status = child.wait(timeout=12)
        exits = []
        for role, handle in handles:
            if kernel.WaitForSingleObject(handle, 3000) != 0:
                raise RuntimeError('Console descendant did not exit')
            code = wintypes.DWORD()
            if not kernel.GetExitCodeProcess(handle, ctypes.byref(code)):
                raise ctypes.WinError(ctypes.get_last_error())
            exits.append((role, code.value))
            kernel.CloseHandle(handle)
        print(json.dumps([status, exits]))
    finally:
        if child.poll() is None:
            child.kill()
            child.wait()
"""


@pytest.mark.skipif(sys.platform != "win32", reason="Requires a Windows console")
@pytest.mark.parametrize("pipeline", [False, True], ids=["python", "pwsh-pipeline"])
def test_console_ctrl_c(config: Path, pipeline: bool) -> None:
    command = [*RUNNER, "--config", str(config), "--scenario", "positive", "--timeout", "45"]
    env = dict(os.environ, LAB_PYTHON=sys.executable)
    if pipeline:
        shell = shutil.which("pwsh")
        if not shell:
            pytest.skip("PowerShell 7 unavailable")
        env["LAB_CONFIG"] = str(config)
        command = [
            shell, "-NoProfile", "-NonInteractive", "-Command",
            "& $env:LAB_PYTHON -B -u -m scripts.verify_live_wazuh --config $env:LAB_CONFIG "
            "--scenario positive --timeout 45 | ForEach-Object { $_ }; exit $LASTEXITCODE",
        ]
    startup = subprocess.STARTUPINFO()
    startup.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    startup.wShowWindow = subprocess.SW_HIDE
    output = config.with_name("console.txt")
    result = subprocess.run(
        [sys._base_executable, "-I", "-S", "-c", _CONTROLLER, str(output), *command],
        cwd=ROOT, env=env, startupinfo=startup, creationflags=subprocess.CREATE_NEW_CONSOLE,
        capture_output=True, timeout=40,
    )
    assert result.returncode == 0, result.stderr
    code, descendants = json.loads(result.stdout)
    transcript = output.read_bytes()
    print(f"exit=0x{code:08X}, descendants={descendants}, summary={b'Local verification passed' in transcript}")
    assert b"Observation window elapsed" not in transcript
    assert b"Traceback" not in transcript
    check_alert(config.with_name("offline.jsonl"), PREFIX)
    if pipeline:
        assert ["interpreter", 0] in descendants
        # Preserve the known host failure without masking interpreter or log failures.
        if code == 1 and ["launcher", 0xFFFFFFFF] in descendants:
            pytest.xfail("PowerShell interrupted the venv launcher despite a clean Python exit")
    assert all(status == 0 for _, status in descendants)
    assert code == 0 and b"Local verification passed" in transcript, transcript
