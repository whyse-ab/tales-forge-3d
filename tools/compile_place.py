#!/usr/bin/env python3
"""Converts places/valley_inn.json into Blood data in rules/valley_inn_data.blood."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "places" / "valley_inn.json"
DST = ROOT / "rules" / "valley_inn_data.blood"

MATERIAL_MAP = {
    "wood": "rules.place_gen.Material.Wood",
    "stone": "rules.place_gen.Material.Stone",
    "plaster": "rules.place_gen.Material.Plaster",
}


def mat(name: str) -> str:
    if name not in MATERIAL_MAP:
        raise ValueError(f"Unknown material: {name}")
    return MATERIAL_MAP[name]


def main() -> None:
    data = json.loads(SRC.read_text(encoding="utf-8"))
    grid = data["grid"]
    rows = grid["rows"]
    row_count = len(rows)
    col_count = len(rows[0])
    if any(len(r) != col_count for r in rows):
        raise ValueError("All grid rows must have equal length.")

    legend = grid["legend"]
    for r_idx, row in enumerate(rows):
        for c_idx, ch in enumerate(row):
            if ch not in legend:
                raise ValueError(f"Unknown symbol {ch!r} at ({c_idx}, {r_idx}).")

    mats = data["materials"]
    cell_m = float(grid["cell_m"])
    seed = int(data["seed"])

    lines = [
        "// Generated from places/valley_inn.json by tools/compile_place.py. Do not edit by hand.",
        "namespace rules.valley_inn_data",
        "",
        "pub fn description() -> rules.place_gen.PlaceDesc {",
        "    let rows: Vec<str> = [",
    ]
    for row in rows:
        lines.append(f'        "{row}",')
    lines.extend([
        "    ]",
        "    rules.place_gen.PlaceDesc {",
        f'        cols: {col_count}u64,',
        f'        rows: {row_count}u64,',
        f'        cell_m: {cell_m:.1f}f32,',
        f'        default_seed: {seed}u32,',
        "        materials: rules.place_gen.Materials {",
        f'            floor: {mat(mats["floor"])},',
        f'            wall: {mat(mats["wall"])},',
        f'            beam: {mat(mats["beam"])},',
        f'            fixture: {mat(mats["fixture"])},',
        f'            hearth: {mat(mats["hearth"])},',
        f'            door: {mat(mats["door"])},',
        f'            stair: {mat(mats["stair"])},',
        "        },",
        "        grid: move rows,",
        "    }",
        "}",
        "",
    ])

    content = "\n".join(lines)
    if not DST.exists() or DST.read_text(encoding="utf-8") != content:
        DST.write_text(content, encoding="utf-8")


if __name__ == "__main__":
    main()
