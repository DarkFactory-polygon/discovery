"""Every check of the GitHub job `test` also gates the OneDev job `test`.

`discovery` is built on two forges: GitHub Actions (`.github/workflows/
python.yml`) and OneDev (`.onedev-buildspec.yml`). A check added to the
GitHub job and forgotten in the OneDev one would make "green" mean different
things depending on where the pull request was opened.

One direction only, one workflow only: the OneDev job also runs the offline
vendor checks, which GitHub runs in `vendor-integrity.yml`; that pair is not
compared here.
"""

from __future__ import annotations

from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
GITHUB = ROOT / ".github" / "workflows" / "python.yml"
ONEDEV = ROOT / ".onedev-buildspec.yml"
COMMANDS_KEY = "commands: |"


def github_commands() -> list[str]:
    """The shell lines of the GitHub job `test`, in order."""
    workflow = yaml.safe_load(GITHUB.read_text())
    steps = workflow["jobs"]["test"]["steps"]
    runs = [step["run"] for step in steps if "run" in step]
    return [line.strip() for run in runs for line in run.splitlines() if line.strip()]


def onedev_script() -> list[str]:
    """The lines OneDev executes: the one `commands:` block of the spec.

    Read as text: the spec carries OneDev's own YAML tags, which a plain
    loader refuses. The block ends at the first line indented no deeper than
    its key. Comment lines are dropped.
    """
    lines = ONEDEV.read_text().splitlines()
    (start,) = [i for i, line in enumerate(lines) if line.strip() == COMMANDS_KEY]
    key_indent = len(lines[start]) - len(lines[start].lstrip())
    script: list[str] = []
    for line in lines[start + 1 :]:
        if line.strip() and len(line) - len(line.lstrip()) <= key_indent:
            break
        if line.strip() and not line.strip().startswith("#"):
            script.append(line.strip())
    return script


def test_github_job_has_commands() -> None:
    assert github_commands(), "the GitHub job `test` runs nothing"


def test_the_only_command_block_belongs_to_the_job_test() -> None:
    text = ONEDEV.read_text()
    assert text.count("- name: test\n") == 1
    assert text.count("!CommandStep") == 1


def test_onedev_script_stops_at_the_first_failure() -> None:
    """One shell script stands for several GitHub steps only under `set -e`:
    without it the step reports the status of the last command alone."""
    assert onedev_script()[0] == "set -e"


def test_every_github_check_runs_on_onedev_in_the_same_order() -> None:
    script = onedev_script()
    positions = []
    for command in github_commands():
        assert command in script, f"not executed by the OneDev job: {command}"
        positions.append(script.index(command))
    assert positions == sorted(positions)
