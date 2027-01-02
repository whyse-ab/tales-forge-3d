#!/usr/bin/env python3
"""Converts pinned Quaternius models and clips into rules/brenna_model_data.blood.

The input folder holds one folder for each Standard zip, named after the zip
without "[Standard]". See credits/quaternius/README.md.
Reading the colour textures needs Pillow.
"""

import argparse
import bisect
import colorsys
import hashlib
import io
import json
import math
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "rules" / "brenna_model_data.blood"

BASE = "Universal Base Characters/Exports/Godot - UE/Female.glb"
OUTFIT_DIR = "Modular Character Outfits - Fantasy/Modular Character Outfits - Fantasy[Standard]/Exports/glTF (Godot-Unreal)/Outfits/"
OUTFIT = OUTFIT_DIR + "Female_Peasant.gltf"
ANIM = "Universal Animation Library/Universal Animation Library[Standard]/Unreal-Godot/UAL1_Standard.glb"

# Every input is checked before conversion.
PINS = {
    "Universal Base Characters/Exports/Godot - UE/Female.glb": "234776fe8e9a939642f80120153ae4c7287ae7f43ed15bc14a23bde3db79a184",
    "Modular Character Outfits - Fantasy/Modular Character Outfits - Fantasy[Standard]/Exports/glTF (Godot-Unreal)/Outfits/Female_Peasant.gltf": "867e23a5f8eec581b3ab4983a05c05d0855f0443cef2a1e9ce835738c3b8513c",
    "Modular Character Outfits - Fantasy/Modular Character Outfits - Fantasy[Standard]/Exports/glTF (Godot-Unreal)/Outfits/Female_Peasant.bin": "f9c352f72f515920d889caea123d6ff5aa7c484c3169a42ade689415a469e567",
    "Modular Character Outfits - Fantasy/Modular Character Outfits - Fantasy[Standard]/Exports/glTF (Godot-Unreal)/Outfits/T_Peasant_BaseColor.png": "d3dfb6e4d6ed15182438ebed18cfbeb1c42f018f101632996584b75c9bffa079",
    "Universal Animation Library/Universal Animation Library[Standard]/Unreal-Godot/UAL1_Standard.glb": "69591853d817488edaa8fd9bf8fc1d821eaeaf789f8627b3cd23b41c4ed67997",
}

HEIGHT = 1.65
FPS = 30
CLIPS = [("IDLE", "Idle_Loop"), ("WALK", "Walk_Loop"), ("TALK", "Idle_Talking_Loop")]
FINGERS = ("index", "middle", "pinky", "ring", "thumb")
REQUIRED = ["root", "pelvis", "spine_01", "spine_02", "spine_03", "neck_01", "Head"] + [
    f"{bone}_{side}"
    for side in ("l", "r")
    for bone in ("clavicle", "upperarm", "lowerarm", "hand", "thigh", "calf", "foot", "ball")
]

# Our material ids from rules/mesh.blood.
PLAIN, SKIN, HAIR, DRESS, CLOAK, LINEN = 0.0, 6.0, 7.0, 8.0, 10.0, 12.0


class ConvertError(Exception):
    pass


def fail(path, message):
    raise ConvertError(f"{path}: {message}")


def normalize(q):
    n = math.sqrt(sum(x * x for x in q))
    if n == 0:
        return (0.0, 0.0, 0.0, 1.0)
    return tuple(x / n for x in q)


def qmul(a, b):
    ax, ay, az, aw = a
    bx, by, bz, bw = b
    return (
        aw * bx + ax * bw + ay * bz - az * by,
        aw * by - ax * bz + ay * bw + az * bx,
        aw * bz + ax * by - ay * bx + az * bw,
        aw * bw - ax * bx - ay * by - az * bz,
    )


def qinv(q):
    return (-q[0], -q[1], -q[2], q[3])


def qrot(q, v):
    x, y, z, w = q
    a, b, c = v
    tx = 2.0 * (y * c - z * b)
    ty = 2.0 * (z * a - x * c)
    tz = 2.0 * (x * b - y * a)
    return (
        a + w * tx + y * tz - z * ty,
        b + w * ty + z * tx - x * tz,
        c + w * tz + x * ty - y * tx,
    )


IDENTITY = (0.0, 0.0, 0.0, 1.0)


def blend(a, b, t):
    if sum(x * y for x, y in zip(a, b)) < 0:
        b = tuple(-x for x in b)
    return normalize(tuple(x + (y - x) * t for x, y in zip(a, b)))


def mirrored_point(p):
    # Quaternius has +X on the left. Our skeleton has -X on the left.
    return (-p[0], p[1], p[2])


def mirrored_rotation(q):
    return (q[0], -q[1], -q[2], q[3])


def matrix_rotation(m):
    """Quaternion of a column-major glTF matrix with uniform scale."""
    cols = [m[0:3], m[4:7], m[8:11]]
    unit = []
    for c in cols:
        n = math.sqrt(sum(x * x for x in c)) or 1.0
        unit.append([x / n for x in c])
    r = [[unit[c][row] for c in range(3)] for row in range(3)]
    t = r[0][0] + r[1][1] + r[2][2]
    if t > 0:
        s = math.sqrt(t + 1.0) * 2
        q = ((r[2][1] - r[1][2]) / s, (r[0][2] - r[2][0]) / s, (r[1][0] - r[0][1]) / s, 0.25 * s)
    elif r[0][0] > r[1][1] and r[0][0] > r[2][2]:
        s = math.sqrt(1.0 + r[0][0] - r[1][1] - r[2][2]) * 2
        q = (0.25 * s, (r[0][1] + r[1][0]) / s, (r[0][2] + r[2][0]) / s, (r[2][1] - r[1][2]) / s)
    elif r[1][1] > r[2][2]:
        s = math.sqrt(1.0 + r[1][1] - r[0][0] - r[2][2]) * 2
        q = ((r[0][1] + r[1][0]) / s, 0.25 * s, (r[1][2] + r[2][1]) / s, (r[0][2] - r[2][0]) / s)
    else:
        s = math.sqrt(max(0.0, 1.0 + r[2][2] - r[0][0] - r[1][1])) * 2
        q = ((r[0][2] + r[2][0]) / s, (r[1][2] + r[2][1]) / s, 0.25 * s, (r[1][0] - r[0][1]) / s)
    return normalize(q)


class Model:
    def __init__(self, path, read_external=None):
        self.path = Path(path)
        self.read_external = read_external or (lambda p: Path(p).read_bytes())
        try:
            data = self.path.read_bytes()
            binary = None
            if data[:4] == b"glTF":
                if len(data) < 20:
                    fail(self.path, "GLB header is incomplete.")
                _, version, length = struct.unpack_from("<4sII", data, 0)
                if version != 2 or length > len(data):
                    fail(self.path, "GLB must be a complete version 2 file.")
                offset = 12
                doc = None
                while offset + 8 <= length:
                    size, kind = struct.unpack_from("<I4s", data, offset)
                    chunk = data[offset + 8:offset + 8 + size]
                    if len(chunk) != size:
                        fail(self.path, "GLB chunk is incomplete.")
                    if kind == b"JSON":
                        doc = json.loads(chunk)
                    elif kind == b"BIN\x00":
                        binary = chunk
                    offset += 8 + size
                if doc is None:
                    fail(self.path, "GLB has no JSON chunk.")
            else:
                doc = json.loads(data)
            self.doc = doc
            self.buffers = []
            for buffer in doc.get("buffers", []):
                if "uri" in buffer:
                    self.buffers.append(self.read_external(self.path.parent / buffer["uri"]))
                elif binary is not None:
                    self.buffers.append(binary)
                else:
                    fail(self.path, "buffer data is missing.")
            self.cache = {}
            self.nodes = doc.get("nodes", [])
            self.attached = {}
            for i, node in enumerate(self.nodes):
                for child in node.get("children", []):
                    if child in self.attached:
                        fail(self.path, f"node {child} is attached to more than one node.")
                    self.attached[child] = i
            if not doc.get("skins"):
                fail(self.path, "missing skeleton (skin).")
            self.joints = doc["skins"][0]["joints"]
            self.names = [self.nodes[i].get("name", "") for i in self.joints]
            if len(set(self.names)) != len(self.names):
                fail(self.path, "skeleton has duplicate bone names.")
            for name in REQUIRED:
                if name not in self.names:
                    fail(self.path, f"missing bone '{name}'.")
            self.bone = {name: i for i, name in enumerate(self.names)}
        except ConvertError:
            raise
        except (OSError, ValueError, KeyError, IndexError, struct.error) as e:
            fail(self.path, f"cannot read model: {e}")

    def view(self, index):
        v = self.doc["bufferViews"][index]
        start = v.get("byteOffset", 0)
        end = start + v["byteLength"]
        data = self.buffers[v.get("buffer", 0)]
        if end > len(data):
            fail(self.path, f"buffer view {index} extends past its buffer.")
        return data[start:end]

    def accessor(self, index):
        if index in self.cache:
            return self.cache[index]
        try:
            a = self.doc["accessors"][index]
            if "sparse" in a or "bufferView" not in a:
                fail(self.path, f"accessor {index} uses an unsupported storage form.")
            fmt, size = {
                5120: ("b", 1), 5121: ("B", 1), 5122: ("h", 2),
                5123: ("H", 2), 5125: ("I", 4), 5126: ("f", 4),
            }[a["componentType"]]
            count = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}[a["type"]]
            v = self.doc["bufferViews"][a["bufferView"]]
            data = self.view(a["bufferView"])
            start = a.get("byteOffset", 0)
            stride = v.get("byteStride", size * count)
            n = a["count"]
            if n and (start + (n - 1) * stride + size * count > len(data)):
                fail(self.path, f"accessor {index} extends past its buffer view.")
            unpack = struct.Struct("<" + fmt * count).unpack_from
            out = [unpack(data, start + i * stride) for i in range(n)]
            if a.get("normalized") and a["componentType"] != 5126:
                div = {5120: 127, 5121: 255, 5122: 32767, 5123: 65535, 5125: 4294967295}[a["componentType"]]
                out = [tuple(max(-1.0, x / div) for x in row) for row in out]
            if any(not math.isfinite(x) for row in out for x in row):
                fail(self.path, f"accessor {index} contains a value that is not finite.")
            self.cache[index] = out
            return out
        except ConvertError:
            raise
        except (KeyError, IndexError, struct.error) as e:
            fail(self.path, f"cannot read accessor {index}: {e}")

    def image(self, material):
        pbr = self.doc.get("materials", [{}])[material].get("pbrMetallicRoughness", {}) if material is not None else {}
        if "baseColorTexture" not in pbr:
            return None, tuple(pbr.get("baseColorFactor", [1.0, 1.0, 1.0, 1.0])[:3])
        texture = self.doc["textures"][pbr["baseColorTexture"]["index"]]
        index = texture["source"]
        key = ("image", index)
        if key not in self.cache:
            image = self.doc["images"][index]
            if "bufferView" in image:
                data = self.view(image["bufferView"])
            else:
                data = self.read_external(self.path.parent / image["uri"])
            try:
                from PIL import Image
            except ImportError:
                fail(self.path, "reading colour textures needs Pillow (python3 -m pip install Pillow).")
            self.cache[key] = Image.open(io.BytesIO(data)).convert("RGB")
        return self.cache[key], tuple(pbr.get("baseColorFactor", [1.0, 1.0, 1.0, 1.0])[:3])

    def globals(self, changes=None):
        """World position and rotation of every node."""
        changes = changes or {}
        result = {}
        active = set()

        def get(i):
            if i in result:
                return result[i]
            if i in active:
                fail(self.path, "skeleton hierarchy contains a cycle.")
            active.add(i)
            node = self.nodes[i]
            c = changes.get(i, {})
            if "matrix" in node:
                m = node["matrix"]
                t = tuple(m[12:15])
                r = matrix_rotation(m)
            else:
                t = tuple(c.get("translation", node.get("translation", (0.0, 0.0, 0.0))))
                r = normalize(c.get("rotation", node.get("rotation", IDENTITY)))
            if i in self.attached:
                pt, pr = get(self.attached[i])
                d = qrot(pr, t)
                t = (pt[0] + d[0], pt[1] + d[1], pt[2] + d[2])
                r = normalize(qmul(pr, r))
            active.remove(i)
            result[i] = (t, r)
            return result[i]

        for i in range(len(self.nodes)):
            get(i)
        return result

    def bone_attached(self, name):
        i = self.joints[self.bone[name]]
        index = {node: self.nodes[node].get("name", "") for node in self.joints}
        while i in self.attached:
            i = self.attached[i]
            if i in index:
                return index[i]
        return None

    def vertex_weights(self, primitive):
        attrs = primitive["attributes"]
        mesh = primitive.get("_mesh", "")
        if "JOINTS_0" not in attrs or "WEIGHTS_0" not in attrs:
            fail(self.path, f"mesh '{mesh}' is missing JOINTS_0 or WEIGHTS_0.")
        joints = self.accessor(attrs["JOINTS_0"])
        weights = self.accessor(attrs["WEIGHTS_0"])
        if len(joints) != len(weights):
            fail(self.path, f"mesh '{mesh}' has different counts of joint and weight records.")
        extra = sorted(k for k in attrs if (k.startswith("WEIGHTS_") or k.startswith("JOINTS_")) and k not in ("WEIGHTS_0", "JOINTS_0"))
        for key in extra:
            if key.startswith("JOINTS_"):
                partner = "WEIGHTS_" + key.split("_", 1)[1]
                if partner not in attrs:
                    fail(self.path, f"mesh '{mesh}' has {key} without {partner}.")
                continue
            for v, row in enumerate(self.accessor(attrs[key])):
                if any(w != 0 for w in row):
                    fail(self.path, f"mesh '{mesh}', vertex {v} has more than 4 bone weights ({key}); the limit is 4.")
        skin_index = primitive.get("_skin", 0)
        skin = self.doc["skins"][skin_index]
        skin_names = [self.nodes[i].get("name", "") for i in skin["joints"]]
        out = []
        for v, (js, ws) in enumerate(zip(joints, weights)):
            if any(w != 0 for w in ws[4:]):
                fail(self.path, f"mesh '{mesh}', vertex {v} has more than 4 bone weights; the limit is 4.")
            if any(w < 0 for w in ws):
                fail(self.path, f"mesh '{mesh}', vertex {v} has a negative bone weight.")
            total = sum(ws)
            if total <= 0:
                fail(self.path, f"mesh '{mesh}', vertex {v} has no bone weights.")
            names = []
            for j, w in zip(js, ws):
                if w == 0:
                    names.append(None)
                    continue
                if int(j) != j or j < 0 or j >= len(skin_names):
                    fail(self.path, f"mesh '{mesh}', vertex {v} refers to missing bone index {j}.")
                names.append(skin_names[int(j)])
            out.append((
                (names + [None] * 4)[:4],
                ([w / total for w in ws[:4]] + [0.0] * 4)[:4],
            ))
        return out

    def primitives(self):
        for node in self.nodes:
            if "mesh" not in node:
                continue
            mesh = self.doc["meshes"][node["mesh"]]
            name = node.get("name", mesh.get("name", ""))
            if "skin" not in node:
                fail(self.path, f"mesh '{name}' is missing its skeleton (skin).")
            for primitive in mesh["primitives"]:
                if primitive.get("mode", 4) != 4:
                    fail(self.path, f"mesh '{name}' is not made of triangles.")
                p = dict(primitive)
                p["_mesh"] = name
                p["_skin"] = node["skin"]
                yield name, p


def is_hand(name):
    return name is not None and (name.startswith("hand_") or name.startswith(FINGERS))


def sample_image(image, uv):
    w, h = image.size
    x = min(w - 1, int((uv[0] % 1.0) * w))
    y = min(h - 1, int((uv[1] % 1.0) * h))
    return tuple(c / 255.0 for c in image.getpixel((x, y)))


def colour(hex_value):
    return tuple(((hex_value >> shift) & 255) / 255.0 for shift in (16, 8, 0))


def is_linen(c):
    _, s, v = colorsys.rgb_to_hsv(*c)
    return v > 0.42 and s < 0.40


def bind_transforms(model, primitive):
    """Transforms a mesh vertex into the bind space of the first joint that moves it."""
    skin = model.doc["skins"][primitive["_skin"]]
    if "inverseBindMatrices" not in skin:
        return None
    g = model.globals()
    matrices = []
    for node, inverse in zip(skin["joints"], model.accessor(skin["inverseBindMatrices"])):
        position, rotation = g[node]
        ir = matrix_rotation(inverse)
        ip = tuple(inverse[12:15])
        d = qrot(rotation, ip)
        matrices.append(((position[0] + d[0], position[1] + d[1], position[2] + d[2]), normalize(qmul(rotation, ir))))
    return matrices


def select_triangles(model, name, primitive, part):
    attrs = primitive["attributes"]
    for required in ("POSITION", "NORMAL"):
        if required not in attrs:
            fail(model.path, f"mesh '{name}' is missing {required}.")
    positions = model.accessor(attrs["POSITION"])
    if "indices" in primitive:
        flat = [row[0] for row in model.accessor(primitive["indices"])]
    else:
        flat = list(range(len(positions)))
    if len(flat) % 3:
        fail(model.path, f"mesh '{name}' has an incomplete triangle.")
    if any(i < 0 or i >= len(positions) for i in flat):
        fail(model.path, f"mesh '{name}' has an index outside its vertices.")
    triangles = [tuple(flat[i:i + 3]) for i in range(0, len(flat), 3)]
    if part != "head":
        return triangles
    # Keep the head, neck and upper chest so the open neck of the blouse shows skin.
    keep = [
        pos[1] >= 1.50 or (pos[1] >= 1.30 and abs(pos[0]) <= 0.17)
        for pos in positions
    ]
    return [t for t in triangles if all(keep[v] for v in t)]


class Surface:
    def __init__(self):
        self.vertices = []
        self.indices = []
        self.lookup = {}

    def add(self, vertex):
        key = tuple(round(x, 5) for x in vertex)
        if key not in self.lookup:
            self.lookup[key] = len(self.vertices)
            self.vertices.append(tuple(vertex))
        return self.lookup[key]


def add_model(surface, model, skeleton, wanted):
    g = model.globals()
    found = set()
    for name in model.names:
        if name not in skeleton:
            fail(model.path, f"bone '{name}' is missing from the base character skeleton.")
        p = g[model.joints[model.bone[name]]][0]
        if math.dist(p, skeleton[name]["source"]) > 0.002:
            fail(model.path, f"bone '{name}' has a different rest position from the base character.")
    for name, primitive in model.primitives():
        part = wanted(name)
        weights = model.vertex_weights(primitive)
        if part is None:
            continue
        found.add(part)
        attrs = primitive["attributes"]
        triangles = select_triangles(model, name, primitive, part)
        positions = model.accessor(attrs["POSITION"])
        normals = model.accessor(attrs["NORMAL"])
        uvs = model.accessor(attrs["TEXCOORD_0"]) if "TEXCOORD_0" in attrs else None
        image, factor = model.image(primitive.get("material")) if part not in ("hair", "brows", "lashes") else (None, (0.0, 0.0, 0.0))
        if image is not None and uvs is None:
            fail(model.path, f"mesh '{name}' has a colour texture but no TEXCOORD_0.")
        binds = bind_transforms(model, primitive)
        skin = model.doc["skins"][primitive["_skin"]]
        local_joints = model.accessor(attrs["JOINTS_0"])

        def point(v):
            p = tuple(positions[v])
            n = tuple(normals[v])
            if binds is not None:
                k = max(range(4), key=lambda i: weights[v][1][i])
                bp, br = binds[local_joints[v][k]]
                rp = qrot(br, p)
                p = (bp[0] + rp[0], bp[1] + rp[1], bp[2] + rp[2])
                n = qrot(br, n)
            return p, n

        points = {}
        for v in sorted({v for t in triangles for v in t}):
            points[v] = point(v)

        def tex(uv):
            if image is None:
                return factor
            c = sample_image(image, uv)
            return tuple(c[i] * factor[i] for i in range(3))

        for triangle in triangles:
            centre = None
            if uvs is not None:
                centre = tuple(sum(uvs[v][k] for v in triangle) / 3.0 for k in range(2))
            c = tex(centre) if centre is not None else factor
            material = PLAIN
            fixed = c
            sampled = False
            hand = sum(
                1 for v in triangle
                if sum(w for n, w in zip(*weights[v]) if is_hand(n)) >= 0.5
            )
            if part in ("head",):
                material = SKIN
                # Keep the lips of the source face as a darker skin colour.
                if image is not None and c[0] > 0.25 and c[1] < c[0] * 0.56 and c[2] > c[1] * 0.75:
                    material = PLAIN
                    fixed = colour(0xB86F5B)
            elif part == "hair":
                material = HAIR
            elif part in ("brows", "lashes"):
                fixed = colour(0x3B2618)
            elif part == "eyes":
                sampled = image is not None
                fixed = colour(0xEFE4C9) if image is None else c
            elif part.startswith("Female_Peasant"):
                arm = part == "Female_Peasant_Arms"
                foot = part == "Female_Peasant_Feet"
                if arm and (hand >= 2 or (c[0] < 0.42 and sum(abs(points[v][0][0]) for v in triangle) / 3 > 0.50)):
                    material = SKIN
                elif foot:
                    fixed = colour(0x4A3020)
                elif is_linen(c):
                    material = LINEN
                elif part == "Female_Peasant_Legs":
                    material = CLOAK
                else:
                    material = DRESS

            output = []
            for v in triangle:
                p, n = points[v]
                vc = tex(uvs[v]) if sampled else fixed
                if material != PLAIN:
                    vc = (0.0, 0.0, 0.0)
                names, ws = weights[v]
                js = [float(skeleton[n]["index"]) if n is not None else 0.0 for n in names]
                vertex = (*mirrored_point(p), *mirrored_point(n), *vc, material, *js, *ws)
                output.append(vertex)
            # Mirroring X reverses the direction of each triangle.
            for vertex in (output[0], output[2], output[1]):
                surface.indices.append(surface.add(vertex))
    missing = set(wanted.parts) - found
    if missing:
        fail(model.path, "missing mesh parts: " + ", ".join(sorted(missing)) + ".")


class Parts:
    def __init__(self, mapping):
        self.mapping = mapping
        self.parts = list(mapping.values())

    def __call__(self, name):
        for key, part in self.mapping.items():
            if name == key or name.startswith(key + ".") or (key == "F_Hair" and name.startswith("F_Hair")):
                return part
        return None


def ordered_bones(base):
    order = []
    seen = set()

    def visit(name):
        if name in seen:
            return
        seen.add(name)
        attached = base.bone_attached(name)
        if attached is not None:
            visit(attached)
        order.append(name)

    for name in base.names:
        visit(name)
    return order


def animation_sampler(model, animation):
    tracks = []
    duration = 0.0
    for channel in animation["channels"]:
        target = channel["target"]
        sampler = animation["samplers"][channel["sampler"]]
        interpolation = sampler.get("interpolation", "LINEAR")
        if interpolation not in ("LINEAR", "STEP"):
            fail(model.path, f"clip '{animation.get('name')}' uses unsupported interpolation {interpolation}.")
        times = [row[0] for row in model.accessor(sampler["input"])]
        values = model.accessor(sampler["output"])
        if not times or len(times) != len(values):
            fail(model.path, f"clip '{animation.get('name')}' has inconsistent key frames.")
        duration = max(duration, times[-1])
        tracks.append((target.get("node"), target["path"], times, values, interpolation))

    def at(time):
        changes = {}
        for node, path, times, values, interpolation in tracks:
            if node is None or path == "weights":
                continue
            k = bisect.bisect_right(times, time) - 1
            if k < 0:
                value = values[0]
            elif k >= len(times) - 1 or interpolation == "STEP":
                value = values[k]
            else:
                u = (time - times[k]) / (times[k + 1] - times[k])
                if path == "rotation":
                    value = blend(values[k], values[k + 1], u)
                else:
                    value = tuple(a + (b - a) * u for a, b in zip(values[k], values[k + 1]))
            changes.setdefault(node, {})[path] = value
        return changes

    return at, duration


def fit_pelvis(clips, order, bones):
    """Fits the pelvis to our planted feet and keeps the movement within each clip."""
    index = {name: i for i, name in enumerate(order)}
    rest = [tuple(bones[i * 3:i * 3 + 3]) for i in range(len(order))]
    frame = len(order) * 4 + 3
    pelvis = index["pelvis"]
    for clip in clips.values():
        data = clip["data"]
        starts = [f * frame for f in range(clip["frames"])]
        p = len(order) * 4
        mean_z = sum(data[k + p + 2] for k in starts) / len(starts)
        lifts = []
        for k in starts:
            data[k + p + 2] -= mean_z
            centre = [rest[pelvis][c] + data[k + p + c] for c in range(3)]
            q = tuple(data[k + pelvis * 4:k + pelvis * 4 + 4])
            side_lifts = []
            for side in ("l", "r"):
                thigh, calf, foot = (index[f"{n}_{side}"] for n in ("thigh", "calf", "foot"))
                d = qrot(q, tuple(rest[thigh][c] - rest[pelvis][c] for c in range(3)))
                hip = [centre[c] + d[c] for c in range(3)]
                length = math.dist(rest[thigh], rest[calf]) + math.dist(rest[calf], rest[foot])
                horizontal = math.hypot(hip[0] - rest[foot][0], hip[2] - rest[foot][2])
                reach = length - 0.006
                wanted = rest[foot][1] + math.sqrt(max(0.0, reach * reach - horizontal * horizontal))
                side_lifts.append(wanted - hip[1])
            lifts.append(min(side_lifts))
        # Use the median so the clips keep their vertical movement.
        lift = sorted(lifts)[len(lifts) // 2]
        for k in starts:
            data[k + p + 1] += lift


def convert_clips(anim, order, skeleton, scale, floor):
    rest = anim.globals()
    clips = {}
    available = {a.get("name"): a for a in anim.doc.get("animations", [])}
    ratio = skeleton["pelvis"]["source"][1] / rest[anim.joints[anim.bone["pelvis"]]][0][1]
    for key, name in CLIPS:
        if name not in available:
            fail(anim.path, f"missing animation clip '{name}'.")
        at, duration = animation_sampler(anim, available[name])
        if duration <= 0:
            fail(anim.path, f"clip '{name}' has no duration.")
        count = max(1, int(round(duration * FPS)))
        data = []
        left_foot = []
        previous = [None] * len(order)
        for f in range(count):
            g = anim.globals(at(duration * f / count))
            deltas = {}
            for name_bone in order:
                if name_bone not in anim.bone:
                    fail(anim.path, f"missing bone '{name_bone}'.")
                node = anim.joints[anim.bone[name_bone]]
                deltas[name_bone] = mirrored_rotation(normalize(qmul(g[node][1], qinv(rest[node][1]))))
            # Root motion is off: the game places and turns the character.
            deltas["root"] = IDENTITY
            for i, name_bone in enumerate(order):
                attached = skeleton[name_bone]["attached"]
                upper = deltas[attached] if attached is not None else IDENTITY
                local = normalize(qmul(qinv(upper), deltas[name_bone]))
                # Toes stay flat with the planted foot.
                if name_bone.startswith("ball_"):
                    local = IDENTITY
                    deltas[name_bone] = upper
                if previous[i] is not None and sum(a * b for a, b in zip(previous[i], local)) < 0:
                    local = tuple(-x for x in local)
                previous[i] = local
                data.extend(local)
            pelvis = anim.joints[anim.bone["pelvis"]]
            root = anim.joints[anim.bone["root"]]
            # Remove the root translation from the pelvis as well.
            diff = [
                (g[pelvis][0][k] - rest[pelvis][0][k]) - (g[root][0][k] - rest[root][0][k])
                for k in range(3)
            ]
            data.extend(x * ratio * scale for x in mirrored_point(diff))
            left_foot.append(g[anim.joints[anim.bone["foot_l"]]][0])
        clips[key] = {"frames": count, "seconds": duration, "data": data, "left_foot": left_foot}
    return clips


def walk_alignment(clip):
    """Finds the clip phase where the left foot starts to swing forward."""
    feet = clip["left_foot"]
    z = [p[2] for p in feet]
    mean = sum(z) / len(z)
    # The left foot is furthest back at the start of its forward swing.
    # Fit the first harmonic to find that point smoothly.
    c = sum((v - mean) * math.cos(math.tau * i / len(z)) for i, v in enumerate(z))
    s = sum((v - mean) * math.sin(math.tau * i / len(z)) for i, v in enumerate(z))
    # z = mean + A cos(t - phi); the minimum is phi + pi.
    return (math.atan2(s, c) / math.tau + 0.5) % 1.0


def convert(base_path, outfit_path, anim_path, read_external=None):
    base = Model(base_path, read_external)
    outfit = Model(outfit_path, read_external)
    anim = Model(anim_path, read_external)
    order = ordered_bones(base)
    if order[0] != "root":
        fail(base.path, "the first bone of the skeleton must be 'root'.")
    g = base.globals()
    skeleton = {}
    for i, name in enumerate(order):
        node = base.joints[base.bone[name]]
        skeleton[name] = {
            "index": i,
            "source": g[node][0],
            "attached": base.bone_attached(name),
        }
    for name in order:
        if name not in anim.bone:
            fail(anim.path, f"missing bone '{name}'.")

    surface = Surface()
    add_model(surface, base, skeleton, Parts({
        "F_Human_Body": "head",
        "F_Eyes": "eyes",
        "F_Eyebrows": "brows",
        "F_Eyelashes": "lashes",
        "F_Hair": "hair",
    }))
    pieces = ["Female_Peasant_Arms", "Female_Peasant_Body", "Female_Peasant_Feet", "Female_Peasant_Legs"]
    add_model(surface, outfit, skeleton, Parts({name: name for name in pieces}))

    floor = min(v[1] for v in surface.vertices)
    top = max(v[1] for v in surface.vertices)
    if top <= floor:
        fail(base.path, "model has no height.")
    scale = HEIGHT / (top - floor)

    def transform(p):
        return (p[0] * scale, (p[1] - floor) * scale, p[2] * scale)

    vertices = []
    for v in surface.vertices:
        n = v[3:6]
        length = math.sqrt(sum(x * x for x in n)) or 1.0
        vertices.extend((*transform(v[0:3]), *(x / length for x in n), *v[6:]))

    bones = []
    attached = []
    for name in order:
        b = skeleton[name]
        bones.extend(transform(mirrored_point(b["source"])))
        attached.append(skeleton[b["attached"]]["index"] if b["attached"] is not None else -1)

    # Centre the feet under the body on the forward axis: the ankles define the depth of the body.
    ankle_z = skeleton["foot_l"]["source"][2] * scale
    vertices = [
        x - ankle_z if i % 18 == 2 else x
        for i, x in enumerate(vertices)
    ]
    bones = [x - ankle_z if i % 3 == 2 else x for i, x in enumerate(bones)]

    clips = convert_clips(anim, order, skeleton, scale, floor)
    fit_pelvis(clips, order, bones)
    lines = [
        "// Generated from Quaternius Standard assets by tools/convert_model.py. Do not edit by hand.",
        "namespace rules.brenna_model_data",
        "",
        f"pub const BONES: u64 = {len(order)}",
        "// Position, normal, colour, material, four bone indices and four bone weights.",
        "pub const STRIDE: u64 = 18",
    ]

    def array(name, kind, values, comment=None, per_line=None):
        if comment:
            lines.append("// " + comment)
        lines.append(f"pub const {name}: [{kind}; {len(values)}] = [")
        size = per_line or 18
        for i in range(0, len(values), size):
            row = values[i:i + size]
            lines.append("    " + ", ".join(fmt(v) if kind == "f32" else str(int(v)) for v in row) + ",")
        lines.append("]")
        lines.append("")

    for label, name in [
        ("PELVIS", "pelvis"), ("HEAD", "Head"), ("SPINE", "spine_01"),
        ("LEFT_THIGH", "thigh_l"), ("LEFT_CALF", "calf_l"), ("LEFT_FOOT", "foot_l"),
        ("RIGHT_THIGH", "thigh_r"), ("RIGHT_CALF", "calf_r"), ("RIGHT_FOOT", "foot_r"),
    ]:
        lines.append(f"pub const {label}: u64 = {skeleton[name]['index']}")
    lines.append("")
    lines.append("// Bones in order: " + ", ".join(order))
    array("ATTACHED_TO", "i32", attached, "Each bone comes after the bone it attaches to; -1 marks the root.")
    array("REST", "f32", bones, "Rest position of each bone in metres, for a character 1.65 m tall.", 9)

    upper = []
    feet = []
    for name in order:
        chain = []
        current = name
        while current is not None:
            chain.append(current)
            current = skeleton[current]["attached"]
        upper.append(1 if "spine_01" in chain else 0)
        feet.append(1 if any(n.startswith("foot_") for n in chain) else 0)
    array("UPPER_BODY", "u8", upper, "1 for the bones that the talk clip moves.", 24)
    lines.pop()
    array("FOOT_CHAIN", "u8", feet, "1 for each foot and the toe bones attached to it.", 24)

    array("VERTICES", "f32", vertices)
    array("INDICES", "u32", surface.indices, per_line=24)

    left = clips["WALK"]["left_foot"]
    for key, _ in CLIPS:
        clip = clips[key]
        lines.append(f"pub const {key}_FRAMES: u64 = {clip['frames']}")
        lines.append(f"pub const {key}_SECONDS: f32 = {fmt(clip['seconds'])}")
        array(key, "f32", clip["data"], "Each frame holds one local rotation (x, y, z, w) per bone, then the pelvis offset (x, y, z).", 16)
    lines.append("// Phase of Walk_Loop where the left foot starts its forward swing.")
    lines.append(f"pub const WALK_LEFT_SWING: f32 = {fmt(walk_alignment(clips['WALK'])) if left else '0.0'}")
    lines.append("")
    return "\n".join(lines)


def fmt(value):
    s = f"{value:.5f}".rstrip("0")
    if s in ("-0.", ""):
        return "0.0"
    if s.endswith("."):
        return s + "0"
    return s


def verify(path):
    path = Path(path)
    if not path.is_file():
        fail(path, "input file is missing.")
    return path.read_bytes()


def main(argv=None):
    parser = argparse.ArgumentParser(description="Convert pinned Quaternius models into rules/brenna_model_data.blood.")
    parser.add_argument("input", type=Path, help="Folder with the unpacked Standard zips.")
    parser.add_argument("--check", action="store_true", help="Fail if the generated file differs from a new conversion.")
    parser.add_argument("--output", type=Path, default=OUT, help="Generated Blood file.")
    args = parser.parse_args(argv)
    source = args.input.resolve()

    def read_checked(path):
        path = Path(path).resolve()
        try:
            rel = path.relative_to(source).as_posix()
        except ValueError:
            fail(path, "input file is outside the input folder.")
        if rel not in PINS:
            fail(path, "input file has no pinned sha256.")
        data = verify(path)
        actual = hashlib.sha256(data).hexdigest()
        if actual != PINS[rel]:
            fail(path, f"sha256 mismatch: expected {PINS[rel]}, got {actual}.")
        return data

    try:
        for rel in PINS:
            read_checked(source / rel)
        content = convert(source / BASE, source / OUTFIT, source / ANIM, read_checked)
        if args.check:
            if not args.output.is_file():
                print(f"Missing generated file: {args.output}", file=sys.stderr)
                return 1
            if args.output.read_bytes() != content.encode("utf-8"):
                print(f"{args.output} is out of date. Run 'python3 tools/convert_model.py <input>' to regenerate it.", file=sys.stderr)
                return 1
            print(f"ok: {args.output} is up to date")
            return 0
        args.output.write_bytes(content.encode("utf-8"))
        print(f"Wrote {args.output}")
        return 0
    except ConvertError as e:
        print(str(e), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
