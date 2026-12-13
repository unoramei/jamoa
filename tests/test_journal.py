"""journal: what the team did and what the guards stopped, one JSON line each in .jamoa/log/."""

import re

from conftest import journal, run_hook

POST = {"hook_event_name": "PostToolUse", "tool_response": {"stdout": "SECRET OUTPUT"}}


def test_records_a_command_that_ran(project):
    result = run_hook("journal", project, "Bash", call={**POST, "agent_type": "tester"}, command="python -m pytest -q")
    assert (result.returncode, result.stdout, result.stderr) == (0, "", "")
    (line,) = journal(project)
    assert line == {"ts": line["ts"], "session": "s1", "agent": "tester", "event": "ran", "tool": "Bash",
                    "what": "python -m pytest -q"}
    assert re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\+00:00", line["ts"])
    assert [f.name for f in (project / ".jamoa" / "log").iterdir()] == [line["ts"][:10] + ".jsonl"]


def test_records_the_file_an_edit_touched_and_never_its_content(project):
    run_hook("journal", project, "Write", call=POST, file_path="src/app.py", content="TOP SECRET CONTENT")
    run_hook("journal", project, "Edit", call=POST, file_path="tests/test_app.py", old_string="a", new_string="b")
    first, second = journal(project)
    assert (first["agent"], first["tool"], first["what"]) == ("main", "Write", "src/app.py")
    assert second["what"] == "tests/test_app.py"
    assert "SECRET" not in "".join(f.read_text(encoding="utf-8") for f in (project / ".jamoa" / "log").iterdir())


def test_a_long_command_is_cut(project):
    run_hook("journal", project, "Bash", call=POST, command="echo " + "x" * 5000)
    assert len(journal(project)[0]["what"]) == 500


def test_records_what_a_guard_blocked(project):
    run_hook("protect_tests", project, "Bash", call={"agent_type": "implementer"}, command="rm tests/test_app.py")
    (line,) = journal(project)
    assert (line["event"], line["hook"], line["agent"]) == ("blocked", "protect-tests", "implementer")
    assert line["what"] == "rm tests/test_app.py" and "tests/test_app.py" in line["why"]


def test_never_gets_in_the_way(project):
    assert run_hook("journal", project, "Bash", call={"tool_input": "not an object"}).returncode == 0
    (project / ".jamoa" / "log").write_text("a file where the directory should be", encoding="utf-8")
    assert run_hook("journal", project, "Bash", call=POST, command="ls").returncode == 0
    # a guard still blocks when it cannot write its journal line
    assert run_hook("protect_tests", project, "Bash", command="rm tests/test_app.py").returncode == 2


def test_writes_nothing_in_a_project_without_jamoa(project):
    (project / ".jamoa" / "project.md").unlink()
    assert run_hook("journal", project, "Bash", call=POST, command="ls").returncode == 0
    assert not (project / ".jamoa" / "log").exists()
