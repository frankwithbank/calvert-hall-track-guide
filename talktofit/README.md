# TalktoFit integration

Vendored web player and catalog subset for Calvert Hall Distance Drills and Lifts.

- `exercise-player.js` - minified ESM build of the TalktoFit web player (bundles three.js)
- `catalog-subset.json` - matched exercise metadata (muscles, mistakes) plus the id map
- `LICENSE` - TalktoFit MIT license
- `gym3d-LICENSE.txt` - MIT license for gym3d equipment meshes used by some clips

Clip binaries, rigs, skins, and equipment load lazily from:

`https://cdn.jsdelivr.net/gh/cihataykas/talktofit-3d-exercises@v2.2.4/data`

Upstream: https://github.com/cihataykas/talktofit-3d-exercises
