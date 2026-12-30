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


def opening(kind: str) -> str:
    return f"rules.place_gen.CellKind.Opening(rules.place_gen.OpeningKind.{kind})"


def fixture(kind: str) -> str:
    return f"rules.place_gen.CellKind.Fixture(rules.place_gen.FixtureKind.{kind})"


ITEM_MAP = {
    "floor": "rules.place_gen.CellKind.Floor",
    "wall": "rules.place_gen.CellKind.Wall",
    "inner door": opening("InnerDoor"),
    "bar desk": fixture("Bar"),
    "barrels": fixture("Barrel"),
    "table": fixture("Table"),
    "chair": "rules.place_gen.CellKind.Chair",
    "open hearth": fixture("OpenHearth"),
    "hearth brickwork": fixture("HearthBrickwork"),
    "kitchen hearth": fixture("KitchenHearth"),
    "store": fixture("Store"),
}

EXIT_MAP = {
    "main_door": "MainDoor",
    "kitchen_back_door": "BackDoor",
    "stairs_up": "StairsUp",
    "stairs_down": "StairsDown",
}


def literal(symbol: str) -> str:
    if len(symbol) != 1 or not symbol.isascii() or not symbol.isprintable():
        raise ValueError(f"Symbol {symbol!r} must be one printable ASCII character.")
    if symbol in ("'", "\\"):
        return "'\\" + symbol + "'"
    return "'" + symbol + "'"


def compile_legend(data: dict) -> dict:
    legend = data["grid"]["legend"]
    cells = {}
    for exit_ in data.get("exits", []):
        symbol = exit_["symbol"]
        kind = exit_["kind"]
        if symbol not in legend:
            raise ValueError(f"Exit symbol {symbol!r} is missing from the legend.")
        if symbol in cells:
            raise ValueError(f"Duplicate exit symbol {symbol!r}.")
        if kind not in EXIT_MAP:
            raise ValueError(f"Unknown exit kind: {kind}")
        cells[symbol] = opening(EXIT_MAP[kind])

    result = {}
    for symbol, entry in legend.items():
        literal(symbol)
        if symbol in cells:
            result[symbol] = cells[symbol]
        else:
            item = entry["item"]
            if item not in ITEM_MAP:
                raise ValueError(f"Unknown legend item {item!r} for symbol {symbol!r}.")
            result[symbol] = ITEM_MAP[item]
    return result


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

    cells = compile_legend(data)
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
    lines.append("    ]")
    lines.append("    let legend: Vec<rules.place_gen.LegendEntry> = [")
    for symbol, kind in cells.items():
        lines.append(f"        rules.place_gen.LegendEntry {{ symbol: {literal(symbol)}, kind: {kind} }},")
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
        "        legend: move legend,",
        "    }",
        "}",
        "",
    ])

    content = "\n".join(lines)
    if not DST.exists() or DST.read_text(encoding="utf-8") != content:
        DST.write_text(content, encoding="utf-8")


if __name__ == "__main__":
    main()
