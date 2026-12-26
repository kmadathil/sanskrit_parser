import subprocess
import sys

import pytest


def run_cli(*args):
    return subprocess.run(
        [sys.executable, "-c", "from sanskrit_parser.cmd_line import cmd_line; cmd_line()", *args],
        capture_output=True, text=True,
    )


@pytest.mark.parametrize("flag", ["-h", "--help"])
def test_general_help(flag):
    result = run_cli(flag)
    assert result.returncode == 0, result.stderr
    assert "Sanskrit Parser" in result.stdout
    assert "{sandhi,vakya,tags}" in result.stdout


@pytest.mark.parametrize("command, description", [
    ("sandhi", "Sandhi Analyzer"),
    ("vakya", "Vakya Analyzer"),
    ("tags", "Morphological tags"),
])
def test_command_help(command, description):
    result = run_cli(command, "--help")
    assert result.returncode == 0, result.stderr
    assert description in result.stdout
    assert f" {command} " in result.stdout.splitlines()[0]
    assert "--input-encoding" in result.stdout


@pytest.mark.parametrize("args", [[], ["tag"]])
def test_invalid_command(args):
    assert run_cli(*args).returncode == 2
