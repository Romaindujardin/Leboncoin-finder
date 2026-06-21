from dataclasses import dataclass
from pathlib import Path


@dataclass
class RunResult:
    written: list[Path]
    new_ads_total: int
    is_baseline: bool
    total_ads: int
    total_gold: int


def search_output_path(output_dir: Path, search_name: str, location: str) -> Path:
    return output_dir / f"{search_name}_{location}.json"


def recap_paths(output_dir: Path) -> tuple[Path, Path]:
    return output_dir / "recap.json", output_dir / "recap_simple.json"
