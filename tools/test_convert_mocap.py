#!/usr/bin/env python3
"""Pure unit tests for CMU -> 16-bone mapping, retargeting and flip fixing."""

import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import convert_mocap as cm


def synthetic_cmu_joints():
    """Minimal 31-joint CMU hierarchy with realistic T-pose arms and splayed legs."""
    spec = [
        ("Hips", -1, (0.0, 0.0, 0.0), None),
        ("LHipJoint", 0, (0.0, 0.0, 0.0), None),
        ("LeftUpLeg", 1, (1.5, -1.6, 0.9), None),
        ("LeftLeg", 2, (2.2, -6.1, 0.0), None),
        ("LeftFoot", 3, (2.6, -7.2, 0.0), None),
        ("LeftToeBase", 4, (0.17, -0.46, 2.42), (0.0, 0.0, 1.2)),
        ("RHipJoint", 0, (0.0, 0.0, 0.0), None),
        ("RightUpLeg", 6, (-1.5, -1.6, 0.9), None),
        ("RightLeg", 7, (-2.2, -6.1, 0.0), None),
        ("RightFoot", 8, (-2.6, -7.2, 0.0), None),
        ("RightToeBase", 9, (-0.17, -0.46, 2.42), (0.0, 0.0, 1.2)),
        ("LowerBack", 0, (0.0, 0.0, 0.0), None),
        ("Spine", 11, (0.0, 2.2, 0.0), None),
        ("Spine1", 12, (0.0, 2.2, 0.0), None),
        ("Neck", 13, (0.0, 0.0, 0.0), None),
        ("Neck1", 14, (0.0, 1.7, 0.0), None),
        ("Head", 15, (0.0, 1.7, 0.0), (0.0, 1.8, 0.0)),
        ("LeftShoulder", 13, (0.0, 0.0, 0.0), None),
        ("LeftArm", 17, (3.6, 1.0, 0.0), None),
        ("LeftForeArm", 18, (5.2, 0.0, 0.0), None),
        ("LeftHand", 19, (3.4, 0.0, 0.0), None),
        ("LeftFingerBase", 20, (0.0, 0.0, 0.0), None),
        ("LeftHandIndex1", 21, (0.6, 0.0, 0.0), (0.5, 0.0, 0.0)),
        ("LThumb", 20, (0.0, 0.0, 0.0), (0.5, 0.0, 0.5)),
        ("RightShoulder", 13, (0.0, 0.0, 0.0), None),
        ("RightArm", 24, (-3.6, 1.0, 0.0), None),
        ("RightForeArm", 25, (-5.2, 0.0, 0.0), None),
        ("RightHand", 26, (-3.4, 0.0, 0.0), None),
        ("RightFingerBase", 27, (0.0, 0.0, 0.0), None),
        ("RightHandIndex1", 28, (-0.6, 0.0, 0.0), (-0.5, 0.0, 0.0)),
        ("RThumb", 27, (0.0, 0.0, 0.0), (-0.5, 0.0, 0.5)),
    ]
    joints = []
    for name, parent, offset, end_site in spec:
        joints.append({
            "name": name,
            "parent": parent,
            "offset": offset,
            "channels": [],
            "ch_start": 0,
            "end_site": end_site,
        })
    return joints


class TestMapping(unittest.TestCase):
    def test_merged_chest_and_head_equal_combined_rotations(self):
        joints = synthetic_cmu_joints()
        by_name = {j["name"]: i for i, j in enumerate(joints)}
        local_rot = [cm.m_id() for _ in joints]

        r_lb = cm.rx(0.2)
        r_sp = cm.ry(-0.3)
        r_sp1 = cm.rz(0.15)
        local_rot[by_name["LowerBack"]] = r_lb
        local_rot[by_name["Spine"]] = r_sp
        local_rot[by_name["Spine1"]] = r_sp1

        r_nk = cm.ry(0.25)
        r_nk1 = cm.rx(-0.1)
        r_hd = cm.rz(0.05)
        local_rot[by_name["Neck"]] = r_nk
        local_rot[by_name["Neck1"]] = r_nk1
        local_rot[by_name["Head"]] = r_hd

        mapped = cm.map_local_rotations(joints, local_rot)
        expected_chest = cm.m_mul(cm.m_mul(r_lb, r_sp), r_sp1)
        expected_head = cm.m_mul(cm.m_mul(r_nk, r_nk1), r_hd)

        self.assertAlmostEqual(cm.rot_angle(mapped[2], expected_chest), 0.0, places=6)
        self.assertAlmostEqual(cm.rot_angle(mapped[3], expected_head), 0.0, places=6)

    def test_dropped_joints_fold_into_next_kept_bone(self):
        joints = synthetic_cmu_joints()
        by_name = {j["name"]: i for i, j in enumerate(joints)}
        local_rot = [cm.m_id() for _ in joints]

        # Rotate only the dropped joints (clavicles and hip connectors)
        r_lsh = cm.rz(-0.35)
        r_rsh = cm.rx(0.25)
        r_lhip = cm.ry(0.4)
        r_rhip = cm.rz(-0.2)
        local_rot[by_name["LeftShoulder"]] = r_lsh
        local_rot[by_name["RightShoulder"]] = r_rsh
        local_rot[by_name["LHipJoint"]] = r_lhip
        local_rot[by_name["RHipJoint"]] = r_rhip

        mapped = cm.map_local_rotations(joints, local_rot)
        self.assertAlmostEqual(cm.rot_angle(mapped[4], r_lsh), 0.0, places=6)
        self.assertAlmostEqual(cm.rot_angle(mapped[7], r_rsh), 0.0, places=6)
        self.assertAlmostEqual(cm.rot_angle(mapped[10], r_lhip), 0.0, places=6)
        self.assertAlmostEqual(cm.rot_angle(mapped[13], r_rhip), 0.0, places=6)


class TestRetarget(unittest.TestCase):
    def test_cmu_standing_rest_pose_maps_to_our_rest_pose(self):
        joints = synthetic_cmu_joints()
        B = cm.build_rest_alignments(joints)
        # In a CMU standing rest pose, every kept bone's world orientation in our mirrored frame
        # equals B[b]^T so that every limb points straight down (-Y) and feet point forward (+Z).
        cmu_world_ours = [cm.m_T(B[b]) for b in range(16)]
        mapped_cmu_local = [cm.m_id()] * 16
        for b in range(1, 16):
            p = cm.PARENTS[b]
            R_loc_ours = cm.m_mul(cm.m_T(cmu_world_ours[p]), cmu_world_ours[b])
            mapped_cmu_local[b] = cm.mirror_mat(R_loc_ours)

        retargeted = cm.retarget_local_rotations(mapped_cmu_local, B, remove_root_yaw=True)
        for b in range(1, 16):
            self.assertAlmostEqual(
                cm.rot_angle(retargeted[b], cm.m_id()),
                0.0,
                places=6,
                msg=f"Bone {cm.BONE_NAMES[b]} should be identity in rest pose",
            )

    def test_limb_rotation_maps_to_same_world_direction(self):
        joints = synthetic_cmu_joints()
        B = cm.build_rest_alignments(joints)
        # Start from CMU standing rest pose, then swing LeftArm forward by 45 deg (pointing along +Z and -Y)
        # and bend LeftLeg (knee) back by 60 deg (pointing along -Z and -Y).
        cmu_world_ours = [cm.m_T(B[b]) for b in range(16)]
        swing_arm = cm.rx(-math.radians(45.0))  # moves -Y toward +Z
        bend_knee = cm.rx(math.radians(60.0))   # moves -Y toward -Z
        cmu_world_ours[4] = cm.m_mul(swing_arm, cmu_world_ours[4])
        cmu_world_ours[5] = cm.m_mul(swing_arm, cmu_world_ours[5])
        cmu_world_ours[6] = cm.m_mul(swing_arm, cmu_world_ours[6])
        cmu_world_ours[11] = cm.m_mul(bend_knee, cmu_world_ours[11])
        cmu_world_ours[12] = cm.m_mul(bend_knee, cmu_world_ours[12])

        mapped_cmu_local = [cm.m_id()] * 16
        for b in range(1, 16):
            p = cm.PARENTS[b]
            mapped_cmu_local[b] = cm.mirror_mat(cm.m_mul(cm.m_T(cmu_world_ours[p]), cmu_world_ours[b]))

        retargeted = cm.retarget_local_rotations(mapped_cmu_local, B, remove_root_yaw=True)
        eulers = [cm.mat_to_euler_yxz(retargeted[b]) for b in range(16)]
        _, w_rot = cm.solve_reference_fk(eulers)

        arm_dir = cm.m_vec(w_rot[4], (0.0, -1.0, 0.0))
        expected_arm = cm.m_vec(swing_arm, (0.0, -1.0, 0.0))
        for a, e in zip(arm_dir, expected_arm):
            self.assertAlmostEqual(a, e, places=5)

        shin_dir = cm.m_vec(w_rot[11], (0.0, -1.0, 0.0))
        expected_shin = cm.m_vec(bend_knee, (0.0, -1.0, 0.0))
        for a, e in zip(shin_dir, expected_shin):
            self.assertAlmostEqual(a, e, places=5)


class TestFlipFix(unittest.TestCase):
    def test_flip_fix_resolves_equivalent_branch_jump(self):
        # Frame 0: (0.2, 0.1, -0.1)
        # Frame 1: equivalent Euler branch (pi - 0.25, 0.12 + pi -> wrapped, -0.12 + pi -> wrapped)
        f0 = [(0.0, 0.0, 0.0)] * 16
        f1 = [(0.0, 0.0, 0.0)] * 16
        f0[4] = (0.2, 0.1, -0.1)
        f1[4] = (cm.wrap_pi(math.pi - 0.25), cm.wrap_pi(0.12 + math.pi), cm.wrap_pi(-0.12 + math.pi))

        fixed = cm.fix_euler_flips([f0, f1])
        p, y, r = fixed[1][4]
        self.assertAlmostEqual(p, 0.25, places=6)
        self.assertAlmostEqual(y, 0.12, places=6)
        self.assertAlmostEqual(r, -0.12, places=6)


class TestFourierFit(unittest.TestCase):
    def test_known_sine_is_recovered(self):
        n = 34

        def signal(phase):
            a = 2.0 * math.pi * phase
            return 0.3 + 0.4 * math.cos(a) - 0.2 * math.sin(a)

        frames = [[signal(i / n)] for i in range(n)]
        fit = cm.fit_curves(frames)
        self.assertEqual(fit["k"], 1)
        coeff = fit["curves"][0]
        for actual, expected in zip(coeff, [0.3, 0.4, -0.2]):
            self.assertAlmostEqual(actual, expected, places=4)
        for phase in (0.0, 0.125, 0.61, 1.0):
            self.assertAlmostEqual(cm.evaluate(coeff, phase), signal(phase), places=4)
        self.assertLess(fit["errors"][0], 0.00002)

    def test_error_falls_as_harmonics_are_added(self):
        n = 48
        values = [
            math.sin(2.0 * math.pi * i / n)
            + 0.3 * math.cos(4.0 * math.pi * i / n)
            + 0.15 * math.sin(6.0 * math.pi * i / n)
            for i in range(n)
        ]
        frames = [[v] for v in values]
        coeff = cm.fourier(values, 3)
        errors = [cm.fit_errors(frames, [coeff[:1 + 2 * k]])[0] for k in range(4)]
        for k in range(3):
            self.assertLess(errors[k + 1], errors[k])
        self.assertLess(errors[3], 0.000001)
        self.assertEqual(cm.fit_curves(frames)["k"], 3)



    def test_action_clips_spec_and_codegen(self):
        names = [spec[0] for spec in cm.ACTION_CLIPS]
        self.assertEqual(names, ["sit", "drink", "wipe", "serve", "talk_explain", "talk_directions"])
        dummy = {
            "name": "sit",
            "source": "143_18",
            "fps": 30,
            "frames": 2,
            "is_loop": False,
            "eulers": [[(0.0, 0.0, 0.0)] * 16, [(0.1, 0.0, 0.0)] * 16],
            "hips_offsets": [(0.0, 0.0, 0.0), (0.0, -0.05, 0.0)],
        }
        code = cm.generate_clips_blood([dummy])
        self.assertIn("namespace rules.motion_clips_data", code)
        self.assertIn("pub const SIT_FRAMES: u64 = 2", code)
        self.assertIn("pub const SIT: [f32; 102] = [", code)


if __name__ == "__main__":
    unittest.main()
