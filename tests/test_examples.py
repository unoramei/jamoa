"""The sample projects must start green: a demo on a red project shows nothing."""

import subprocess
import sys

import pytest
from test_skills import ROOT

EXAMPLES = sorted(p for p in (ROOT / "examples").iterdir() if p.is_dir())


@pytest.mark.parametrize("example", EXAMPLES, ids=lambda p: p.name)
def test_example_suite_passes(example):
    done = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider"], cwd=example,
                          capture_output=True, text=True)
    assert done.returncode == 0, done.stdout
