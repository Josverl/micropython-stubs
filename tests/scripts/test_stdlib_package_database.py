import importlib.util
import io
import json
import subprocess
import sys
from pathlib import Path

import pytest
from stubber.publish.database import create_database, get_database


@pytest.fixture
def stdlib_build(monkeypatch):
    import mpflash.versions

    monkeypatch.setattr(mpflash.versions, "get_stable_mp_version", lambda: "1.29.0")
    path = Path(__file__).resolve().parents[2] / "publish" / "micropython-stdlib-stubs" / "build.py"
    spec = importlib.util.spec_from_file_location("stdlib_build", path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    monkeypatch.setitem(sys.modules, spec.name, module)
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def database_root(tmp_path):
    data = tmp_path / "data"
    data.mkdir()
    create_database(data / "all_packages.db").close()
    return tmp_path


def _records(root):
    conn = get_database(root / "data", production=True)
    try:
        return [dict(row) for row in conn.execute("SELECT * FROM packages ORDER BY pkg_version")]
    finally:
        conn.close()


def test_history_import_is_idempotent_and_preserves_yanked_releases(stdlib_build, database_root, monkeypatch):
    payload = {
        "releases": {
            "1.22.0": [{"yanked": False}],
            "1.23.0": [{"yanked": False}],
            "1.26.0.post3": [{"yanked": False}],
            "1.29.0.post1": [{"yanked": True}],
            "1.29.0.post2": [{"yanked": False}],
            "1.30.0": [],
        }
    }
    monkeypatch.setattr(
        stdlib_build.urllib.request,
        "urlopen",
        lambda url, timeout: io.BytesIO(json.dumps(payload).encode()),
    )
    assert stdlib_build.record_stdlib_releases(database_root, [("1.26.0.post3", False)]) == 1
    assert stdlib_build.sync_stdlib_history(database_root) == 3
    assert stdlib_build.sync_stdlib_history(database_root) == 0
    rows = _records(database_root)
    assert [(row["mpy_version"], row["pkg_version"], row["publish"]) for row in rows] == [
        ("1.23.0", "1.23.0", 1),
        ("1.26.0", "1.26.0.post3", 1),
        ("1.29.0", "1.29.0.post1", 0),
        ("1.29.0", "1.29.0.post2", 1),
    ]
    assert all(row["name"] == "micropython-stdlib-stubs" and row["port"] == "" for row in rows)


@pytest.mark.parametrize("returncode", [0, 1])
def test_publish_records_only_successful_release(stdlib_build, database_root, monkeypatch, returncode):
    import keyring

    package_dir = database_root / "package"
    package_dir.mkdir()
    (package_dir / "pyproject.toml").write_text(
        '[project]\nname = "micropython-stdlib-stubs"\nversion = "1.29.0.post2"\n', encoding="utf-8"
    )
    monkeypatch.setattr(keyring, "get_password", lambda *_: "test-token")
    monkeypatch.setattr(
        stdlib_build.subprocess,
        "run",
        lambda *args, **kwargs: subprocess.CompletedProcess(args[0], returncode, "", "upload failed"),
    )
    if returncode:
        with pytest.raises(stdlib_build.click.ClickException, match="upload failed"):
            stdlib_build.publish_stdlib(database_root, package_dir)
        assert _records(database_root) == []
    else:
        stdlib_build.publish_stdlib(database_root, package_dir)
        stdlib_build.publish_stdlib(database_root, package_dir)
        rows = _records(database_root)
        assert [(row["mpy_version"], row["pkg_version"], row["publish"]) for row in rows] == [("1.29.0", "1.29.0.post2", 1)]


def test_missing_database_is_not_created(stdlib_build, tmp_path):
    with pytest.raises(FileNotFoundError):
        stdlib_build.record_stdlib_releases(tmp_path, [("1.29.0.post2", False)])
    assert not (tmp_path / "data").exists()
