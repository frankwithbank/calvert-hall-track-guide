#!/usr/bin/env python3
"""Surgically add/replace only carioca + rollFoot clips in hmrig/motions.json.

Does not regenerate or rewrite any other motion.
"""
from __future__ import annotations

import json
from pathlib import Path

STAND_Y = 0.073
BALL_R = 0.035


def merge(*dicts):
    out = {}
    for d in dicts:
        for k, v in d.items():
            if k in out and isinstance(out[k], dict) and isinstance(v, dict):
                out[k] = {**out[k], **v}
            else:
                out[k] = v
    return out


def spine(flex=0, rot=0, side=0):
    n = 5
    df, dr, ds = flex / n, rot / n, side / n
    return {f"spine_{i:02d}": {"flexion": df, "rotation": dr, "side_bend": ds} for i in range(1, 6)}


def arms_guard(swing=0.0):
    # Arms out for balance; tiny opposite swing, never across midline.
    return {
        "upper_arm_r": {"flexion": 6 + 8 * swing, "abduction": 42, "rotation": -6, "horizontal": 0},
        "upper_arm_l": {"flexion": 6 - 8 * swing, "abduction": 42, "rotation": -6, "horizontal": 0},
        "forearm_r": {"flexion": 22},
        "forearm_l": {"flexion": 22},
        "radius_r": {"supination": -80},
        "radius_l": {"supination": -80},
        "shoulder_r": {"elevation": 0},
        "shoulder_l": {"elevation": 0},
    }


def carioca_key(
    t,
    x,
    hip_yaw,
    r_abd,
    l_abd,
    r_flex,
    l_flex,
    r_rot,
    l_rot,
    label,
    swing=0.0,
    r_shin=None,
    l_shin=None,
):
    # Face the camera (+Z). Travel on X. Hips yaw; shoulders counter-yaw and stay square.
    # Slight forward lean only (pelvis flexion 4).
    rs = r_shin if r_shin is not None else (12 if r_flex > 30 else 6)
    ls = l_shin if l_shin is not None else (12 if l_flex > 30 else 6)
    angles = merge(
        spine(flex=2, rot=-hip_yaw * 0.75, side=0),
        {
            "root": {"flexion": 0, "side_bend": 0, "rotation": 0},
            "pelvis": {"flexion": 4, "rotation": hip_yaw, "side_bend": 0},
            "thigh_r": {"flexion": r_flex, "abduction": r_abd, "rotation": r_rot},
            "shin_r": {"flexion": rs},
            "thigh_l": {"flexion": l_flex, "abduction": l_abd, "rotation": l_rot},
            "shin_l": {"flexion": ls},
            "foot_r": {"dorsiflexion": 2, "inversion": 0},
            "foot_l": {"dorsiflexion": 2, "inversion": 0},
            "toes_r": {"extension": 0},
            "toes_l": {"extension": 0},
        },
        arms_guard(swing),
    )
    return {
        "t": round(t, 3),
        "label": label,
        "rootTranslation": [round(x, 4), STAND_Y, 0.0],
        "angles": angles,
        "stance": True,
    }


def build_carioca():
    # Front-facing lateral travel: open → cross front → open → cross behind → reverse.
    # Cross-front: trail high-flex + adduct. Cross-behind: trail low-flex/extension + adduct + external rot.
    keys = [
        carioca_key(0.00, -0.22, 10, 26, 8, 12, 10, 4, 0, "Lead steps out", 0.2),
        carioca_key(0.14, -0.10, 22, 10, -26, 16, 58, 8, -18, "Trail crosses in front", 0.5, l_shin=18),
        carioca_key(0.28, 0.02, 10, 28, 8, 12, 10, 4, 0, "Lead steps out", 0.0),
        # Behind: trail barely flexed, adducted past lead, foot tucked back.
        carioca_key(0.42, 0.14, -20, 8, -30, 10, 8, 10, 28, "Trail crosses behind", -0.4, l_shin=22),
        carioca_key(0.56, 0.24, 10, 26, 8, 12, 10, 4, 0, "Lead steps out", 0.2),
        carioca_key(0.70, 0.12, -22, -26, 10, 58, 16, -18, 8, "Cross front return", -0.5, r_shin=18),
        carioca_key(0.84, 0.00, -10, 8, 28, 10, 12, 0, 4, "Lead steps out", 0.0),
        carioca_key(0.94, -0.12, 20, -30, 8, 8, 10, 28, 10, "Cross behind return", 0.4, r_shin=22),
        carioca_key(1.00, -0.22, 10, 26, 8, 12, 10, 4, 0, "Cycle", 0.2),
    ]
    dur = 3.0
    for k in keys:
        k["t"] = round(k["t"] * dur, 3)
    return {
        "loop": True,
        "duration": dur,
        "view": "front",
        "contact": "feetDual",
        "muscles": {
            "drives": ["hip_abductors", "adductors", "hip_rotators"],
            "assists": ["obliques"],
        },
        "keys": keys,
    }


def roll_key(t_frac, ball_local_z, foot_df, toes, knee, label):
    # Weight on left. Right foot rides a ball attached in foot_r local space.
    # Keyframe prop [lx, ly, lz] is a local offset; player keeps y on the floor.
    angles = merge(
        spine(flex=4, rot=0, side=0),
        {
            "root": {"flexion": 0, "side_bend": 0, "rotation": 0},
            "pelvis": {"flexion": 2, "rotation": 0, "side_bend": 0},
            "thigh_l": {"flexion": 6, "abduction": 6, "rotation": 0},
            "shin_l": {"flexion": 6},
            "foot_l": {"dorsiflexion": 2, "inversion": 0},
            "toes_l": {"extension": 0},
            # Rolling leg: knee soft, foot tipped onto the ball under the arch.
            "thigh_r": {"flexion": 22, "abduction": 10, "rotation": 4},
            "shin_r": {"flexion": knee},
            "foot_r": {"dorsiflexion": foot_df, "inversion": 8},
            "toes_r": {"extension": toes},
            "upper_arm_r": {"flexion": 4, "abduction": 10, "rotation": 0, "horizontal": 0},
            "upper_arm_l": {"flexion": 4, "abduction": 10, "rotation": 0, "horizontal": 0},
            "forearm_r": {"flexion": 14},
            "forearm_l": {"flexion": 14},
            "radius_r": {"supination": -80},
            "radius_l": {"supination": -80},
        },
    )
    return {
        "t": t_frac,
        "label": label,
        "rootTranslation": [0.0, STAND_Y, 0.0],
        "angles": angles,
        "stance": True,
        # Local to foot_r: slight medial, ball radius height handled by player, z slides heel→toe.
        "props": {"ball": [0.02, BALL_R, ball_local_z]},
    }


def build_roll_foot():
    # Heel → mid → toes → mid → heel under the right arch (attach=foot_r).
    keys = [
        roll_key(0.00, -0.04, 16, -10, 34, "Roll toward the heel"),
        roll_key(0.25, 0.0, 4, 0, 30, "Through the arch"),
        roll_key(0.50, 0.05, -14, 14, 28, "Roll forward to the toes"),
        roll_key(0.75, 0.0, 4, 0, 30, "Through the arch"),
        roll_key(1.00, -0.04, 16, -10, 34, "Back to the heel"),
    ]
    dur = 2.8
    for k in keys:
        k["t"] = round(k["t"] * dur, 3)
    return {
        "loop": True,
        "duration": dur,
        "view": "foot",
        "contact": "plantLeft",
        "props": [
            {
                "id": "ball",
                "kind": "sphere",
                "radius": BALL_R,
                "color": "#9a6b42",
                "attach": "foot_r",
            }
        ],
        "muscles": {
            "drives": ["foot_muscles"],
            "assists": ["calves"],
        },
        "keys": keys,
    }


def main():
    root = Path(__file__).resolve().parents[1]
    path = root / "hmrig" / "motions.json"
    data = json.loads(path.read_text())
    before = set(data)
    data["carioca"] = build_carioca()
    data["rollFoot"] = build_roll_foot()
    path.write_text(json.dumps(data, separators=(",", ":")))
    after = set(data)
    print(f"Updated {path}")
    print(f"clips: {len(before)} -> {len(after)} (added {sorted(after - before)})")
    print("carioca keys", len(data["carioca"]["keys"]), "view", data["carioca"]["view"])
    print("rollFoot keys", len(data["rollFoot"]["keys"]), "view", data["rollFoot"]["view"])


if __name__ == "__main__":
    main()
