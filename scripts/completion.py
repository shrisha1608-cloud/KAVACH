"""Calculate KAVACH completion percentage from completion.yaml and optionally update README badge."""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path
from typing import Any

import yaml

REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_YAML = REPO_ROOT / "completion.yaml"
README_PATH = REPO_ROOT / "README.md"
BADGE_START = "<!-- COMPLETION_BADGE_START -->"
BADGE_END = "<!-- COMPLETION_BADGE_END -->"

STATUS_CREDIT = {
    "done": 1.0,
    "partial": 0.5,
    "missing": 0.0,
}


def compute_completion(yaml_path: Path = DEFAULT_YAML) -> dict[str, Any]:
    raw = yaml.safe_load(yaml_path.read_text(encoding="utf-8")) or {}
    categories_out: list[dict[str, Any]] = []
    total_weight = 0.0
    total_earned = 0.0

    for cat in raw.get("categories", []):
        cat_weight = float(cat["weight"])
        item_weight_sum = 0.0
        cat_earned = 0.0
        penalties: list[str] = []

        for item in cat.get("items", []):
            w = float(item["weight"])
            status = str(item.get("status", "missing")).strip().lower()
            evidence = str(item.get("evidence", "")).strip()
            credit = float(item["custom_credit"]) if "custom_credit" in item else STATUS_CREDIT.get(status, 0.0)
            if status == "done" and not evidence:
                # Penalise any "done" claim with no evidence
                credit = 0.0
                penalties.append(f"{item['id']}: missing evidence for done status")
            item_weight_sum += w
            cat_earned += w * credit

        if abs(item_weight_sum - cat_weight) > 1e-6:
            raise ValueError(
                f"Category '{cat['id']}' item weights ({item_weight_sum}) != category weight ({cat_weight})"
            )

        total_weight += cat_weight
        total_earned += cat_earned
        categories_out.append(
            {
                "id": cat["id"],
                "name": cat["name"],
                "weight": cat_weight,
                "earned": round(cat_earned, 2),
                "pct": round((cat_earned / cat_weight) * 100.0, 1) if cat_weight else 0.0,
                "penalties": penalties,
            }
        )

    if abs(total_weight - 100.0) > 1e-6:
        raise ValueError(f"Total category weights must equal 100, got {total_weight}")

    overall_pct = round((total_earned / total_weight) * 100.0, 1)
    return {
        "project": raw.get("project", "KAVACH"),
        "formula": raw.get("scoring_formula", ""),
        "total_weight": total_weight,
        "total_earned": round(total_earned, 2),
        "overall_pct": overall_pct,
        "categories": categories_out,
    }


def format_table(summary: dict[str, Any]) -> str:
    lines = [
        f"Project: {summary['project']}",
        f"Overall Completion: {summary['overall_pct']:.1f}% ({summary['total_earned']:.2f} / {summary['total_weight']:.0f})",
        f"Formula: {summary['formula']}",
        "",
        "| Category | Weight | Earned | Completion |",
        "| :--- | :---: | :---: | :---: |",
    ]
    for c in summary["categories"]:
        lines.append(f"| {c['name']} | {c['weight']:.0f} | {c['earned']:.2f} | {c['pct']:.1f}% |")
    return "\n".join(lines)


def update_readme_badge(pct: float, readme_path: Path = README_PATH) -> None:
    color = "brightgreen" if pct >= 85 else "blue" if pct >= 70 else "yellow"
    badge = (
        f"{BADGE_START}\n"
        f"![Completion](https://img.shields.io/badge/completion-{pct:.1f}%25-{color})\n"
        f"{BADGE_END}"
    )
    text = readme_path.read_text(encoding="utf-8")
    pattern = re.compile(rf"{re.escape(BADGE_START)}.*?{re.escape(BADGE_END)}", re.DOTALL)
    if pattern.search(text):
        updated = pattern.sub(badge, text, count=1)
    else:
        lines = text.splitlines()
        if lines and lines[0].startswith("# "):
            updated = "\n".join([lines[0], "", badge, "", *lines[1:]]) + "\n"
        else:
            updated = badge + "\n\n" + text
    readme_path.write_text(updated, encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description="Compute KAVACH completion percentage from completion.yaml")
    parser.add_argument("--yaml", type=Path, default=DEFAULT_YAML)
    parser.add_argument("--update-readme", action="store_true")
    args = parser.parse_args()

    summary = compute_completion(args.yaml)
    print(format_table(summary))
    if args.update_readme:
        update_readme_badge(summary["overall_pct"])
        print(f"\nUpdated completion badge in {README_PATH} ({summary['overall_pct']:.1f}%).")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        sys.exit(1)
