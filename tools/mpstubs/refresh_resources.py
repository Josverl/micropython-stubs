"""Refresh package resources from the repository before building a release."""

from pathlib import Path
from shutil import copyfile


def main() -> None:
    package_root = Path(__file__).resolve().parent
    repo_root = package_root.parents[1]
    resources = package_root / "src" / "mpstubs" / "data"
    resources.mkdir(parents=True, exist_ok=True)
    for source in (repo_root / "data" / "stub-packages.json", repo_root / "examples" / "src" / "pyproject.toml"):
        destination = resources / source.name
        copyfile(source, destination)
        print(f"Updated {destination.relative_to(repo_root)}")


if __name__ == "__main__":
    main()
