#!/usr/bin/env python3
"""Generate hmrig/motions.json pose clips for Classic-only exercises.

Clips carry:
  view: stand | lying | lateral | quad  (camera fit hint)
  contact: feet | back | side | none    (floor pin mode)
  keys[].stance: bool                   (pin support foot when true)
"""
from __future__ import annotations

import json
import math
from pathlib import Path

STAND_Y = 0.073

M = {
    "calves": {"drives": ["calves"], "assists": ["shins"]},
    "hamstrings": {"drives": ["hamstrings"], "assists": ["calves"]},
    "glutes": {"drives": ["glutes"], "assists": ["hamstrings"]},
    "hips": {"drives": ["hip_abductors", "glutes"], "assists": ["hip_rotators"]},
    "quads": {"drives": ["quads"], "assists": ["hip_flexors"]},
    "core": {"drives": ["abs", "obliques"], "assists": ["deep_core"]},
    "shoulders": {"drives": ["shoulders"], "assists": ["traps"]},
    "full": {"drives": ["glutes", "quads"], "assists": ["calves", "shoulders"]},
}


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
    # Distribute across vertebrae so totals stay near the requested degrees.
    n = 5
    df, dr, ds = flex / n, rot / n, side / n
    return {f"spine_{i:02d}": {"flexion": df, "rotation": dr, "side_bend": ds} for i in range(1, 6)}


def pose(angles, root_t=(0.0, STAND_Y, 0.0), label="", stance=True):
    return {
        "label": label,
        "rootTranslation": [round(float(x), 4) for x in root_t],
        "angles": angles,
        "stance": stance,
    }


def clip(keys, dur, muscles, view="stand", contact="feet", loop=True):
    out_keys = []
    for t, p in keys:
        out_keys.append(
            {
                "t": round(t * dur, 3),
                "label": p.get("label", ""),
                "rootTranslation": p["rootTranslation"],
                "angles": p["angles"],
                "stance": bool(p.get("stance", True)),
            }
        )
    return {"loop": loop, "duration": dur, "muscles": muscles, "view": view, "contact": contact, "keys": out_keys}


def hang_arms():
    return {
        "upper_arm_r": {"flexion": 2, "abduction": 8, "rotation": 0, "horizontal": 0},
        "upper_arm_l": {"flexion": 2, "abduction": 8, "rotation": 0, "horizontal": 0},
        "forearm_r": {"flexion": 12},
        "forearm_l": {"flexion": 12},
        "radius_r": {"supination": -80},
        "radius_l": {"supination": -80},
    }


def sprint_arms(drive):
    """drive: +1 right knee up (left arm forward), -1 left knee up (right arm forward).
    Sagittal swing only; keep a little abduction so arms never cross the midline.
    """
    d = max(-1.0, min(1.0, drive))
    return {
        # Sagittal swing with intentional clearance off the chest midline.
        "upper_arm_r": {"flexion": 8 - 28 * d, "abduction": 22, "rotation": 12, "horizontal": 0},
        "upper_arm_l": {"flexion": 8 + 28 * d, "abduction": 22, "rotation": 12, "horizontal": 0},
        "forearm_r": {"flexion": 85},
        "forearm_l": {"flexion": 85},
        "radius_r": {"supination": -90},
        "radius_l": {"supination": -90},
    }


def guard_arms():
    """Carioca / lateral: arms out for balance, shoulders square, no torso tip."""
    return {
        "upper_arm_r": {"flexion": 8, "abduction": 38, "rotation": -8, "horizontal": 0},
        "upper_arm_l": {"flexion": 8, "abduction": 38, "rotation": -8, "horizontal": 0},
        "forearm_r": {"flexion": 18},
        "forearm_l": {"flexion": 18},
        "radius_r": {"supination": -80},
        "radius_l": {"supination": -80},
        "shoulder_r": {"elevation": 0},
        "shoulder_l": {"elevation": 0},
    }


def stand_legs(tr=5, tl=5, kr=8, kl=8, ar=3, al=3):
    return {
        "thigh_r": {"flexion": tr, "abduction": ar, "rotation": 0},
        "thigh_l": {"flexion": tl, "abduction": al, "rotation": 0},
        "shin_r": {"flexion": kr},
        "shin_l": {"flexion": kl},
        "foot_r": {"dorsiflexion": 4},
        "foot_l": {"dorsiflexion": 4},
    }


def skip_frame(r_th, r_kn, l_th, l_kn, drive, x=0.0, air=0.0, label="", stance=None):
    """Upright skip/run frame. drive for opposite arm swing. air>0 = airborne."""
    if stance is None:
        stance = air < 0.01
    a = merge(
        spine(flex=-1, rot=0),
        {"pelvis": {"flexion": -2, "rotation": 0, "side_bend": 0}},
        {
            "thigh_r": {"flexion": r_th, "abduction": 4, "rotation": 0},
            "shin_r": {"flexion": r_kn},
            "thigh_l": {"flexion": l_th, "abduction": 4, "rotation": 0},
            "shin_l": {"flexion": l_kn},
            "foot_r": {"dorsiflexion": 8 if r_kn > 40 else 2},
            "foot_l": {"dorsiflexion": 8 if l_kn > 40 else 2},
        },
        sprint_arms(drive),
    )
    return pose(a, (x, STAND_Y + air, 0), label, stance=stance)


def bskip_cycle():
    # Tall hips: knee to ~hip height (thigh ~95), extend lower leg, paw under hips.
    return [
        (0.00, skip_frame(8, 10, 8, 10, 0.0, 0.00, 0.00, "Tall hips", True)),
        (0.14, skip_frame(110, 112, 8, 10, 1.0, 0.04, 0.02, "Drive knee up", False)),
        (0.28, skip_frame(98, 8, 10, 12, 0.9, 0.09, 0.01, "Extend lower leg", True)),
        (0.42, skip_frame(26, 20, 10, 12, 0.2, 0.15, 0.00, "Paw under hips", True)),
        (0.56, skip_frame(8, 10, 110, 112, -1.0, 0.20, 0.02, "Other knee up", False)),
        (0.70, skip_frame(10, 12, 98, 8, -0.9, 0.26, 0.01, "Extend", True)),
        (0.84, skip_frame(12, 14, 28, 22, -0.2, 0.32, 0.00, "Paw under", True)),
        (1.00, skip_frame(8, 10, 8, 10, 0.0, 0.36, 0.00, "Tall hips", True)),
    ]


def askip_cycle(back=False):
    sign = -1 if back else 1
    return [
        (0.00, skip_frame(6, 8, 6, 8, 0.0, 0.00 * sign, 0.00, "Tall", True)),
        (0.20, skip_frame(100, 105, 10, 12, 1.0, 0.05 * sign, 0.02, "Knee drive", False)),
        (0.40, skip_frame(22, 28, 10, 12, 0.25, 0.12 * sign, 0.00, "Step under", True)),
        (0.60, skip_frame(10, 12, 100, 105, -1.0, 0.18 * sign, 0.02, "Other knee", False)),
        (0.80, skip_frame(10, 12, 22, 28, -0.25, 0.26 * sign, 0.00, "Step under", True)),
        (1.00, skip_frame(6, 8, 6, 8, 0.0, 0.30 * sign, 0.00, "Tall", True)),
    ]


def carioca_frame(x, pelvis_yaw, r_abd, l_abd, r_flex, l_flex, r_rot, l_rot, label):
    """Upright lateral carioca. Hips rotate; shoulders counter-rotate to stay square.
    Trail leg crosses by adducting (negative abduction) in front or behind.
    """
    # Keep the trunk plumb: hips may yaw, shoulders counter-yaw, no side lean.
    a = merge(
        spine(flex=0, rot=-pelvis_yaw * 0.7, side=0),
        {
            "root": {"flexion": 0, "side_bend": 0, "rotation": 0},
            "pelvis": {"flexion": 0, "rotation": pelvis_yaw, "side_bend": 0},
            "thigh_r": {"flexion": max(8, r_flex), "abduction": r_abd, "rotation": r_rot},
            "shin_r": {"flexion": 8 if r_flex > 35 else 5},
            "thigh_l": {"flexion": max(8, l_flex), "abduction": l_abd, "rotation": l_rot},
            "shin_l": {"flexion": 8 if l_flex > 35 else 5},
            "foot_r": {"dorsiflexion": 0},
            "foot_l": {"dorsiflexion": 0},
        },
        guard_arms(),
    )
    return pose(a, (x, STAND_Y, 0), label, stance=True)


def side_skip_frame(x, lead_right, up, label):
    if lead_right:
        r_th, r_kn, r_abd = (80, 85, 32) if up else (12, 18, 10)
        l_th, l_kn, l_abd = (35, 45, 8) if up else (12, 18, 8)
    else:
        l_th, l_kn, l_abd = (80, 85, 32) if up else (12, 18, 10)
        r_th, r_kn, r_abd = (35, 45, 8) if up else (12, 18, 8)
    arms = (
        {
            "upper_arm_r": {"flexion": 150, "abduction": 18, "rotation": 0},
            "upper_arm_l": {"flexion": 150, "abduction": 18, "rotation": 0},
            "forearm_r": {"flexion": 15},
            "forearm_l": {"flexion": 15},
            "radius_r": {"supination": -80},
            "radius_l": {"supination": -80},
        }
        if up
        else hang_arms()
    )
    a = merge(
        spine(0),
        {
            "pelvis": {"flexion": 0, "rotation": 0},
            "thigh_r": {"flexion": r_th, "abduction": r_abd, "rotation": 0},
            "shin_r": {"flexion": r_kn},
            "thigh_l": {"flexion": l_th, "abduction": l_abd, "rotation": 0},
            "shin_l": {"flexion": l_kn},
            "foot_r": {"dorsiflexion": 4},
            "foot_l": {"dorsiflexion": 4},
        },
        arms,
    )
    air = 0.08 if up else 0.0
    return pose(a, (x, STAND_Y + air, 0), label, stance=not up)


def build():
    motions = {}

    # --- Priority running drills ---
    motions["bSkip"] = clip(bskip_cycle(), 1.9, M["hamstrings"], view="stand", contact="feet")
    motions["aSkip"] = clip(askip_cycle(False), 1.7, M["quads"], view="stand", contact="feet")
    motions["aSkipBack"] = clip(askip_cycle(True), 1.8, M["quads"], view="stand", contact="feet")

    # Moving +x: right lead steps out; left trail crosses in front then behind.
    # Returning -x: left lead; right trail crosses.
    motions["carioca"] = clip(
        [
            (0.00, carioca_frame(-0.16, 6, 22, 5, 12, 10, 2, 0, "Lead steps out")),
            (0.12, carioca_frame(-0.06, 12, 12, -16, 14, 46, 4, -12, "Trail crosses in front")),
            (0.25, carioca_frame(0.04, 6, 24, 6, 12, 10, 2, 0, "Lead steps out")),
            (0.38, carioca_frame(0.12, -10, 10, -14, 10, 40, 6, 14, "Trail crosses behind")),
            (0.50, carioca_frame(0.16, 6, 22, 5, 12, 10, 2, 0, "Lead steps out")),
            (0.62, carioca_frame(0.06, -12, -16, 12, 46, 14, -12, 4, "Cross front return")),
            (0.75, carioca_frame(-0.04, -6, 6, 24, 10, 12, 0, 2, "Lead steps out")),
            (0.88, carioca_frame(-0.12, 10, -14, 10, 40, 10, 14, 6, "Cross behind return")),
            (1.00, carioca_frame(-0.16, 6, 22, 5, 12, 10, 2, 0, "Cycle")),
        ],
        3.2,
        M["hips"],
        view="lateral",
        contact="feetDual",
    )

    motions["sideSkip"] = clip(
        [
            (0.00, side_skip_frame(-0.36, True, False, "Push off")),
            (0.12, side_skip_frame(-0.24, True, True, "Lead drives out and up")),
            (0.24, side_skip_frame(-0.12, True, False, "Land light")),
            (0.36, side_skip_frame(0.00, True, True, "Skip")),
            (0.48, side_skip_frame(0.12, True, False, "Land")),
            (0.60, side_skip_frame(0.12, False, True, "Turn: lead left")),
            (0.72, side_skip_frame(0.00, False, False, "Land")),
            (0.84, side_skip_frame(-0.12, False, True, "Skip")),
            (1.00, side_skip_frame(-0.36, False, False, "Land")),
        ],
        2.4,
        M["hips"],
        view="lateral",
        contact="feet",
    )

    motions["shuffle"] = clip(
        [
            (0.00, side_skip_frame(-0.28, True, False, "Athletic stance")),
            (0.25, side_skip_frame(-0.08, True, False, "Shuffle right")),
            (0.50, side_skip_frame(0.16, True, False, "Continue")),
            (0.75, side_skip_frame(-0.04, False, False, "Shuffle left")),
            (1.00, side_skip_frame(-0.28, False, False, "Return")),
        ],
        1.8,
        M["hips"],
        view="lateral",
        contact="feetDual",
    )

    motions["highKneeWalk"] = clip(
        [
            (0.00, skip_frame(8, 10, 8, 10, 0, 0.00, 0, "Walk tall", True)),
            (0.25, skip_frame(118, 120, 10, 12, 1, 0.06, 0, "High knee", True)),
            (0.50, skip_frame(12, 14, 12, 14, 0, 0.12, 0, "Step", True)),
            (0.75, skip_frame(10, 12, 118, 120, -1, 0.18, 0, "Other high knee", True)),
            (1.00, skip_frame(8, 10, 8, 10, 0, 0.24, 0, "Step", True)),
        ],
        2.0,
        M["quads"],
        view="stand",
        contact="feet",
    )

    motions["buttKick"] = clip(
        [
            (0.00, skip_frame(6, 8, 6, 8, 0, 0.00, 0, "Tall", True)),
            (0.25, skip_frame(12, 128, 6, 8, 0.6, 0.06, 0.01, "Heel to glute", False)),
            (0.50, skip_frame(6, 8, 6, 8, 0, 0.12, 0, "Step", True)),
            (0.75, skip_frame(6, 8, 12, 128, -0.6, 0.18, 0.01, "Other heel", False)),
            (1.00, skip_frame(6, 8, 6, 8, 0, 0.24, 0, "Step", True)),
        ],
        1.4,
        M["hamstrings"],
        view="stand",
        contact="feet",
    )

    motions["bounding"] = clip(
        [
            (0.00, skip_frame(25, 45, 25, 45, 0, 0.00, 0.00, "Load", True)),
            (0.22, skip_frame(95, 85, 5, 25, 1, 0.18, 0.16, "Drive and float", False)),
            (0.45, skip_frame(35, 55, 40, 60, 0.2, 0.38, 0.00, "Land soft", True)),
            (0.68, skip_frame(5, 25, 95, 85, -1, 0.56, 0.16, "Other bound", False)),
            (0.90, skip_frame(40, 60, 35, 55, -0.2, 0.74, 0.00, "Land", True)),
            (1.00, skip_frame(25, 45, 25, 45, 0, 0.80, 0.00, "Load", True)),
        ],
        2.2,
        M["full"],
        view="stand",
        contact="feet",
    )

    motions["straightLeg"] = clip(
        [
            (0.00, skip_frame(6, 8, 6, 8, 0, 0.00, 0, "Tall soft knees", True)),
            (0.25, skip_frame(70, 5, 10, 12, 0.7, 0.10, 0.01, "Straight leg swing", False)),
            (0.50, skip_frame(10, 12, 10, 12, 0, 0.22, 0, "Contact under", True)),
            (0.75, skip_frame(10, 12, 70, 5, -0.7, 0.34, 0.01, "Other swing", False)),
            (1.00, skip_frame(6, 8, 6, 8, 0, 0.44, 0, "Contact", True)),
        ],
        1.8,
        M["hamstrings"],
        view="stand",
        contact="feet",
    )

    motions["straightPop"] = clip(
        [
            (0.00, skip_frame(8, 10, 8, 10, 0, 0.00, 0.00, "Tall", True)),
            (0.20, skip_frame(55, 6, 14, 18, 0.6, 0.08, 0.00, "Swing", True)),
            (0.40, skip_frame(18, 12, 12, 14, 0.3, 0.18, 0.10, "Pop off the ground", False)),
            (0.60, skip_frame(14, 18, 55, 6, -0.6, 0.28, 0.00, "Other swing", True)),
            (0.80, skip_frame(12, 14, 18, 12, -0.3, 0.38, 0.10, "Pop", False)),
            (1.00, skip_frame(8, 10, 8, 10, 0, 0.46, 0.00, "Tall", True)),
        ],
        1.6,
        M["calves"],
        view="stand",
        contact="feet",
    )

    motions["toySoldier"] = clip(
        [
            (0.00, skip_frame(6, 8, 6, 8, 0, 0.00, 0, "Tall", True)),
            (0.25, skip_frame(78, 5, 10, 12, 0.8, 0.06, 0, "Kick straight", True)),
            (0.50, skip_frame(6, 8, 6, 8, 0, 0.14, 0, "Step", True)),
            (0.75, skip_frame(10, 12, 78, 5, -0.8, 0.22, 0, "Other kick", True)),
            (1.00, skip_frame(6, 8, 6, 8, 0, 0.28, 0, "Step", True)),
        ],
        2.0,
        M["hamstrings"],
        view="stand",
        contact="feet",
    )

    # Quad pull / knee hug: tall, no torso collapse
    def single_leg_hold(side, mode, label):
        a = merge(spine(-1), hang_arms(), stand_legs())
        if mode == "quad":
            key_th, key_sh = ("thigh_r", "shin_r") if side == "r" else ("thigh_l", "shin_l")
            arm = "upper_arm_r" if side == "r" else "upper_arm_l"
            fa = "forearm_r" if side == "r" else "forearm_l"
            a[key_th] = {"flexion": 12, "abduction": 8, "rotation": 0}
            a[key_sh] = {"flexion": 130}
            a[arm] = {"flexion": -35, "abduction": 12, "rotation": 25}
            a[fa] = {"flexion": 55}
        else:
            key_th, key_sh = ("thigh_r", "shin_r") if side == "r" else ("thigh_l", "shin_l")
            a[key_th] = {"flexion": 105, "abduction": 10, "rotation": 0}
            a[key_sh] = {"flexion": 100}
            a["upper_arm_r"] = {"flexion": 55, "abduction": 8, "rotation": 0}
            a["upper_arm_l"] = {"flexion": 55, "abduction": 8, "rotation": 0}
            a["forearm_r"] = {"flexion": 90}
            a["forearm_l"] = {"flexion": 90}
        return pose(a, (0, STAND_Y, 0), label, True)

    motions["quadPull"] = clip(
        [(0, single_leg_hold("r", "quad", "Pull heel, stay tall")), (0.45, single_leg_hold("r", "quad", "Hold")), (0.55, single_leg_hold("l", "quad", "Switch")), (1, single_leg_hold("l", "quad", "Hold"))],
        2.6,
        M["quads"],
    )
    motions["kneeHug"] = clip(
        [(0, single_leg_hold("r", "hug", "Hug knee")), (0.45, single_leg_hold("r", "hug", "Hold")), (0.55, single_leg_hold("l", "hug", "Switch")), (1, single_leg_hold("l", "hug", "Hold"))],
        2.6,
        M["glutes"],
    )

    motions["legSwing"] = clip(
        [
            (0.0, skip_frame(6, 8, 70, 8, 0.4, 0, 0, "Swing front", True)),
            (0.5, skip_frame(6, 8, -22, 12, -0.3, 0, 0, "Swing back", True)),
            (1.0, skip_frame(6, 8, 70, 8, 0.4, 0, 0, "Swing front", True)),
        ],
        2.0,
        M["hips"],
    )

    motions["scoops"] = clip(
        [
            (0.0, skip_frame(10, 12, 10, 12, 0, 0, 0, "Tall", True)),
            (
                0.35,
                pose(
                    merge(
                        {"spine_01": {"flexion": 8}, "spine_02": {"flexion": 10}, "spine_03": {"flexion": 10}, "pelvis": {"flexion": 12}},
                        hang_arms(),
                        {
                            "thigh_r": {"flexion": 28, "abduction": 4},
                            "shin_r": {"flexion": 10},
                            "thigh_l": {"flexion": 42, "abduction": 4},
                            "shin_l": {"flexion": 8},
                            "upper_arm_r": {"flexion": -12, "abduction": 10},
                            "upper_arm_l": {"flexion": -12, "abduction": 10},
                        },
                    ),
                    (0.05, STAND_Y, 0),
                    "Scoop",
                    True,
                ),
            ),
            (0.7, skip_frame(10, 12, 10, 12, 0, 0.12, 0, "Stand tall", True)),
            (1.0, skip_frame(10, 12, 10, 12, 0, 0.18, 0, "Step", True)),
        ],
        2.4,
        M["hamstrings"],
    )

    motions["crossGrab"] = clip(
        [
            (0.0, pose(merge(spine(-1), hang_arms(), stand_legs()), (0, STAND_Y, 0), "Step tall", True)),
            (
                0.4,
                pose(
                    merge(
                        spine(-1, rot=8),
                        hang_arms(),
                        stand_legs(),
                        {
                            "thigh_r": {"flexion": 85, "abduction": 22, "rotation": -15},
                            "shin_r": {"flexion": 100},
                            "upper_arm_l": {"flexion": 55, "abduction": 15},
                            "forearm_l": {"flexion": 80},
                        },
                    ),
                    (0, STAND_Y, 0),
                    "Cradle pull",
                    True,
                ),
            ),
            (0.7, pose(merge(spine(-1), hang_arms(), stand_legs()), (0.06, STAND_Y, 0), "Switch", True)),
            (
                1.0,
                pose(
                    merge(
                        spine(-1, rot=-8),
                        hang_arms(),
                        stand_legs(),
                        {
                            "thigh_l": {"flexion": 85, "abduction": 22, "rotation": -15},
                            "shin_l": {"flexion": 100},
                            "upper_arm_r": {"flexion": 55, "abduction": 15},
                            "forearm_r": {"flexion": 80},
                        },
                    ),
                    (0.06, STAND_Y, 0),
                    "Cradle other side",
                    True,
                ),
            ),
        ],
        3.6,
        M["hips"],
    )

    motions["skipHeight"] = clip(
        [
            (0.0, skip_frame(22, 35, 22, 35, 0, 0, 0, "Load", True)),
            (0.25, skip_frame(100, 100, 15, 20, 1, 0.05, 0.18, "Skip for height", False)),
            (0.5, skip_frame(28, 40, 28, 40, 0, 0.12, 0, "Land", True)),
            (0.75, skip_frame(15, 20, 100, 100, -1, 0.18, 0.18, "Other skip", False)),
            (1.0, skip_frame(22, 35, 22, 35, 0, 0.24, 0, "Land", True)),
        ],
        1.8,
        M["full"],
    )

    def hop(dx, air, label):
        return pose(
            merge(
                spine(-1),
                sprint_arms(0.4),
                {
                    "thigh_r": {"flexion": 32, "abduction": 5},
                    "shin_r": {"flexion": 50},
                    "thigh_l": {"flexion": 65, "abduction": 8},
                    "shin_l": {"flexion": 85},
                },
            ),
            (dx, STAND_Y + air, 0),
            label,
            stance=air < 0.01,
        )

    motions["slHopFB"] = clip([(0, hop(0, 0, "Load")), (0.35, hop(0.1, 0.09, "Hop forward")), (0.7, hop(0, 0, "Land")), (1, hop(-0.1, 0.09, "Hop back"))], 1.4, M["calves"])
    motions["slHopSS"] = clip([(0, hop(0, 0, "Load")), (0.35, hop(0.12, 0.08, "Hop side")), (0.7, hop(0, 0, "Land")), (1, hop(-0.12, 0.08, "Other side"))], 1.4, M["calves"])
    motions["slHopDiag"] = clip([(0, hop(0, 0, "Load")), (0.35, hop(0.1, 0.09, "Diag hop")), (0.7, hop(0, 0, "Land")), (1, hop(-0.08, 0.09, "Other diag"))], 1.4, M["calves"])
    motions["skaters"] = clip(
        [
            (0.0, side_skip_frame(-0.18, True, False, "Load")),
            (0.25, side_skip_frame(0.05, False, True, "Bound")),
            (0.5, side_skip_frame(0.22, False, False, "Stick")),
            (0.75, side_skip_frame(0.0, True, True, "Bound")),
            (1.0, side_skip_frame(-0.18, True, False, "Stick")),
        ],
        1.8,
        M["glutes"],
        view="lateral",
    )
    motions["hurdleHop"] = clip(
        [
            (0.0, skip_frame(28, 48, 28, 48, 0, 0, 0, "Load", True)),
            (0.35, skip_frame(70, 80, 70, 80, 0.3, 0.14, 0.2, "Hop over", False)),
            (0.7, skip_frame(32, 52, 32, 52, 0, 0.28, 0, "Land soft", True)),
            (1.0, skip_frame(28, 48, 28, 48, 0, 0.32, 0, "Reset", True)),
        ],
        1.6,
        M["full"],
    )

    # Toe / heel / calf
    def walk_on(phase, heels=False):
        f = math.sin(phase * 2 * math.pi)
        return pose(
            merge(
                spine(-1),
                sprint_arms(f),
                {
                    "thigh_r": {"flexion": 16 + 8 * f, "abduction": 3},
                    "shin_r": {"flexion": 10},
                    "thigh_l": {"flexion": 16 - 8 * f, "abduction": 3},
                    "shin_l": {"flexion": 10},
                    "foot_r": {"dorsiflexion": 32 if heels else -22},
                    "foot_l": {"dorsiflexion": 32 if heels else -22},
                },
            ),
            (phase * 0.22, STAND_Y + (0.0 if heels else 0.015), 0),
            "Heel walk" if heels else "Toe walk",
            True,
        )

    motions["toeWalk"] = clip([(0, walk_on(0)), (0.5, walk_on(0.5)), (1, walk_on(1))], 1.4, M["calves"])
    motions["heelWalk"] = clip([(0, walk_on(0, True)), (0.5, walk_on(0.5, True)), (1, walk_on(1, True))], 1.4, M["calves"])
    motions["toeVars"] = clip([(0, walk_on(0)), (0.35, walk_on(0.35)), (0.5, walk_on(0.5, True)), (0.85, walk_on(0.85, True)), (1, walk_on(1))], 2.4, M["calves"])
    motions["calfRaise"] = clip(
        [
            (0, pose(merge(spine(-1), hang_arms(), stand_legs(), {"foot_r": {"dorsiflexion": 6}, "foot_l": {"dorsiflexion": 6}}), (0, STAND_Y, 0), "Lower", True)),
            (0.5, pose(merge(spine(-1), hang_arms(), stand_legs(), {"foot_r": {"dorsiflexion": -32}, "foot_l": {"dorsiflexion": -32}}), (0, STAND_Y + 0.03, 0), "Rise", True)),
            (1, pose(merge(spine(-1), hang_arms(), stand_legs(), {"foot_r": {"dorsiflexion": 6}, "foot_l": {"dorsiflexion": 6}}), (0, STAND_Y, 0), "Lower", True)),
        ],
        2.0,
        M["calves"],
    )
    motions["calfStretch"] = clip(
        [
            (0, pose(merge(spine(6), hang_arms(), {"thigh_r": {"flexion": 12}, "shin_r": {"flexion": 5}, "thigh_l": {"flexion": 45}, "shin_l": {"flexion": 18}, "foot_r": {"dorsiflexion": 22}}), (0, STAND_Y, 0), "Stretch", True)),
            (1, pose(merge(spine(6), hang_arms(), {"thigh_l": {"flexion": 12}, "shin_l": {"flexion": 5}, "thigh_r": {"flexion": 45}, "shin_r": {"flexion": 18}, "foot_l": {"dorsiflexion": 22}}), (0, STAND_Y, 0), "Other side", True)),
        ],
        3.0,
        M["calves"],
    )
    motions["hipHike"] = clip(
        [
            (0, pose(merge(spine(0, side=-6), hang_arms(), stand_legs(), {"pelvis": {"side_bend": -10}}), (0, STAND_Y, 0), "Hike", True)),
            (1, pose(merge(spine(0, side=6), hang_arms(), stand_legs(), {"pelvis": {"side_bend": 10}}), (0, STAND_Y, 0), "Other hike", True)),
        ],
        2.2,
        M["hips"],
    )
    motions["glute"] = clip(
        [
            (0, pose(merge(spine(-5), hang_arms(), stand_legs()), (0, STAND_Y, 0), "Squeeze", True)),
            (1, pose(merge(spine(0), hang_arms(), stand_legs()), (0, STAND_Y, 0), "Relax", True)),
        ],
        2.4,
        M["glutes"],
    )
    motions["kickback"] = clip(
        [
            (0, pose(merge(spine(-2), hang_arms(), stand_legs(), {"thigh_l": {"flexion": -22}, "shin_l": {"flexion": 10}}), (0, STAND_Y, 0), "Kick back", True)),
            (0.5, pose(merge(spine(-1), hang_arms(), stand_legs()), (0, STAND_Y, 0), "Return", True)),
            (0.75, pose(merge(spine(-2), hang_arms(), stand_legs(), {"thigh_r": {"flexion": -22}, "shin_r": {"flexion": 10}}), (0, STAND_Y, 0), "Other", True)),
            (1, pose(merge(spine(-1), hang_arms(), stand_legs()), (0, STAND_Y, 0), "Return", True)),
        ],
        2.0,
        M["glutes"],
    )
    motions["standClam"] = clip(
        [
            (0, pose(merge(spine(-1), hang_arms(), {"thigh_r": {"flexion": 32, "abduction": 8}, "shin_r": {"flexion": 55}, "thigh_l": {"flexion": 32, "abduction": 8}, "shin_l": {"flexion": 55}}), (0, STAND_Y, 0), "Ready", True)),
            (0.5, pose(merge(spine(-1), hang_arms(), {"thigh_r": {"flexion": 36, "abduction": 32}, "shin_r": {"flexion": 55}, "thigh_l": {"flexion": 32, "abduction": 8}, "shin_l": {"flexion": 55}}), (0, STAND_Y, 0), "Open", True)),
            (1, pose(merge(spine(-1), hang_arms(), {"thigh_r": {"flexion": 32, "abduction": 8}, "shin_r": {"flexion": 55}, "thigh_l": {"flexion": 32, "abduction": 8}, "shin_l": {"flexion": 55}}), (0, STAND_Y, 0), "Close", True)),
        ],
        2.0,
        M["hips"],
    )

    # Sitting / supine activation
    def sit_base():
        return merge(
            {"root": {"flexion": -8}},
            hang_arms(),
            spine(8),
            {"thigh_r": {"flexion": 90}, "shin_r": {"flexion": 90}, "thigh_l": {"flexion": 90}, "shin_l": {"flexion": 90}},
        )

    motions["sitRot"] = clip(
        [
            (0, pose(sit_base(), (0, 0.05, 0.04), "Lift knee", True)),
            (0.5, pose(merge(sit_base(), {"thigh_r": {"flexion": 90, "abduction": 40, "rotation": -15}, "shin_r": {"flexion": 90}}), (0, 0.05, 0.04), "Circle out", True)),
            (1, pose(sit_base(), (0, 0.05, 0.04), "Reset", True)),
        ],
        3.0,
        M["hips"],
        view="lying",
        contact="back",
    )

    def knee_pull(side):
        a = merge(
            {"root": {"flexion": -90}},
            hang_arms(),
            {
                "thigh_r": {"flexion": 115 if side == "r" else 12},
                "shin_r": {"flexion": 95 if side == "r" else 5},
                "thigh_l": {"flexion": 115 if side == "l" else 12},
                "shin_l": {"flexion": 95 if side == "l" else 5},
                "upper_arm_r": {"flexion": 45},
                "upper_arm_l": {"flexion": 45},
                "forearm_r": {"flexion": 80},
                "forearm_l": {"flexion": 80},
            },
        )
        return pose(a, (0, 0.02, 0), "Pull knee", True)

    motions["kneePull"] = clip([(0, knee_pull("r")), (0.5, knee_pull("l")), (1, knee_pull("r"))], 3.2, M["glutes"], view="lying", contact="back")

    def ham_rope(high):
        a = merge(
            {"root": {"flexion": -90}},
            {
                "thigh_r": {"flexion": 78 if high else 52},
                "shin_r": {"flexion": 5},
                "thigh_l": {"flexion": 12},
                "shin_l": {"flexion": 5},
                "upper_arm_r": {"flexion": 75},
                "forearm_r": {"flexion": 20},
                "upper_arm_l": {"flexion": 15, "abduction": -6},
            },
        )
        return pose(a, (0, 0.02, 0), "Raise" if high else "Ease", True)

    motions["hamRope"] = clip([(0, ham_rope(True)), (1, ham_rope(False))], 3.2, M["hamstrings"], view="lying", contact="back")
    motions["sideRope"] = clip(
        [
            (0, pose(merge({"root": {"flexion": -90}}, {"thigh_r": {"flexion": 70, "abduction": 42}, "shin_r": {"flexion": 5}, "thigh_l": {"flexion": 12}, "shin_l": {"flexion": 5}, "upper_arm_r": {"flexion": 65}}), (0, 0.02, 0), "Out", True)),
            (1, pose(merge({"root": {"flexion": -90}}, {"thigh_r": {"flexion": 70, "abduction": 5}, "shin_r": {"flexion": 5}, "thigh_l": {"flexion": 12}, "shin_l": {"flexion": 5}, "upper_arm_r": {"flexion": 65}}), (0, 0.02, 0), "Center", True)),
        ],
        3.2,
        M["hips"],
        view="lying",
        contact="back",
    )

    # Bridges
    def bridge(up, n_th=108, n_kn=112, f_th=108, f_kn=112, label="Bridge"):
        flex = -108 if up else -96
        a = merge(
            {"root": {"flexion": flex}},
            {
                "thigh_r": {"flexion": n_th},
                "shin_r": {"flexion": n_kn},
                "thigh_l": {"flexion": f_th},
                "shin_l": {"flexion": f_kn},
                "upper_arm_r": {"flexion": -15, "abduction": 12},
                "upper_arm_l": {"flexion": -15, "abduction": 12},
                "forearm_r": {"flexion": 8},
                "forearm_l": {"flexion": 8},
                "radius_r": {"supination": -90},
                "radius_l": {"supination": -90},
            },
        )
        return pose(a, (0, 0.45 if up else 0.35, 0), label, True)

    motions["popUps"] = clip([(0, bridge(True, label="Pop up")), (1, bridge(False, 120, 122, 120, 122, "Drop"))], 0.9, M["glutes"], view="lying", contact="back")
    motions["slStraighten"] = clip(
        [(0, bridge(True, label="Bridge")), (0.35, bridge(True, 100, 5, 108, 112, "Straighten")), (0.7, bridge(True, label="Bend in")), (1, bridge(False, 125, 125, 125, 125, "Lower"))],
        3.6,
        M["glutes"],
        view="lying",
        contact="back",
    )
    motions["marching"] = clip(
        [(0, bridge(True, 145, 105, 108, 112, "March")), (0.25, bridge(True, label="Down")), (0.5, bridge(True, 108, 112, 145, 105, "Other")), (0.75, bridge(True, label="Down")), (1, bridge(True, 145, 105, 108, 112, "March"))],
        2.6,
        M["glutes"],
        view="lying",
        contact="back",
    )
    motions["slPopUps"] = clip([(0, bridge(True, 145, 12, 108, 112, "Pop")), (1, bridge(False, 145, 12, 122, 122, "Lower"))], 1.1, M["glutes"], view="lying", contact="back")
    motions["slSide"] = clip([(0, bridge(True, 100, 5, 108, 112, "Straight")), (0.5, bridge(True, 118, 5, 108, 112, "Out")), (1, bridge(True, 100, 5, 108, 112, "In"))], 3.0, M["glutes"], view="lying", contact="back")

    # Side-lying myrtle
    def side_lie(raise_deg, label):
        a = merge(
            {"root": {"side_bend": 88}},
            {
                "thigh_r": {"flexion": 5, "abduction": raise_deg},
                "shin_r": {"flexion": 5},
                "thigh_l": {"flexion": 5, "abduction": 5},
                "shin_l": {"flexion": 18},
                "upper_arm_l": {"flexion": 18},
                "forearm_l": {"flexion": 45},
            },
        )
        return pose(a, (0, 0.06, 0), label, True)

    motions["sideRaise"] = clip([(0, side_lie(8, "Lower")), (0.5, side_lie(42, "Raise")), (1, side_lie(8, "Lower"))], 2.2, M["hips"], view="lying", contact="side")

    def clam(open_, reverse=False):
        a = merge(
            {"root": {"side_bend": 88}},
            {
                "thigh_r": {"flexion": 42, "abduction": 32 if open_ else 8, "rotation": (-20 if reverse else 20) if open_ else 0},
                "shin_r": {"flexion": 90},
                "thigh_l": {"flexion": 42, "abduction": 5},
                "shin_l": {"flexion": 90},
                "upper_arm_l": {"flexion": 18},
                "forearm_l": {"flexion": 45},
            },
        )
        return pose(a, (0, 0.06, 0), "Open" if open_ else "Close", True)

    motions["clam"] = clip([(0, clam(False)), (0.5, clam(True)), (1, clam(False))], 2.0, M["hips"], view="lying", contact="side")
    motions["revClam"] = clip([(0, clam(False, True)), (0.5, clam(True, True)), (1, clam(False, True))], 2.0, M["hips"], view="lying", contact="side")

    # All fours
    def a4(th=0, kn=90, label="All fours"):
        a = merge(
            {"root": {"flexion": 90}},
            {
                "thigh_r": {"flexion": 0, "abduction": 4},
                "shin_r": {"flexion": 90},
                "thigh_l": {"flexion": th, "abduction": 4},
                "shin_l": {"flexion": kn},
                "upper_arm_r": {"flexion": 90, "abduction": 4},
                "upper_arm_l": {"flexion": 90, "abduction": 4},
                "forearm_r": {"flexion": 0},
                "forearm_l": {"flexion": 0},
                "hand_r": {"flexion": -95},
                "hand_l": {"flexion": -95},
                "radius_r": {"supination": -90},
                "radius_l": {"supination": -90},
            },
        )
        return pose(a, (0, 0.18, 0), label, True)

    motions["a4Straight"] = clip([(0, a4(0, 90, "Ready")), (0.5, a4(-18, 5, "Kick back")), (1, a4(0, 90, "Return"))], 2.2, M["glutes"], view="quad", contact="none")
    motions["a4Hinged"] = clip([(0, a4(0, 90, "Ready")), (0.5, a4(-14, 90, "Hinged kick")), (1, a4(0, 90, "Return"))], 2.2, M["glutes"], view="quad", contact="none")
    motions["a4CircF"] = clip([(0, a4(10, 80, "Front")), (0.33, a4(0, 70, "Out")), (0.66, a4(-14, 60, "Back")), (1, a4(10, 80, "Front"))], 2.8, M["hips"], view="quad", contact="none")
    motions["a4CircB"] = clip([(0, a4(-14, 60, "Back")), (0.33, a4(0, 70, "Out")), (0.66, a4(10, 80, "Front")), (1, a4(-14, 60, "Back"))], 2.8, M["hips"], view="quad", contact="none")
    motions["donkey"] = clip([(0, a4(0, 90, "Ready")), (0.5, a4(-28, 90, "Donkey")), (1, a4(0, 90, "Return"))], 1.6, M["glutes"], view="quad", contact="none")

    # Steeple
    def l_hold(lift=0):
        a = merge({"root": {"flexion": -90}}, {"thigh_r": {"flexion": 90}, "shin_r": {"flexion": 5}, "thigh_l": {"flexion": 10 + lift}, "shin_l": {"flexion": 5}, "upper_arm_r": {"flexion": 18}, "upper_arm_l": {"flexion": 18}})
        return pose(a, (0, 0.02, 0), "L hold" if lift == 0 else "Lift", True)

    motions["lHold"] = clip([(0, l_hold(0)), (1, l_hold(0))], 3.0, M["hamstrings"], view="lying", contact="back")
    motions["lLift"] = clip([(0, l_hold(0)), (0.5, l_hold(22)), (1, l_hold(0))], 2.4, M["hamstrings"], view="lying", contact="back")
    motions["ironCross"] = clip(
        [
            (0, pose(merge({"root": {"flexion": -90}}, {"thigh_r": {"flexion": 90, "abduction": 65}, "shin_r": {"flexion": 5}, "thigh_l": {"flexion": 90, "abduction": 65}, "shin_l": {"flexion": 5}}), (0, 0.02, 0), "Open", True)),
            (1, pose(merge({"root": {"flexion": -90}}, {"thigh_r": {"flexion": 90, "abduction": 18}, "shin_r": {"flexion": 5}, "thigh_l": {"flexion": 90, "abduction": 18}, "shin_l": {"flexion": 5}}), (0, 0.02, 0), "Ease", True)),
        ],
        3.0,
        M["hips"],
        view="lying",
        contact="back",
    )
    motions["rollOver"] = clip(
        [
            (0, pose(merge({"root": {"flexion": -90, "rotation": 0}}, {"thigh_r": {"flexion": 90}, "shin_r": {"flexion": 5}, "thigh_l": {"flexion": 18}, "shin_l": {"flexion": 5}}), (0, 0.02, 0), "Start", True)),
            (0.5, pose(merge({"root": {"flexion": -90, "rotation": 35}}, {"thigh_r": {"flexion": 90}, "shin_r": {"flexion": 5}, "thigh_l": {"flexion": 90}, "shin_l": {"flexion": 5}}), (0, 0.02, 0), "Roll", True)),
            (1, pose(merge({"root": {"flexion": -90, "rotation": 0}}, {"thigh_r": {"flexion": 18}, "shin_r": {"flexion": 5}, "thigh_l": {"flexion": 90}, "shin_l": {"flexion": 5}}), (0, 0.02, 0), "Other", True)),
        ],
        3.2,
        M["hips"],
        view="lying",
        contact="back",
    )

    # Hurdles / ladders (simplified grounded footwork)
    def hurdle_step(x, knee, label):
        return skip_frame(knee, 100 if knee > 60 else 18, 14, 18, 0.4 if knee > 60 else 0, x, 0, label, True)

    motions["h2Front"] = clip([(0, hurdle_step(0, 18, "Approach")), (0.35, hurdle_step(0.1, 95, "Lead in")), (0.7, hurdle_step(0.2, 88, "Trail")), (1, hurdle_step(0.3, 18, "Out"))], 2.4, M["quads"])
    motions["hSingle"] = clip([(0, hurdle_step(0, 18, "Approach")), (0.5, hurdle_step(0.14, 100, "Single")), (1, hurdle_step(0.28, 18, "Through"))], 2.0, M["quads"])
    motions["h2Back"] = clip([(0, hurdle_step(0, 18, "Approach")), (0.35, hurdle_step(-0.1, 92, "Lead back")), (0.7, hurdle_step(-0.2, 88, "Trail")), (1, hurdle_step(-0.3, 18, "Out"))], 2.4, M["quads"])
    motions["hPenguin"] = clip(
        [
            (0, pose(merge(spine(-1), hang_arms(), {"thigh_r": {"flexion": 14, "abduction": 16}, "shin_r": {"flexion": 10}, "thigh_l": {"flexion": 14, "abduction": 16}, "shin_l": {"flexion": 10}}), (0, STAND_Y, 0), "Penguin", True)),
            (0.5, pose(merge(spine(-1), hang_arms(), {"thigh_r": {"flexion": 22, "abduction": 26}, "shin_r": {"flexion": 14}, "thigh_l": {"flexion": 10, "abduction": 10}, "shin_l": {"flexion": 10}}), (0.08, STAND_Y, 0), "Step", True)),
            (1, pose(merge(spine(-1), hang_arms(), {"thigh_l": {"flexion": 22, "abduction": 26}, "shin_l": {"flexion": 14}, "thigh_r": {"flexion": 10, "abduction": 10}, "shin_r": {"flexion": 10}}), (0.16, STAND_Y, 0), "Other", True)),
        ],
        2.0,
        M["hips"],
    )
    motions["hSide"] = motions["sideSkip"]
    motions["overUnder"] = clip([(0, skip_frame(18, 28, 18, 28, 0, 0, 0, "Ready", True)), (0.3, skip_frame(88, 98, 18, 28, 0.5, 0.1, 0.03, "Over", False)), (0.6, skip_frame(38, 85, 38, 40, 0, 0.2, 0, "Under", True)), (1, skip_frame(18, 28, 18, 28, 0, 0.28, 0, "Reset", True))], 2.4, M["full"])

    def ladder(x, quick_r, label):
        return skip_frame(22 if quick_r else 14, 38 if quick_r else 18, 14 if quick_r else 22, 18 if quick_r else 38, 0.3, x, 0, label, True)

    motions["ldSingle"] = clip([(i / 4, ladder(i * 0.07, i % 2 == 0, "Single")) for i in range(5)], 1.6, M["calves"])
    motions["ldTwo"] = clip([(i / 4, ladder(i * 0.07, True, "Two in")) for i in range(5)], 1.6, M["calves"])
    motions["ickey"] = clip([(0, ladder(0, True, "In")), (0.25, ladder(0.06, False, "Out")), (0.5, ladder(0.12, True, "In")), (0.75, ladder(0.18, False, "Out")), (1, ladder(0.24, True, "In"))], 1.4, M["calves"])
    motions["inOutHops"] = clip([(0, skip_frame(18, 28, 18, 28, 0, 0, 0, "In", True)), (0.5, skip_frame(24, 34, 24, 34, 0.2, 0, 0.07, "Out hop", False)), (1, skip_frame(18, 28, 18, 28, 0, 0, 0, "In", True))], 1.2, M["calves"])
    motions["hipTwist"] = clip(
        [
            (0, pose(merge(spine(0, rot=18), hang_arms(), {"thigh_r": {"flexion": 18, "rotation": 15}, "thigh_l": {"flexion": 18, "rotation": 15}, "shin_r": {"flexion": 22}, "shin_l": {"flexion": 22}}), (0, STAND_Y, 0), "Twist", True)),
            (1, pose(merge(spine(0, rot=-18), hang_arms(), {"thigh_r": {"flexion": 18, "rotation": -15}, "thigh_l": {"flexion": 18, "rotation": -15}, "shin_r": {"flexion": 22}, "shin_l": {"flexion": 22}}), (0.08, STAND_Y, 0), "Other", True)),
        ],
        1.6,
        M["hips"],
    )
    motions["ldSideways"] = clip([(0, side_skip_frame(-0.18, True, False, "Side")), (0.5, side_skip_frame(0.08, True, False, "Through")), (1, side_skip_frame(0.26, True, False, "Out"))], 1.6, M["hips"], view="lateral")
    motions["inOuts"] = motions["inOutHops"]
    motions["ickeySide"] = clip([(0, side_skip_frame(-0.18, True, False, "In")), (0.33, side_skip_frame(-0.04, True, False, "Out")), (0.66, side_skip_frame(0.1, True, False, "In")), (1, side_skip_frame(0.24, True, False, "Out"))], 1.5, M["hips"], view="lateral")

    # Core
    def plank(kind="full", walk=0, tap=None):
        if kind == "back":
            a = merge({"root": {"flexion": -90}}, {"thigh_r": {"flexion": 5}, "thigh_l": {"flexion": 5}, "shin_r": {"flexion": 5}, "shin_l": {"flexion": 5}, "upper_arm_r": {"flexion": -18, "abduction": 12}, "upper_arm_l": {"flexion": -18, "abduction": 12}})
            return pose(a, (0, 0.12, 0), "Back plank", True)
        flex = 78 if kind == "forearm" else 70
        arm_flex = 88 if kind == "forearm" else 62
        elbow = 88 if kind == "forearm" else -4
        a = merge(
            {"root": {"flexion": flex}},
            spine(1),
            {
                "thigh_r": {"flexion": 5},
                "thigh_l": {"flexion": 5},
                "shin_r": {"flexion": 5},
                "shin_l": {"flexion": 5},
                "upper_arm_r": {"flexion": arm_flex, "abduction": 6, "rotation": -28},
                "upper_arm_l": {"flexion": arm_flex, "abduction": 6, "rotation": -28},
                "forearm_r": {"flexion": elbow},
                "forearm_l": {"flexion": elbow},
                "hand_r": {"flexion": -100},
                "hand_l": {"flexion": -100},
                "radius_r": {"supination": -140},
                "radius_l": {"supination": -140},
            },
        )
        if tap == "r":
            a["upper_arm_r"] = {"flexion": 25, "abduction": 18, "rotation": -15}
        if tap == "l":
            a["upper_arm_l"] = {"flexion": 25, "abduction": 18, "rotation": -15}
        return pose(a, (walk, 0.2, 0), "Plank", True)

    motions["backPlank"] = clip([(0, plank("back")), (1, plank("back"))], 3.0, M["glutes"], view="lying", contact="back")
    motions["forearmToFull"] = clip([(0, plank("forearm")), (0.5, plank("full")), (1, plank("forearm"))], 2.8, M["core"], view="quad", contact="none")
    motions["walkPlank"] = clip([(0, plank("full", -0.06)), (0.5, plank("full", 0.06)), (1, plank("full", -0.06))], 2.4, M["core"], view="quad", contact="none")
    motions["taps"] = clip([(0, plank("full")), (0.35, plank("full", 0, "r")), (0.7, plank("full", 0, "l")), (1, plank("full"))], 2.2, M["core"], view="quad", contact="none")

    def crunch(side=0, up=0.5, label="Crunch"):
        a = merge(
            {"root": {"flexion": -90}},
            {
                "spine_01": {"flexion": -6 * up, "rotation": 12 * side},
                "spine_02": {"flexion": -8 * up, "rotation": 12 * side},
                "spine_03": {"flexion": -10 * up, "rotation": 10 * side},
                "thigh_r": {"flexion": 48},
                "shin_r": {"flexion": 90},
                "thigh_l": {"flexion": 48},
                "shin_l": {"flexion": 90},
                "upper_arm_r": {"flexion": 35},
                "upper_arm_l": {"flexion": 35},
                "forearm_r": {"flexion": 100},
                "forearm_l": {"flexion": 100},
            },
        )
        return pose(a, (0, 0.02, 0), label, True)

    motions["penguins"] = clip([(0, crunch(-1, 0.4, "Side")), (0.5, crunch(1, 0.4, "Other")), (1, crunch(-1, 0.4, "Side"))], 2.0, M["core"], view="lying", contact="back")
    motions["lemon"] = clip([(0, crunch(0, 0.2, "Low")), (0.5, crunch(0, 1.0, "Squeeze")), (1, crunch(0, 0.2, "Low"))], 2.2, M["core"], view="lying", contact="back")
    motions["elbowKnee"] = clip(
        [
            (0, pose(merge({"root": {"flexion": -90}}, {"spine_03": {"flexion": -8, "rotation": 18}, "thigh_r": {"flexion": 95}, "shin_r": {"flexion": 90}, "thigh_l": {"flexion": 18}, "shin_l": {"flexion": 18}, "upper_arm_l": {"flexion": 85}, "forearm_l": {"flexion": 95}}), (0, 0.02, 0), "Elbow to knee", True)),
            (0.5, pose(merge({"root": {"flexion": -90}}, {"spine_03": {"flexion": -8, "rotation": -18}, "thigh_l": {"flexion": 95}, "shin_l": {"flexion": 90}, "thigh_r": {"flexion": 18}, "shin_r": {"flexion": 18}, "upper_arm_r": {"flexion": 85}, "forearm_r": {"flexion": 95}}), (0, 0.02, 0), "Switch", True)),
            (1, pose(merge({"root": {"flexion": -90}}, {"spine_03": {"flexion": -8, "rotation": 18}, "thigh_r": {"flexion": 95}, "shin_r": {"flexion": 90}, "thigh_l": {"flexion": 18}, "shin_l": {"flexion": 18}, "upper_arm_l": {"flexion": 85}, "forearm_l": {"flexion": 95}}), (0, 0.02, 0), "Elbow to knee", True)),
        ],
        2.0,
        M["core"],
        view="lying",
        contact="back",
    )
    def flutter_pose(r_th, l_th, label="Flutter"):
        return pose(
            merge(
                {"root": {"flexion": -90}},
                {
                    "thigh_r": {"flexion": r_th, "abduction": 4},
                    "shin_r": {"flexion": 4},
                    "thigh_l": {"flexion": l_th, "abduction": 4},
                    "shin_l": {"flexion": 4},
                    "upper_arm_r": {"flexion": -10, "abduction": 8},
                    "upper_arm_l": {"flexion": -10, "abduction": 8},
                    "forearm_r": {"flexion": 8},
                    "forearm_l": {"flexion": 8},
                    "radius_r": {"supination": -90},
                    "radius_l": {"supination": -90},
                },
            ),
            (0, 0.02, 0),
            label,
            True,
        )

    motions["flutter"] = clip(
        [(0, flutter_pose(38, 4)), (0.5, flutter_pose(4, 38)), (1, flutter_pose(38, 4))],
        1.0,
        M["core"],
        view="lying",
        contact="back",
    )
    motions["sixInches"] = clip(
        [
            (0, pose(merge({"root": {"flexion": -90}}, {"thigh_r": {"flexion": 16}, "shin_r": {"flexion": 5}, "thigh_l": {"flexion": 16}, "shin_l": {"flexion": 5}, "upper_arm_r": {"flexion": -12}, "upper_arm_l": {"flexion": -12}}), (0, 0.02, 0), "Hold", True)),
            (1, pose(merge({"root": {"flexion": -90}}, {"thigh_r": {"flexion": 18}, "shin_r": {"flexion": 5}, "thigh_l": {"flexion": 14}, "shin_l": {"flexion": 5}}), (0, 0.02, 0), "Stay tight", True)),
        ],
        3.0,
        M["core"],
        view="lying",
        contact="back",
    )

    # Lift gaps
    motions["jumpShrug"] = clip(
        [
            (0, pose(merge(spine(-2), hang_arms(), {"thigh_r": {"flexion": 32}, "shin_r": {"flexion": 42}, "thigh_l": {"flexion": 32}, "shin_l": {"flexion": 42}, "upper_arm_r": {"flexion": 18, "abduction": 8}, "upper_arm_l": {"flexion": 18, "abduction": 8}, "shoulder_r": {"elevation": 0}, "shoulder_l": {"elevation": 0}}), (0, STAND_Y, 0), "Load", True)),
            (0.35, pose(merge(spine(-1), hang_arms(), stand_legs(), {"upper_arm_r": {"flexion": 28, "abduction": 12}, "upper_arm_l": {"flexion": 28, "abduction": 12}, "shoulder_r": {"elevation": 22}, "shoulder_l": {"elevation": 22}}), (0, STAND_Y + 0.1, 0), "Jump shrug", False)),
            (0.7, pose(merge(spine(-1), hang_arms(), {"thigh_r": {"flexion": 22}, "shin_r": {"flexion": 32}, "thigh_l": {"flexion": 22}, "shin_l": {"flexion": 32}, "shoulder_r": {"elevation": 4}, "shoulder_l": {"elevation": 4}}), (0, STAND_Y, 0), "Land", True)),
            (1, pose(merge(spine(-2), hang_arms(), {"thigh_r": {"flexion": 32}, "shin_r": {"flexion": 42}, "thigh_l": {"flexion": 32}, "shin_l": {"flexion": 42}}), (0, STAND_Y, 0), "Reset", True)),
        ],
        1.6,
        M["shoulders"],
    )
    motions["stepUp"] = clip(
        [
            (0, pose(merge(spine(-1), hang_arms(), {"thigh_r": {"flexion": 65}, "shin_r": {"flexion": 75}, "thigh_l": {"flexion": 5}, "shin_l": {"flexion": 5}}), (-0.04, STAND_Y, 0), "Step", True)),
            (0.5, pose(merge(spine(-1), hang_arms(), {"thigh_r": {"flexion": 5}, "shin_r": {"flexion": 5}, "thigh_l": {"flexion": 65}, "shin_l": {"flexion": 85}}), (0.04, STAND_Y + 0.07, 0), "Drive up", True)),
            (1, pose(merge(spine(-1), hang_arms(), stand_legs()), (0.04, STAND_Y + 0.07, 0), "Stand tall", True)),
        ],
        2.4,
        M["quads"],
    )
    motions["runArms"] = clip(
        [
            (0, pose(merge(spine(-1), sprint_arms(1), stand_legs()), (0, STAND_Y, 0), "Arm swing", True)),
            (0.5, pose(merge(spine(-1), sprint_arms(-1), stand_legs()), (0, STAND_Y, 0), "Opposite", True)),
            (1, pose(merge(spine(-1), sprint_arms(1), stand_legs()), (0, STAND_Y, 0), "Arm swing", True)),
        ],
        1.2,
        M["shoulders"],
    )
    motions["pushPress"] = clip(
        [
            (0, pose(merge(spine(-1), {"thigh_r": {"flexion": 35}, "shin_r": {"flexion": 48}, "thigh_l": {"flexion": 35}, "shin_l": {"flexion": 48}, "upper_arm_r": {"flexion": 85, "abduction": 35, "rotation": -35}, "upper_arm_l": {"flexion": 85, "abduction": 35, "rotation": -35}, "forearm_r": {"flexion": 88}, "forearm_l": {"flexion": 88}, "radius_r": {"supination": -90}, "radius_l": {"supination": -90}}), (0, STAND_Y, 0), "Dip", True)),
            (0.45, pose(merge(spine(-2), stand_legs(), {"upper_arm_r": {"flexion": 165, "abduction": 8, "rotation": -15}, "upper_arm_l": {"flexion": 165, "abduction": 8, "rotation": -15}, "forearm_r": {"flexion": 5}, "forearm_l": {"flexion": 5}, "radius_r": {"supination": -90}, "radius_l": {"supination": -90}}), (0, STAND_Y + 0.03, 0), "Drive overhead", True)),
            (1, pose(merge(spine(-1), {"thigh_r": {"flexion": 35}, "shin_r": {"flexion": 48}, "thigh_l": {"flexion": 35}, "shin_l": {"flexion": 48}, "upper_arm_r": {"flexion": 85, "abduction": 35, "rotation": -35}, "upper_arm_l": {"flexion": 85, "abduction": 35, "rotation": -35}, "forearm_r": {"flexion": 88}, "forearm_l": {"flexion": 88}}), (0, STAND_Y, 0), "Reset", True)),
        ],
        2.0,
        M["shoulders"],
    )

    return motions


def main():
    root = Path(__file__).resolve().parents[1]
    motions = build()
    out = root / "hmrig" / "motions.json"
    out.write_text(json.dumps(motions, separators=(",", ":")))
    print(f"Wrote {len(motions)} clips to {out} ({out.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
