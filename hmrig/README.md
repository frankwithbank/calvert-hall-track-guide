# human-muscle-rig integration

Anatomy 3D for Calvert Hall drills that do **not** already have a TalktoFit clip.

- `player.js` - ESM viewer (three.js from jsDelivr, named-angle pose solver, muscle highlight)
- `motions.json` - joint-angle keyframe clips generated from Classic coaching cues
- `meta.json` - slim metadata (joints, structures, groups, palette, drivers)
- `male.lite.meshopt.glb` / `female.lite.meshopt.glb` - lite meshopt figures from [human-muscle-rig](https://github.com/robin38n/human-muscle-rig) v1.2.0
- License texts and `NOTICE.md` for attribution

TalktoFit exercises stay on the TalktoFit player. This folder is only used when `RIG_MAP` matches and `TTF_MAP` does not.

Regenerate motions:

```bash
python3 scripts/gen-hmrig-motions.py
```
