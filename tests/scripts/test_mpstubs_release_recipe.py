import os
import shutil
import subprocess
from pathlib import Path

import pytest

JUSTFILE = Path(__file__).resolve().parents[2] / "justfile"


@pytest.fixture
def release_repo(tmp_path):
    if not shutil.which("just") or not shutil.which("uv"):
        pytest.skip("just and uv are required")
    env = {
        **os.environ,
        "GIT_CONFIG_NOSYSTEM": "1",
        "GIT_CONFIG_GLOBAL": os.devnull,
        "GIT_AUTHOR_NAME": "Test",
        "GIT_AUTHOR_EMAIL": "test@example.invalid",
        "GIT_COMMITTER_NAME": "Test",
        "GIT_COMMITTER_EMAIL": "test@example.invalid",
        "GIT_TERMINAL_PROMPT": "0",
    }
    remote = tmp_path / "remote.git"
    repo = tmp_path / "repo"
    subprocess.run(["git", "init", "--bare", str(remote)], env=env, check=True, capture_output=True)
    subprocess.run(["git", "init", "-b", "main", str(repo)], env=env, check=True, capture_output=True)
    subprocess.run(["git", "remote", "add", "origin", str(remote)], cwd=repo, env=env, check=True)
    return repo, remote, env


def _git(repo, env, *args):
    return subprocess.run(["git", *args], cwd=repo, env=env, check=True, capture_output=True, text=True).stdout.strip()


def _publish(repo, env):
    return subprocess.run(
        ["just", "--justfile", str(JUSTFILE), "--working-directory", str(repo), "release-mpstubs"],
        cwd=repo,
        env=env,
        check=False,
        capture_output=True,
        text=True,
    )


def test_release_tags_committed_remote_main_version(release_repo):
    repo, remote, env = release_repo
    version_file = repo / "tools" / "mpstubs" / "src" / "mpstubs" / "__init__.py"
    version_file.parent.mkdir(parents=True)
    version_file.write_text('__version__ = "0.4.2"\n', encoding="utf-8")
    _git(repo, env, "add", ".")
    _git(repo, env, "commit", "-m", "Release version")
    commit = _git(repo, env, "rev-parse", "HEAD")
    _git(repo, env, "push", "origin", "main")
    version_file.write_text('__version__ = "9.9.9"\n', encoding="utf-8")

    result = _publish(repo, env)
    assert result.returncode == 0, result.stderr
    assert _git(repo, env, "rev-parse", "mpstubs-v0.4.2^{commit}") == commit
    assert _git(repo, env, "cat-file", "-t", "mpstubs-v0.4.2") == "tag"
    assert _git(repo, env, "ls-remote", "--tags", str(remote), "refs/tags/mpstubs-v0.4.2^{}").startswith(commit)
    assert _publish(repo, env).returncode != 0


def test_release_rejects_missing_version(release_repo):
    repo, remote, env = release_repo
    version_file = repo / "tools" / "mpstubs" / "src" / "mpstubs" / "__init__.py"
    version_file.parent.mkdir(parents=True)
    version_file.write_text('"""No version."""\n', encoding="utf-8")
    _git(repo, env, "add", ".")
    _git(repo, env, "commit", "-m", "Missing version")
    _git(repo, env, "push", "origin", "main")

    result = _publish(repo, env)
    assert result.returncode != 0
    assert "Could not read the mpstubs version" in result.stderr
    assert not _git(repo, env, "ls-remote", "--tags", str(remote))
