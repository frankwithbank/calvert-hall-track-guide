#!/usr/bin/env python3
"""Generate hmrig/motions.json pose clips for Classic-only exercises."""
from __future__ import annotations

import json
import math
from pathlib import Path

STAND_Y = 0.073

# Prefer metadata group ids (expanded in the player) plus a few structure ids.
M = {
    "calves": {"drives": ["calves"], "assists": ["shins"]},
    "hamstrings": {"drives": ["hamstrings"], "assists": ["calves"]},
    "glutes": {"drives": ["glutes"], "assists": ["hamstrings"]},
    "hips": {"drives": ["hip_abductors", "glutes"], "assists": ["hip_rotators"]},
    "quads": {"drives": ["quads"], "assists": ["hip_flexors"]},
    "core": {"drives": ["abs", "obliques"], "assists": ["deep_core"]},
    "shoulders": {"drives": ["shoulders"], "assists": ["traps"]},
    "lats": {"drives": ["lats"], "assists": ["upper_back"]},
    "full": {"drives": ["glutes", "quads"], "assists": ["calves", "shoulders"]},
    "chest": {"drives": ["chest"], "assists": ["shoulders", "triceps"]},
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
    return {f"spine_{i:02d}": {"flexion": flex, "rotation": rot, "side_bend": side} for i in range(1, 6)}


def pose(angles, root_t=(0.0, STAND_Y, 0.0), label=""):
    return {"label": label, "rootTranslation": [round(x, 4) for x in root_t], "angles": angles}


def clip(keys, dur, muscles, loop=True):
    out_keys = []
    for t, p in keys:
        item = {
            "t": round(t * dur, 3),
            "label": p.get("label", ""),
            "rootTranslation": p["rootTranslation"],
            "angles": p["angles"],
        }
        out_keys.append(item)
    return {"loop": loop, "duration": dur, "muscles": muscles, "keys": out_keys}


def stand_arms():
    return {
        "upper_arm_r": {"flexion": 2, "abduction": -8, "rotation": 0},
        "upper_arm_l": {"flexion": 2, "abduction": -8, "rotation": 0},
        "forearm_r": {"flexion": 8},
        "forearm_l": {"flexion": 8},
        "radius_r": {"supination": -75},
        "radius_l": {"supination": -75},
    }


def run_arms(phase):
    f = math.sin(phase * 2 * math.pi)
    return {
        "upper_arm_r": {"flexion": 15 + 35 * f, "abduction": -6, "rotation": -10},
        "upper_arm_l": {"flexion": 15 - 35 * f, "abduction": -6, "rotation": -10},
        "forearm_r": {"flexion": 40},
        "forearm_l": {"flexion": 40},
        "radius_r": {"supination": -90},
        "radius_l": {"supination": -90},
    }


def skip_pose(near_flex, near_knee, far_flex, far_knee, lift_y, phase_arm, root_x=0, hip_rot=0, label=""):
    a = merge(
        spine(flex=-4, rot=hip_rot * 0.3),
        {
            "root": {"rotation": hip_rot},
            "pelvis": {"rotation": hip_rot * 0.5},
            "thigh_r": {"flexion": near_flex, "abduction": 4},
            "shin_r": {"flexion": near_knee},
            "thigh_l": {"flexion": far_flex, "abduction": 4},
            "shin_l": {"flexion": far_knee},
            "foot_r": {"dorsiflexion": 5 if near_knee < 40 else 12},
            "foot_l": {"dorsiflexion": 5 if far_knee < 40 else 12},
        },
        run_arms(phase_arm),
    )
    return pose(a, (root_x, STAND_Y + lift_y, 0), label)


def side_skip(x, y, lead_side, up, label):
    if lead_side > 0:
        th_r, kn_r = (85, 90) if up else (15, 20)
        th_l, kn_l = (40, 50) if up else (15, 20)
        abd_r, abd_l = (35 if up else 12), 8
    else:
        th_l, kn_l = (85, 90) if up else (15, 20)
        th_r, kn_r = (40, 50) if up else (15, 20)
        abd_l, abd_r = (35 if up else 12), 8
    a = merge(
        spine(-3),
        {
            "thigh_r": {"flexion": th_r, "abduction": abd_r},
            "shin_r": {"flexion": kn_r},
            "thigh_l": {"flexion": th_l, "abduction": abd_l},
            "shin_l": {"flexion": kn_l},
            "upper_arm_r": {"flexion": 150 if up else 10, "abduction": 20 if up else -5},
            "upper_arm_l": {"flexion": 150 if up else 10, "abduction": 20 if up else -5},
            "forearm_r": {"flexion": 20},
            "forearm_l": {"flexion": 20},
            "radius_r": {"supination": -80},
            "radius_l": {"supination": -80},
        },
    )
    return pose(a, (x, STAND_Y + y, 0), label)


def carioca_frame(x, hip_yaw, lead_flex, lead_abd, trail_flex, trail_abd, trail_rot, label):
    a = merge(
        spine(flex=-2, rot=hip_yaw * 0.4),
        {
            "root": {"rotation": hip_yaw},
            "pelvis": {"rotation": hip_yaw * 0.7},
            "thigh_r": {"flexion": lead_flex, "abduction": lead_abd, "rotation": 10},
            "shin_r": {"flexion": 15 if lead_flex > 30 else 8},
            "thigh_l": {"flexion": trail_flex, "abduction": trail_abd, "rotation": trail_rot},
            "shin_l": {"flexion": 20 if trail_flex > 40 else 10},
            "upper_arm_r": {"flexion": 20, "abduction": 55, "rotation": -20},
            "upper_arm_l": {"flexion": 20, "abduction": 55, "rotation": -20},
            "forearm_r": {"flexion": 25},
            "forearm_l": {"flexion": 25},
            "radius_r": {"supination": -80},
            "radius_l": {"supination": -80},
        },
    )
    return pose(a, (x, STAND_Y, 0), label)


def supine(root_flex=-90, y=0.12, z=0.0):
    return (0.0, y, z), {"root": {"flexion": root_flex}}


def build():
    motions = {}

    motions["aSkip"] = clip(
        [
            (0.0, skip_pose(5, 5, 5, 5, 0, 0, 0, 0, "Tall posture")),
            (0.2, skip_pose(95, 100, 8, 10, 0.06, 0.25, 0.05, 5, "Drive knee up")),
            (0.4, skip_pose(20, 30, 10, 8, 0.02, 0.5, 0.12, 0, "Step under")),
            (0.6, skip_pose(8, 10, 95, 100, 0.06, 0.75, 0.18, -5, "Other knee drive")),
            (0.8, skip_pose(10, 8, 20, 30, 0.02, 1.0, 0.25, 0, "Step under")),
            (1.0, skip_pose(5, 5, 5, 5, 0, 0, 0.3, 0, "Cycle")),
        ],
        1.6,
        M["quads"],
    )
    motions["aSkipBack"] = clip(
        [
            (0.0, skip_pose(5, 5, 5, 5, 0, 0, 0, 0, "Tall")),
            (0.25, skip_pose(90, 105, 10, 10, 0.05, 0.25, -0.08, -8, "Knee drive back")),
            (0.5, skip_pose(15, 25, 15, 25, 0.02, 0.5, -0.16, 0, "Step")),
            (0.75, skip_pose(10, 10, 90, 105, 0.05, 0.75, -0.24, 8, "Other side")),
            (1.0, skip_pose(5, 5, 5, 5, 0, 0, -0.3, 0, "Cycle")),
        ],
        1.8,
        M["quads"],
    )
    motions["bSkip"] = clip(
        [
            (0.0, skip_pose(8, 8, 8, 8, 0, 0, 0, 0, "Tall hips")),
            (0.18, skip_pose(100, 110, 10, 10, 0.07, 0.2, 0.04, 4, "Knee up")),
            (0.35, skip_pose(85, 15, 12, 12, 0.08, 0.35, 0.1, 6, "Extend lower leg")),
            (0.5, skip_pose(25, 20, 10, 10, 0.02, 0.5, 0.18, 0, "Paw down")),
            (0.68, skip_pose(10, 10, 100, 110, 0.07, 0.7, 0.22, -4, "Other knee up")),
            (0.85, skip_pose(12, 12, 85, 15, 0.08, 0.85, 0.28, -6, "Extend")),
            (1.0, skip_pose(8, 8, 8, 8, 0, 0, 0.34, 0, "Land tall")),
        ],
        1.8,
        M["hamstrings"],
    )
    motions["highKneeWalk"] = clip(
        [
            (0.0, skip_pose(10, 10, 10, 10, 0, 0, 0, 0, "Walk tall")),
            (0.25, skip_pose(110, 120, 15, 15, 0.02, 0.25, 0.08, 0, "High knee")),
            (0.5, skip_pose(15, 15, 15, 15, 0, 0.5, 0.16, 0, "Step")),
            (0.75, skip_pose(15, 15, 110, 120, 0.02, 0.75, 0.24, 0, "Other high knee")),
            (1.0, skip_pose(10, 10, 10, 10, 0, 0, 0.3, 0, "Step")),
        ],
        2.0,
        M["quads"],
    )
    motions["buttKick"] = clip(
        [
            (0.0, skip_pose(5, 5, 5, 5, 0, 0, 0, 0, "Tall")),
            (0.25, skip_pose(15, 130, 5, 5, 0.03, 0.25, 0.06, 0, "Heel to glute")),
            (0.5, skip_pose(5, 5, 5, 5, 0, 0.5, 0.12, 0, "Step")),
            (0.75, skip_pose(5, 5, 15, 130, 0.03, 0.75, 0.18, 0, "Other heel")),
            (1.0, skip_pose(5, 5, 5, 5, 0, 0, 0.24, 0, "Step")),
        ],
        1.4,
        M["hamstrings"],
    )
    motions["bounding"] = clip(
        [
            (0.0, skip_pose(20, 40, 20, 40, 0, 0, 0, 0, "Load")),
            (0.2, skip_pose(95, 90, -10, 20, 0.18, 0.2, 0.15, 8, "Drive and float")),
            (0.45, skip_pose(30, 50, 40, 60, 0.02, 0.45, 0.35, 0, "Land soft")),
            (0.65, skip_pose(-10, 20, 95, 90, 0.18, 0.65, 0.5, -8, "Other bound")),
            (0.9, skip_pose(40, 60, 30, 50, 0.02, 0.9, 0.7, 0, "Land")),
            (1.0, skip_pose(20, 40, 20, 40, 0, 0, 0.75, 0, "Load")),
        ],
        2.2,
        M["full"],
    )
    motions["straightLeg"] = clip(
        [
            (0.0, skip_pose(5, 5, 5, 5, 0, 0, 0, 0, "Tall, soft knees")),
            (0.25, skip_pose(70, 5, 10, 10, 0.04, 0.25, 0.1, 0, "Straight leg swing")),
            (0.5, skip_pose(10, 10, 10, 10, 0, 0.5, 0.2, 0, "Contact under")),
            (0.75, skip_pose(10, 10, 70, 5, 0.04, 0.75, 0.3, 0, "Other swing")),
            (1.0, skip_pose(5, 5, 5, 5, 0, 0, 0.4, 0, "Contact")),
        ],
        1.8,
        M["hamstrings"],
    )
    motions["straightPop"] = clip(
        [
            (0.0, skip_pose(8, 8, 8, 8, 0, 0, 0, 0, "Tall")),
            (0.2, skip_pose(55, 5, 15, 20, 0.02, 0.2, 0.08, 0, "Swing")),
            (0.4, skip_pose(20, 10, 10, 10, 0.12, 0.4, 0.18, 0, "Pop off the ground")),
            (0.6, skip_pose(15, 20, 55, 5, 0.02, 0.6, 0.28, 0, "Other swing")),
            (0.8, skip_pose(10, 10, 20, 10, 0.12, 0.8, 0.38, 0, "Pop")),
            (1.0, skip_pose(8, 8, 8, 8, 0, 0, 0.45, 0, "Tall")),
        ],
        1.6,
        M["calves"],
    )
    motions["carioca"] = clip(
        [
            (0.0, carioca_frame(-0.35, 15, 25, 25, 15, 10, 0, "Lead steps out")),
            (0.125, carioca_frame(-0.2, 35, 40, 15, 55, 5, -25, "Trail crosses in front")),
            (0.25, carioca_frame(-0.05, 15, 25, 28, 15, 10, 0, "Lead steps out")),
            (0.375, carioca_frame(0.1, -25, 20, 20, 45, -15, 30, "Trail crosses behind")),
            (0.5, carioca_frame(0.25, 15, 25, 25, 15, 10, 0, "Lead steps out")),
            (0.625, carioca_frame(0.1, 35, 55, 5, 40, 15, -25, "Cross front return")),
            (0.75, carioca_frame(-0.05, 15, 25, 28, 15, 10, 0, "Lead steps out")),
            (0.875, carioca_frame(-0.2, -25, 45, -15, 20, 20, 30, "Cross behind return")),
            (1.0, carioca_frame(-0.35, 15, 25, 25, 15, 10, 0, "Cycle")),
        ],
        3.2,
        M["hips"],
    )
    motions["sideSkip"] = clip(
        [
            (0.0, side_skip(-0.4, 0, 1, False, "Push off")),
            (0.12, side_skip(-0.28, 0.1, 1, True, "Lead drives out and up")),
            (0.24, side_skip(-0.16, 0, 1, False, "Land light")),
            (0.36, side_skip(-0.04, 0.1, 1, True, "Skip")),
            (0.48, side_skip(0.08, 0, 1, False, "Land")),
            (0.6, side_skip(0.08, 0.1, -1, True, "Turn: lead left")),
            (0.72, side_skip(-0.04, 0, -1, False, "Land")),
            (0.84, side_skip(-0.16, 0.1, -1, True, "Skip")),
            (1.0, side_skip(-0.4, 0, -1, False, "Land")),
        ],
        2.4,
        M["hips"],
    )
    motions["shuffle"] = clip(
        [
            (0.0, side_skip(-0.3, 0, 1, False, "Athletic stance")),
            (0.25, side_skip(-0.1, 0.02, 1, False, "Shuffle right")),
            (0.5, side_skip(0.15, 0, 1, False, "Continue")),
            (0.75, side_skip(-0.05, 0.02, -1, False, "Shuffle left")),
            (1.0, side_skip(-0.3, 0, -1, False, "Return")),
        ],
        1.8,
        M["hips"],
    )

    def quad_pull(side, pull):
        standing = merge(
            stand_arms(),
            spine(-2),
            {
                "thigh_r": {"flexion": 5, "abduction": 4},
                "shin_r": {"flexion": 5},
                "thigh_l": {"flexion": 5, "abduction": 4},
                "shin_l": {"flexion": 5},
            },
        )
        if side == "r":
            standing["thigh_r"] = {"flexion": 15 if pull else 5, "abduction": 8}
            standing["shin_r"] = {"flexion": 135 if pull else 5}
            standing["upper_arm_r"] = {"flexion": -40 if pull else 2, "abduction": 15, "rotation": 30}
            standing["forearm_r"] = {"flexion": 50 if pull else 8}
        else:
            standing["thigh_l"] = {"flexion": 15 if pull else 5, "abduction": 8}
            standing["shin_l"] = {"flexion": 135 if pull else 5}
            standing["upper_arm_l"] = {"flexion": -40 if pull else 2, "abduction": 15, "rotation": 30}
            standing["forearm_l"] = {"flexion": 50 if pull else 8}
        return pose(standing, (0, STAND_Y, 0), "Pull heel to glute, stay tall" if pull else "Switch")

    motions["quadPull"] = clip(
        [(0.0, quad_pull("r", True)), (0.45, quad_pull("r", True)), (0.55, quad_pull("l", True)), (1.0, quad_pull("l", True))],
        2.6,
        M["quads"],
    )

    def knee_hug(side, hug):
        a = merge(
            stand_arms(),
            spine(-2),
            {
                "thigh_r": {"flexion": 5, "abduction": 4},
                "shin_r": {"flexion": 5},
                "thigh_l": {"flexion": 5, "abduction": 4},
                "shin_l": {"flexion": 5},
            },
        )
        th = "thigh_r" if side == "r" else "thigh_l"
        sh = "shin_r" if side == "r" else "shin_l"
        a[th] = {"flexion": 110 if hug else 5, "abduction": 10}
        a[sh] = {"flexion": 100 if hug else 5}
        for arm in ("upper_arm_r", "upper_arm_l"):
            a[arm] = {"flexion": 70 if hug else 2, "abduction": 10}
        for fa in ("forearm_r", "forearm_l"):
            a[fa] = {"flexion": 90 if hug else 8}
        return pose(a, (0, STAND_Y, 0), "Hug knee to chest" if hug else "Switch")

    motions["kneeHug"] = clip(
        [(0, knee_hug("r", True)), (0.45, knee_hug("r", True)), (0.55, knee_hug("l", True)), (1, knee_hug("l", True))],
        2.6,
        M["glutes"],
    )

    # Toy soldier / straight kick
    motions["toySoldier"] = clip(
        [
            (0.0, skip_pose(5, 5, 5, 5, 0, 0, 0, 0, "Tall")),
            (0.25, skip_pose(80, 5, 10, 10, 0.02, 0.25, 0.05, 0, "Kick straight")),
            (0.5, skip_pose(5, 5, 5, 5, 0, 0.5, 0.12, 0, "Step")),
            (0.75, skip_pose(10, 10, 80, 5, 0.02, 0.75, 0.2, 0, "Other kick")),
            (1.0, skip_pose(5, 5, 5, 5, 0, 0, 0.28, 0, "Step")),
        ],
        2.0,
        M["hamstrings"],
    )
    motions["scoops"] = clip(
        [
            (0.0, skip_pose(10, 10, 10, 10, 0, 0, 0, 0, "Hinge ready")),
            (
                0.3,
                pose(
                    merge(
                        spine(25),
                        stand_arms(),
                        {
                            "thigh_r": {"flexion": 40},
                            "shin_r": {"flexion": 10},
                            "thigh_l": {"flexion": 40},
                            "shin_l": {"flexion": 10},
                            "upper_arm_r": {"flexion": -20, "abduction": 10},
                            "upper_arm_l": {"flexion": -20, "abduction": 10},
                        },
                    ),
                    (0, STAND_Y - 0.04, 0),
                    "Scoop to the floor",
                ),
            ),
            (0.6, skip_pose(10, 10, 10, 10, 0, 0, 0.1, 0, "Stand tall")),
            (1.0, skip_pose(10, 10, 10, 10, 0, 0, 0.2, 0, "Step")),
        ],
        2.4,
        M["hamstrings"],
    )
    motions["legSwing"] = clip(
        [
            (0.0, skip_pose(5, 5, 70, 10, 0, 0, 0, 0, "Swing front")),
            (0.5, skip_pose(5, 5, -25, 15, 0, 0.5, 0, 0, "Swing back")),
            (1.0, skip_pose(5, 5, 70, 10, 0, 0, 0, 0, "Swing front")),
        ],
        2.0,
        M["hips"],
    )
    motions["skipHeight"] = clip(
        [
            (0.0, skip_pose(20, 30, 20, 30, 0, 0, 0, 0, "Load")),
            (0.25, skip_pose(100, 100, 15, 20, 0.2, 0.25, 0.05, 0, "Skip for height")),
            (0.5, skip_pose(25, 35, 25, 35, 0.02, 0.5, 0.12, 0, "Land")),
            (0.75, skip_pose(15, 20, 100, 100, 0.2, 0.75, 0.18, 0, "Other skip")),
            (1.0, skip_pose(20, 30, 20, 30, 0, 0, 0.25, 0, "Land")),
        ],
        1.8,
        M["full"],
    )

    # Single-leg hops
    def hop(dx, dy, label):
        return pose(
            merge(
                spine(-2),
                run_arms(0.2),
                {
                    "thigh_r": {"flexion": 35, "abduction": 5},
                    "shin_r": {"flexion": 55},
                    "thigh_l": {"flexion": 70, "abduction": 8},
                    "shin_l": {"flexion": 90},
                },
            ),
            (dx, STAND_Y + dy, 0),
            label,
        )

    motions["slHopFB"] = clip(
        [(0, hop(0, 0, "Load")), (0.35, hop(0.12, 0.1, "Hop forward")), (0.7, hop(0, 0, "Land")), (1, hop(-0.12, 0.1, "Hop back"))],
        1.4,
        M["calves"],
    )
    motions["slHopSS"] = clip(
        [(0, hop(0, 0, "Load")), (0.35, hop(0.14, 0.08, "Hop side")), (0.7, hop(0, 0, "Land")), (1, hop(-0.14, 0.08, "Hop other side"))],
        1.4,
        M["calves"],
    )
    motions["slHopDiag"] = clip(
        [(0, hop(0, 0, "Load")), (0.35, hop(0.12, 0.1, "Diag hop")), (0.7, hop(0, 0, "Land")), (1, hop(-0.1, 0.1, "Other diag"))],
        1.4,
        M["calves"],
    )
    motions["skaters"] = clip(
        [
            (0.0, side_skip(-0.2, 0, 1, False, "Load right")),
            (0.25, side_skip(0.05, 0.08, -1, True, "Bound left")),
            (0.5, side_skip(0.25, 0, -1, False, "Stick")),
            (0.75, side_skip(0.0, 0.08, 1, True, "Bound right")),
            (1.0, side_skip(-0.2, 0, 1, False, "Stick")),
        ],
        1.8,
        M["glutes"],
    )
    motions["hurdleHop"] = clip(
        [
            (0.0, skip_pose(30, 50, 30, 50, 0, 0, 0, 0, "Load")),
            (0.35, skip_pose(70, 80, 70, 80, 0.22, 0.3, 0.15, 0, "Hop over")),
            (0.7, skip_pose(35, 55, 35, 55, 0.02, 0.6, 0.3, 0, "Land soft")),
            (1.0, skip_pose(30, 50, 30, 50, 0, 0, 0.35, 0, "Reset")),
        ],
        1.6,
        M["full"],
    )

    # Cross grab
    motions["crossGrab"] = clip(
        [
            (
                0.0,
                pose(
                    merge(stand_arms(), spine(-2), {"thigh_r": {"flexion": 5}, "shin_r": {"flexion": 5}, "thigh_l": {"flexion": 5}, "shin_l": {"flexion": 5}}),
                    (0, STAND_Y, 0),
                    "Step tall",
                ),
            ),
            (
                0.4,
                pose(
                    merge(
                        stand_arms(),
                        spine(-2, rot=15),
                        {
                            "thigh_r": {"flexion": 90, "abduction": 25, "rotation": -20},
                            "shin_r": {"flexion": 100},
                            "thigh_l": {"flexion": 5},
                            "shin_l": {"flexion": 5},
                            "upper_arm_l": {"flexion": 60, "abduction": 20},
                            "forearm_l": {"flexion": 80},
                        },
                    ),
                    (0, STAND_Y, 0),
                    "Cradle pull",
                ),
            ),
            (
                0.7,
                pose(
                    merge(stand_arms(), spine(-2), {"thigh_r": {"flexion": 5}, "shin_r": {"flexion": 5}, "thigh_l": {"flexion": 5}, "shin_l": {"flexion": 5}}),
                    (0.08, STAND_Y, 0),
                    "Switch",
                ),
            ),
            (
                1.0,
                pose(
                    merge(
                        stand_arms(),
                        spine(-2, rot=-15),
                        {
                            "thigh_l": {"flexion": 90, "abduction": 25, "rotation": -20},
                            "shin_l": {"flexion": 100},
                            "thigh_r": {"flexion": 5},
                            "shin_r": {"flexion": 5},
                            "upper_arm_r": {"flexion": 60, "abduction": 20},
                            "forearm_r": {"flexion": 80},
                        },
                    ),
                    (0.08, STAND_Y, 0),
                    "Cradle other side",
                ),
            ),
        ],
        3.6,
        M["hips"],
    )

    # Toe / heel walks
    def toe_walk(phase, heels=False):
        f = math.sin(phase * 2 * math.pi)
        return pose(
            merge(
                spine(-2),
                run_arms(phase),
                {
                    "thigh_r": {"flexion": 18 + 10 * f},
                    "shin_r": {"flexion": 8},
                    "thigh_l": {"flexion": 18 - 10 * f},
                    "shin_l": {"flexion": 8},
                    "foot_r": {"dorsiflexion": -25 if not heels else 35},
                    "foot_l": {"dorsiflexion": -25 if not heels else 35},
                },
            ),
            (phase * 0.25, STAND_Y + (0.02 if not heels else 0), 0),
            "Heels walk" if heels else "Toe walk",
        )

    motions["toeWalk"] = clip([(0, toe_walk(0)), (0.5, toe_walk(0.5)), (1, toe_walk(1))], 1.4, M["calves"])
    motions["heelWalk"] = clip([(0, toe_walk(0, True)), (0.5, toe_walk(0.5, True)), (1, toe_walk(1, True))], 1.4, M["calves"])
    motions["toeVars"] = clip(
        [(0, toe_walk(0)), (0.33, toe_walk(0.33)), (0.5, toe_walk(0.5, True)), (0.83, toe_walk(0.83, True)), (1, toe_walk(1))],
        2.4,
        M["calves"],
    )
    motions["calfRaise"] = clip(
        [
            (
                0,
                pose(
                    merge(stand_arms(), spine(-2), {"thigh_r": {"flexion": 5}, "thigh_l": {"flexion": 5}, "shin_r": {"flexion": 5}, "shin_l": {"flexion": 5}, "foot_r": {"dorsiflexion": 5}, "foot_l": {"dorsiflexion": 5}}),
                    (0, STAND_Y, 0),
                    "Lower",
                ),
            ),
            (
                0.5,
                pose(
                    merge(stand_arms(), spine(-2), {"thigh_r": {"flexion": 5}, "thigh_l": {"flexion": 5}, "shin_r": {"flexion": 5}, "shin_l": {"flexion": 5}, "foot_r": {"dorsiflexion": -35}, "foot_l": {"dorsiflexion": -35}}),
                    (0, STAND_Y + 0.04, 0),
                    "Rise on toes",
                ),
            ),
            (
                1,
                pose(
                    merge(stand_arms(), spine(-2), {"thigh_r": {"flexion": 5}, "thigh_l": {"flexion": 5}, "shin_r": {"flexion": 5}, "shin_l": {"flexion": 5}, "foot_r": {"dorsiflexion": 5}, "foot_l": {"dorsiflexion": 5}}),
                    (0, STAND_Y, 0),
                    "Lower",
                ),
            ),
        ],
        2.0,
        M["calves"],
    )
    motions["calfStretch"] = clip(
        [
            (
                0,
                pose(
                    merge(stand_arms(), spine(8), {"thigh_r": {"flexion": 15}, "shin_r": {"flexion": 5}, "thigh_l": {"flexion": 50}, "shin_l": {"flexion": 20}, "foot_r": {"dorsiflexion": 25}}),
                    (0, STAND_Y, 0),
                    "Stretch calf",
                ),
            ),
            (
                1,
                pose(
                    merge(stand_arms(), spine(8), {"thigh_l": {"flexion": 15}, "shin_l": {"flexion": 5}, "thigh_r": {"flexion": 50}, "shin_r": {"flexion": 20}, "foot_l": {"dorsiflexion": 25}}),
                    (0, STAND_Y, 0),
                    "Other side",
                ),
            ),
        ],
        3.0,
        M["calves"],
    )
    motions["hipHike"] = clip(
        [
            (
                0,
                pose(
                    merge(stand_arms(), spine(0, side=-8), {"thigh_r": {"flexion": 5}, "thigh_l": {"flexion": 5}, "pelvis": {"side_bend": -12}}),
                    (0, STAND_Y, 0),
                    "Hike hip",
                ),
            ),
            (
                1,
                pose(
                    merge(stand_arms(), spine(0, side=8), {"thigh_r": {"flexion": 5}, "thigh_l": {"flexion": 5}, "pelvis": {"side_bend": 12}}),
                    (0, STAND_Y, 0),
                    "Other hike",
                ),
            ),
        ],
        2.2,
        M["hips"],
    )

    # Glute / band standing
    motions["glute"] = clip(
        [
            (0, pose(merge(stand_arms(), spine(-6), {"thigh_r": {"flexion": 5}, "thigh_l": {"flexion": 5}}), (0, STAND_Y, 0), "Tuck and squeeze")),
            (1, pose(merge(stand_arms(), spine(0), {"thigh_r": {"flexion": 5}, "thigh_l": {"flexion": 5}}), (0, STAND_Y, 0), "Relax")),
        ],
        2.4,
        M["glutes"],
    )
    motions["kickback"] = clip(
        [
            (0, pose(merge(stand_arms(), spine(-4), {"thigh_r": {"flexion": 5}, "thigh_l": {"flexion": -25}, "shin_l": {"flexion": 10}}), (0, STAND_Y, 0), "Kick back")),
            (0.5, pose(merge(stand_arms(), spine(-2), {"thigh_r": {"flexion": 5}, "thigh_l": {"flexion": 5}, "shin_l": {"flexion": 10}}), (0, STAND_Y, 0), "Return")),
            (0.75, pose(merge(stand_arms(), spine(-4), {"thigh_l": {"flexion": 5}, "thigh_r": {"flexion": -25}, "shin_r": {"flexion": 10}}), (0, STAND_Y, 0), "Other kick")),
            (1, pose(merge(stand_arms(), spine(-2), {"thigh_r": {"flexion": 5}, "thigh_l": {"flexion": 5}}), (0, STAND_Y, 0), "Return")),
        ],
        2.0,
        M["glutes"],
    )
    motions["standClam"] = clip(
        [
            (0, pose(merge(stand_arms(), spine(-2), {"thigh_r": {"flexion": 35, "abduction": 8}, "shin_r": {"flexion": 55}, "thigh_l": {"flexion": 35, "abduction": 8}, "shin_l": {"flexion": 55}}), (0, STAND_Y, 0), "Ready")),
            (0.5, pose(merge(stand_arms(), spine(-2), {"thigh_r": {"flexion": 40, "abduction": 35}, "shin_r": {"flexion": 55}, "thigh_l": {"flexion": 35, "abduction": 8}, "shin_l": {"flexion": 55}}), (0, STAND_Y, 0), "Open against band")),
            (1, pose(merge(stand_arms(), spine(-2), {"thigh_r": {"flexion": 35, "abduction": 8}, "shin_r": {"flexion": 55}, "thigh_l": {"flexion": 35, "abduction": 8}, "shin_l": {"flexion": 55}}), (0, STAND_Y, 0), "Close")),
        ],
        2.0,
        M["hips"],
    )

    # Sitting / supine activation
    def sit_base():
        rt, root = supine(-5, 0.05)
        # sitting-ish: root slight, hips flexed
        return merge(root, stand_arms(), spine(10), {"thigh_r": {"flexion": 90}, "shin_r": {"flexion": 90}, "thigh_l": {"flexion": 90}, "shin_l": {"flexion": 90}}), (0, 0.05, 0.05)

    def sit_rot(out):
        a, rt = sit_base()
        if out:
            a["thigh_r"] = {"flexion": 90, "abduction": 45, "rotation": -20}
            a["shin_r"] = {"flexion": 90}
        return pose(a, rt, "Circle the knee out" if out else "Lift the knee")

    motions["sitRot"] = clip([(0, sit_rot(False)), (0.5, sit_rot(True)), (1, sit_rot(False))], 3.0, M["hips"])

    def knee_pull(side):
        rt, root = supine()
        a = merge(
            root,
            stand_arms(),
            {
                "thigh_r": {"flexion": 120 if side == "r" else 10},
                "shin_r": {"flexion": 100 if side == "r" else 5},
                "thigh_l": {"flexion": 120 if side == "l" else 10},
                "shin_l": {"flexion": 100 if side == "l" else 5},
                "upper_arm_r": {"flexion": 50},
                "upper_arm_l": {"flexion": 50},
                "forearm_r": {"flexion": 80},
                "forearm_l": {"flexion": 80},
            },
        )
        return pose(a, rt, "Pull knee to chest")

    motions["kneePull"] = clip([(0, knee_pull("r")), (0.5, knee_pull("l")), (1, knee_pull("r"))], 3.2, M["glutes"])

    def ham_rope(high):
        rt, root = supine()
        a = merge(
            root,
            {
                "thigh_r": {"flexion": 80 if high else 55},
                "shin_r": {"flexion": 5},
                "thigh_l": {"flexion": 10},
                "shin_l": {"flexion": 5},
                "upper_arm_r": {"flexion": 80},
                "forearm_r": {"flexion": 20},
                "upper_arm_l": {"flexion": 20, "abduction": -8},
            },
        )
        return pose(a, rt, "Raise straight leg" if high else "Ease off")

    motions["hamRope"] = clip([(0, ham_rope(True)), (1, ham_rope(False))], 3.2, M["hamstrings"])

    def side_rope(out):
        rt, root = supine()
        a = merge(
            root,
            {
                "thigh_r": {"flexion": 70, "abduction": 45 if out else 5},
                "shin_r": {"flexion": 5},
                "thigh_l": {"flexion": 10},
                "shin_l": {"flexion": 5},
                "upper_arm_r": {"flexion": 70},
                "forearm_r": {"flexion": 20},
            },
        )
        return pose(a, rt, "Guide leg out" if out else "Back to center")

    motions["sideRope"] = clip([(0, side_rope(True)), (1, side_rope(False))], 3.2, M["hips"])

    # Bridges
    def bridge(up, n_th=110, n_kn=115, f_th=110, f_kn=115, label="Bridge"):
        # Classic B1 uses root flex ~-108
        flex = -108 if up else -95
        y = 0.1 if up else 0.08
        a = merge(
            {"root": {"flexion": flex}},
            {
                "thigh_r": {"flexion": n_th},
                "shin_r": {"flexion": n_kn},
                "thigh_l": {"flexion": f_th},
                "shin_l": {"flexion": f_kn},
                "upper_arm_r": {"flexion": -20, "abduction": 15},
                "upper_arm_l": {"flexion": -20, "abduction": 15},
                "forearm_r": {"flexion": 10},
                "forearm_l": {"flexion": 10},
                "radius_r": {"supination": -90},
                "radius_l": {"supination": -90},
            },
        )
        return pose(a, (0, y, 0), label)

    motions["popUps"] = clip([(0, bridge(True, label="Pop up")), (1, bridge(False, 122, 124, 122, 124, "Drop"))], 0.9, M["glutes"])
    motions["slStraighten"] = clip(
        [
            (0, bridge(True, label="Bridge up")),
            (0.35, bridge(True, 100, 5, 110, 115, "Straighten one leg")),
            (0.7, bridge(True, label="Bend back in")),
            (1, bridge(False, 130, 130, 130, 130, "Lower")),
        ],
        3.6,
        M["glutes"],
    )
    motions["marching"] = clip(
        [
            (0, bridge(True, 150, 110, 110, 115, "March knee up")),
            (0.25, bridge(True, label="Foot down")),
            (0.5, bridge(True, 110, 115, 150, 110, "Other knee")),
            (0.75, bridge(True, label="Foot down")),
            (1, bridge(True, 150, 110, 110, 115, "March")),
        ],
        2.6,
        M["glutes"],
    )
    motions["slPopUps"] = clip([(0, bridge(True, 150, 10, 110, 115, "Pop on one leg")), (1, bridge(False, 150, 10, 124, 124, "Lower"))], 1.1, M["glutes"])
    motions["slSide"] = clip(
        [
            (0, bridge(True, 100, 5, 110, 115, "Leg straight")),
            (0.5, bridge(True, 120, 5, 110, 115, "Move out")),
            (1, bridge(True, 100, 5, 110, 115, "Back in")),
        ],
        3.0,
        M["glutes"],
    )

    # Side-lying myrtle
    def side_lie(raise_deg, tilt=0, label="Raise"):
        a = merge(
            {"root": {"side_bend": 90, "flexion": 0}},
            {
                "thigh_r": {"flexion": 5, "abduction": raise_deg, "rotation": tilt},
                "shin_r": {"flexion": 5},
                "thigh_l": {"flexion": 5, "abduction": 5},
                "shin_l": {"flexion": 20},
                "upper_arm_r": {"flexion": 10, "abduction": 10},
                "upper_arm_l": {"flexion": 20, "abduction": -5},
                "forearm_l": {"flexion": 40},
                "head": {"side_bend": 10},
            },
        )
        return pose(a, (0, 0.08, 0), label)

    motions["sideRaise"] = clip([(0, side_lie(10, 0, "Lower")), (0.5, side_lie(45, 0, "Raise")), (1, side_lie(10, 0, "Lower"))], 2.2, M["hips"])

    def clam(open_, reverse=False):
        a = merge(
            {"root": {"side_bend": 90}},
            {
                "thigh_r": {"flexion": 45, "abduction": 35 if open_ else 8, "rotation": (-25 if reverse else 25) if open_ else 0},
                "shin_r": {"flexion": 90},
                "thigh_l": {"flexion": 45, "abduction": 5},
                "shin_l": {"flexion": 90},
                "upper_arm_l": {"flexion": 20},
                "forearm_l": {"flexion": 50},
            },
        )
        return pose(a, (0, 0.08, 0), "Open" if open_ else "Close")

    motions["clam"] = clip([(0, clam(False)), (0.5, clam(True)), (1, clam(False))], 2.0, M["hips"])
    motions["revClam"] = clip([(0, clam(False, True)), (0.5, clam(True, True)), (1, clam(False, True))], 2.0, M["hips"])

    # All fours
    def a4(th=0, kn=90, label="All fours"):
        a = merge(
            {"root": {"flexion": 90}},
            {
                "thigh_r": {"flexion": 0, "abduction": 5},
                "shin_r": {"flexion": 90},
                "thigh_l": {"flexion": th, "abduction": 5},
                "shin_l": {"flexion": kn},
                "upper_arm_r": {"flexion": 90, "abduction": 5},
                "upper_arm_l": {"flexion": 90, "abduction": 5},
                "forearm_r": {"flexion": 0},
                "forearm_l": {"flexion": 0},
                "hand_r": {"flexion": -95},
                "hand_l": {"flexion": -95},
                "radius_r": {"supination": -90},
                "radius_l": {"supination": -90},
                "spine_01": {"flexion": 0},
            },
        )
        return pose(a, (0, 0.12, 0), label)

    motions["a4Straight"] = clip([(0, a4(0, 90, "Ready")), (0.5, a4(-20, 5, "Kick straight back")), (1, a4(0, 90, "Return"))], 2.2, M["glutes"])
    motions["a4Hinged"] = clip([(0, a4(0, 90, "Ready")), (0.5, a4(-15, 90, "Hinged kick")), (1, a4(0, 90, "Return"))], 2.2, M["glutes"])
    motions["a4CircF"] = clip(
        [
            (0, a4(10, 80, "Front")),
            (0.33, a4(0, 70, "Out")),
            (0.66, a4(-15, 60, "Back")),
            (1, a4(10, 80, "Front")),
        ],
        2.8,
        M["hips"],
    )
    motions["a4CircB"] = clip(
        [
            (0, a4(-15, 60, "Back")),
            (0.33, a4(0, 70, "Out")),
            (0.66, a4(10, 80, "Front")),
            (1, a4(-15, 60, "Back")),
        ],
        2.8,
        M["hips"],
    )
    motions["donkey"] = clip([(0, a4(0, 90, "Ready")), (0.5, a4(-30, 90, "Donkey whip")), (1, a4(0, 90, "Return"))], 1.6, M["glutes"])

    # Steeple / L stretch
    def l_hold(lift=0):
        rt, root = supine(-90, 0.1)
        a = merge(
            root,
            {
                "thigh_r": {"flexion": 90},
                "shin_r": {"flexion": 5},
                "thigh_l": {"flexion": 10 + lift},
                "shin_l": {"flexion": 5},
                "upper_arm_r": {"flexion": 20},
                "upper_arm_l": {"flexion": 20},
            },
        )
        return pose(a, rt, "L hold" if lift == 0 else "Lift the bottom leg")

    motions["lHold"] = clip([(0, l_hold(0)), (1, l_hold(0))], 3.0, M["hamstrings"])
    motions["lLift"] = clip([(0, l_hold(0)), (0.5, l_hold(25)), (1, l_hold(0))], 2.4, M["hamstrings"])
    motions["ironCross"] = clip(
        [
            (
                0,
                pose(
                    merge({"root": {"flexion": -90}}, {"thigh_r": {"flexion": 90, "abduction": 70}, "shin_r": {"flexion": 5}, "thigh_l": {"flexion": 90, "abduction": 70}, "shin_l": {"flexion": 5}}),
                    (0, 0.1, 0),
                    "Open to cross",
                ),
            ),
            (
                1,
                pose(
                    merge({"root": {"flexion": -90}}, {"thigh_r": {"flexion": 90, "abduction": 20}, "shin_r": {"flexion": 5}, "thigh_l": {"flexion": 90, "abduction": 20}, "shin_l": {"flexion": 5}}),
                    (0, 0.1, 0),
                    "Ease in",
                ),
            ),
        ],
        3.0,
        M["hips"],
    )
    motions["rollOver"] = clip(
        [
            (
                0,
                pose(
                    merge({"root": {"flexion": -90, "rotation": 0}}, {"thigh_r": {"flexion": 90}, "shin_r": {"flexion": 5}, "thigh_l": {"flexion": 20}, "shin_l": {"flexion": 5}}),
                    (0, 0.1, 0),
                    "Start",
                ),
            ),
            (
                0.5,
                pose(
                    merge({"root": {"flexion": -90, "rotation": 40}}, {"thigh_r": {"flexion": 90}, "shin_r": {"flexion": 5}, "thigh_l": {"flexion": 90}, "shin_l": {"flexion": 5}}),
                    (0, 0.1, 0),
                    "Roll over",
                ),
            ),
            (
                1,
                pose(
                    merge({"root": {"flexion": -90, "rotation": 0}}, {"thigh_r": {"flexion": 20}, "shin_r": {"flexion": 5}, "thigh_l": {"flexion": 90}, "shin_l": {"flexion": 5}}),
                    (0, 0.1, 0),
                    "Other side",
                ),
            ),
        ],
        3.2,
        M["hips"],
    )

    # Hurdles (simplified step patterns)
    def hurdle_step(x, knee_high, label):
        return skip_pose(knee_high, 100 if knee_high > 60 else 20, 15, 20, 0.03 if knee_high > 60 else 0, 0.3, x, 0, label)

    motions["h2Front"] = clip(
        [(0, hurdle_step(0, 20, "Approach")), (0.35, hurdle_step(0.1, 100, "Lead into box")), (0.7, hurdle_step(0.2, 90, "Trail in")), (1, hurdle_step(0.3, 20, "Out"))],
        2.4,
        M["quads"],
    )
    motions["hSingle"] = clip(
        [(0, hurdle_step(0, 20, "Approach")), (0.5, hurdle_step(0.15, 105, "Single lead")), (1, hurdle_step(0.3, 20, "Step through"))],
        2.0,
        M["quads"],
    )
    motions["h2Back"] = clip(
        [(0, hurdle_step(0, 20, "Approach back")), (0.35, hurdle_step(-0.1, 95, "Lead back")), (0.7, hurdle_step(-0.2, 90, "Trail")), (1, hurdle_step(-0.3, 20, "Out"))],
        2.4,
        M["quads"],
    )
    motions["hPenguin"] = clip(
        [
            (0, pose(merge(stand_arms(), spine(-2), {"thigh_r": {"flexion": 15, "abduction": 18}, "shin_r": {"flexion": 10}, "thigh_l": {"flexion": 15, "abduction": 18}, "shin_l": {"flexion": 10}}), (0, STAND_Y, 0), "Penguin stance")),
            (0.5, pose(merge(stand_arms(), spine(-2), {"thigh_r": {"flexion": 25, "abduction": 28}, "shin_r": {"flexion": 15}, "thigh_l": {"flexion": 10, "abduction": 10}, "shin_l": {"flexion": 10}}), (0.08, STAND_Y, 0), "Step")),
            (1, pose(merge(stand_arms(), spine(-2), {"thigh_l": {"flexion": 25, "abduction": 28}, "shin_l": {"flexion": 15}, "thigh_r": {"flexion": 10, "abduction": 10}, "shin_r": {"flexion": 10}}), (0.16, STAND_Y, 0), "Other step")),
        ],
        2.0,
        M["hips"],
    )
    motions["hSide"] = motions["sideSkip"]
    motions["overUnder"] = clip(
        [
            (0, skip_pose(20, 30, 20, 30, 0, 0, 0, 0, "Ready")),
            (0.3, skip_pose(90, 100, 20, 30, 0.05, 0.3, 0.1, 0, "Over")),
            (0.6, skip_pose(40, 90, 40, 40, 0.02, 0.6, 0.2, 0, "Under")),
            (1, skip_pose(20, 30, 20, 30, 0, 0, 0.3, 0, "Reset")),
        ],
        2.4,
        M["full"],
    )

    # Ladders
    def ladder(x, quick_r, label):
        return skip_pose(25 if quick_r else 15, 40 if quick_r else 20, 15 if quick_r else 25, 20 if quick_r else 40, 0.01, 0.4, x, 0, label)

    motions["ldSingle"] = clip([(i / 4, ladder(i * 0.08, i % 2 == 0, "Single quick")) for i in range(5)], 1.6, M["calves"])
    motions["ldTwo"] = clip([(i / 4, ladder(i * 0.08, True, "Two in")) for i in range(5)], 1.6, M["calves"])
    motions["ickey"] = clip(
        [
            (0, ladder(0, True, "In")),
            (0.25, ladder(0.06, False, "Out")),
            (0.5, ladder(0.12, True, "In")),
            (0.75, ladder(0.18, False, "Out")),
            (1, ladder(0.24, True, "In")),
        ],
        1.4,
        M["calves"],
    )
    motions["inOutHops"] = clip(
        [
            (0, skip_pose(20, 30, 20, 30, 0, 0, 0, 0, "In")),
            (0.5, skip_pose(25, 35, 25, 35, 0.08, 0.5, 0, 0, "Out hop")),
            (1, skip_pose(20, 30, 20, 30, 0, 0, 0, 0, "In")),
        ],
        1.2,
        M["calves"],
    )
    motions["hipTwist"] = clip(
        [
            (0, pose(merge(stand_arms(), spine(0, rot=25), {"thigh_r": {"flexion": 20, "rotation": 20}, "thigh_l": {"flexion": 20, "rotation": 20}, "shin_r": {"flexion": 25}, "shin_l": {"flexion": 25}}), (0, STAND_Y, 0), "Twist")),
            (1, pose(merge(stand_arms(), spine(0, rot=-25), {"thigh_r": {"flexion": 20, "rotation": -20}, "thigh_l": {"flexion": 20, "rotation": -20}, "shin_r": {"flexion": 25}, "shin_l": {"flexion": 25}}), (0.1, STAND_Y, 0), "Twist other way")),
        ],
        1.6,
        M["hips"],
    )
    motions["ldSideways"] = clip([(0, side_skip(-0.2, 0, 1, False, "Side")), (0.5, side_skip(0.1, 0.02, 1, False, "Through")), (1, side_skip(0.3, 0, 1, False, "Out"))], 1.6, M["hips"])
    motions["inOuts"] = motions["inOutHops"]
    motions["ickeySide"] = clip(
        [
            (0, side_skip(-0.2, 0, 1, False, "Side in")),
            (0.33, side_skip(-0.05, 0.02, 1, False, "Out")),
            (0.66, side_skip(0.1, 0.02, 1, False, "In")),
            (1, side_skip(0.25, 0, 1, False, "Out")),
        ],
        1.5,
        M["hips"],
    )

    # Core gaps
    def plank(kind="front", walk=0, tap=None):
        # kind: front, back, full, forearm
        if kind == "back":
            a = merge(
                {"root": {"flexion": -90}},
                {
                    "thigh_r": {"flexion": 5},
                    "thigh_l": {"flexion": 5},
                    "shin_r": {"flexion": 5},
                    "shin_l": {"flexion": 5},
                    "upper_arm_r": {"flexion": -20, "abduction": 15},
                    "upper_arm_l": {"flexion": -20, "abduction": 15},
                    "forearm_r": {"flexion": 10},
                    "forearm_l": {"flexion": 10},
                },
            )
            return pose(a, (0, 0.12, 0), "Back plank")
        flex = 80 if kind == "forearm" else 72
        arm_flex = 90 if kind == "forearm" else 65
        elbow = 90 if kind == "forearm" else -5
        a = merge(
            {"root": {"flexion": flex}},
            spine(1),
            {
                "thigh_r": {"flexion": 5},
                "thigh_l": {"flexion": 5},
                "shin_r": {"flexion": 5},
                "shin_l": {"flexion": 5},
                "upper_arm_r": {"flexion": arm_flex, "abduction": 8 + (10 if tap == "r" else 0), "rotation": -30},
                "upper_arm_l": {"flexion": arm_flex, "abduction": 8 + (10 if tap == "l" else 0), "rotation": -30},
                "forearm_r": {"flexion": elbow},
                "forearm_l": {"flexion": elbow},
                "hand_r": {"flexion": -100},
                "hand_l": {"flexion": -100},
                "radius_r": {"supination": -140},
                "radius_l": {"supination": -140},
            },
        )
        if tap == "r":
            a["upper_arm_r"] = {"flexion": 20, "abduction": 20, "rotation": -20}
        if tap == "l":
            a["upper_arm_l"] = {"flexion": 20, "abduction": 20, "rotation": -20}
        return pose(a, (walk, 0.14, 0), "Plank")

    motions["backPlank"] = clip([(0, plank("back")), (1, plank("back"))], 3.0, M["glutes"])
    motions["forearmToFull"] = clip([(0, plank("forearm")), (0.5, plank("full")), (1, plank("forearm"))], 2.8, M["core"])
    motions["walkPlank"] = clip([(0, plank("full", -0.08)), (0.5, plank("full", 0.08)), (1, plank("full", -0.08))], 2.4, M["core"])
    motions["taps"] = clip([(0, plank("full", 0, None)), (0.35, plank("full", 0, "r")), (0.7, plank("full", 0, "l")), (1, plank("full", 0, None))], 2.2, M["core"])

    def crunch_twist(side=0, up=0.5):
        rt, root = supine(-90, 0.1)
        a = merge(
            root,
            {
                "spine_01": {"flexion": -8 * up, "rotation": 15 * side},
                "spine_02": {"flexion": -10 * up, "rotation": 15 * side},
                "spine_03": {"flexion": -12 * up, "rotation": 12 * side},
                "thigh_r": {"flexion": 50},
                "shin_r": {"flexion": 90},
                "thigh_l": {"flexion": 50},
                "shin_l": {"flexion": 90},
                "upper_arm_r": {"flexion": 40},
                "upper_arm_l": {"flexion": 40},
                "forearm_r": {"flexion": 100},
                "forearm_l": {"flexion": 100},
            },
        )
        return pose(a, rt, "Crunch")

    motions["penguins"] = clip(
        [
            (0, crunch_twist(-1, 0.4)),
            (0.5, crunch_twist(1, 0.4)),
            (1, crunch_twist(-1, 0.4)),
        ],
        2.0,
        M["core"],
    )
    motions["lemon"] = clip([(0, crunch_twist(0, 0.2)), (0.5, crunch_twist(0, 1.0)), (1, crunch_twist(0, 0.2))], 2.2, M["core"])
    motions["elbowKnee"] = clip(
        [
            (
                0,
                pose(
                    merge(
                        {"root": {"flexion": -90}},
                        {
                            "spine_03": {"flexion": -10, "rotation": 20},
                            "thigh_r": {"flexion": 100},
                            "shin_r": {"flexion": 90},
                            "thigh_l": {"flexion": 20},
                            "shin_l": {"flexion": 20},
                            "upper_arm_l": {"flexion": 90},
                            "forearm_l": {"flexion": 100},
                        },
                    ),
                    (0, 0.1, 0),
                    "Elbow to opposite knee",
                ),
            ),
            (
                0.5,
                pose(
                    merge(
                        {"root": {"flexion": -90}},
                        {
                            "spine_03": {"flexion": -10, "rotation": -20},
                            "thigh_l": {"flexion": 100},
                            "shin_l": {"flexion": 90},
                            "thigh_r": {"flexion": 20},
                            "shin_r": {"flexion": 20},
                            "upper_arm_r": {"flexion": 90},
                            "forearm_r": {"flexion": 100},
                        },
                    ),
                    (0, 0.1, 0),
                    "Switch",
                ),
            ),
            (
                1,
                pose(
                    merge(
                        {"root": {"flexion": -90}},
                        {
                            "spine_03": {"flexion": -10, "rotation": 20},
                            "thigh_r": {"flexion": 100},
                            "shin_r": {"flexion": 90},
                            "thigh_l": {"flexion": 20},
                            "shin_l": {"flexion": 20},
                            "upper_arm_l": {"flexion": 90},
                            "forearm_l": {"flexion": 100},
                        },
                    ),
                    (0, 0.1, 0),
                    "Elbow to opposite knee",
                ),
            ),
        ],
        2.0,
        M["core"],
    )
    motions["flutter"] = clip(
        [
            (
                0,
                pose(
                    merge(
                        {"root": {"flexion": -90}},
                        {"thigh_r": {"flexion": 25}, "shin_r": {"flexion": 5}, "thigh_l": {"flexion": 5}, "shin_l": {"flexion": 5}, "upper_arm_r": {"flexion": -10}, "upper_arm_l": {"flexion": -10}},
                    ),
                    (0, 0.1, 0),
                    "Flutter",
                ),
            ),
            (
                0.5,
                pose(
                    merge(
                        {"root": {"flexion": -90}},
                        {"thigh_l": {"flexion": 25}, "shin_l": {"flexion": 5}, "thigh_r": {"flexion": 5}, "shin_r": {"flexion": 5}, "upper_arm_r": {"flexion": -10}, "upper_arm_l": {"flexion": -10}},
                    ),
                    (0, 0.1, 0),
                    "Flutter",
                ),
            ),
            (
                1,
                pose(
                    merge(
                        {"root": {"flexion": -90}},
                        {"thigh_r": {"flexion": 25}, "shin_r": {"flexion": 5}, "thigh_l": {"flexion": 5}, "shin_l": {"flexion": 5}},
                    ),
                    (0, 0.1, 0),
                    "Flutter",
                ),
            ),
        ],
        1.2,
        M["core"],
    )
    motions["sixInches"] = clip(
        [
            (
                0,
                pose(
                    merge(
                        {"root": {"flexion": -90}},
                        {"thigh_r": {"flexion": 15}, "shin_r": {"flexion": 5}, "thigh_l": {"flexion": 15}, "shin_l": {"flexion": 5}, "upper_arm_r": {"flexion": -15}, "upper_arm_l": {"flexion": -15}},
                    ),
                    (0, 0.1, 0),
                    "Hold six inches",
                ),
            ),
            (
                1,
                pose(
                    merge(
                        {"root": {"flexion": -90}},
                        {"thigh_r": {"flexion": 18}, "shin_r": {"flexion": 5}, "thigh_l": {"flexion": 12}, "shin_l": {"flexion": 5}},
                    ),
                    (0, 0.1, 0),
                    "Stay tight",
                ),
            ),
        ],
        3.0,
        M["core"],
    )

    # Lift gaps
    motions["jumpShrug"] = clip(
        [
            (0, pose(merge(stand_arms(), spine(-4), {"thigh_r": {"flexion": 35}, "shin_r": {"flexion": 45}, "thigh_l": {"flexion": 35}, "shin_l": {"flexion": 45}, "upper_arm_r": {"flexion": 20, "abduction": 10}, "upper_arm_l": {"flexion": 20, "abduction": 10}, "shoulder_r": {"elevation": 0}, "shoulder_l": {"elevation": 0}}), (0, STAND_Y, 0), "Load")),
            (0.35, pose(merge(stand_arms(), spine(-2), {"thigh_r": {"flexion": 5}, "shin_r": {"flexion": 5}, "thigh_l": {"flexion": 5}, "shin_l": {"flexion": 5}, "upper_arm_r": {"flexion": 30, "abduction": 15}, "upper_arm_l": {"flexion": 30, "abduction": 15}, "shoulder_r": {"elevation": 25}, "shoulder_l": {"elevation": 25}}), (0, STAND_Y + 0.12, 0), "Jump shrug")),
            (0.7, pose(merge(stand_arms(), spine(-2), {"thigh_r": {"flexion": 25}, "shin_r": {"flexion": 35}, "thigh_l": {"flexion": 25}, "shin_l": {"flexion": 35}, "shoulder_r": {"elevation": 5}, "shoulder_l": {"elevation": 5}}), (0, STAND_Y + 0.02, 0), "Land")),
            (1, pose(merge(stand_arms(), spine(-4), {"thigh_r": {"flexion": 35}, "shin_r": {"flexion": 45}, "thigh_l": {"flexion": 35}, "shin_l": {"flexion": 45}}), (0, STAND_Y, 0), "Reset")),
        ],
        1.6,
        M["shoulders"],
    )
    motions["stepUp"] = clip(
        [
            (0, pose(merge(stand_arms(), spine(-2), {"thigh_r": {"flexion": 70}, "shin_r": {"flexion": 80}, "thigh_l": {"flexion": 5}, "shin_l": {"flexion": 5}}), (-0.05, STAND_Y, 0), "Step to side")),
            (0.5, pose(merge(stand_arms(), spine(-2), {"thigh_r": {"flexion": 5}, "shin_r": {"flexion": 5}, "thigh_l": {"flexion": 70}, "shin_l": {"flexion": 90}}), (0.05, STAND_Y + 0.08, 0), "Drive up")),
            (1, pose(merge(stand_arms(), spine(-2), {"thigh_r": {"flexion": 5}, "shin_r": {"flexion": 5}, "thigh_l": {"flexion": 5}, "shin_l": {"flexion": 5}}), (0.05, STAND_Y + 0.08, 0), "Stand tall")),
        ],
        2.4,
        M["quads"],
    )
    motions["runArms"] = clip(
        [
            (0, pose(merge(spine(-2), run_arms(0), {"thigh_r": {"flexion": 5}, "thigh_l": {"flexion": 5}, "shin_r": {"flexion": 5}, "shin_l": {"flexion": 5}}), (0, STAND_Y, 0), "Arm swing")),
            (0.5, pose(merge(spine(-2), run_arms(0.5), {"thigh_r": {"flexion": 5}, "thigh_l": {"flexion": 5}, "shin_r": {"flexion": 5}, "shin_l": {"flexion": 5}}), (0, STAND_Y, 0), "Opposite swing")),
            (1, pose(merge(spine(-2), run_arms(1), {"thigh_r": {"flexion": 5}, "thigh_l": {"flexion": 5}}), (0, STAND_Y, 0), "Arm swing")),
        ],
        1.2,
        M["shoulders"],
    )
    motions["pushPress"] = clip(
        [
            (0, pose(merge(spine(-2), {"thigh_r": {"flexion": 40}, "shin_r": {"flexion": 55}, "thigh_l": {"flexion": 40}, "shin_l": {"flexion": 55}, "upper_arm_r": {"flexion": 90, "abduction": 40, "rotation": -40}, "upper_arm_l": {"flexion": 90, "abduction": 40, "rotation": -40}, "forearm_r": {"flexion": 90}, "forearm_l": {"flexion": 90}, "radius_r": {"supination": -90}, "radius_l": {"supination": -90}}), (0, STAND_Y, 0), "Dip")),
            (0.45, pose(merge(spine(-4), {"thigh_r": {"flexion": 5}, "shin_r": {"flexion": 5}, "thigh_l": {"flexion": 5}, "shin_l": {"flexion": 5}, "upper_arm_r": {"flexion": 170, "abduction": 10, "rotation": -20}, "upper_arm_l": {"flexion": 170, "abduction": 10, "rotation": -20}, "forearm_r": {"flexion": 5}, "forearm_l": {"flexion": 5}, "radius_r": {"supination": -90}, "radius_l": {"supination": -90}}), (0, STAND_Y + 0.04, 0), "Drive overhead")),
            (1, pose(merge(spine(-2), {"thigh_r": {"flexion": 40}, "shin_r": {"flexion": 55}, "thigh_l": {"flexion": 40}, "shin_l": {"flexion": 55}, "upper_arm_r": {"flexion": 90, "abduction": 40, "rotation": -40}, "upper_arm_l": {"flexion": 90, "abduction": 40, "rotation": -40}, "forearm_r": {"flexion": 90}, "forearm_l": {"flexion": 90}}), (0, STAND_Y, 0), "Reset")),
        ],
        2.0,
        M["shoulders"],
    )

    # Map exercise id -> motion key (same names mostly)
    # Export under motion keys; index.html maps exercise id -> motion key via EX.m
    return motions


def main():
    root = Path(__file__).resolve().parents[1]
    motions = build()
    out = root / "hmrig" / "motions.json"
    out.write_text(json.dumps(motions, separators=(",", ":")))
    print(f"Wrote {len(motions)} clips to {out} ({out.stat().st_size} bytes)")
    print(", ".join(sorted(motions)))


if __name__ == "__main__":
    main()
