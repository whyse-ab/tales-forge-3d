#!/usr/bin/env python3
"""Converts place files into Blood data. The second place is for tests only."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "places" / "valley_inn.json"
DST = ROOT / "rules" / "valley_inn_data.blood"
TEST_SRC = ROOT / "places" / "test_workshop.json"
TEST_DST = ROOT / "rules" / "test_workshop_data_tests.blood"

FIXTURE_MAP = {
    "open_hearth": "OpenHearth",
    "bar_desk": "Bar",
    "barrels": "Barrel",
    "table": "Table",
    "store": "Store",
}
SIDE_MAP = {"front": "Front", "back": "Back", "left": "Left", "right": "Right"}


def text_literal(value: str) -> str:
    if not isinstance(value, str):
        raise ValueError(f"Expected text, got {value!r}.")
    return json.dumps(value, ensure_ascii=False).replace("$", "$$")


def compile_destinations(data: dict) -> list:
    result = []
    ids = set()
    commands = set()
    serving = 0
    for entry in data.get("fixtures", []):
        ident = entry["id"]
        command = entry.get("go", ident)
        if not ident or not command:
            raise ValueError("Each fixture needs an id and a /go text.")
        if ident in ids or command in commands:
            raise ValueError(f"Duplicate fixture id or /go text: {ident!r}.")
        ids.add(ident)
        commands.add(command)
        kind = entry["kind"]
        if kind not in FIXTURE_MAP:
            raise ValueError(f"Unknown fixture kind: {kind}")
        if entry["approach"] not in SIDE_MAP:
            raise ValueError(f"Unknown approach side: {entry['approach']}")
        taps = entry.get("taps", "any")
        if taps not in ("any", "approach"):
            raise ValueError(f"Unknown tap rule: {taps}")
        serves = bool(entry.get("serves", False))
        serving += int(serves)
        result.append(
            "        rules.place_gen.Destination { "
            f"id: {text_literal(ident)}, go: {text_literal(command)}, "
            f"kind: rules.place_gen.FixtureKind.{FIXTURE_MAP[kind]}, "
            f"approach: rules.place_gen.Side.{SIDE_MAP[entry['approach']]}, "
            f"taps_from_any_side: {str(taps == 'any').lower()}, "
            f"serves: {str(serves).lower()} "
            "},"
        )
    if serving > 1:
        raise ValueError("A place has one serving fixture at most.")
    if data.get("serving_stranger") is not None:
        if not data["serving_stranger"]:
            raise ValueError("serving_stranger must be a character id.")
        if serving != 1:
            raise ValueError("The serving stranger needs one serving fixture.")
    return result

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


def compile_place(src: Path, dst: Path, namespace: str) -> None:
    data = json.loads(src.read_text(encoding="utf-8"))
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
        f"// Generated from {src.relative_to(ROOT).as_posix()} by tools/compile_place.py. Do not edit by hand.",
        f"namespace {namespace}",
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
    destinations = compile_destinations(data)
    who = data.get("serving_stranger")
    stranger = ".None" if who is None else f".Some({text_literal(who)})"
    text_data = data.get("text", {})
    fields = ("fallback", "rate_limited", "unavailable", "timeout", "arrival_title")
    unknown = set(text_data) - set(fields)
    if unknown:
        raise ValueError(f"Unknown text fields: {sorted(unknown)}")

    lines.extend([
        "    ]",
        "    rules.place_gen.PlaceDesc {",
        f'        cols: {col_count}u64,',
        f'        rows: {row_count}u64,',
        f'        cell_m: {cell_m}f32,',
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
        f"        serving_stranger: {stranger},",
        "        destinations: [",
    ])
    lines.extend("    " + line for line in destinations)
    lines.extend([
        "        ],",
        "        text: rules.place_gen.PlaceText {",
    ])
    for field in fields:
        lines.append(f"            {field}: {text_literal(text_data.get(field, ''))},")
    lines.extend([
        "        },",
        "    }",
        "}",
        "",
    ])

    content = "\n".join(lines)
    if not dst.exists() or dst.read_text(encoding="utf-8") != content:
        dst.write_text(content, encoding="utf-8")


def main() -> None:
    compile_place(SRC, DST, "rules.valley_inn_data")
    compile_place(TEST_SRC, TEST_DST, "rules.test_workshop_data")


if __name__ == "__main__":
    main()
