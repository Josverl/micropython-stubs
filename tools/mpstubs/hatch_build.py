from pathlib import Path
from typing import Any

from hatchling.builders.hooks.plugin.interface import BuildHookInterface


class CustomBuildHook(BuildHookInterface):
    def initialize(self, version: str, build_data: dict[str, Any]) -> None:
        root = Path(self.root)
        # Keep one repository metadata source: sdists carry their own copy,
        # while checkout builds read the JSON from the repository root.
        metadata = root / "data" / "stub-packages.json"
        if not metadata.is_file():
            metadata = root.parent.parent / "data" / "stub-packages.json"
        if not metadata.is_file():
            raise FileNotFoundError(f"Stub package metadata not found: {metadata}")
        # Sdists need the source for later builds; wheels need it inside the package.
        destination = "data/stub-packages.json" if self.target_name == "sdist" else "mpstubs/data/stub-packages.json"
        build_data["force_include"][str(metadata)] = destination
