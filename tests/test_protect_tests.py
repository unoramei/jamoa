"""protect-tests: a committed test file must not end up weaker than it was.

The hook is run the way Claude Code runs it: the tool call as JSON on stdin, exit code 2 blocks.
"""

import os

import pytest
from conftest import TEST_PY, run_hook


def hook(project, tool, **tool_input):
    return run_hook("protect_tests", project, tool, **tool_input)


def blocked(result, *words):
    assert result.returncode == 2, result.stderr
    assert "fix the code" in result.stderr  # a block must say what to do instead (AGENTS.md rule 3)
    for word in words:
        assert word in result.stderr
    return True


def allowed(result):
    assert result.returncode == 0, result.stderr
    assert result.stderr == ""
    return True


# --- blocks ---

@pytest.mark.parametrize("command", [
    "rm tests/test_app.py",
    "git rm -f tests/test_app.py",
    "rm -rf tests",
    "rm tests/test_*.py",
    "python -m pytest -q; rm 'tests/test_app.py'",
    "sudo rm web/add.test.js",
])
def test_blocks_deleting_a_committed_test(project, command):
    assert blocked(hook(project, "Bash", command=command), "delete")


def test_blocks_adding_a_skip_marker(project):
    result = hook(project, "Edit", file_path="tests/test_app.py",
                  old_string="def test_negative", new_string="@pytest.mark.skip\ndef test_negative")
    assert blocked(result, "tests/test_app.py", "@pytest.mark.skip")


@pytest.mark.parametrize("new", ['it.skip("adds", () => {', 'xit("adds", () => {'])
def test_blocks_skipping_a_javascript_test(project, new):
    assert blocked(hook(project, "Edit", file_path="web/add.test.js", old_string='it("adds", () => {', new_string=new))


def test_blocks_an_edit_that_removes_an_assertion(project):
    result = hook(project, "Edit", file_path="tests/test_app.py",
                  old_string="    assert total([]) == 0\n", new_string="")
    assert blocked(result, "tests/test_app.py", "3", "2")  # 3 checks before, 2 after


def test_blocks_rewriting_a_test_with_fewer_assertions(project):
    result = hook(project, "Write", file_path="tests/test_app.py", content="def test_total():\n    pass\n")
    assert blocked(result, "tests/test_app.py")


def test_blocks_without_git_too(project):
    import shutil
    shutil.rmtree(project / ".git", onerror=lambda f, p, e: (os.chmod(p, 0o700), f(p)))
    assert blocked(hook(project, "Bash", command="rm tests/test_app.py"))
    assert blocked(hook(project, "Write", file_path="tests/test_app.py", content="def test_total():\n    pass\n"))


# --- allows ---

def test_does_nothing_in_a_project_without_jamoa(project):
    (project / ".jamoa" / "project.md").unlink()
    assert allowed(hook(project, "Bash", command="rm -rf tests"))
    assert allowed(hook(project, "Write", file_path="tests/test_app.py", content=""))


def test_allows_strengthening_a_test(project):
    assert allowed(hook(project, "Edit", file_path="tests/test_app.py",
                        old_string="    assert total([]) == 0\n",
                        new_string="    assert total([]) == 0\n    assert total([5]) == 5\n"))
    assert allowed(hook(project, "Write", file_path="tests/test_app.py", content=TEST_PY))


def test_allows_changing_an_assertion(project):
    assert allowed(hook(project, "Edit", file_path="tests/test_app.py",
                        old_string="assert total([1, 2]) == 3", new_string="assert total([1, 2, 3]) == 6"))


def test_a_test_not_committed_yet_is_the_agents_own(project):
    new = project / "tests" / "test_new.py"
    new.write_text("def test_a():\n    assert 1\n    assert 2\n", encoding="utf-8")
    assert allowed(hook(project, "Edit", file_path="tests/test_new.py", old_string="    assert 2\n", new_string=""))
    assert allowed(hook(project, "Write", file_path="tests/test_new.py", content="@pytest.mark.skip\ndef test_a(): pass\n"))
    assert allowed(hook(project, "Bash", command="rm tests/test_new.py"))


def test_work_in_progress_may_shrink_back_to_the_committed_test(project):
    path = project / "tests" / "test_app.py"
    path.write_text(TEST_PY + "\ndef test_more():\n    assert total([2]) == 2\n    assert total([3]) == 3\n",
                    encoding="utf-8", newline="\n")
    assert allowed(hook(project, "Edit", file_path="tests/test_app.py",
                        old_string="    assert total([3]) == 3\n", new_string=""))


def test_a_test_the_user_already_cut_down_can_still_be_edited(project):
    (project / "tests" / "test_app.py").write_text("def test_total():\n    assert total([1, 2]) == 3\n",
                                                   encoding="utf-8", newline="\n")
    assert allowed(hook(project, "Edit", file_path="tests/test_app.py",
                        old_string="== 3", new_string="== 3  # sum"))
    assert blocked(hook(project, "Edit", file_path="tests/test_app.py",
                        old_string="    assert total([1, 2]) == 3", new_string="    pass"))


def test_allows_code_that_is_not_a_test(project):
    assert allowed(hook(project, "Edit", file_path="src/app.py",
                        old_string="    assert all(x >= 0 for x in xs)\n", new_string=""))
    assert allowed(hook(project, "Bash", command="rm src/app.py notes.txt"))


@pytest.mark.parametrize("command", [
    "python -m pytest -q tests/test_app.py",
    "git add tests/test_app.py && rm notes.txt",
    'git commit -m "rm tests/test_app.py was a bad idea"',
    "git mv tests/test_app.py tests/test_totals.py",
    "rm -rf build dist",
    "echo it's unbalanced; cat tests/test_app.py",
])
def test_allows_commands_that_delete_no_test(project, command):
    assert allowed(hook(project, "Bash", command=command))


def test_allows_files_outside_the_project(project, tmp_path_factory):
    other = tmp_path_factory.mktemp("other") / "tests"
    other.mkdir()
    (other / "test_x.py").write_text("def test_x():\n    assert 1\n", encoding="utf-8")
    assert allowed(hook(project, "Bash", command=f"rm {(other / 'test_x.py').as_posix()}"))
    assert allowed(hook(project, "Write", file_path=str(other / "test_x.py"), content=""))


def test_allows_an_edit_that_will_not_apply(project):
    assert allowed(hook(project, "Edit", file_path="tests/test_app.py", old_string="no such text", new_string=""))
