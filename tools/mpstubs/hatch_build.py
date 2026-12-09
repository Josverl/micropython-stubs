from pathlib import Path
from typing import Any

from hatchling.builders.hooks.plugin.interface import BuildHookInterface


class CustomBuildHook(BuildHookInterface):
    def initialize(self, version: str, build_data: dict[str, Any]) -> None:
        root = Path(self.root)
        metadata = root / "data" / "stub-packages.json"
        if not metadata.is_file():
            metadata = root.parent.parent / "data" / "stub-packages.json"
        if not metadata.is_file():
            raise FileNotFoundError(f"Stub package metadata not found: {metadata}")
        destination = "data/stub-packages.json" if self.target_name == "sdist" else "mpstubs/data/stub-packages.json"
        build_data["force_include"][str(metadata)] = destination
