#!/usr/bin/env python3
"""Downloads pinned CMU BVH motion capture clips and writes rules/gait_curves_data.blood."""

import argparse
import hashlib
import math
import os
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "rules" / "gait_curves_data.blood"
TEST_OUT = ROOT / "rules" / "gait_source_tests.blood"
CLIPS_OUT = ROOT / "rules" / "motion_clips_data.blood"

# Adding a harmonic is worth its cost when it lowers the largest joint-angle error by at least 1 degree.
MIN_GAIN = math.pi / 180.0

COMMIT = "09a07f54f3bbb58797325f009282d0b2048a2871"
RAW_BASE = f"https://raw.githubusercontent.com/una-dinosauria/cmu-mocap/{COMMIT}/data"

# Pinned clips: (clip_name, source_id, rel_path, sha256, start_30fps, end_30fps, is_walk)
# 140_06 "Idle" drops its hips after ~2.1 s; idle uses the calm standing stretch before that.
CLIPS = [
    (
        "walk",
        "137_29",
        "137/137_29.bvh",
        "8888d4e7d60ddea63a595ca7e54ac9c3f71772d70d6cec8237f0451695024bfa",
        154,
        188,
        True,
    ),
    (
        "slow_walk",
        "91_10",
        "091/91_10.bvh",
        "ed74f3531857f24e9b8e4010d08e975d6e476ed87459c021d1ab82cf839f738a",
        563,
        615,
        True,
    ),
    (
        "run",
        "139_10",
        "139/139_10.bvh",
        "6662bd2269da1e8416d5df1852a3b30146229db4afc4fb38110c8d61629aed05",
        160,
        171,
        True,
    ),
    # 144_33 walks back and forth; frames [798..835) are one stride of a straight stretch.
    (
        "woman_walk",
        "144_33",
        "144/144_33.bvh",
        "a3a0617536b8eedfaac3cdd23b34539c1488f77b1fc7bf9d6375752550e9cae9",
        798,
        835,
        True,
    ),
    (
        "idle",
        "140_06",
        "140/140_06.bvh",
        "a4035318459ac8313c822fa8b6fbfc9fb873308a052ea410a67b26c679b16407",
        2,
        50,
        False,
    ),
]

# JogThrough replaces Run only when Run does not loop cleanly.
RUN_ALTERNATIVE = (
    "run",
    "104_01",
    "104/104_01.bvh",
    "8820a57680c074514431d068d0c649d1f012405fdca7eb3a9313a32ac9699b46",
    25,
    47,
    True,
)

# rules/characters.blood: measured speeds are metres per second for these statures.

# Inn action clips stored as 30 fps frame data in rules/motion_clips_data.blood.
# Each entry: (name, source_id, rel_path, sha256, start_30fps, end_30fps_exclusive, is_loop)
ACTION_CLIPS = [
    (
        "sit",
        "143_18",
        "143/143_18.bvh",
        "1b55e3b6fe9254c14acc5cc53cd6e8ede16d21682029c4ccf56d374d612f508f",
        15,
        90,
        False,
    ),
    (
        "drink",
        "137_26",
        "137/137_26.bvh",
        "c18c0f8277a2a5ad162593e018a83c5d57158c0b77438292f7abe90f3ce8a500",
        198,
        306,
        False,
    ),
    (
        "wipe",
        "143_26",
        "143/143_26.bvh",
        "8f4c4e0e412e1d67a641e6ad18b27616eee9cb50418afeb0609c3910fff4bc57",
        22,
        138,
        False,
    ),
    (
        "serve",
        "80_27",
        "080/80_27.bvh",
        "6032e645b6dc5b7339293be220549fbffb72dde4eff116119b199ef7f5c8229c",
        24,
        102,
        False,
    ),
    (
        "talk_explain",
        "18_08",
        "018/18_08.bvh",
        "b57e6ba15cf2bde4e6e4233da53425dde6d91952fb2bff17a89c5fce18a1a0ce",
        295,
        350,
        True,
    ),
    (
        "talk_directions",
        "139_25",
        "139/139_25.bvh",
        "913edf36c461c7011afe42e190b4884ead885b1ceb7fb461aa4f63272039fad7",
        36,
        156,
        False,
    ),
]

REFERENCE_HEIGHT = 1.573
MAN_STATURE = 1.75
WOMAN_STATURE = 1.65

TARGET_FPS = 30
SOURCE_FPS = 120
DECIMATE = SOURCE_FPS // TARGET_FPS

# Our 16-bone humanoid skeleton (rules/skeleton.blood).
PARENTS = [-1, 0, 1, 2, 2, 4, 5, 2, 7, 8, 1, 10, 11, 1, 13, 14]
BONE_NAMES = [
    "root", "hips", "chest", "head",
    "left_upper_arm", "left_forearm", "left_hand",
    "right_upper_arm", "right_forearm", "right_hand",
    "left_thigh", "left_shin", "left_foot",
    "right_thigh", "right_shin", "right_foot",
]

# CMU joint chains merged or folded into each of our 16 bones.
# Dropped joints (LHipJoint, RHipJoint, LeftShoulder, RightShoulder) are folded into the next kept bone.
# Leaf joints (fingers, thumbs, toes) are dropped.
BONE_CHAINS = [
    [],                                  # 0: root (in-place)
    ["Hips"],                            # 1: hips
    ["LowerBack", "Spine", "Spine1"],    # 2: chest (merged)
    ["Neck", "Neck1", "Head"],           # 3: head (merged)
    ["LeftShoulder", "LeftArm"],         # 4: left_upper_arm (clavicle folded)
    ["LeftForeArm"],                     # 5: left_forearm
    ["LeftHand"],                        # 6: left_hand
    ["RightShoulder", "RightArm"],       # 7: right_upper_arm (clavicle folded)
    ["RightForeArm"],                    # 8: right_forearm
    ["RightHand"],                       # 9: right_hand
    ["LHipJoint", "LeftUpLeg"],          # 10: left_thigh (hip connector folded)
    ["LeftLeg"],                         # 11: left_shin
    ["LeftFoot"],                        # 12: left_foot
    ["RHipJoint", "RightUpLeg"],         # 13: right_thigh (hip connector folded)
    ["RightLeg"],                        # 14: right_shin
    ["RightFoot"],                       # 15: right_foot
]

# Reference body constants from rules/character_surface.blood (stature scale 1).
HIP_Y = 0.67
BELT_Y = 0.69
BODY_TOP = 1.33
SHOULDER_X = 0.175
SHOULDER_Y = 1.27
HIP_X = 0.070
UPPER_ARM_LENGTH = 0.29
FOREARM_LENGTH = 0.28
THIGH_LENGTH = 0.29
SHIN_LENGTH = 0.29

M_MIRROR = ((-1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0))


def v_add(a, b):
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def v_sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def v_mul(a, s):
    return (a[0] * s, a[1] * s, a[2] * s)


def v_dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def v_cross(a, b):
    return (
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    )


def v_len(a):
    return math.sqrt(v_dot(a, a))


def v_norm(a):
    l = v_len(a)
    return (a[0] / l, a[1] / l, a[2] / l) if l > 1e-9 else (0.0, 0.0, 0.0)


def m_id():
    return ((1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0))


def m_T(A):
    return (
        (A[0][0], A[1][0], A[2][0]),
        (A[0][1], A[1][1], A[2][1]),
        (A[0][2], A[1][2], A[2][2]),
    )


def m_mul(A, B):
    return tuple(
        tuple(A[r][0] * B[0][c] + A[r][1] * B[1][c] + A[r][2] * B[2][c] for c in range(3))
        for r in range(3)
    )


def m_vec(A, v):
    return (
        A[0][0] * v[0] + A[0][1] * v[1] + A[0][2] * v[2],
        A[1][0] * v[0] + A[1][1] * v[1] + A[1][2] * v[2],
        A[2][0] * v[0] + A[2][1] * v[1] + A[2][2] * v[2],
    )


def rx(a):
    c, s = math.cos(a), math.sin(a)
    return ((1.0, 0.0, 0.0), (0.0, c, -s), (0.0, s, c))


def ry(a):
    c, s = math.cos(a), math.sin(a)
    return ((c, 0.0, s), (0.0, 1.0, 0.0), (-s, 0.0, c))


def rz(a):
    c, s = math.cos(a), math.sin(a)
    return ((c, -s, 0.0), (s, c, 0.0), (0.0, 0.0, 1.0))


def mirror_vec(v):
    return (-v[0], v[1], v[2])


def mirror_mat(R):
    return m_mul(m_mul(M_MIRROR, R), M_MIRROR)


def rot_between(u, v):
    """Shortest-arc 3x3 rotation matrix mapping unit vector u to unit vector v."""
    u = v_norm(u)
    v = v_norm(v)
    c = v_dot(u, v)
    if c > 1.0 - 1e-9:
        return m_id()
    if c < -1.0 + 1e-9:
        ax = v_cross(u, (0.0, 0.0, 1.0))
        if v_len(ax) < 1e-6:
            ax = v_cross(u, (1.0, 0.0, 0.0))
        x, y, z = v_norm(ax)
        return (
            (2 * x * x - 1, 2 * x * y, 2 * x * z),
            (2 * x * y, 2 * y * y - 1, 2 * y * z),
            (2 * x * z, 2 * y * z, 2 * z * z - 1),
        )
    ax = v_cross(u, v)
    s2 = v_dot(ax, ax)
    vx, vy, vz = ax
    K = ((0.0, -vz, vy), (vz, 0.0, -vx), (-vy, vx, 0.0))
    K2 = m_mul(K, K)
    f = (1.0 - c) / s2
    I = m_id()
    return tuple(
        tuple(I[r][col] + K[r][col] + K2[r][col] * f for col in range(3))
        for r in range(3)
    )


def basis_from_forward_up(fwd, up_hint):
    """Orthonormal basis (right, up, forward) with forward = norm(fwd)."""
    f = v_norm(fwd)
    r = v_norm(v_cross(up_hint, f))
    u = v_cross(f, r)
    return ((r[0], u[0], f[0]), (r[1], u[1], f[1]), (r[2], u[2], f[2]))


def euler_to_mat_yxz(pitch, yaw, roll):
    """Matches rules/skeleton.blood solve: Ry(yaw) * Rx(pitch) * Rz(roll)."""
    return m_mul(m_mul(ry(yaw), rx(pitch)), rz(roll))


def mat_to_euler_yxz(R):
    """Decomposes R = Ry(yaw) * Rx(pitch) * Rz(roll) into (pitch, yaw, roll)."""
    fx, fy, fz = R[0][2], R[1][2], R[2][2]
    ry_v, uy_v = R[1][0], R[1][1]
    rx_v, rz_v = R[0][0], R[2][0]
    h = math.hypot(fx, fz)
    pitch = math.atan2(-fy, h)
    if h > 1e-5:
        yaw = math.atan2(fx, fz)
        roll = math.atan2(ry_v, uy_v)
    else:
        yaw = math.atan2(-rz_v, rx_v)
        roll = 0.0
    return (pitch, yaw, roll)


def rot_angle(R1, R2):
    """Geodesic angle in radians between two 3x3 rotation matrices."""
    tr = sum(R1[r][c] * R2[r][c] for r in range(3) for c in range(3))
    return math.acos(max(-1.0, min(1.0, (tr - 1.0) * 0.5)))


def wrap_pi(a):
    return (a + math.pi) % (2.0 * math.pi) - math.pi


def cache_dir():
    override = os.environ.get("MOCAP_CACHE_DIR")
    if override:
        return Path(override)
    xdg = os.environ.get("XDG_CACHE_HOME")
    base = Path(xdg) if xdg else Path.home() / ".cache"
    return base / "tales-forge-3d" / "cmu-mocap" / COMMIT


def fetch_bvh(rel_path: str, expected_sha256: str) -> str:
    """Downloads a pinned BVH file (or reuses a hash-verified cache entry)."""
    cdir = cache_dir()
    name = Path(rel_path).name
    cached = cdir / f"{expected_sha256[:16]}_{name}"
    if cached.is_file():
        data = cached.read_bytes()
        got = hashlib.sha256(data).hexdigest()
        if got == expected_sha256:
            return data.decode("utf-8")
        raise ValueError(f"Cached {cached} hash mismatch: expected {expected_sha256}, got {got}")

    url = f"{RAW_BASE}/{rel_path}"
    with urllib.request.urlopen(url, timeout=60) as resp:
        data = resp.read()
    got = hashlib.sha256(data).hexdigest()
    if got != expected_sha256:
        raise ValueError(f"Hash mismatch for {url}: expected {expected_sha256}, got {got}")
    cdir.mkdir(parents=True, exist_ok=True)
    cached.write_bytes(data)
    return data.decode("utf-8")


def parse_bvh(text: str):
    """Parses a BVH file into (joints, frame_time, frames)."""
    lines = text.splitlines()
    joints = []
    stack = []
    i = 0
    ch_offset = 0
    while i < len(lines):
        toks = lines[i].strip().split()
        if not toks:
            i += 1
            continue
        if toks[0] == "MOTION":
            i += 1
            break
        if toks[0] in ("ROOT", "JOINT"):
            parent = stack[-1] if stack else -1
            idx = len(joints)
            joints.append({
                "name": toks[1],
                "parent": parent,
                "offset": (0.0, 0.0, 0.0),
                "channels": [],
                "ch_start": ch_offset,
                "end_site": None,
            })
            stack.append(idx)
        elif toks[0] == "End":
            stack.append(-2)
        elif toks[0] == "OFFSET":
            off = (float(toks[1]), float(toks[2]), float(toks[3]))
            if stack[-1] == -2:
                joints[stack[-2]]["end_site"] = off
            else:
                joints[stack[-1]]["offset"] = off
        elif toks[0] == "CHANNELS":
            n = int(toks[1])
            joints[stack[-1]]["channels"] = toks[2 : 2 + n]
            ch_offset += n
        elif toks[0] == "}":
            stack.pop()
        i += 1

    n_frames = int(lines[i].split(":")[1].strip())
    frame_time = float(lines[i + 1].split(":")[1].strip())
    frames = []
    for line in lines[i + 2 :]:
        s = line.strip()
        if s:
            frames.append([float(x) for x in s.split()])
    if len(frames) != n_frames:
        raise ValueError(f"Expected {n_frames} frames, parsed {len(frames)}")
    return joints, frame_time, frames


def eval_bvh_frame(joints, frame_vals):
    """Computes world positions, world rotations and local rotations of all BVH joints."""
    world_pos = []
    world_rot = []
    local_rot = []
    for j in joints:
        p = j["parent"]
        ch = j["channels"]
        vals = frame_vals[j["ch_start"] : j["ch_start"] + len(ch)]
        tx, ty, tz = j["offset"]
        R_loc = m_id()
        for cname, val in zip(ch, vals):
            if cname == "Xposition":
                tx = val
            elif cname == "Yposition":
                ty = val
            elif cname == "Zposition":
                tz = val
            elif cname == "Xrotation":
                R_loc = m_mul(R_loc, rx(math.radians(val)))
            elif cname == "Yrotation":
                R_loc = m_mul(R_loc, ry(math.radians(val)))
            elif cname == "Zrotation":
                R_loc = m_mul(R_loc, rz(math.radians(val)))
        local_rot.append(R_loc)
        if p < 0:
            world_pos.append((tx, ty, tz))
            world_rot.append(R_loc)
        else:
            wp = v_add(world_pos[p], m_vec(world_rot[p], (tx, ty, tz)))
            wr = m_mul(world_rot[p], R_loc)
            world_pos.append(wp)
            world_rot.append(wr)
    return world_pos, world_rot, local_rot


def map_local_rotations(joints, local_rot):
    """Maps CMU's 31 local rotations to our 16 bones by merging chains and folding dropped joints."""
    by_name = {j["name"]: i for i, j in enumerate(joints)}
    mapped = [m_id()] * 16
    for b in range(1, 16):
        R = m_id()
        for cname in BONE_CHAINS[b]:
            R = m_mul(R, local_rot[by_name[cname]])
        mapped[b] = R
    return mapped


def build_rest_alignments(joints):
    """Builds per-bone alignment matrices B[b] mapping our rest basis to CMU's mirrored rest basis."""
    by_name = {j["name"]: i for i, j in enumerate(joints)}
    rest_pos = []
    for j in joints:
        p = j["parent"]
        bp = rest_pos[p] if p >= 0 else (0.0, 0.0, 0.0)
        rest_pos.append(v_add(bp, j["offset"]))

    def dir_between(a, b):
        return v_norm(mirror_vec(v_sub(rest_pos[by_name[b]], rest_pos[by_name[a]])))

    B = [m_id()] * 16
    B[1] = m_id()
    B[2] = rot_between((0.0, 1.0, 0.0), dir_between("Hips", "Spine1"))
    head_top = v_add(rest_pos[by_name["Head"]], joints[by_name["Head"]]["end_site"])
    B[3] = rot_between((0.0, 1.0, 0.0), v_norm(mirror_vec(v_sub(head_top, rest_pos[by_name["Spine1"]]))))
    B[4] = rot_between((0.0, -1.0, 0.0), dir_between("LeftArm", "LeftForeArm"))
    B[5] = rot_between((0.0, -1.0, 0.0), dir_between("LeftForeArm", "LeftHand"))
    B[6] = rot_between((0.0, -1.0, 0.0), dir_between("LeftHand", "LeftHandIndex1"))
    B[7] = rot_between((0.0, -1.0, 0.0), dir_between("RightArm", "RightForeArm"))
    B[8] = rot_between((0.0, -1.0, 0.0), dir_between("RightForeArm", "RightHand"))
    B[9] = rot_between((0.0, -1.0, 0.0), dir_between("RightHand", "RightHandIndex1"))
    B[10] = rot_between((0.0, -1.0, 0.0), dir_between("LeftUpLeg", "LeftLeg"))
    B[11] = rot_between((0.0, -1.0, 0.0), dir_between("LeftLeg", "LeftFoot"))
    l_shin_up = v_mul(dir_between("LeftLeg", "LeftFoot"), -1.0)
    B[12] = basis_from_forward_up(dir_between("LeftFoot", "LeftToeBase"), l_shin_up)
    B[13] = rot_between((0.0, -1.0, 0.0), dir_between("RightUpLeg", "RightLeg"))
    B[14] = rot_between((0.0, -1.0, 0.0), dir_between("RightLeg", "RightFoot"))
    r_shin_up = v_mul(dir_between("RightLeg", "RightFoot"), -1.0)
    B[15] = basis_from_forward_up(dir_between("RightFoot", "RightToeBase"), r_shin_up)
    return B


def retarget_local_rotations(mapped_cmu_local, B, remove_root_yaw: bool = True):
    """Mirrors mapped CMU local rotations into our frame, removes root yaw if requested, and retargets onto our rest pose."""
    # Reconstruct mapped CMU world rotations in our mirrored coordinate system.
    cmu_world_ours = [m_id()] * 16
    for b in range(1, 16):
        p = PARENTS[b]
        R_loc_ours = mirror_mat(mapped_cmu_local[b])
        cmu_world_ours[b] = m_mul(cmu_world_ours[p], R_loc_ours)

    R_unyaw = m_id()
    if remove_root_yaw:
        R_h = cmu_world_ours[1]
        heading = math.atan2(R_h[0][2], R_h[2][2])
        R_unyaw = ry(-heading)

    ours_world = [m_id()] * 16
    for b in range(1, 16):
        ours_world[b] = m_mul(m_mul(R_unyaw, cmu_world_ours[b]), B[b])

    ours_local = [m_id()] * 16
    for b in range(1, 16):
        p = PARENTS[b]
        ours_local[b] = m_mul(m_T(ours_world[p]), ours_world[b])
    return ours_local


def fix_euler_flips(frames_eulers):
    """Makes each bone's Euler (pitch, yaw, roll) continuous from frame to frame without changing its 3D rotation."""
    if not frames_eulers:
        return []
    out = [list(frames_eulers[0])]
    for f in range(1, len(frames_eulers)):
        prev = out[-1]
        cur = []
        for b in range(16):
            p, y, r = frames_eulers[f][b]
            pp, py, pr = prev[b]
            # Two equivalent YXZ Euler representations of the same rotation matrix:
            #   (p, y, r) and (pi - p, y + pi, r + pi), each with 2*pi wraps.
            candidates = [
                (p, y, r),
                (wrap_pi(math.pi - p), wrap_pi(y + math.pi), wrap_pi(r + math.pi)),
            ]
            best = candidates[0]
            best_cost = 1e9
            for cp, cy, cr in candidates:
                # Keep angles in [-pi, pi] as required by rules.skeleton.put
                cost = abs(cp - pp) + abs(cy - py) + abs(cr - pr)
                if cost < best_cost:
                    best_cost = cost
                    best = (cp, cy, cr)
            cur.append(best)
        out.append(cur)
    return out


def clamp_joint_limits(eulers):
    """Matches rules/skeleton.blood put limits (knees bend back only: [0, 2.7])."""
    out = list(eulers)
    for shin in (11, 14):
        p, y, r = out[shin]
        out[shin] = (max(0.0, min(2.7, p)), y, r)
    return out


def solve_reference_fk(eulers, hips_offset=(0.0, 0.0, 0.0)):
    """Exact replica of rules/skeleton.blood solve at stature scale 1, build_width 1, limb_size 1."""
    rest = [
        (0.0, 0.0, 0.0),
        (0.0, HIP_Y, 0.0),
        (0.0, BELT_Y - HIP_Y, 0.0),
        (0.0, BODY_TOP - BELT_Y, 0.0),
        (-SHOULDER_X, SHOULDER_Y - BELT_Y, 0.0),
        (0.0, -UPPER_ARM_LENGTH, 0.0),
        (0.0, -FOREARM_LENGTH, 0.0),
        (SHOULDER_X, SHOULDER_Y - BELT_Y, 0.0),
        (0.0, -UPPER_ARM_LENGTH, 0.0),
        (0.0, -FOREARM_LENGTH, 0.0),
        (-HIP_X, 0.0, 0.0),
        (0.0, -THIGH_LENGTH, 0.0),
        (0.0, -SHIN_LENGTH, 0.0),
        (HIP_X, 0.0, 0.0),
        (0.0, -THIGH_LENGTH, 0.0),
        (0.0, -SHIN_LENGTH, 0.0),
    ]
    w_pos = []
    w_rot = []
    for i in range(16):
        p, y, r = eulers[i]
        R_loc = euler_to_mat_yxz(p, y, r)
        ox, oy, oz = rest[i]
        if i == 1:
            ox += hips_offset[0]
            oy += hips_offset[1]
            oz += hips_offset[2]
        par = PARENTS[i]
        if par < 0:
            w_pos.append((ox, oy, oz))
            w_rot.append(R_loc)
        else:
            w_pos.append(v_add(w_pos[par], m_vec(w_rot[par], (ox, oy, oz))))
            w_rot.append(m_mul(w_rot[par], R_loc))
    return w_pos, w_rot


def reference_lowest_boot_y(w_pos, w_rot):
    """Lowest Y of the standard non-skirt boot box at scale 1 (rules/characters.blood)."""
    cx, cy, cz = 0.0, -0.04, 0.035
    hx, hy, hz = 0.055, 0.05, 0.11
    min_y = 1e9
    for bone in (12, 15):
        pos = w_pos[bone]
        R = w_rot[bone]
        for sx in (-1.0, 1.0):
            for sy in (-1.0, 1.0):
                for sz in (-1.0, 1.0):
                    wp = v_add(pos, m_vec(R, (cx + sx * hx, cy + sy * hy, cz + sz * hz)))
                    if wp[1] < min_y:
                        min_y = wp[1]
    return min_y


def world_rotations(local):
    world = [local[0]]
    for b in range(1, 16):
        world.append(m_mul(world[PARENTS[b]], local[b]))
    return world


def positions(local):
    return solve_reference_fk([mat_to_euler_yxz(m) for m in local])[0]


def upright_walk(local):
    """Removes sideways tilt and places each walking foot under its hip."""
    local = list(local)
    for b in (1, 2, 3):
        w = world_rotations(local)
        # Keep the turn around the vertical axis; the shoulders and the eyes stay level.
        heading = ry(math.atan2(w[b][0][2], w[b][2][2]))
        local[b] = m_mul(m_T(w[PARENTS[b]]), heading)

    for thigh, side in ((10, -1.0), (13, 1.0)):
        shin, foot = thigh + 1, thigh + 2
        p = positions(local)
        w = world_rotations(local)
        v = v_sub(p[foot], p[thigh])
        ratio = (side * HIP_X - p[thigh][0]) / math.hypot(v[0], v[1])
        turn = math.asin(max(-1.0, min(1.0, ratio))) - math.atan2(v[0], -v[1])
        local[thigh] = m_mul(m_T(w[1]), m_mul(rz(turn), w[thigh]))
        # Keep heel-to-toe pitch, with the boot facing forward and level across its width.
        pitch, _, _ = mat_to_euler_yxz(w[foot])
        w = world_rotations(local)
        local[foot] = m_mul(m_T(w[shin]), rx(pitch))
    return local


def relaxed_walk_arms(local, name="walk"):
    """Swings both arms equally against the legs and keeps the hands beside the body."""
    local = list(local)
    p = positions(local)
    legs = []
    for thigh in (10, 13):
        v = v_sub(p[thigh + 2], p[thigh])
        legs.append(math.atan2(v[2], -v[1]))
    # The runner pumps bent arms; the woman swings her softer arms beside her skirt.
    gain, elbow, outward = 0.35, 8.0, 0.0
    if name == "run":
        gain, elbow, outward = 0.70, 75.0, 5.0
    elif name == "woman_walk":
        gain, elbow, outward = 0.30, 18.0, 16.0
    # Forward angle of the left arm. The right arm mirrors this angle.
    swing = -gain * (legs[0] - legs[1])
    chest_inv = m_T(world_rotations(local)[2])
    for upper, sign in ((4, 1.0), (7, -1.0)):
        forward = sign * swing
        arm = rx(-forward)
        if outward:
            arm = m_mul(rz(-sign * math.radians(outward)), arm)
        local[upper] = m_mul(chest_inv, arm)
        # A small elbow bend keeps the walking hand low.
        local[upper + 1] = rx(-math.radians(elbow) - 0.2 * max(0.0, forward))
        local[upper + 2] = m_id()
    return local


def lean_run(local, lean):
    """Leans the whole running body forward by turning the hips and keeps the head level and forward."""
    local = list(local)
    local[1] = m_mul(rx(lean), local[1])
    local[3] = m_T(world_rotations(local)[2])
    return local


def run_contacts(joints, frames, sampled_src, scale_to_ref):
    """Returns the clearance of each captured running foot above its lowest point in the clip."""
    by_name = {j["name"]: i for i, j in enumerate(joints)}
    markers = [("LeftFoot", "LeftToeBase"), ("RightFoot", "RightToeBase")]
    heights = []
    for idx in sampled_src:
        wp, _, _ = eval_bvh_frame(joints, frames[idx])
        heights.append({n: wp[by_name[n]][1] * scale_to_ref for pair in markers for n in pair})
    floor = {n: min(h[n] for h in heights) for pair in markers for n in pair}
    return [[min(h[n] - floor[n] for n in pair) for pair in markers] for h in heights]


def close_idle_loop(extended):
    """Spreads the drift from the first frame to the closing frame across the idle loop."""
    e = fix_euler_flips([[mat_to_euler_yxz(m) for m in frame] for frame in extended])
    n = len(e) - 1
    return [
        [
            euler_to_mat_yxz(*[
                e[i][b][c] - (e[n][b][c] - e[0][b][c]) * i / n
                for c in range(3)
            ])
            for b in range(16)
        ]
        for i in range(n)
    ]


def planted_idle(local, ankle_y):
    """Holds both idle feet flat at fixed, hip-width positions while the upper body moves."""
    local = list(local)
    p = positions(local)
    for thigh, side in ((10, -1.0), (13, 1.0)):
        shin, foot = thigh + 1, thigh + 2
        hip = p[thigh]
        target = (side * HIP_X, ankle_y, 0.0)
        v = v_sub(target, hip)
        d = min(v_len(v), THIGH_LENGTH + SHIN_LENGTH)
        down = v_norm(v)
        up = v_mul(down, -1.0)
        forward = v_norm(v_sub((0.0, 0.0, 1.0), v_mul(up, up[2])))
        right = v_cross(up, forward)
        middle = (
            (right[0], up[0], forward[0]),
            (right[1], up[1], forward[1]),
            (right[2], up[2], forward[2]),
        )
        # Equal thigh and shin lengths: the knee bends forward by half the shin angle.
        cosine = (d * d - THIGH_LENGTH * THIGH_LENGTH - SHIN_LENGTH * SHIN_LENGTH) / (2.0 * THIGH_LENGTH * SHIN_LENGTH)
        knee = math.acos(max(-1.0, min(1.0, cosine)))
        upper = m_mul(middle, rx(-knee / 2.0))
        lower = m_mul(middle, rx(knee / 2.0))
        local[thigh] = m_mul(m_T(world_rotations(local)[1]), upper)
        local[shin] = rx(knee)
        local[foot] = m_T(lower)
    return local


def convert_clip(name, source_id, rel_path, sha256, start_30, end_30, is_walk):
    text = fetch_bvh(rel_path, sha256)
    joints, frame_time, frames = parse_bvh(text)
    by_name = {j["name"]: i for i, j in enumerate(joints)}
    B = build_rest_alignments(joints)

    # Subject leg length in CMU units -> scale factor to our reference units (scale 1).
    cmu_leg = 0.5 * (
        v_len(joints[by_name["LeftLeg"]]["offset"])
        + v_len(joints[by_name["LeftFoot"]]["offset"])
        + v_len(joints[by_name["RightLeg"]]["offset"])
        + v_len(joints[by_name["RightFoot"]]["offset"])
    )
    scale_to_ref = (THIGH_LENGTH + SHIN_LENGTH) / cmu_leg

    # Resample 120 -> 30 fps starting at frame 1 (frame 0 is cgspeed's neutral bind frame).
    sampled_src = [1 + k * DECIMATE for k in range(start_30, end_30)]

    # Measure raw BVH max rotation-channel jump per 30fps step (before flip fix).
    raw_max_jump_deg = 0.0
    for idx in range(len(sampled_src) - 1):
        f1 = frames[sampled_src[idx]]
        f2 = frames[sampled_src[idx + 1]]
        for j in joints:
            for ci, cname in enumerate(j["channels"]):
                if "rotation" not in cname:
                    continue
                k = j["ch_start"] + ci
                d = abs(f2[k] - f1[k])
                if d > raw_max_jump_deg:
                    raw_max_jump_deg = d

    root_positions = []
    local_rot_frames = []
    for src_idx in sampled_src:
        wp, _wr, lr = eval_bvh_frame(joints, frames[src_idx])
        root_positions.append(mirror_vec(wp[0]))
        mapped = map_local_rotations(joints, lr)
        local_rot_frames.append(retarget_local_rotations(mapped, B, remove_root_yaw=True))

    lean = 0.0
    clearance = [[0.0, 0.0] for _ in sampled_src]
    swing_share = 0.5
    if name == "run":
        # A small forward lean, as in the captured running hips.
        lean = math.radians(10.0)
        clearance = run_contacts(joints, frames, sampled_src, scale_to_ref)
    if is_walk:
        local_rot_frames = [
            relaxed_walk_arms(lean_run(upright_walk(local), lean) if name == "run" else upright_walk(local), name)
            for local in local_rot_frames
        ]
    else:
        _, _, end_lr = eval_bvh_frame(joints, frames[1 + end_30 * DECIMATE])
        closing = retarget_local_rotations(map_local_rotations(joints, end_lr), B, remove_root_yaw=True)
        local_rot_frames = close_idle_loop(local_rot_frames + [closing])
        # Choose one ankle height that every frame reaches with slightly bent knees.
        reach = THIGH_LENGTH + SHIN_LENGTH - 0.003
        ankle_y = -1e9
        for local in local_rot_frames:
            p = positions(local)
            for thigh, side in ((10, -1.0), (13, 1.0)):
                hip = p[thigh]
                horizontal = math.hypot(side * HIP_X - hip[0], hip[2])
                ankle_y = max(ankle_y, hip[1] - math.sqrt(max(0.0, reach * reach - horizontal * horizontal)))
        local_rot_frames = [planted_idle(local, ankle_y) for local in local_rot_frames]

    raw_eulers = [
        clamp_joint_limits([mat_to_euler_yxz(local[b]) for b in range(16)])
        for local in local_rot_frames
    ]

    # Measure stride distance along the curved walk path (including closing step to frame end_30).
    stride_ref = 0.0
    if is_walk:
        end_wp, _, _ = eval_bvh_frame(joints, frames[1 + end_30 * DECIMATE])
        path_pts = root_positions + [mirror_vec(end_wp[0])]
        dist_cmu = sum(
            math.hypot(path_pts[i + 1][0] - path_pts[i][0], path_pts[i + 1][2] - path_pts[i][2])
            for i in range(len(path_pts) - 1)
        )
        stride_ref = dist_cmu * scale_to_ref
        if name == "woman_walk":
            dx = path_pts[-1][0] - path_pts[0][0]
            dz = path_pts[-1][2] - path_pts[0][2]
            straight = math.hypot(dx, dz)
            if straight <= 0.0:
                raise ValueError("The woman walk stretch does not move forward.")
            lateral = max(
                abs((p[0] - path_pts[0][0]) * dz - (p[2] - path_pts[0][2]) * dx) / straight
                for p in path_pts
            ) * scale_to_ref
            if lateral > 0.12:
                raise ValueError(f"The woman walk stretch is not straight: {lateral:.3f} reference units to the side.")

    fixed_eulers = fix_euler_flips(raw_eulers)

    # Compute per-frame hips vertical offset in reference units so the lowest boot rests on y = 0.
    hips_offsets = []
    for eulers in fixed_eulers:
        wp_ref, wr_ref = solve_reference_fk(eulers, (0.0, 0.0, 0.0))
        y_min = reference_lowest_boot_y(wp_ref, wr_ref)
        hips_offsets.append((0.0, -y_min, 0.0))

    if name == "run":
        # Measure how long each captured running foot stays near the floor, at the source sample rate.
        source = run_contacts(joints, frames, range(sampled_src[0], sampled_src[-1] + DECIMATE), scale_to_ref)
        stance = sum(1 for c in source for height in c if height < 0.012) / (2.0 * len(source))
        swing_share = 1.0 - stance
        # Keep the captured flight: raise the hips by the clearance of the lower source foot.
        for i, (ox, oy, oz) in enumerate(hips_offsets):
            hips_offsets[i] = (ox, oy + min(clearance[i]), oz)

    # Stats: loop seam and max inner turn (geodesic rotation angle between neighbouring frames).
    n = len(fixed_eulers)
    solved_mats = [[euler_to_mat_yxz(*e) for e in fe] for fe in fixed_eulers]
    inner_max = 0.0
    for f in range(n - 1):
        for b in range(1, 16):
            a = rot_angle(solved_mats[f][b], solved_mats[f + 1][b])
            if a > inner_max:
                inner_max = a
    seam_max = max(rot_angle(solved_mats[n - 1][b], solved_mats[0][b]) for b in range(1, 16))

    # Max per-frame Euler component turn after flip fix.
    fixed_max_euler_deg = 0.0
    for f in range(n - 1):
        for b in range(1, 16):
            for c in range(3):
                d = math.degrees(abs(fixed_eulers[f + 1][b][c] - fixed_eulers[f][b][c]))
                if d > fixed_max_euler_deg:
                    fixed_max_euler_deg = d

    return {
        "name": name,
        "source": source_id,
        "fps": TARGET_FPS,
        "frames": n,
        "stride": stride_ref,
        "eulers": fixed_eulers,
        "hips_offsets": hips_offsets,
        "swing_share": swing_share,
        "stats": {
            "raw_max_jump_deg": raw_max_jump_deg,
            "fixed_max_euler_deg": fixed_max_euler_deg,
            "inner_max_deg": math.degrees(inner_max),
            "seam_max_deg": math.degrees(seam_max),
            "stride_ref": stride_ref,
        },
    }


def fmt_f32(val: float) -> str:
    s = f"{val:.5f}"
    if s == "-0.00000":
        return "0.0"
    s = s.rstrip("0")
    if s.endswith("."):
        s += "0"
    return s


def clip_frames(clip: dict) -> list[list[float]]:
    """Returns 48 joint angles and 3 hip offsets for each corrected frame."""
    out = []
    for f in range(clip["frames"]):
        row = [float(v) for bone in clip["eulers"][f] for v in bone]
        row.extend(float(v) for v in clip["hips_offsets"][f])
        out.append(row)
    return out


def fourier(values: list[float], limit: int) -> list[float]:
    """Least-squares Fourier coefficients of evenly spaced samples over one cycle."""
    n = len(values)
    out = [math.fsum(values) / n]
    for h in range(1, limit + 1):
        angles = [2.0 * math.pi * h * i / n for i in range(n)]
        out.append(2.0 / n * math.fsum(v * math.cos(a) for v, a in zip(values, angles)))
        out.append(2.0 / n * math.fsum(v * math.sin(a) for v, a in zip(values, angles)))
    return out


def evaluate(coeff: list[float], phase: float) -> float:
    """Evaluates a constant plus cosine and sine pairs at a phase from 0 to 1."""
    v = coeff[0]
    for h in range(1, (len(coeff) - 1) // 2 + 1):
        a = 2.0 * math.pi * h * phase
        v += coeff[2 * h - 1] * math.cos(a) + coeff[2 * h] * math.sin(a)
    return v


def fit_errors(frames: list[list[float]], curves: list[list[float]]) -> list[float]:
    """Largest absolute error of each channel at the source frames."""
    n = len(frames)
    return [
        max(abs(evaluate(c, i / n) - frames[i][ch]) for i in range(n))
        for ch, c in enumerate(curves)
    ]


def fit_curves(frames: list[list[float]], measured: int | None = None) -> dict:
    """Fits every channel and chooses the smallest k whose next harmonic adds little accuracy.

    Starts at k = 1. Stops when adding one harmonic lowers the largest error
    by less than MIN_GAIN, or at the last harmonic below half the sample rate.
    """
    n = len(frames)
    channels = len(frames[0])
    measured = channels if measured is None else measured
    limit = max(1, (n - 1) // 2)
    full = [fourier([row[c] for row in frames], limit) for c in range(channels)]

    def at(k):
        return [[float(fmt_f32(v)) for v in c[:1 + 2 * k]] for c in full]

    k = 1
    curves = at(k)
    errors = fit_errors(frames, curves)
    while k < limit:
        following = at(k + 1)
        next_errors = fit_errors(frames, following)
        if max(errors[:measured]) - max(next_errors[:measured]) < MIN_GAIN:
            break
        k, curves, errors = k + 1, following, next_errors
    return {"k": k, "curves": curves, "errors": errors}


def left_swing_start(frames: list[list[float]]) -> float:
    """Phase where the left foot is farthest back and starts to swing forward."""
    z = []
    for f in frames:
        e = [f[b * 3:b * 3 + 3] for b in range(16)]
        z.append(solve_reference_fk(e, f[48:])[0][12][2])
    n = len(z)
    i = min(range(n), key=lambda j: z[j])
    a, b, c = z[(i - 1) % n], z[i], z[(i + 1) % n]
    curve = a - 2.0 * b + c
    shift = 0.5 * (a - c) / curve if curve > 0.0 else 0.0
    return ((i + max(-0.5, min(0.5, shift))) / n) % 1.0


def running_swing_begin(frames: list[list[float]]) -> float:
    """Phase where the running left foot leaves the floor, before it reaches its back point."""
    n = len(frames)
    y = []
    for f in frames:
        e = [f[b * 3:b * 3 + 3] for b in range(16)]
        pos, rot = solve_reference_fk(e, f[48:])
        y.append(min(
            pos[12][1] + m_vec(rot[12], (0.0, -0.04 + sy * 0.05, 0.035 + sz * 0.11))[1]
            for sy in (-1.0, 1.0) for sz in (-1.0, 1.0)
        ))
    back = int(round(left_swing_start(frames) * n)) % n
    # Search backward from the highest left foot near its back point to the last contact.
    i = max(((back + d) % n for d in range(-3, 4)), key=lambda j: y[j])
    contact = 0.02
    for _ in range(n):
        previous = (i - 1) % n
        if y[previous] < contact:
            return previous / n
        i = previous
    raise ValueError("The running clip has no left foot contact.")


def swing_curves(curves: list[list[float]], start: float, share: float = 0.5) -> list[list[float]]:
    """Fits the lift of each free foot from the fitted walk.

    The lift is zero when the foot leaves the floor and when it lands.
    Each row holds sine coefficients of sin(pi * h * t), t from 0 to 1.
    """
    def low(i, phase):
        v = [evaluate(c, phase) for c in curves]
        e = [v[b * 3:b * 3 + 3] for b in range(16)]
        pos, rot = solve_reference_fk(e, v[48:])
        b = 12 + 3 * i
        return max(0.0, min(
            pos[b][1] + m_vec(rot[b], (0.0, -0.04 + sy * 0.05, 0.035 + sz * 0.11))[1]
            for sy in (-1.0, 1.0) for sz in (-1.0, 1.0)
        ))

    rows = []
    count = 32
    k = (len(curves[0]) - 1) // 2
    for i in range(2):
        begin = start + 0.5 * i
        y0, y1 = low(i, begin), low(i, begin + share)
        ys = []
        for j in range(1, count):
            t = j / count
            ys.append(low(i, begin + share * t) - (y0 * (1.0 - t) + y1 * t))
        rows.append([
            2.0 / count * math.fsum(y * math.sin(math.pi * h * j / count) for j, y in enumerate(ys, 1))
            for h in range(1, k + 1)
        ])
    return rows


def generate_blood(clips: list[dict]) -> str:
    lines = [
        f"// Generated from CMU mocap ({COMMIT[:12]}) by tools/convert_mocap.py. Do not edit by hand.",
        "namespace rules.gait_curves_data",
        "",
    ]
    walk_start = next(
        float(fmt_f32(left_swing_start(clip_frames(c)))) for c in clips if c["name"] == "walk"
    )
    for clip in clips:
        name = clip["name"]
        frames = clip_frames(clip)
        # Root bone 0 is set by the game; channels 3..47 are the joint angles of bones 1..15.
        fit = fit_curves([row[3:] for row in frames], 45)
        k = fit["k"]
        curves = [[0.0] * (1 + 2 * k) for _ in range(3)] + fit["curves"]
        errors = [0.0] * 3 + fit["errors"]
        # Round the recorded bound up so every measured error stays within it.
        angle_error = math.ceil(max(errors[:48]) * 100000.0) / 100000.0
        hip_error = math.ceil(max(errors[48:]) * 100000.0) / 100000.0
        clip["fit"] = {"k": k, "angle_error": angle_error, "hip_error": hip_error}
        upper = name.upper()
        lines.extend([
            f'// CMU clip {clip["source"]}.',
            f"pub const {upper}_HARMONICS: u64 = {k}",
            f"pub const {upper}_ANGLE_ERROR: f32 = {fmt_f32(angle_error)}",
            f"pub const {upper}_HIP_ERROR: f32 = {fmt_f32(hip_error)}",
        ])
        if name == "idle":
            lines.append(f"pub const IDLE_SECONDS: f32 = {fmt_f32(clip['frames'] / clip['fps'])}")
        if name != "idle":
            stature = WOMAN_STATURE if name == "woman_walk" else MAN_STATURE
            speed = clip["stride"] * clip["fps"] / clip["frames"] * stature / REFERENCE_HEIGHT
            clip["speed"] = speed
            start = float(fmt_f32(left_swing_start(frames)))
            lines.extend([
                f"pub const {upper}_STRIDE: f32 = {fmt_f32(clip['stride'])}",
                f"// Metres per second at a stature of {stature:.2f} m.",
                f"pub const {upper}_SPEED: f32 = {fmt_f32(speed)}",
            ])
            if name == "walk":
                lines.append(f"pub const LEFT_SWING_START: f32 = {fmt_f32(start)}")
            else:
                lines.append(
                    "// Phase added to the walk phase so this clip starts the left swing with the walk.\n"
                    f"pub const {upper}_PHASE_SHIFT: f32 = {fmt_f32(start - walk_start)}"
                )
        lines.extend([
            "",
            "// Each row is one channel: 16 bones * (pitch, yaw, roll) in radians, then hips offset (x, y, z).",
            "// A row holds the constant, then the cosine and sine coefficients of harmonics 1 to k.",
            f"pub const {upper}: [f32; {51 * (1 + 2 * k)}] = [",
        ])
        for c in curves:
            lines.append("    " + ", ".join(fmt_f32(v) for v in c) + ",")
        lines.extend(["]", ""])
        if name != "idle":
            if name == "run":
                lines.extend([
                    "// Part of a stride in which one running foot is off the floor.",
                    f"pub const RUN_SWING_SHARE: f32 = {fmt_f32(clip['swing_share'])}",
                    "",
                ])
            rows = swing_curves(curves, running_swing_begin(frames) if name == "run" else start, clip["swing_share"])
            lines.extend([
                "// Free foot lift: left foot, then right foot.",
                "// Each row is h = 1..k coefficients of sin(pi * h * t) over one swing, in reference units.",
                f"pub const {'SWING' if name == 'walk' else upper + '_SWING'}: [f32; {2 * k}] = [",
            ])
            for row in rows:
                lines.append("    " + ", ".join(fmt_f32(v) for v in row) + ",")
            lines.extend(["]", ""])
    return "\n".join(lines)


def generate_test_source(clips: list[dict]) -> str:
    """Writes corrected source frames for the fit-error test only."""
    lines = [
        f"// Generated from CMU mocap ({COMMIT[:12]}) by tools/convert_mocap.py. Do not edit by hand.",
        "namespace rules.gait_source_tests",
        "",
    ]
    for clip in clips:
        lines.extend([
            f"pub fn {clip['name']}() -> Vec<f32> {{",
            "    let data: Vec<f32> = [",
        ])
        for row in clip_frames(clip):
            lines.append("        " + ", ".join(fmt_f32(v) for v in row) + ",")
        lines.extend(["    ]", "    move data", "}", ""])
    return "\n".join(lines)


def upright_directions(local):
    """Stands the directions actor upright with both feet flat, keeping the turns and arm gestures."""
    local = list(local)
    for b in (1, 2, 3):
        w = world_rotations(local)
        heading = ry(math.atan2(w[b][0][2], w[b][2][2]))
        local[b] = m_mul(m_T(w[PARENTS[b]]), heading)
    # Slightly bent knees, as in a relaxed stance.
    return planted_idle(local, HIP_Y - THIGH_LENGTH - SHIN_LENGTH + 0.005)


def convert_action_clip(name, source_id, rel_path, sha256, start_30, end_30, is_loop):
    """Converts one inn action clip to 30 fps 16-bone Euler frames with grounded hips."""
    text = fetch_bvh(rel_path, sha256)
    joints, _frame_time, frames = parse_bvh(text)
    B = build_rest_alignments(joints)

    sampled_src = [1 + k * DECIMATE for k in range(start_30, end_30)]
    local_rot_frames = []
    for src_idx in sampled_src:
        _wp, _wr, lr = eval_bvh_frame(joints, frames[src_idx])
        mapped = map_local_rotations(joints, lr)
        local_rot_frames.append(retarget_local_rotations(mapped, B, remove_root_yaw=True))

    if is_loop:
        _wp, _wr, end_lr = eval_bvh_frame(joints, frames[1 + end_30 * DECIMATE])
        closing = retarget_local_rotations(map_local_rotations(joints, end_lr), B, remove_root_yaw=True)
        local_rot_frames = close_idle_loop(local_rot_frames + [closing])

    if name == "talk_directions":
        local_rot_frames = [upright_directions(local) for local in local_rot_frames]

    eulers = [[mat_to_euler_yxz(R) for R in frame] for frame in local_rot_frames]
    eulers = [clamp_joint_limits(f) for f in eulers]
    eulers = fix_euler_flips(eulers)

    hips_offsets = []
    for f_eul in eulers:
        wp, wr = solve_reference_fk(f_eul, (0.0, 0.0, 0.0))
        low_y = reference_lowest_boot_y(wp, wr)
        hips_offsets.append((0.0, -low_y, 0.0))

    inner_max_deg = 0.0
    for i in range(len(local_rot_frames) - 1):
        for b in range(1, 16):
            d = math.degrees(rot_angle(local_rot_frames[i][b], local_rot_frames[i + 1][b]))
            if d > inner_max_deg:
                inner_max_deg = d
    seam_max_deg = 0.0
    if is_loop:
        for b in range(1, 16):
            d = math.degrees(rot_angle(local_rot_frames[-1][b], local_rot_frames[0][b]))
            if d > seam_max_deg:
                seam_max_deg = d

    return {
        "name": name,
        "source": source_id,
        "fps": TARGET_FPS,
        "frames": len(eulers),
        "is_loop": is_loop,
        "eulers": eulers,
        "hips_offsets": hips_offsets,
        "stats": {
            "inner_max_deg": inner_max_deg,
            "seam_max_deg": seam_max_deg,
        },
    }


def generate_clips_blood(action_clips: list[dict]) -> str:
    """Writes 30 fps frame data for inn action clips to rules/motion_clips_data.blood."""
    lines = [
        f"// Generated from CMU mocap ({COMMIT[:12]}) by tools/convert_mocap.py. Do not edit by hand.",
        "namespace rules.motion_clips_data",
        "",
        "pub const FLOATS_PER_FRAME: u64 = 51",
        f"pub const FPS: u32 = {TARGET_FPS}",
        "",
    ]
    for clip in action_clips:
        upper = clip["name"].upper()
        frames = clip_frames(clip)
        total = len(frames) * 51
        lines.extend([
            f'// CMU clip {clip["source"]}.',
            f"pub const {upper}_FRAMES: u64 = {len(frames)}",
            "// Each row is one frame: 16 bones * (pitch, yaw, roll) in radians, then hips offset (x, y, z).",
            f"pub const {upper}: [f32; {total}] = [",
        ])
        for row in frames:
            lines.append("    " + ", ".join(fmt_f32(v) for v in row) + ",")
        lines.extend(["]", ""])
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description="Convert pinned CMU BVH clips into rules/gait_curves_data.blood.")
    parser.add_argument("--check", action="store_true", help="Fail if rules/gait_curves_data.blood is out of date.")
    parser.add_argument("--stats", action="store_true", help="Print clip conversion statistics.")
    args = parser.parse_args()

    clips = []
    for spec in CLIPS:
        clip = convert_clip(*spec)
        if clip["name"] == "run" and clip["stats"]["seam_max_deg"] > clip["stats"]["inner_max_deg"]:
            clip = convert_clip(*RUN_ALTERNATIVE)
        clips.append(clip)
    output = generate_blood(clips)
    action_clips = [convert_action_clip(*spec) for spec in ACTION_CLIPS]
    clips_output = generate_clips_blood(action_clips)

    if args.stats:
        for c in clips:
            st = c["stats"]
            fit = c["fit"]
            print(
                f"{c['name']}: k={fit['k']}, largest angle error={math.degrees(fit['angle_error']):.3f} deg, "
                f"largest hip error={fit['hip_error']:.5f} ref"
            )
            print(
                f"{c['name']} ({c['source']}): {c['frames']} frames @ {c['fps']} fps, "
                f"stride={st['stride_ref']:.5f} ref, speed={c.get('speed', 0.0):.5f} m/s, "
                f"seam={st['seam_max_deg']:.2f} deg <= inner={st['inner_max_deg']:.2f} deg, "
                f"max_turn raw={st['raw_max_jump_deg']:.2f} deg -> fixed={st['fixed_max_euler_deg']:.2f} deg"
            )

    if args.stats:
        for c in action_clips:
            st = c["stats"]
            kind = "loop" if c["is_loop"] else "one-off"
            print(
                f"action {c['name']} ({c['source']}, {kind}): {c['frames']} frames @ {c['fps']} fps "
                f"({c['frames'] / c['fps']:.2f}s), seam={st['seam_max_deg']:.2f} deg, inner={st['inner_max_deg']:.2f} deg"
            )

    outputs = {OUT: output, TEST_OUT: generate_test_source(clips), CLIPS_OUT: clips_output}
    if args.check:
        failed = False
        for path, content in outputs.items():
            if not path.is_file():
                print(f"Missing generated file: {path}", file=sys.stderr)
                failed = True
            elif path.read_text(encoding="utf-8") != content:
                print(
                    f"{path.relative_to(ROOT)} is out of date. Run 'python3 tools/convert_mocap.py' to regenerate it.",
                    file=sys.stderr,
                )
                failed = True
            else:
                print(f"ok: {path.relative_to(ROOT)} is up to date")
        return 1 if failed else 0

    for path, content in outputs.items():
        path.write_text(content, encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
