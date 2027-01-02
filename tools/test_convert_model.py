#!/usr/bin/env python3
"""Tests for the model converter with small synthetic glTF files."""

import contextlib
import hashlib
import io
import json
import struct
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import convert_model as cm


class Fixture:
    def __init__(self, bones):
        self.binary = bytearray()
        self.doc = {
            "asset": {"version": "2.0"},
            "nodes": [],
            "skins": [{"joints": []}],
            "meshes": [],
            "bufferViews": [],
            "accessors": [],
            "buffers": [],
        }
        self.bone = {}
        ancestors = {
            "root": None, "pelvis": "root", "spine_01": "pelvis",
            "spine_02": "spine_01", "spine_03": "spine_02",
            "neck_01": "spine_03", "Head": "neck_01",
        }
        for side in ("l", "r"):
            for names, start in (
                (("clavicle", "upperarm", "lowerarm", "hand"), "spine_03"),
                (("thigh", "calf", "foot", "ball"), "pelvis"),
            ):
                for name in names:
                    ancestors[f"{name}_{side}"] = start
                    start = f"{name}_{side}"
        for name in bones:
            node = {"name": name, "translation": [0.0, 0.0 if name == "root" else 0.05, 0.0]}
            if name == "pelvis":
                node["translation"] = [0.0, 1.0, 0.0]
            for side, sign in (("_l", 1.0), ("_r", -1.0)):
                if name in ("upperarm" + side, "lowerarm" + side, "hand" + side):
                    node["translation"] = [sign * 0.2, 0.0, 0.0]
                elif name in ("calf" + side, "foot" + side):
                    node["translation"] = [0.0, -0.4, 0.0]
            self.bone[name] = len(self.doc["nodes"])
            self.doc["nodes"].append(node)
            self.doc["skins"][0]["joints"].append(self.bone[name])
        for name, i in self.bone.items():
            attached = ancestors[name]
            while attached is not None and attached not in self.bone:
                attached = ancestors[attached]
            if attached is not None:
                self.doc["nodes"][self.bone[attached]].setdefault("children", []).append(i)

    def add(self, rows, kind, integer=False, normalized=False):
        code, component = ("H", 5123) if integer else ("f", 5126)
        while len(self.binary) % 4:
            self.binary.append(0)
        start = len(self.binary)
        for row in rows:
            self.binary.extend(struct.pack("<" + code * len(row), *row))
        views = self.doc["bufferViews"]
        views.append({"buffer": 0, "byteOffset": start, "byteLength": len(self.binary) - start})
        accessor = {"bufferView": len(views) - 1, "componentType": component,
                    "count": len(rows), "type": kind}
        if normalized:
            accessor["normalized"] = True
        self.doc["accessors"].append(accessor)
        return len(self.doc["accessors"]) - 1

    def mesh(self, name, extra=0.0):
        attrs = {
            "POSITION": self.add([(0.1, 0.0, 0.0), (0.1, 1.8, 0.0), (-0.1, 1.6, 0.0)], "VEC3"),
            "NORMAL": self.add([(0.0, 0.0, 1.0)] * 3, "VEC3"),
            "TEXCOORD_0": self.add([(0.0, 0.0), (1.0, 0.0), (0.0, 1.0)], "VEC2"),
            "JOINTS_0": self.add([(1, 2, 3, 4)] * 3, "VEC4", integer=True),
            "WEIGHTS_0": self.add([(0.25, 0.25, 0.25, 0.25)] * 3, "VEC4"),
        }
        if extra:
            attrs["JOINTS_1"] = self.add([(0, 0, 0, 0)] * 3, "VEC4", integer=True)
            attrs["WEIGHTS_1"] = self.add([(extra, 0.0, 0.0, 0.0)] * 3, "VEC4")
        indices = self.add([(0,), (1,), (2,)], "SCALAR", integer=True)
        self.doc["nodes"].append({"name": name, "mesh": len(self.doc["meshes"]), "skin": 0})
        self.doc["meshes"].append({"primitives": [{"attributes": attrs, "indices": indices}]})

    def animations(self):
        times = self.add([(0.0,), (0.1,)], "SCALAR")
        rotations = self.add([(0.0, 0.0, 0.0, 1.0), (0.0, 0.0, 0.0, 1.0)], "VEC4")
        moves = self.add([(0.0, 0.0, 0.0), (0.0, 0.0, 2.0)], "VEC3")
        self.doc["animations"] = [
            {
                "name": name,
                "samplers": [
                    {"input": times, "output": rotations, "interpolation": "LINEAR"},
                    {"input": times, "output": moves, "interpolation": "LINEAR"},
                ],
                "channels": [
                    {"sampler": 0, "target": {"node": self.bone.get("Head", 0), "path": "rotation"}},
                    {"sampler": 1, "target": {"node": self.bone.get("root", 0), "path": "translation"}},
                ],
            }
            for _, name in cm.CLIPS
        ]

    def save(self, path):
        path.parent.mkdir(parents=True, exist_ok=True)
        binary = bytes(self.binary)
        self.doc["buffers"] = [{"byteLength": len(binary)}]
        if path.suffix == ".gltf":
            binary_path = path.with_suffix(".bin")
            binary_path.write_bytes(binary)
            self.doc["buffers"][0]["uri"] = binary_path.name
            path.write_text(json.dumps(self.doc))
            return
        text = json.dumps(self.doc).encode()
        text += b" " * (-len(text) % 4)
        binary += b"\0" * (-len(binary) % 4)
        chunks = struct.pack("<I4s", len(text), b"JSON") + text + struct.pack("<I4s", len(binary), b"BIN\0") + binary
        path.write_bytes(struct.pack("<4sII", b"glTF", 2, 12 + len(chunks)) + chunks)


class TestConvertModel(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.output = self.root / "generated.blood"

    def make(self, extra=0.0, missing=None):
        for kind, rel in (("base", cm.BASE), ("outfit", cm.OUTFIT), ("anim", cm.ANIM)):
            bones = [name for name in cm.REQUIRED if (kind, name) != missing]
            fixture = Fixture(bones)
            if kind == "base":
                for name in ("F_Human_Body", "F_Eyes", "F_Eyebrows", "F_Eyelashes", "F_Hair"):
                    fixture.mesh(name, extra if name == "F_Human_Body" else 0.0)
            elif kind == "outfit":
                for name in ("Female_Peasant_Arms", "Female_Peasant_Body", "Female_Peasant_Feet", "Female_Peasant_Legs"):
                    fixture.mesh(name)
            else:
                fixture.animations()
            fixture.save(self.root / rel)
        pins = {}
        for rel in (cm.BASE, cm.OUTFIT, str(Path(cm.OUTFIT).with_suffix(".bin")), cm.ANIM):
            pins[Path(rel).as_posix()] = hashlib.sha256((self.root / rel).read_bytes()).hexdigest()
        self.pins = pins

    def run_converter(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with mock.patch.object(cm, "PINS", self.pins), contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = cm.main([str(self.root), "--output", str(self.output), *args])
        return code, err.getvalue()

    def test_more_than_four_weights_names_file_and_problem(self):
        self.make(extra=0.1)
        code, err = self.run_converter()
        self.assertEqual(code, 1)
        self.assertIn(str(self.root / cm.BASE), err)
        self.assertIn("more than 4 bone weights", err)
        self.assertFalse(self.output.exists())

    def test_missing_bone_names_file_and_problem(self):
        for kind, rel in (("base", cm.BASE), ("outfit", cm.OUTFIT), ("anim", cm.ANIM)):
            with self.subTest(kind=kind):
                self.make(missing=(kind, "calf_l"))
                code, err = self.run_converter()
                self.assertEqual(code, 1)
                self.assertIn(str(self.root / rel), err)
                self.assertIn("missing bone 'calf_l'", err)
                self.assertFalse(self.output.exists())

    def test_two_runs_write_identical_bytes(self):
        self.make()
        self.assertEqual(self.run_converter(), (0, ""))
        first = self.output.read_bytes()
        self.assertEqual(self.run_converter(), (0, ""))
        self.assertEqual(first, self.output.read_bytes())
        text = first.decode()
        self.assertTrue(text.startswith("// Generated "))
        self.assertIn("Do not edit by hand.", text.splitlines()[0])
        heights = self.array(text, "VERTICES")[1::18]
        self.assertAlmostEqual(min(heights), 0.0)
        self.assertAlmostEqual(max(heights), cm.HEIGHT)
        # The mirrored first vertex moves from +X to -X.
        self.assertLess(self.array(text, "VERTICES")[0], 0.0)
        frames = self.array(text, "WALK")
        size = len(cm.REQUIRED) * 4 + 3
        for start in range(0, len(frames), size):
            offset = frames[start + size - 3:start + size]
            self.assertEqual((offset[0], offset[2]), (0.0, 0.0))
            self.assertEqual(offset, frames[size - 3:size])

    def test_player_converts_male_ranger_and_run(self):
        self.make()
        for kind, rel in (("base", cm.PLAYER_BASE), ("outfit", cm.PLAYER_OUTFIT)):
            fixture = Fixture(cm.REQUIRED)
            names = (["M_Human_Body", "M_Eyes", "M_Eyebrows", "M_Eyelashes", "M_Hair_SimpleParted"]
                     if kind == "base" else cm.RANGER)
            for name in names:
                fixture.mesh(name)
            fixture.save(self.root / rel)
        anim = Fixture(cm.REQUIRED)
        anim.animations()
        run = json.loads(json.dumps(anim.doc["animations"][1]))
        run["name"] = "Jog_Fwd_Loop"
        anim.doc["animations"].append(run)
        anim.save(self.root / cm.ANIM)
        self.pins[cm.ANIM] = hashlib.sha256((self.root / cm.ANIM).read_bytes()).hexdigest()
        player_pins = {
            rel: hashlib.sha256((self.root / rel).read_bytes()).hexdigest()
            for rel in (cm.PLAYER_BASE, cm.PLAYER_OUTFIT, str(Path(cm.PLAYER_OUTFIT).with_suffix(".bin")))
        }
        with mock.patch.object(cm, "PLAYER_PINS", player_pins):
            self.assertEqual(self.run_converter("--character", "player"), (0, ""))
            self.assertEqual(self.run_converter("--character", "player", "--check"), (0, ""))
        text = self.output.read_text()
        self.assertIn("namespace rules.player_model_data", text)
        self.assertAlmostEqual(max(self.array(text, "VERTICES")[1::18]), cm.PLAYER_HEIGHT)
        self.assertTrue(self.array(text, "RUN"))

    def test_check_fails_on_edited_output(self):
        self.make()
        self.assertEqual(self.run_converter()[0], 0)
        self.assertEqual(self.run_converter("--check")[0], 0)
        edited = self.output.read_bytes() + b"// edited\n"
        self.output.write_bytes(edited)
        code, err = self.run_converter("--check")
        self.assertEqual(code, 1)
        self.assertIn("out of date", err)
        self.assertEqual(self.output.read_bytes(), edited)

    def test_changed_input_fails_sha256(self):
        self.make()
        path = self.root / cm.BASE
        path.write_bytes(path.read_bytes() + b"x")
        code, err = self.run_converter()
        self.assertEqual(code, 1)
        self.assertIn(str(path), err)
        self.assertIn("sha256 mismatch", err)

    @staticmethod
    def array(text, name):
        start = text.index("[", text.index(f"pub const {name}:"))
        start = text.index("= [", start) + 3
        end = text.index("]", start)
        return [float(x) for x in text[start:end].replace("\n", " ").split(",") if x.strip()]


if __name__ == "__main__":
    unittest.main()
