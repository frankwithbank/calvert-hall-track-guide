/**
 * human-muscle-rig viewer for Calvert Hall gap exercises.
 * Lazy-loads three.js + lite meshopt GLB, poses by named joint angles.
 * MIT code adapted from robin38n/human-muscle-rig viewer engine (compose/ease/rhythm).
 */
import * as THREE from "three";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { MeshoptDecoder } from "three/addons/libs/meshopt_decoder.module.js";

const BASE = new URL(".", import.meta.url).href;
const IDENTITY = new THREE.Quaternion();
const _q = new THREE.Quaternion();
const _v = new THREE.Vector3();
const _v2 = new THREE.Vector3();
const rad = THREE.MathUtils.degToRad;
const SOLE = 0.03;

function carriedBy(joints, q) {
  return joints.reduce((carried, j) => carried.multiply(q[j]), new THREE.Quaternion());
}

class Rig {
  constructor(meta) {
    this.index = new Map(meta.joints.map((j, i) => [j.name, i]));
    this.joints = meta.joints.map((j, i) => {
      const parent = j.parent == null ? -1 : this.index.get(j.parent);
      const position = new THREE.Vector3(...j.position);
      const offset =
        parent < 0 ? position.clone() : position.clone().sub(new THREE.Vector3(...meta.joints[parent].position));
      return {
        name: j.name,
        index: i,
        parent,
        position,
        offset,
        dof: Object.entries(j.dof || {}).map(([name, axis]) => [name, new THREE.Vector3(...axis).normalize()]),
        ease: j.ease && { of: this.index.get(j.ease.of), share: j.ease.share },
        keeps: j.keeps === undefined ? undefined : this.index.get(j.keeps),
        driven: !!j.driven,
      };
    });
    this.brought = [];
    for (const [target, sources] of Object.entries(meta.drivers?.with || {})) {
      const [joint, dof] = target.split(".");
      for (const [source, share] of Object.entries(sources)) {
        const [of, by] = source.split(".");
        for (const side of ["_r", "_l"]) this.brought.push({ joint: joint + side, dof, of: of + side, by, share });
      }
    }
    this.rhythm = meta.drivers?.shoulder_rhythm || null;
    this.arms = [];
    if (this.rhythm) {
      for (const side of ["_r", "_l"]) {
        const arm = this.index.get(this.rhythm.arm + side);
        const child = this.joints.findIndex((j) => j.parent === arm && !j.ease && j.keeps === undefined);
        const bone = this.joints[child].position.clone().sub(this.joints[arm].position).normalize();
        const turns = Object.entries(this.rhythm.split).map(([target, part]) => {
          const [joint, dof] = target.split(".");
          return { joint: this.index.get(joint + side), dof, part };
        });
        const girdle = [];
        const turned = new Set(turns.map((t) => t.joint));
        for (let j = this.joints[arm].parent; turned.size; j = this.joints[j].parent) {
          girdle.unshift(j);
          turned.delete(j);
        }
        this.arms.push({ arm, bone, girdle, turns });
      }
    }
    this.follows = [];
    for (const f of meta.drivers?.follow || []) {
      for (const [side, flip] of [
        ["_r", 1],
        ["_l", -1],
      ]) {
        const joint = this.index.get(f.joint + side);
        const leader = this.index.get(f.of + side);
        this.follows.push({
          joint,
          leader,
          point: new THREE.Vector3(f.point[0] * flip, f.point[1], f.point[2]),
        });
      }
    }
  }

  compose(joint, angles, out = new THREE.Quaternion()) {
    out.identity();
    for (const [name, axis] of this.joints[joint].dof) {
      const a = angles?.[name];
      if (a) out.multiply(_q.setFromAxisAngle(axis, rad(a)));
    }
    return out;
  }

  solve(given) {
    const angles = { ...given };
    for (const { joint, dof, of, by, share } of this.brought) {
      const own = angles[joint];
      angles[joint] = { ...own, [dof]: (own?.[dof] || 0) + share * (given[of]?.[by] || 0) };
    }
    const q = this.joints.map((j) => this.compose(j.index, angles[j.name]));
    if (this.rhythm) {
      for (const arm of this.arms) {
        const turn = this.#turn(arm, q[arm.arm]);
        const driven = new Map();
        for (const { joint, dof, part } of arm.turns) {
          const own = driven.get(joint) || { ...angles[this.joints[joint].name] };
          own[dof] = (own[dof] || 0) + turn * part;
          driven.set(joint, own);
        }
        for (const [joint, own] of driven) this.compose(joint, own, q[joint]);
        q[arm.arm].premultiply(carriedBy(arm.girdle, q).invert());
      }
    }
    for (const { joint, leader, point } of this.follows) {
      const moved = point.clone();
      for (let j = leader; j !== this.joints[joint].parent; j = this.joints[j].parent) {
        moved.sub(this.joints[j].position).applyQuaternion(q[j]).add(this.joints[j].position);
      }
      const origin = this.joints[joint].position;
      q[joint].setFromUnitVectors(point.clone().sub(origin).normalize(), moved.sub(origin).normalize());
    }
    for (const { index, ease } of this.joints) {
      if (ease) q[index].slerpQuaternions(IDENTITY, q[ease.of], ease.share);
    }
    for (const { index, parent, keeps } of this.joints) {
      if (keeps !== undefined) q[index].copy(this.#between(q, parent, keeps));
    }
    return q;
  }

  #between(q, a, b) {
    const out = new THREE.Quaternion();
    const down = [];
    while (a !== b) {
      if (a > b) {
        out.multiply(_q.copy(q[a]).invert());
        a = this.joints[a].parent;
      } else {
        down.push(b);
        b = this.joints[b].parent;
      }
    }
    for (const j of down.reverse()) out.multiply(q[j]);
    return out;
  }

  #turn(arm, armRotation) {
    const { from, share, limit } = this.rhythm;
    const rhythm = (degrees) => THREE.MathUtils.clamp((degrees - from) * share, 0, limit);
    const direction = _v.copy(arm.bone).applyQuaternion(armRotation);
    const lifted = THREE.MathUtils.radToDeg(Math.acos(THREE.MathUtils.clamp(arm.bone.dot(direction), -1, 1)));
    const behind = THREE.MathUtils.radToDeg(Math.asin(THREE.MathUtils.clamp(-direction.z, 0, 1)));
    return rhythm(lifted) - 2 * rhythm(behind);
  }
}

function lerpAngles(a, b, t) {
  const out = {};
  const keys = new Set([...Object.keys(a || {}), ...Object.keys(b || {})]);
  for (const joint of keys) {
    const aj = a?.[joint] || {};
    const bj = b?.[joint] || {};
    const dofs = new Set([...Object.keys(aj), ...Object.keys(bj)]);
    out[joint] = {};
    for (const d of dofs) out[joint][d] = (aj[d] || 0) + ((bj[d] || 0) - (aj[d] || 0)) * t;
  }
  return out;
}

function lerpVec3(a, b, t) {
  return [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t];
}

function ease(t) {
  return t * t * (3 - 2 * t);
}

export class RigPlayer {
  constructor(canvas, opts = {}) {
    this.canvas = canvas;
    this.accent = opts.accent || "#FF5C70";
    this.background = opts.background || "#0B0B0C";
    this.playing = true;
    this.speed = 1;
    this.clock = 0;
    this.clip = null;
    this.clipId = null;
    this.sex = "male";
    this.muscle = 0;
    this._raf = 0;
    this._drag = null;
    this._theta = 0.45;
    this._phi = 0.28;
    this._radius = 2.8;
    this._camTarget = new THREE.Vector3(0, 0.95, 0);
    this._userOrbit = false;
    this._followCamera = true;
    this._ready = null;
    this._bones = null;
    this._root = null;
    this._rig = null;
    this._meta = null;
    this._palette = null;
    this._paletteData = null;
    this._defaultColors = null;
    this._motions = null;
    this._label = "";
    this._last = performance.now();
    this._onMuscle = opts.onMuscle || null;
    this._propMeshes = new Map();
    this._propAttach = new Map();
    this._setupRenderer();
    this._bindPointer();
  }

  setColors(accent, background) {
    this.accent = accent;
    this.background = background;
    if (this.renderer) this.renderer.setClearColor(new THREE.Color(background), 1);
    if (this.scene) {
      this.scene.background = new THREE.Color(background);
      if (this._hemi) this._hemi.color = new THREE.Color(accent);
    }
  }

  get label() {
    return this._label;
  }

  async ensure() {
    if (this._ready) return this._ready;
    this._ready = this._loadAssets();
    return this._ready;
  }

  async load(motionId, sex = "male") {
    await this.ensure();
    if (sex !== this.sex) {
      this.sex = sex;
      await this._loadBody(sex);
    }
    const clip = this._motions[motionId];
    if (!clip) throw new Error("missing motion " + motionId);
    this.clip = clip;
    this.clipId = motionId;
    this.clock = 0;
    this.muscle = 0;
    this._userOrbit = false;
    this._setupProps(clip);
    this._applyHighlight();
    this._fitCameraToClip();
    this._sample(0);
    this.play();
    return true;
  }

  play() {
    this.playing = true;
    this._last = performance.now();
    if (!this._raf) this._loop();
  }

  pause() {
    this.playing = false;
  }

  select(index) {
    this.muscle = index | 0;
    this._applyHighlight();
    if (this._onMuscle) this._onMuscle(this.muscle);
  }

  dispose() {
    this.pause();
    cancelAnimationFrame(this._raf);
    this._raf = 0;
    if (this.renderer) {
      this.renderer.dispose();
      this.renderer = null;
    }
  }

  _setupRenderer() {
    const renderer = new THREE.WebGLRenderer({ canvas: this.canvas, antialias: true, alpha: false, powerPreference: "high-performance" });
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    renderer.outputColorSpace = THREE.SRGBColorSpace;
    renderer.setClearColor(new THREE.Color(this.background), 1);
    this.renderer = renderer;
    this.scene = new THREE.Scene();
    this.scene.background = new THREE.Color(this.background);
    this.camera = new THREE.PerspectiveCamera(32, 1, 0.05, 30);
    this._hemi = new THREE.HemisphereLight(this.accent, "#222222", 0.55);
    this.scene.add(this._hemi);
    const key = new THREE.DirectionalLight(0xffffff, 1.1);
    key.position.set(1.5, 2.2, 1.2);
    this.scene.add(key);
    const fill = new THREE.DirectionalLight(0xffffff, 0.35);
    fill.position.set(-1.2, 1.0, -0.8);
    this.scene.add(fill);
    const floor = new THREE.Mesh(
      new THREE.CircleGeometry(1.8, 48),
      new THREE.MeshBasicMaterial({ color: 0x151518, transparent: true, opacity: 0.9 })
    );
    floor.rotation.x = -Math.PI / 2;
    floor.position.y = 0;
    this.scene.add(floor);
    this._floor = floor;
    this._resize();
  }

  _bindPointer() {
    const el = this.canvas;
    const onDown = (e) => {
      this._drag = { x: e.clientX ?? e.touches?.[0]?.clientX, y: e.clientY ?? e.touches?.[0]?.clientY };
    };
    const onMove = (e) => {
      if (!this._drag) return;
      const x = e.clientX ?? e.touches?.[0]?.clientX;
      const y = e.clientY ?? e.touches?.[0]?.clientY;
      const dx = x - this._drag.x;
      const dy = y - this._drag.y;
      this._drag = { x, y };
      this._userOrbit = true;
      this._theta -= dx * 0.005;
      this._phi = Math.max(0.08, Math.min(1.35, this._phi + dy * 0.005));
    };
    const onUp = () => {
      this._drag = null;
    };
    el.addEventListener("pointerdown", onDown);
    window.addEventListener("pointermove", onMove);
    window.addEventListener("pointerup", onUp);
    el.addEventListener(
      "wheel",
      (e) => {
        e.preventDefault();
        this._userOrbit = true;
        this._radius = Math.max(1.4, Math.min(6.5, this._radius + e.deltaY * 0.002));
      },
      { passive: false }
    );
    this._onResize = () => this._resize();
    window.addEventListener("resize", this._onResize);
  }

  _resize() {
    if (!this.renderer) return;
    const parent = this.canvas.parentElement || this.canvas;
    const w = Math.max(1, parent.clientWidth || 320);
    const h = Math.max(1, parent.clientHeight || 320);
    this.renderer.setSize(w, h, false);
    this.camera.aspect = w / h;
    this.camera.updateProjectionMatrix();
  }

  async _loadAssets() {
    const [meta, motions] = await Promise.all([
      fetch(BASE + "meta.json").then((r) => {
        if (!r.ok) throw new Error("meta " + r.status);
        return r.json();
      }),
      fetch(BASE + "motions.json").then((r) => {
        if (!r.ok) throw new Error("motions " + r.status);
        return r.json();
      }),
    ]);
    this._meta = meta;
    this._motions = motions;
    this._rig = new Rig(meta);
    this._initPalette(meta);
    await this._loadBody(this.sex);
  }

  _initPalette(meta) {
    const { cells, cellPixels, rows, width, height, shadeMin } = meta.palette;
    const data = new Uint8Array(width * height * 4);
    const tex = new THREE.DataTexture(data, width, height, THREE.RGBAFormat);
    tex.colorSpace = THREE.SRGBColorSpace;
    tex.flipY = false;
    tex.minFilter = tex.magFilter = THREE.LinearFilter;
    tex.generateMipmaps = false;
    this._palette = tex;
    this._paletteData = data;
    this._paletteInfo = { cells, cellPixels, rows, width, height, shadeMin };
    const layerColor = new Map((meta.layers || []).map((l) => [l.id, l.defaultColor]));
    this._defaultColors = new Map(
      meta.structures.map((s) => [s.id, s.defaultColor || layerColor.get(s.layer) || [180, 140, 130]])
    );
    this._structures = meta.structures;
    this._paintDefaults();
  }

  _paint(cell, rgb, alpha = 255, floor) {
    const { cellPixels, rows, width, shadeMin } = this._paletteInfo;
    const f0 = floor ?? shadeMin;
    const data = this._paletteData;
    for (let row = 0; row < rows; row++) {
      const f = f0 + (1 - f0) * (row / (rows - 1));
      for (let p = 0; p < cellPixels; p++) {
        const i = (row * width + cell * cellPixels + p) * 4;
        data[i] = Math.round(rgb[0] * f);
        data[i + 1] = Math.round(rgb[1] * f);
        data[i + 2] = Math.round(rgb[2] * f);
        data[i + 3] = alpha;
      }
    }
  }

  _paintDefaults() {
    for (const s of this._structures) this._paint(s.cell, this._defaultColors.get(s.id));
    for (const p of this._meta.patches || []) {
      const cover = this._structures.find((s) => s.id === p.covering);
      if (cover) this._paint(p.cell, this._defaultColors.get(cover.id));
    }
    this._palette.needsUpdate = true;
  }

  _expandMuscleRef(id) {
    const group = (this._meta.groups || []).find((g) => g.id === id);
    const out = group ? group.structures.slice() : [];
    if (!group) {
      const ids = new Set([id]);
      if (!id.endsWith("_r") && !id.endsWith("_l")) {
        ids.add(id + "_r");
        ids.add(id + "_l");
      }
      out.push(...ids);
    }
    // Plantar fascia rides with foot-muscle highlights for roll-foot cues.
    if (id === "foot_muscles") {
      out.push("plantar_aponeurosis_r", "plantar_aponeurosis_l", "long_plantar_ligament_r", "long_plantar_ligament_l");
    }
    return out;
  }

  _muscleList() {
    if (!this.clip) return [];
    const m = this.clip.muscles || {};
    return [...(m.drives || []), ...(m.assists || [])];
  }

  _applyHighlight() {
    if (!this._palette) return;
    this._paintDefaults();
    if (!this.clip) return;
    const accent = new THREE.Color(this.accent);
    const rgb = [Math.round(accent.r * 255), Math.round(accent.g * 255), Math.round(accent.b * 255)];
    const list = this._muscleList();
    let targets = [];
    if (this.muscle <= 0) {
      for (const id of list) targets.push(...this._expandMuscleRef(id));
    } else {
      const id = list[this.muscle - 1];
      if (!id) return;
      targets = this._expandMuscleRef(id);
    }
    const set = new Set(targets);
    for (const s of this._structures) {
      if (set.has(s.id)) this._paint(s.cell, rgb);
    }
    for (const p of this._meta.patches || []) {
      if ((p.deep || []).some((d) => set.has(d))) this._paint(p.cell, rgb);
    }
    this._palette.needsUpdate = true;
  }

  muscleChips() {
    if (!this.clip) return [];
    const m = this.clip.muscles || {};
    const drives = m.drives || [];
    const assists = m.assists || [];
    const pretty = (id) => {
      const g = (this._meta.groups || []).find((x) => x.id === id);
      if (g?.names?.en) return g.names.en;
      return id.replace(/_r$|_l$/, "").replace(/_/g, " ").replace(/\b\w/g, (c) => c.toUpperCase());
    };
    return [
      { id: 0, name: "All muscles" },
      ...drives.map((id, i) => ({ id: i + 1, name: pretty(id), role: "drive" })),
      ...assists.map((id, i) => ({ id: drives.length + i + 1, name: pretty(id), role: "assist" })),
    ];
  }

  async _loadBody(sex) {
    const file = sex === "female" ? "female.lite.meshopt.glb" : "male.lite.meshopt.glb";
    const loader = new GLTFLoader();
    loader.setMeshoptDecoder(MeshoptDecoder);
    const gltf = await loader.loadAsync(BASE + file);
    if (this._root) this.scene.remove(this._root);
    this._root = gltf.scene;
    this.scene.add(this._root);
    this._bones = new Map();
    this._root.traverse((o) => {
      if (o.isBone) this._bones.set(o.name, o);
      if (o.isSkinnedMesh) {
        o.frustumCulled = false;
        o.material = o.material.clone();
        o.material.map = this._palette;
        o.material.side = THREE.DoubleSide;
        o.material.needsUpdate = true;
      }
    });
  }

  _poseAt(time, updateCamera) {
    if (!this.clip || !this._rig || !this._bones) return null;
    const keys = this.clip.keys;
    const dur = this.clip.duration || 2;
    let t = ((time % dur) + dur) % dur;
    let i = 0;
    while (i < keys.length - 2 && keys[i + 1].t <= t) i++;
    const a = keys[i];
    const b = keys[Math.min(i + 1, keys.length - 1)];
    const span = Math.max(1e-6, b.t - a.t);
    const u = ease(Math.min(1, Math.max(0, (t - a.t) / span)));
    const angles = lerpAngles(a.angles, b.angles, u);
    const rootT = lerpVec3(a.rootTranslation || [0, 0.073, 0], b.rootTranslation || [0, 0.073, 0], u);
    const stance = (a.stance !== false) || (b.stance !== false);
    const q = this._rig.solve(angles);
    for (let j = 0; j < this._rig.joints.length; j++) {
      const bone = this._bones.get(this._rig.joints[j].name);
      if (bone) bone.quaternion.copy(q[j]);
    }
    const rootBone = this._bones.get("root");
    if (rootBone) {
      rootBone.position.set(
        this._rig.joints[0].offset.x + rootT[0],
        this._rig.joints[0].offset.y + rootT[1],
        this._rig.joints[0].offset.z + rootT[2]
      );
    }
    this._root.updateMatrixWorld(true);
    this._applyFloorContact(stance);
    this._root.updateMatrixWorld(true);
    this._updateProps(a, b, u);
    this._seatPropContact();
    this._label = u < 0.5 ? a.label || "" : b.label || "";
    if (updateCamera) this._updateCamera();
    return { rootT, stance };
  }

  _setupProps(clip) {
    for (const mesh of this._propMeshes.values()) {
      this.scene.remove(mesh);
      mesh.geometry?.dispose?.();
      mesh.material?.dispose?.();
    }
    this._propMeshes.clear();
    this._propAttach = new Map();
    for (const def of clip.props || []) {
      if (def.kind !== "sphere") continue;
      const r = def.radius || 0.035;
      const mesh = new THREE.Mesh(
        new THREE.SphereGeometry(r, 24, 16),
        new THREE.MeshStandardMaterial({
          color: new THREE.Color(def.color || "#9a6b42"),
          roughness: 0.78,
          metalness: 0.05,
        })
      );
      mesh.castShadow = false;
      mesh.receiveShadow = false;
      this.scene.add(mesh);
      const id = def.id || "ball";
      this._propMeshes.set(id, mesh);
      if (def.attach) this._propAttach.set(id, def.attach);
    }
  }

  _updateProps(a, b, u) {
    if (!this._propMeshes.size) return;
    const ap = a.props || {};
    const bp = b.props || {};
    for (const [id, mesh] of this._propMeshes) {
      const pa = ap[id];
      const pb = bp[id] || pa;
      if (!pa && !pb) {
        mesh.visible = false;
        continue;
      }
      mesh.visible = true;
      const from = pa || pb;
      const to = pb || pa;
      const x = from[0] + (to[0] - from[0]) * u;
      const y = from[1] + (to[1] - from[1]) * u;
      const z = from[2] + (to[2] - from[2]) * u;
      mesh.userData.propLocal = [x, y, z];
      this._placePropMesh(id, mesh, x, y, z);
    }
  }

  _placePropMesh(id, mesh, x, y, z) {
    const attach = this._propAttach.get(id);
    if (attach) {
      const bone = this._bones.get(attach);
      if (bone) {
        bone.getWorldPosition(_v);
        bone.getWorldQuaternion(_q);
        // Local offset in the attached foot frame; keep the ball on the floor.
        _v2.set(x, 0, z).applyQuaternion(_q).add(_v);
        const radius = mesh.geometry?.parameters?.radius || 0.035;
        mesh.position.set(_v2.x, Math.max(y, radius), _v2.z);
        return;
      }
    }
    mesh.position.set(x, y, z);
  }

  _seatPropContact() {
    // Lift only the attached rolling foot onto the ball; plant foot stays pinned.
    if (!this._propAttach?.size) return;
    for (const [id, boneName] of this._propAttach) {
      const mesh = this._propMeshes.get(id);
      const bone = this._bones.get(boneName);
      if (!mesh?.visible || !bone) continue;
      const radius = mesh.geometry?.parameters?.radius || 0.035;
      bone.getWorldPosition(_v);
      const sole = _v.y - SOLE;
      const top = mesh.position.y + radius * 0.9;
      const need = top - sole;
      if (need <= 0.002) continue;
      const parent = bone.parent;
      if (!parent) continue;
      const before = bone.getWorldPosition(new THREE.Vector3());
      const after = before.clone().add(new THREE.Vector3(0, need, 0));
      parent.worldToLocal(after);
      parent.worldToLocal(before);
      bone.position.add(after.sub(before));
      this._root.updateMatrixWorld(true);
      // Re-pin support foot, then refresh ball under the seated foot.
      this._applyFloorContact(true);
      this._root.updateMatrixWorld(true);
      const loc = mesh.userData.propLocal || [0, radius, 0];
      this._placePropMesh(id, mesh, loc[0], loc[1], loc[2]);
    }
  }

  _soleY(side) {
    const foot = this._bones.get("foot" + side);
    if (!foot) return 0;
    foot.getWorldPosition(_v);
    return _v.y - SOLE;
  }

  _bodyPointY(name) {
    const bone = this._bones.get(name);
    if (!bone) return 0;
    bone.getWorldPosition(_v);
    return _v.y;
  }

  _applyFloorContact(stance) {
    const rootBone = this._bones.get("root");
    if (!rootBone) return;
    const mode = this.clip.contact || "feet";
    if (mode === "none") return;
    if (mode === "back") {
      const y = Math.min(this._bodyPointY("pelvis"), this._bodyPointY("spine_01"), this._bodyPointY("spine_02"));
      rootBone.position.y += 0.03 - y;
      return;
    }
    if (mode === "side") {
      const y = Math.min(this._bodyPointY("pelvis"), this._soleY("_l"), this._soleY("_r"));
      rootBone.position.y += 0.02 - y;
      return;
    }
    if (mode === "plantLeft") {
      const yl = this._soleY("_l");
      rootBone.position.y -= yl;
      return;
    }
    if (mode === "plantRight") {
      const yr = this._soleY("_r");
      rootBone.position.y -= yr;
      return;
    }
    const yr = this._soleY("_r");
    const yl = this._soleY("_l");
    const lowest = Math.min(yr, yl);
    // Support foot is the lower sole. Always pin that to the floor during
    // stance (and whenever any foot has sunk through), so a raised swing
    // leg never yanks the plant foot underground.
    if (stance || mode === "feetDual" || lowest < 0) rootBone.position.y -= lowest;
  }

  _worldBounds() {
    // Bone points only. SkinnedMesh AABB is often stale/inflated and blows out framing.
    const box = new THREE.Box3();
    const names = [
      "head", "neck", "pelvis", "spine_01", "spine_02", "spine_03", "spine_04", "spine_05",
      "thigh_r", "thigh_l", "shin_r", "shin_l", "foot_r", "foot_l",
      "upper_arm_r", "upper_arm_l", "forearm_r", "forearm_l", "hand_r", "hand_l",
      "shoulder_r", "shoulder_l",
    ];
    for (const name of names) {
      const bone = this._bones.get(name);
      if (!bone) continue;
      bone.getWorldPosition(_v);
      box.expandByPoint(_v);
    }
    // Approximate crown and soles beyond joint centers.
    const head = this._bones.get("head");
    if (head) {
      head.getWorldPosition(_v);
      _v.y += 0.14;
      box.expandByPoint(_v);
    }
    for (const side of ["_r", "_l"]) {
      const foot = this._bones.get("foot" + side);
      if (!foot) continue;
      foot.getWorldPosition(_v);
      const sole = _v.clone();
      sole.y -= SOLE;
      box.expandByPoint(sole);
      // toes forward in foot local +Z-ish world
      _v2.set(0, -SOLE, 0.08).applyQuaternion(foot.getWorldQuaternion(new THREE.Quaternion())).add(_v);
      box.expandByPoint(_v2);
    }
    for (const mesh of this._propMeshes.values()) {
      if (mesh.visible) box.expandByPoint(mesh.position);
    }
    return box;
  }

  _fitCameraToClip() {
    if (!this.clip) return;
    const boxes = [];
    const dur = this.clip.duration || 2;
    const samples = 20;
    let maxH = 0;
    let maxW = 0;
    for (let i = 0; i <= samples; i++) {
      this._poseAt((i / samples) * dur, false);
      const b = this._worldBounds();
      if (b.isEmpty()) continue;
      boxes.push(b.clone());
      const s = b.getSize(new THREE.Vector3());
      maxH = Math.max(maxH, s.y);
      maxW = Math.max(maxW, Math.max(s.x, s.z));
    }
    if (!boxes.length) return;
    // Mid-clip body for centering; full-ROM height/width for zoom.
    const mid = boxes[Math.floor(boxes.length / 2)];
    const center = mid.getCenter(new THREE.Vector3());
    this._camTarget.copy(center);
    const view = this.clip.view || "stand";
    if (view === "lying") {
      // Elevated oblique side view so a square canvas still shows both legs.
      this._theta = Math.PI * 0.42;
      this._phi = 0.78;
    } else if (view === "front") {
      // Face-on start; follow lateral travel so shoulders stay readable.
      this._theta = 0.08;
      this._phi = 0.16;
      this._camTarget.y = Math.max(0.85, center.y);
    } else if (view === "foot") {
      // Oblique lower-body close-up: foot, ball, and shin stay clear.
      this._theta = 0.55;
      this._phi = 0.32;
      const foot = this._bones.get("foot_r") || this._bones.get("foot_l");
      if (foot) {
        foot.getWorldPosition(_v);
        this._camTarget.set(_v.x, Math.max(0.28, _v.y + 0.18), _v.z);
      } else {
        this._camTarget.set(center.x, 0.35, center.z);
      }
    } else if (view === "lateral") {
      // Front-quarter so square shoulders read clearly while traveling sideways.
      this._theta = 0.48;
      this._phi = 0.18;
    } else if (view === "quad") {
      this._theta = 0.55;
      this._phi = 0.5;
    } else {
      this._theta = 0.35;
      this._phi = 0.14;
      // Bias framing slightly toward the feet so soles stay in a phone canvas.
      this._camTarget.y -= maxH * 0.04;
    }
    const aspect = Math.max(this.camera.aspect || 1, 0.6);
    const vFov = THREE.MathUtils.degToRad(this.camera.fov);
    const hFov = 2 * Math.atan(Math.tan(vFov / 2) * aspect);
    const padH = maxH * 1.12 + 0.1;
    const padW = maxW * 1.12 + 0.1;
    const fitH = padH / (2 * Math.tan(vFov / 2));
    const fitW = padW / (2 * Math.tan(hFov / 2));
    if (view === "lying") this._radius = Math.max(fitH, fitW) * 1.12;
    else if (view === "front") this._radius = Math.max(fitH * 1.1, Math.min(fitW * 0.95, fitH * 1.35));
    else if (view === "foot") this._radius = Math.max(1.15, Math.min(fitH, fitW) * 0.55);
    else if (view === "lateral") this._radius = Math.max(fitH * 1.08, Math.min(fitW * 0.95, fitH * 1.3));
    else this._radius = Math.max(fitH * 1.18, Math.min(fitW * 1.08, fitH * 1.4));
    this._radius = Math.max(view === "foot" ? 1.05 : 1.7, Math.min(this._radius, 4.8));
    this._floor.scale.setScalar(Math.max(1.3, maxW * 0.85));
    this._followCamera = true;
    this._updateCamera(true);
    this._ensureFrustumMargins();
  }

  _ensureFrustumMargins() {
    if (!this.camera || !this._bones) return;
    const points = [];
    for (const [name, dy] of [
      ["head", 0.16],
      ["foot_r", -SOLE - 0.02],
      ["foot_l", -SOLE - 0.02],
      ["hand_r", 0],
      ["hand_l", 0],
    ]) {
      const bone = this._bones.get(name);
      if (!bone) continue;
      bone.getWorldPosition(_v);
      _v.y += dy;
      points.push(_v.clone());
    }
    for (const mesh of this._propMeshes.values()) {
      if (mesh.visible) points.push(mesh.position.clone());
    }
    const worstOf = () => {
      let worst = 0;
      for (const p of points) {
        _v2.copy(p).project(this.camera);
        worst = Math.max(worst, Math.abs(_v2.x), Math.abs(_v2.y));
      }
      return worst;
    };
    for (let guard = 0; guard < 12; guard++) {
      this._updateCamera(true);
      if (worstOf() <= 0.86) break;
      this._radius *= 1.06;
    }
    const view = this.clip.view || "stand";
    // Lying bodies are thin on a square canvas; nudge in until they fill it.
    if (view === "lying") {
      for (let guard = 0; guard < 10; guard++) {
        this._updateCamera(true);
        const w = worstOf();
        if (w >= 0.78) break;
        this._radius *= 0.94;
      }
    }
    if (view === "foot") {
      for (let guard = 0; guard < 8; guard++) {
        this._updateCamera(true);
        const w = worstOf();
        if (w >= 0.72) break;
        this._radius *= 0.94;
      }
    }
  }

  _updateCamera(force = false) {
    if ((this._followCamera || force) && !this._userOrbit && this._bones) {
      const view = this.clip?.view || "stand";
      if (view === "foot") {
        const foot = this._bones.get("foot_r") || this._bones.get("foot_l");
        const shin = this._bones.get("shin_r") || this._bones.get("shin_l");
        if (foot) {
          foot.getWorldPosition(_v);
          if (shin) {
            shin.getWorldPosition(_v2);
            _v.lerp(_v2, 0.35);
          }
          _v.y = Math.max(0.22, _v.y);
          if (force) this._camTarget.copy(_v);
          else this._camTarget.lerp(_v, 0.2);
        }
      } else {
        const box = this._worldBounds();
        if (!box.isEmpty()) {
          box.getCenter(_v2);
          if (view === "front") _v2.y = Math.max(0.85, _v2.y);
          if (force) this._camTarget.copy(_v2);
          else this._camTarget.lerp(_v2, 0.25);
        }
      }
    }
    const target = this._camTarget;
    const x = target.x + this._radius * Math.sin(this._theta) * Math.cos(this._phi);
    const y = target.y + this._radius * Math.sin(this._phi);
    const z = target.z + this._radius * Math.cos(this._theta) * Math.cos(this._phi);
    this.camera.position.set(x, Math.max(0.08, y), z);
    this.camera.lookAt(target);
  }

  _sample(time) {
    this._poseAt(time, true);
  }

  _loop = () => {
    this._raf = requestAnimationFrame(this._loop);
    const now = performance.now();
    const dt = Math.min(0.05, (now - this._last) / 1000);
    this._last = now;
    this._resize();
    if (this.playing && this.clip) {
      this.clock += dt * this.speed;
      this._sample(this.clock);
    } else if (this.clip) {
      this._sample(this.clock);
    }
    if (this.renderer) this.renderer.render(this.scene, this.camera);
  };
}
