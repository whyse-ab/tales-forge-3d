#!/usr/bin/env python3
"""Tests for tools/convert_model.py with small synthetic glTF files."""

import json
import math
import struct
import sys
import tempfile
import unittest
from pathlib import Path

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
            "animations": [],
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
                node["translation"] = [0.0, 0.90, 0.0]
            for side, sign in (("_l", 1.0), ("_r", -1.0)):
                if name in ("upperarm" + side, "lowerarm" + side, "hand" + side):
                    node["translation"] = [sign * 0.2, 0.0, 0.0]
                elif name == "thigh" + side:
                    node["translation"] = [sign * 0.1, 0.0, 0.0]
                elif name == "calf" + side:
                    node["translation"] = [0.0, -0.45, 0.0]
                elif name == "foot" + side:
                    node["translation"] = [0.0, -0.40, 0.0]
                elif name == "ball" + side:
                    node["translation"] = [0.0, -0.04, 0.12]
            self.bone[name] = len(self.doc["nodes"])
            self.doc["nodes"].append(node)
            self.doc["skins"][0]["joints"].append(self.bone[name])
        for name, i in self.bone.items():
            attached = ancestors[name]
            while attached is not None and attached not in self.bone:
                attached = ancestors[attached]
            if attached is not None:
                self.doc["nodes"][self.bone[attached]].setdefault("children", []).append(i)

    def add(self, rows, kind, integer=False):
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
        self.doc["accessors"].append(accessor)
        return len(self.doc["accessors"]) - 1

    def add_clip(self, name, duration, tracks):
        samplers = []
        channels = []
        for bone_name, path, times, values in tracks:
            if bone_name not in self.bone:
                continue
            inp = self.add([(t,) for t in times], "SCALAR")
            kind = "VEC4" if path == "rotation" else "VEC3"
            out = self.add(values, kind)
            samplers.append({"input": inp, "output": out, "interpolation": "LINEAR"})
            channels.append({"sampler": len(samplers) - 1, "target": {"node": self.bone[bone_name], "path": path}})
        self.doc["animations"].append({"name": name, "samplers": samplers, "channels": channels})

    def write_glb(self, path):
        while len(self.binary) % 4:
            self.binary.append(0)
        self.doc["buffers"] = [{"byteLength": len(self.binary)}]
        header_json = json.dumps(self.doc).encode("utf-8")
        while len(header_json) % 4:
            header_json += b" "
        total = 12 + 8 + len(header_json) + 8 + len(self.binary)
        out = bytearray()
        out.extend(struct.pack("<III", 0x46546C67, 2, total))
        out.extend(struct.pack("<II", len(header_json), 0x4E4F534A))
        out.extend(header_json)
        out.extend(struct.pack("<II", len(self.binary), 0x004E4942))
        out.extend(self.binary)
        Path(path).write_bytes(out)


def walking_tracks(duration=1.0, samples=16, lift=0.2, stride=0.4):
    """Builds synthetic left/right thigh and ball tracks with clear stance and swing."""
    times = [duration * i / samples for i in range(samples + 1)]
    tracks = []
    for side, shift in (("l", 0.0), ("r", 0.5)):
        vals = []
        for i in range(samples + 1):
            phase = ((i / samples) + shift) % 1.0
            # Stance for phase in [0, 0.5): y = -0.04 (floor), z moves from +stride/2 to -stride/2.
            # Swing for phase in [0.5, 1.0): lifts by lift and returns forward.
            if phase < 0.5:
                u = phase / 0.5
                y = -0.04
                z = 0.12 + stride * (0.5 - u)
            else:
                u = (phase - 0.5) / 0.5
                y = -0.04 + lift * math.sin(math.pi * u)
                z = 0.12 + stride * (-0.5 + u)
            vals.append((0.0, y, z))
        tracks.append((f"ball_{side}", "translation", times, vals))
    return tracks


class TestConvertModel(unittest.TestCase):
    def test_missing_bone_stops_with_file_and_clip(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            base_path = tmp / "base.glb"
            anim_path = tmp / "anim_missing.glb"
            Fixture(cm.REQUIRED).write_glb(base_path)
            # Omit foot_r in the animation file.
            bones_missing = [b for b in cm.REQUIRED if b != "foot_r"]
            anim = Fixture(bones_missing)
            anim.add_clip("Walk_Loop", 1.0, walking_tracks())
            anim.write_glb(anim_path)

            with self.assertRaises(cm.ConvertError) as ctx:
                cm.convert_clip_bank(base_path, anim_path, selected=[("WALK", "Walk_Loop", True)])
            msg = str(ctx.exception)
            self.assertIn("anim_missing.glb", msg)
            self.assertIn("Walk_Loop", msg)
            self.assertIn("foot_r", msg)

    def test_clip_without_foot_contacts_stops_with_file_and_clip(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            base_path = tmp / "base.glb"
            anim_path = tmp / "anim_float.glb"
            Fixture(cm.REQUIRED).write_glb(base_path)
            # Stationary clip: feet never travel backward during stance.
            anim = Fixture(cm.REQUIRED)
            anim.add_clip("Float_Walk", 1.0, [
                ("pelvis", "translation", [0.0, 1.0], [(0.0, 0.9, 0.0), (0.0, 0.9, 0.0)]),
            ])
            anim.write_glb(anim_path)

            with self.assertRaises(cm.ConvertError) as ctx:
                cm.convert_clip_bank(base_path, anim_path, selected=[("WALK", "Float_Walk", True)])
            msg = str(ctx.exception)
            self.assertIn("anim_float.glb", msg)
            self.assertIn("Float_Walk", msg)

    def test_valid_locomotion_clip_measures_stride_and_landing(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            base_path = tmp / "base.glb"
            anim_path = tmp / "anim_ok.glb"
            Fixture(cm.REQUIRED).write_glb(base_path)
            anim = Fixture(cm.REQUIRED)
            anim.add_clip("Walk_Loop", 1.0, walking_tracks(stride=0.4))
            anim.write_glb(anim_path)

            text = cm.convert_clip_bank(base_path, anim_path, selected=[("WALK", "Walk_Loop", True)])
            self.assertIn("WALK_STRIDE_PER_PELVIS", text)
            self.assertIn("WALK_LEFT_LAND", text)


if __name__ == "__main__":
    unittest.main()
