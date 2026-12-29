"""Run setup.sh on a copy of the template."""
from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).parents[1]
# Split up so setup.sh's own rename leaves it alone: a renamed project skips these tests.
TEMPLATE = "crewai_" + "template"

pytestmark = pytest.mark.skipif(not (ROOT / "src" / TEMPLATE).exists(), reason="setup.sh has already run")


@pytest.fixture
def project(tmp_path):
    for name in ("setup.sh", "pyproject.toml", "README.md", ".env.example"):
        shutil.copy(ROOT / name, tmp_path / name)
    shutil.copytree(ROOT / "src" / TEMPLATE, tmp_path / "src" / TEMPLATE)
    return tmp_path


def run_setup(project, name, answers=()):
    return subprocess.run(
        ["bash", "setup.sh", name],
        cwd=project,
        input="".join(f"{answer}\n" for answer in answers),
        capture_output=True,
        text=True,
        timeout=60,
    )


def test_setup_keeps_special_characters(project):
    answers = [r'CI/CD & "R\D" crew', "A/B & Co", "a&b@example.com", "n", "y", "y", "sk-a/b&c", "n"]
    result = run_setup(project, "my_crew", answers)

    assert result.returncode == 0, result.stderr
    pyproject = (project / "pyproject.toml").read_text()
    assert r'description = "CI/CD & \"R\\D\" crew"' in pyproject
    assert 'authors = [{ name = "A/B & Co", email = "a&b@example.com" }]' in pyproject
    assert 'name = "my_crew"' in pyproject
    assert "OPENAI_API_KEY=sk-a/b&c\n" in (project / ".env").read_text()
    assert (project / "README.md").read_text().startswith("# MyCrew\n")
    assert "class MyCrew:" in (project / "src" / "my_crew" / "crew.py").read_text()
    assert not (project / "src" / TEMPLATE).exists()


@pytest.mark.parametrize("name", [TEMPLATE, "my-crew", "a/b"])
def test_setup_refuses_a_bad_name(project, name):
    before = (project / "pyproject.toml").read_text()

    assert run_setup(project, name).returncode == 1
    assert (project / "src" / TEMPLATE / "crew.py").exists()
    assert (project / "pyproject.toml").read_text() == before
