# Third-party licenses

## TalktoFit 3D Exercises

Interactive 3D exercise clips and the web player come from
[TalktoFit 3D Exercises](https://github.com/cihataykas/talktofit-3d-exercises)
(v2.2.4), MIT License. Copyright (c) 2026 Mustafa Cihat Aykaş.

Full license text: [talktofit/LICENSE](talktofit/LICENSE)

Motion files and shared body/equipment assets are loaded on demand from the
upstream release via jsDelivr. This guide vendors a minified copy of the web
player (`talktofit/exercise-player.js`) and a slim exercise catalog subset.

## gym3d equipment meshes

Some TalktoFit clips use gym bench meshes from
[gym3d](https://github.com/devteamdrew/gym3d) (MIT License, Copyright (c) 2026
devteamdrew), as documented in TalktoFit's provenance. Those meshes are not
copied into this repository; they load from the TalktoFit data CDN when an
exercise needs them (for example incline dumbbell press).

License text kept for compliance: [talktofit/gym3d-LICENSE.txt](talktofit/gym3d-LICENSE.txt)

## human-muscle-rig

Anatomy models for drills and lifts that do not have a TalktoFit match come from
[human-muscle-rig](https://github.com/robin38n/human-muscle-rig) (v1.2.0).

- Repository code (pipeline, viewer engine ideas used in `hmrig/player.js`):
  MIT License. Copyright (c) 2026 Robin Neubauer.
  Full text: [hmrig/LICENSE-MIT.txt](hmrig/LICENSE-MIT.txt)
- Release assets (lite meshopt GLB files, metadata): Creative Commons
  Attribution 4.0 International (CC BY 4.0).
  Full text: [hmrig/LICENSE-CC-BY-4.0.txt](hmrig/LICENSE-CC-BY-4.0.txt)

Required attribution (also in [hmrig/NOTICE.md](hmrig/NOTICE.md)):

> human-muscle-rig © 2026 Robin Neubauer, licensed under CC BY 4.0
> (https://creativecommons.org/licenses/by/4.0/). Adapted from BodyParts3D,
> © The Database Center for Life Science licensed under CC Attribution 4.0
> International (https://dbarchive.biosciencedbc.jp/en/bodyparts3d/).

BodyParts3D source meshes are © The Database Center for Life Science
(CC BY 4.0). See the upstream NOTICE for additional third-party force and
fibre data credits (CC BY 4.0 and MIT).
