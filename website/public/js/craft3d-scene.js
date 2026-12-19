  import * as THREE from 'https://cdn.jsdelivr.net/npm/three@0.186.1/build/three.module.js';

  const canvas = document.getElementById('craft3DCanvas');
  const hint = document.getElementById('craft3DHint');
  if (!canvas) throw new Error('no craft3DCanvas');

  const BASE = '/website/';

  // Scene setup
  const scene = new THREE.Scene();
  scene.background = null;

  const camera = new THREE.PerspectiveCamera(30, 1, 0.1, 100);
  // Fixed angle — 75° from horizontal (15° tilt from straight down)
  camera.position.set(0, 6.5, 3.5);
  camera.lookAt(0, 0.3, 0);

  const renderer = new THREE.WebGLRenderer({ canvas, alpha: true, antialias: true });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));

  // Lighting
  const ambient = new THREE.AmbientLight(0xffffff, 0.85);
  scene.add(ambient);
  const dirLight = new THREE.DirectionalLight(0xfff5e0, 0.9);
  dirLight.position.set(3, 6, 4);
  scene.add(dirLight);
  const dirLight2 = new THREE.DirectionalLight(0xddeeff, 0.5);
  dirLight2.position.set(-3, 4, -2);
  scene.add(dirLight2);

  // Crafting table block — NO rotation, locked in place
  const loader = new THREE.TextureLoader();
  loader.crossOrigin = 'anonymous';

  // ── Mob texture cache: preload common mob textures at startup so they're
  //    available immediately (avoids intermittent 502/fallback during scenes)
  const mobTexCache = {};
  function getCachedMobTex(path) {
    if (mobTexCache[path]) return mobTexCache[path];
    var tex = loader.load(BASE + path);
    tex.magFilter = THREE.NearestFilter; tex.minFilter = THREE.NearestFilter;
    tex.generateMipmaps = false; tex.colorSpace = THREE.SRGBColorSpace;
    mobTexCache[path] = tex;
    return tex;
  }
  // preload common mob textures
  ['entity/illager/evoker.png', 'entity/zombie/zombie.png', 'entity/skeleton/skeleton.png',
   'entity/creeper/creeper.png', 'entity/enderman/enderman.png', 'textures/entity/blaze/blaze.png',
   'entity/illager/evoker.png'].forEach(function (p) {
    if (p.startsWith('entity/')) getCachedMobTex('textures/' + p);
  });
  // also preload Steve
  getCachedMobTex('textures/steve.png');
  // preload tool + common block textures (axe/sword for chop/attack, logs/leaves for trees)
  ['textures/items/diamond-axe.png', 'textures/items/diamond-sword.png',
   'textures/blocks/oak-log.png', 'textures/blocks/leaves.png'].forEach(function (p) {
    var t = loader.load(BASE + p);
    t.magFilter = THREE.NearestFilter; t.minFilter = THREE.NearestFilter;
    t.generateMipmaps = false; t.colorSpace = THREE.SRGBColorSpace;
    mobTexCache[p] = t;
  });
  const topTex = loader.load(BASE + 'textures/blocks/crafting-table-top.png', () => {
    if (hint) hint.hidden = true;
  });
  const sideTex = loader.load(BASE + 'textures/blocks/crafting-table-side.png');
  // CRITICAL: disable mipmaps + use NearestFilter for BOTH mag AND min
  // to keep the 16x16 pixel-art texture crisp at any scale (no blurriness)
  [topTex, sideTex].forEach(tex => {
    tex.magFilter = THREE.NearestFilter;
    tex.minFilter = THREE.NearestFilter;
    tex.generateMipmaps = false;
    tex.colorSpace = THREE.SRGBColorSpace;
  });

  const blockGeo = new THREE.BoxGeometry(2, 2, 2);
  const materials = [
    new THREE.MeshLambertMaterial({ map: sideTex }),
    new THREE.MeshLambertMaterial({ map: sideTex }),
    new THREE.MeshLambertMaterial({ map: topTex }),
    new THREE.MeshLambertMaterial({ color: 0x8B5A2B }),
    new THREE.MeshLambertMaterial({ map: sideTex }),
    new THREE.MeshLambertMaterial({ map: sideTex }),
  ];
  const tableBlock = new THREE.Mesh(blockGeo, materials);
  scene.add(tableBlock);

  // Items sit on a GROUP that is locked to the table (no rotation)
  const itemGroup = new THREE.Group();
  scene.add(itemGroup);

  // Camera animation: smooth transition between idle and recipe-view
  let camTargetX = 0, camTargetY = 6.5, camTargetZ = 3.5;
  let camLookX = 0, camLookY = 0.3, camLookZ = 0;
  let camAnimating = false;
  // helper to set camera target + lookAt in one go
  function camTo(x, y, z, lx, ly, lz) {
    camTargetX = x; camTargetY = y; camTargetZ = z;
    camLookX = lx; camLookY = ly; camLookZ = lz;
    camAnimating = true;
  }

  function clearItems() {
    // Remove all old item meshes + dispose geometry/materials
    while (itemGroup.children.length > 0) {
      const child = itemGroup.children[0];
      if (child.geometry) child.geometry.dispose();
      if (child.material) {
        var mats = Array.isArray(child.material) ? child.material : [child.material];
        mats.forEach(function(m){ if (m.map) m.map.dispose(); m.dispose(); });
      }
      itemGroup.remove(child);
    }
  }

  var __craft3dApi = {
    clearItems: clearItems,
    dropItem: function(itemName, slotIdx) {
      const url = BASE + 'textures/items/' + itemName + '.png';
      loader.load(url, (tex) => {
        tex.magFilter = THREE.NearestFilter;
        tex.minFilter = THREE.NearestFilter;
        tex.generateMipmaps = false;
        tex.colorSpace = THREE.SRGBColorSpace;
        createItemPlane(tex, slotIdx);
      }, undefined, () => {
        loader.load(BASE + 'textures/blocks/' + itemName + '.png', (tex) => {
          tex.magFilter = THREE.NearestFilter;
          tex.minFilter = THREE.NearestFilter;
          tex.generateMipmaps = false;
          tex.colorSpace = THREE.SRGBColorSpace;
          createItemPlane(tex, slotIdx);
        });
      });
    },
    showRecipe: function() {
      camTargetY = 7.5;
      camTargetZ = 1.5;
      camAnimating = true;
    },
    resetCamera: function() {
      clearItems();
      clearScene();
      camTargetY = 6.5;
      camTargetZ = 3.5;
      camAnimating = true;
    },
    showMobScene: function(itemName) {
      // Dispatch to the right discovery scene based on where the item is found
      var d = getDiscovery(itemName);
      if (d.type === 'mine_tree') startMineTreeScene(itemName, d.tree);
      else if (d.type === 'chest_loot') startChestLootScene(itemName);
      else startMobScene(itemName, d.mob); // mob_drop — pass the mob id
    },
    nextScene: function() {
      advanceScene();
    }
  };
  // expose the real API + flush any calls queued before the scene was ready
  window.__craft3D = __craft3dApi;
  if (typeof window.__craft3dReady === 'function') window.__craft3dReady(__craft3dApi);


  // ═══ MOB / CHEST DISCOVERY ANIMATION ═══
  // Scenes: 0=mob_approach, 1=mob_attack+drop, 2=zoom_item, 3=chest_fall, 4=chest_open+prize
  let sceneState = -1;
  let sceneItemMesh = null;
  let sceneMob = null;
  let sceneMobId = 'evoker';
  let sceneSteve = null;
  let sceneChest = null;
  let sceneChestLid = null;
  let sceneGroup = null;

  function clearScene() {
    if (sceneGroup) {
      scene.remove(sceneGroup);
      sceneGroup.traverse(obj => {
        if (obj.geometry) obj.geometry.dispose();
        if (obj.material) {
          var mats = Array.isArray(obj.material) ? obj.material : [obj.material];
          mats.forEach(function(m){ if (m.map) m.map.dispose(); m.dispose(); });
        }
      });
      sceneGroup = null;
    }
    sceneState = -1;
    sceneItemMesh = null;
    sceneMob = null;
    sceneSteve = null;
    sceneTree = null;
    sceneChest = null;
    sceneChestLid = null;
    var sb = document.getElementById('sceneBtns');
    if (sb) sb.hidden = true;
    var sn = document.getElementById('sceneNextBtn');
    if (sn) sn.hidden = false;
  }

  // Helper: set UV for a BoxGeometry face (CORRECT Three.js vertex order)
  // faceIdx: 0=right(+X), 1=left(-X), 2=top(+Y), 3=bottom(-Y), 4=front(+Z), 5=back(-Z)
  // x0,y0 = top-left pixel; x1,y1 = bottom-right pixel; s = texture size
  function setFaceUV(geo, faceIdx, x0, y0, x1, y1, s) {
    var base = faceIdx * 4;
    var uv = geo.attributes.uv;
    var u0 = x0 / s, u1 = x1 / s;
    var vTop = 1 - y0 / s, vBot = 1 - y1 / s;
    // Three.js BoxGeometry UV order: v0=TL, v1=TR, v2=BL, v3=BR
    uv.setXY(base,     u0, vTop);
    uv.setXY(base + 1, u1, vTop);
    uv.setXY(base + 2, u0, vBot);
    uv.setXY(base + 3, u1, vBot);
  }

  // Flip the U (horizontal) coordinate on the +X(right) and -X(left) faces.
  // Minecraft skin wrapping requires these side faces to be mirrored vs the
  // default BoxGeometry UV order, otherwise the head sides appear reversed.
  function flipSideUVs(geo) {
    var uv = geo.attributes.uv;
    [0, 1].forEach(function (faceIdx) {
      var base = faceIdx * 4;
      var ua = uv.getX(base), ub = uv.getX(base + 1);
      uv.setXY(base,     ub, uv.getY(base));
      uv.setXY(base + 1, ua, uv.getY(base + 1));
      uv.setXY(base + 2, ub, uv.getY(base + 2));
      uv.setXY(base + 3, ua, uv.getY(base + 3));
    });
    geo.attributes.uv.needsUpdate = true;
  }

  // ═══════════════════════════════════════════════════════════════
  //  REAL MINECRAFT PLAYER MODEL (UV-mapped skin + limb pivots)
  //  Limbs are pivot Groups at shoulder/hip so they can swing.
  //  userData.parts = { head, body, armR, armL, legR, legL }
  //  userData.lambertMats = materials that support emissive (for death flash)
  // ═══════════════════════════════════════════════════════════════
  function buildPlayerFromTexture(skinTex, scale) {
    skinTex.magFilter = THREE.NearestFilter;
    skinTex.minFilter = THREE.NearestFilter;
    skinTex.generateMipmaps = false;
    skinTex.colorSpace = THREE.SRGBColorSpace;

    var s = 64;
    var texH = (skinTex.image && skinTex.image.height) ? skinTex.image.height : 64;
    var isOld = texH < 64; // 64×32 old format → left limbs mirror right
    var mkMat = function () {
      return new THREE.MeshLambertMaterial({ map: skinTex, transparent: true, opacity: 1, side: THREE.DoubleSide });
    };

    var root = new THREE.Group();
    var P = {};
    var mats = [];

    // ── HEAD (8×8×8) ──
    var hs = 0.5 * scale;
    var headGeo = new THREE.BoxGeometry(hs, hs, hs);
    setFaceUV(headGeo, 4, 8, 8, 16, 16, s);    // front (face)
    setFaceUV(headGeo, 5, 24, 8, 32, 16, s);   // back
    setFaceUV(headGeo, 0, 0, 8, 8, 16, s);     // right
    setFaceUV(headGeo, 1, 16, 8, 24, 16, s);   // left
    setFaceUV(headGeo, 2, 8, 0, 16, 8, s);     // top
    setFaceUV(headGeo, 3, 16, 0, 24, 8, s);    // bottom
    flipSideUVs(headGeo); // mirror side faces so head sides aren't reversed
    var head = new THREE.Mesh(headGeo, mkMat());
    head.position.y = 1.5 * scale;
    root.add(head); P.head = head; mats.push(head.material);

    // ── BODY (8×12×4) ──
    var bw = 0.5 * scale, bh = 0.75 * scale, bd = 0.25 * scale;
    var bodyGeo = new THREE.BoxGeometry(bw, bh, bd);
    setFaceUV(bodyGeo, 4, 20, 20, 28, 32, s);
    setFaceUV(bodyGeo, 5, 32, 20, 40, 32, s);
    setFaceUV(bodyGeo, 0, 28, 20, 32, 32, s);
    setFaceUV(bodyGeo, 1, 16, 20, 20, 32, s);
    setFaceUV(bodyGeo, 2, 20, 16, 28, 20, s);
    setFaceUV(bodyGeo, 3, 28, 16, 36, 20, s);
    flipSideUVs(bodyGeo);
    var body = new THREE.Mesh(bodyGeo, mkMat());
    body.position.y = 0.85 * scale;
    root.add(body); P.body = body; mats.push(body.material);

    // ── LIMB builder: pivot Group at the joint, mesh hangs below ──
    var aw = 0.25 * scale, ah = 0.75 * scale, ad = 0.25 * scale;
    function buildLimb(uvs, px, py) {
      var geo = new THREE.BoxGeometry(aw, ah, ad);
      setFaceUV(geo, 4, uvs.f[0], uvs.f[1], uvs.f[2], uvs.f[3], s);
      setFaceUV(geo, 5, uvs.b[0], uvs.b[1], uvs.b[2], uvs.b[3], s);
      setFaceUV(geo, 0, uvs.r[0], uvs.r[1], uvs.r[2], uvs.r[3], s);
      setFaceUV(geo, 1, uvs.l[0], uvs.l[1], uvs.l[2], uvs.l[3], s);
      setFaceUV(geo, 2, uvs.t[0], uvs.t[1], uvs.t[2], uvs.t[3], s);
      setFaceUV(geo, 3, uvs.bt[0], uvs.bt[1], uvs.bt[2], uvs.bt[3], s);
      flipSideUVs(geo);
      var mesh = new THREE.Mesh(geo, mkMat());
      mesh.position.y = -ah / 2; // hang below the pivot (joint)
      var pivot = new THREE.Group();
      pivot.add(mesh);
      pivot.position.set(px, py, 0);
      mats.push(mesh.material);
      return pivot;
    }

    var armUVR = { f: [44, 20, 48, 32], b: [52, 20, 56, 32], r: [48, 20, 52, 32], l: [40, 20, 44, 32], t: [44, 16, 48, 20], bt: [48, 16, 52, 20] };
    var armUVL = isOld ? armUVR : { f: [36, 52, 40, 64], b: [44, 52, 48, 64], r: [40, 52, 44, 64], l: [32, 52, 36, 64], t: [36, 48, 40, 52], bt: [40, 48, 44, 52] };
    var legUVR = { f: [4, 20, 8, 32], b: [12, 20, 16, 32], r: [8, 20, 12, 32], l: [0, 20, 4, 32], t: [4, 16, 8, 20], bt: [8, 16, 12, 20] };
    var legUVL = isOld ? legUVR : { f: [20, 52, 24, 64], b: [28, 52, 32, 64], r: [24, 52, 28, 64], l: [16, 52, 20, 64], t: [20, 48, 24, 52], bt: [24, 48, 28, 52] };

    var shoulderY = 1.225 * scale, hipY = 0.525 * scale;
    P.armR = buildLimb(armUVR, 0.375 * scale, shoulderY); root.add(P.armR);
    P.armL = buildLimb(armUVL, -0.375 * scale, shoulderY); root.add(P.armL);
    P.legR = buildLimb(legUVR, 0.125 * scale, hipY); root.add(P.legR);
    P.legL = buildLimb(legUVL, -0.125 * scale, hipY); root.add(P.legL);

    root.userData.parts = P;
    root.userData.lambertMats = mats;
    return root;
  }

  // Async wrapper: load skin URL → build model
  async function createPlayerModel(skinUrl, scale) {
    var skinTex = await new Promise(function (resolve, reject) {
      loader.load(skinUrl, resolve, undefined, reject);
    });
    return buildPlayerFromTexture(skinTex, scale);
  }

  // ── Evoker: REAL Minecraft entity texture (illager) ──
  // The illager head uses the standard player-head UV (face at 8,8-16,16),
  // so buildPlayerFromTexture renders the real evoker face correctly. The
  // body/arms map onto the illager robe (real dark robe + gold trim colors).
  function makeEvokerSkinTexture() {
    var c = document.createElement('canvas');
    c.width = 64; c.height = 64;
    var ctx = c.getContext('2d');
    ctx.clearRect(0, 0, 64, 64);
    var skin = '#B0B0BA', skinD = '#9696A0';
    var robe = '#1E1E2C', robeD = '#14141F';
    var gold = '#F0C840', dark = '#101018', beard = '#D0D0CC';
    // HEAD
    ctx.fillStyle = skin;  ctx.fillRect(8, 8, 8, 8);   // front
    ctx.fillStyle = skinD; ctx.fillRect(24, 8, 8, 8);  // back
    ctx.fillStyle = skin;  ctx.fillRect(0, 8, 8, 8);   // right
    ctx.fillStyle = skin;  ctx.fillRect(16, 8, 8, 8);  // left
    ctx.fillStyle = skinD; ctx.fillRect(8, 0, 8, 8);   // top
    ctx.fillStyle = skinD; ctx.fillRect(16, 0, 8, 8);  // bottom
    // face: angry eyebrows, eyes, beard
    ctx.fillStyle = dark;
    ctx.fillRect(9, 10, 2, 1); ctx.fillRect(13, 10, 4, 1);          // eyebrows
    ctx.fillRect(10, 11, 2, 2); ctx.fillRect(14, 11, 2, 2);         // eyes
    ctx.fillStyle = beard; ctx.fillRect(9, 13, 6, 2);               // beard
    // BODY (robe)
    ctx.fillStyle = robe;  ctx.fillRect(20, 20, 8, 12);  // front
    ctx.fillStyle = robeD; ctx.fillRect(32, 20, 8, 12);  // back
    ctx.fillStyle = robeD; ctx.fillRect(28, 20, 4, 12);  // right
    ctx.fillStyle = robeD; ctx.fillRect(16, 20, 4, 12);  // left
    ctx.fillStyle = robeD; ctx.fillRect(20, 16, 8, 4);   // top
    ctx.fillStyle = robe;  ctx.fillRect(28, 16, 8, 4);   // bottom
    ctx.fillStyle = gold;  ctx.fillRect(21, 20, 6, 1); ctx.fillRect(23, 20, 2, 2); // gold collar
    // RIGHT ARM
    ctx.fillStyle = robe;  ctx.fillRect(44, 20, 4, 12);
    ctx.fillStyle = robeD; ctx.fillRect(52, 20, 4, 12);
    ctx.fillStyle = robeD; ctx.fillRect(48, 20, 4, 12);
    ctx.fillStyle = robeD; ctx.fillRect(40, 20, 4, 12);
    ctx.fillStyle = robeD; ctx.fillRect(44, 16, 4, 4);
    ctx.fillStyle = robe;  ctx.fillRect(48, 16, 4, 4);
    // LEFT ARM (64×64 lower layer)
    ctx.fillStyle = robe;  ctx.fillRect(36, 52, 4, 12);
    ctx.fillStyle = robeD; ctx.fillRect(44, 52, 4, 12);
    ctx.fillStyle = robeD; ctx.fillRect(40, 52, 4, 12);
    ctx.fillStyle = robeD; ctx.fillRect(32, 52, 4, 12);
    ctx.fillStyle = robeD; ctx.fillRect(36, 48, 4, 4);
    ctx.fillStyle = robe;  ctx.fillRect(40, 48, 4, 4);
    // RIGHT LEG
    ctx.fillStyle = robeD; ctx.fillRect(4, 20, 4, 12);
    ctx.fillStyle = robeD; ctx.fillRect(12, 20, 4, 12);
    ctx.fillStyle = robeD; ctx.fillRect(8, 20, 4, 12);
    ctx.fillStyle = robeD; ctx.fillRect(0, 20, 4, 12);
    ctx.fillStyle = robeD; ctx.fillRect(4, 16, 4, 4);
    ctx.fillStyle = robeD; ctx.fillRect(8, 16, 4, 4);
    // LEFT LEG (64×64 lower layer)
    ctx.fillStyle = robeD; ctx.fillRect(20, 52, 4, 12);
    ctx.fillStyle = robeD; ctx.fillRect(28, 52, 4, 12);
    ctx.fillStyle = robeD; ctx.fillRect(24, 52, 4, 12);
    ctx.fillStyle = robeD; ctx.fillRect(16, 52, 4, 12);
    ctx.fillStyle = robeD; ctx.fillRect(20, 48, 4, 4);
    ctx.fillStyle = robeD; ctx.fillRect(24, 48, 4, 4);

    var tex = new THREE.CanvasTexture(c);
    tex.magFilter = THREE.NearestFilter;
    tex.minFilter = THREE.NearestFilter;
    tex.generateMipmaps = false;
    tex.colorSpace = THREE.SRGBColorSpace;
    return tex;
  }

  // Build the Evoker model using the REAL Minecraft entity texture (illager).
  // Falls back to the canvas-generated skin if the real texture fails to load.
  function createEvokerModel(scale) {
    return new Promise(function (resolve) {
      loader.load(BASE + 'textures/entity/illager/evoker.png', function (tex) {
        resolve(buildPlayerFromTexture(tex, scale));
      }, undefined, function () {
        resolve(buildPlayerFromTexture(makeEvokerSkinTexture(), scale));
      });
    });
  }

  // ═══ MOB MODEL DISPATCHER ═══
  // Maps each mob id → its entity texture path + model archetype.
  // Humanoid mobs reuse the player model with their real skin; distinctive
  // mobs (creeper, enderman, blaze) get purpose-built geometry.
  var MOB_TEXTURES = {
    'evoker': 'entity/illager/evoker.png',
    'vindicator': 'entity/vindicator/vindicator.png',
    'pillager': 'entity/pillager/pillager.png',
    'zombie': 'entity/zombie/zombie.png',
    'husk': 'entity/husk/husk.png',
    'drowned': 'entity/zombie/drowned.png',
    'zombie-villager': 'entity/zombie/zombie_villager.png',
    'zombified-piglin': 'entity/zombified-piglin/zombified-piglin.png',
    'skeleton': 'entity/skeleton/skeleton.png',
    'stray': 'entity/stray/stray.png',
    'wither-skeleton': 'entity/wither-skeleton/wither-skeleton.png',
    'bogged': 'entity/skeleton/bogged.png',
    'witch': 'entity/witch/witch.png',
    'iron-golem': 'entity/iron-golem/iron-golem.png',
    'creeper': 'entity/creeper/creeper.png',
    'enderman': 'entity/enderman/enderman.png',
    'blaze': 'entity/blaze/blaze.png'
  };
  // mobs that use the standard biped (player) model with their skin
  var BIPED_MOBS = {
    'evoker': 1, 'vindicator': 1, 'pillager': 1,
    'zombie': 1, 'husk': 1, 'drowned': 1, 'zombie-villager': 1, 'zombified-piglin': 1,
    'skeleton': 1, 'stray': 1, 'wither-skeleton': 1, 'bogged': 1,
    'witch': 1, 'iron-golem': 1.4 // iron golem is bigger
  };

  // Build a creeper model: big head + body + 4 short corner legs (no arms)
  function buildCreeperModel(tex, scale) {
    tex.magFilter = THREE.NearestFilter; tex.minFilter = THREE.NearestFilter;
    tex.generateMipmaps = false; tex.colorSpace = THREE.SRGBColorSpace;
    var s = (tex.image && tex.image.width) || 64;
    var mkMat = function () { return new THREE.MeshLambertMaterial({ map: tex, transparent: true, opacity: 1, side: THREE.DoubleSide }); };
    var root = new THREE.Group();
    var P = {}; var mats = [];
    // HEAD 8×8×8 (creeper face uses the same UV as the player head)
    var hs = 0.5 * scale;
    var headGeo = new THREE.BoxGeometry(hs, hs, hs);
    setFaceUV(headGeo, 4, 8, 8, 16, 16, s); setFaceUV(headGeo, 5, 24, 8, 32, 16, s);
    setFaceUV(headGeo, 0, 0, 8, 8, 16, s); setFaceUV(headGeo, 1, 16, 8, 24, 16, s);
    setFaceUV(headGeo, 2, 8, 0, 16, 8, s); setFaceUV(headGeo, 3, 16, 0, 24, 8, s);
    flipSideUVs(headGeo);
    var head = new THREE.Mesh(headGeo, mkMat()); head.position.y = 1.5 * scale;
    root.add(head); P.head = head; mats.push(head.material);
    // BODY 8×12×4
    var bw = 0.5 * scale, bh = 0.75 * scale, bd = 0.25 * scale;
    var bodyGeo = new THREE.BoxGeometry(bw, bh, bd);
    setFaceUV(bodyGeo, 4, 20, 20, 28, 32, s); setFaceUV(bodyGeo, 5, 32, 20, 40, 32, s);
    setFaceUV(bodyGeo, 0, 28, 20, 32, 32, s); setFaceUV(bodyGeo, 1, 16, 20, 20, 32, s);
    setFaceUV(bodyGeo, 2, 20, 16, 28, 20, s); setFaceUV(bodyGeo, 3, 28, 16, 36, 20, s);
    flipSideUVs(bodyGeo);
    var body = new THREE.Mesh(bodyGeo, mkMat()); body.position.y = 0.85 * scale;
    root.add(body); P.body = body; mats.push(body.material);
    // 4 LEGS 4×6×4 at the corners (creeper has no arms). Leg UV = player leg region.
    var lw = 0.25 * scale, lh = 0.375 * scale, ld = 0.25 * scale;
    function buildLeg(px, pz) {
      var geo = new THREE.BoxGeometry(lw, lh, ld);
      setFaceUV(geo, 4, 4, 20, 8, 26, s); setFaceUV(geo, 5, 12, 20, 16, 26, s);
      setFaceUV(geo, 0, 8, 20, 12, 26, s); setFaceUV(geo, 1, 0, 20, 4, 26, s);
      setFaceUV(geo, 2, 4, 16, 8, 20, s); setFaceUV(geo, 3, 8, 16, 12, 20, s);
      flipSideUVs(geo);
      var mesh = new THREE.Mesh(geo, mkMat()); mesh.position.y = -lh / 2;
      var pivot = new THREE.Group(); pivot.add(mesh); pivot.position.set(px, 0.5 * scale, pz);
      mats.push(mesh.material); return pivot;
    }
    P.legFR = buildLeg(0.125 * scale, 0.125 * scale); root.add(P.legFR);
    P.legFL = buildLeg(-0.125 * scale, 0.125 * scale); root.add(P.legFL);
    P.legBR = buildLeg(0.125 * scale, -0.125 * scale); root.add(P.legBR);
    P.legBL = buildLeg(-0.125 * scale, -0.125 * scale); root.add(P.legBL);
    // creeper has no arms — reuse leg pivots for animation compatibility
    P.armR = P.legFR; P.armL = P.legFL; P.legR = P.legBR; P.legL = P.legBL;
    root.userData.parts = P; root.userData.lambertMats = mats;
    return root;
  }

  // Build a blaze model: floating head + body cube + 6 rod cubes circling it
  function buildBlazeModel(tex, scale) {
    tex.magFilter = THREE.NearestFilter; tex.minFilter = THREE.NearestFilter;
    tex.generateMipmaps = false; tex.colorSpace = THREE.SRGBColorSpace;
    var mkMat = function () { return new THREE.MeshLambertMaterial({ map: tex, transparent: true, opacity: 1, side: THREE.DoubleSide }); };
    var root = new THREE.Group();
    var P = {}; var mats = [];
    // head: small 8×8×8 cube at top
    var head = new THREE.Mesh(new THREE.BoxGeometry(0.5 * scale, 0.5 * scale, 0.5 * scale), mkMat());
    head.position.y = 1.4 * scale; root.add(head); P.head = head; mats.push(head.material);
    // body: 8×8×8 cube
    var body = new THREE.Mesh(new THREE.BoxGeometry(0.5 * scale, 0.5 * scale, 0.5 * scale), mkMat());
    body.position.y = 0.8 * scale; root.add(body); P.body = body; mats.push(body.material);
    // 6 rods circling the body (use the blaze texture, small cubes)
    P.rods = [];
    for (var i = 0; i < 6; i++) {
      var ang = (i / 6) * Math.PI * 2;
      var rod = new THREE.Mesh(new THREE.BoxGeometry(0.12 * scale, 0.5 * scale, 0.12 * scale), mkMat());
      rod.position.set(Math.cos(ang) * 0.5 * scale, 0.5 * scale, Math.sin(ang) * 0.5 * scale);
      root.add(rod); P.rods.push(rod); mats.push(rod.material);
    }
    // no limbs — give dummy pivots so death anim doesn't crash
    P.armR = { rotation: { x: 0 } }; P.armL = { rotation: { x: 0 } };
    P.legR = { rotation: { x: 0 } }; P.legL = { rotation: { x: 0 } };
    root.userData.parts = P; root.userData.lambertMats = mats;
    // blaze floats + bobs
    var t0 = performance.now();
    root.userData.idle = function (now) {
      var t = (now - t0) / 1000;
      root.position.y = Math.sin(t * 2) * 0.15;
      root.rotation.y = t * 0.6;
    };
    return root;
  }

  // Create the right mob model for a given mob id (async — loads texture)
  // Illager mobs (evoker, vindicator, pillager) share the illager model:
  // player head/body/arms UV + a distinctive NOSE cube on the head front,
  // legs hidden under the robe, arms crossed in the iconic pose.
  var ILLAGER_MOBS = { 'evoker': 1, 'vindicator': 1, 'pillager': 1 };

  function buildIllagerModel(tex, scale) {
    var root = buildPlayerFromTexture(tex, scale);
    var P = root.userData.parts;
    var s = 64;
    var px = (0.5 * scale) / 8;
    // ── REPLACE the body with the illager robe UV (texOffs 0,44 — the dark
    //    robe with gold trim, NOT the player body UV at 16,16 which is gray).
    //    Illager body box: 8×12×4 at texOffs(0,44).
    if (P.body) {
      root.remove(P.body);
      if (P.body.geometry) P.body.geometry.dispose();
      var bw = 0.5 * scale, bh = 0.75 * scale, bd = 0.25 * scale;
      var bodyGeo = new THREE.BoxGeometry(bw, bh, bd);
      // ModelRenderer UV for box (8,12,4) at texOffs(0,44):
      setFaceUV(bodyGeo, 2, 4, 44, 12, 48, s);   // top    (u+d, v)=(4,44) size(8,4)
      setFaceUV(bodyGeo, 3, 12, 44, 20, 48, s);  // bottom (u+d+w, v)=(12,44)
      setFaceUV(bodyGeo, 0, 0, 48, 4, 60, s);    // right  (u, v+d)=(0,48) size(4,12)
      setFaceUV(bodyGeo, 4, 4, 48, 12, 60, s);   // front  (u+d, v+d)=(4,48) size(8,12)
      setFaceUV(bodyGeo, 1, 12, 48, 16, 60, s);  // left   (u+d+w, v+d)=(12,48) size(4,12)
      setFaceUV(bodyGeo, 5, 16, 48, 24, 60, s);  // back   (u+2d+w, v+d)=(16,48) size(8,12)
      flipSideUVs(bodyGeo);
      var bodyMat = new THREE.MeshLambertMaterial({ map: tex, transparent: true, opacity: 1, side: THREE.DoubleSide });
      P.body = new THREE.Mesh(bodyGeo, bodyMat);
      P.body.position.y = 0.85 * scale;
      root.add(P.body);
      root.userData.lambertMats.push(bodyMat);
    }
    // ── NOSE: 4×4×2 box (texOffs 24,0) — the distinctive illager nose ──
    var nw = 4 * px, nh = 4 * px, nd = 2 * px;
    var noseGeo = new THREE.BoxGeometry(nw, nh, nd);
    setFaceUV(noseGeo, 2, 26, 0, 30, 2, s);
    setFaceUV(noseGeo, 3, 30, 0, 34, 2, s);
    setFaceUV(noseGeo, 0, 24, 2, 26, 6, s);
    setFaceUV(noseGeo, 4, 26, 2, 30, 6, s);
    setFaceUV(noseGeo, 1, 30, 2, 32, 6, s);
    setFaceUV(noseGeo, 5, 32, 2, 36, 6, s);
    flipSideUVs(noseGeo);
    var noseMat = new THREE.MeshLambertMaterial({ map: tex, transparent: true, opacity: 1, side: THREE.DoubleSide });
    var nose = new THREE.Mesh(noseGeo, noseMat);
    nose.scale.set(1.7, 2.1, 1.7);
    nose.position.set(0, -0.13 * scale, 0.25 * scale + (nd * 1.7) / 2 + 0.01);
    P.head.add(nose);
    root.userData.lambertMats.push(noseMat);
    // ── hide the legs (the robe covers them) ──
    if (P.legR) P.legR.visible = false;
    if (P.legL) P.legL.visible = false;
    root.userData.isIllager = true;
    return root;
  }

  // Idle for illagers: breathing bob + arms held crossed in front (iconic pose)
  function setIdleIllagerAnim(model) {
    var t0 = performance.now();
    var P = model.userData.parts;
    model.userData.animate = function (now) {
      var t = (now - t0) / 1000;
      model.position.y = Math.sin(t * 1.8) * 0.025;
      if (P.head) P.head.rotation.z = Math.sin(t * 1.8 + 0.5) * 0.03;
      // arms crossed in front: both rotated forward strongly + tilted inward
      if (P.armR) { P.armR.rotation.x = -1.5 + Math.sin(t * 1.8) * 0.03; P.armR.rotation.z = 0.6; }
      if (P.armL) { P.armL.rotation.x = -1.5 - Math.sin(t * 1.8) * 0.03; P.armL.rotation.z = -0.6; }
    };
  }

  function createMobModel(mobId, scale) {
    mobId = mobId || 'evoker';
    scale = scale || 1;
    return new Promise(function (resolve) {
      var texPath = MOB_TEXTURES[mobId];
      // use cached texture (preloaded at startup) — Three.js auto-updates the
      // material when the texture finishes loading, so we can resolve immediately
      function loadTex(path, onDone) {
        onDone(getCachedMobTex(path));
      }
      // distinctive models
      if (mobId === 'creeper') {
        loadTex('textures/' + texPath, function (tex) { resolve(buildCreeperModel(tex, scale)); });
        return;
      }
      if (mobId === 'blaze') {
        loadTex('textures/' + texPath, function (tex) { resolve(buildBlazeModel(tex, scale)); });
        return;
      }
      // illager mobs (evoker/vindicator/pillager) → illager model with nose + crossed arms
      if (ILLAGER_MOBS[mobId]) {
        var illPath = texPath ? 'textures/' + texPath : 'textures/entity/illager/evoker.png';
        loadTex(illPath, function (tex) { resolve(buildIllagerModel(tex, scale)); });
        return;
      }
      // enderman = tall player (scale 1.5)
      var sc = (mobId === 'enderman') ? scale * 1.5 : (BIPED_MOBS[mobId] && BIPED_MOBS[mobId] !== 1 ? BIPED_MOBS[mobId] : scale);
      if (texPath) {
        loadTex('textures/' + texPath, function (tex) { resolve(buildPlayerFromTexture(tex, sc)); });
      } else {
        resolve(buildPlayerFromTexture(makeEvokerSkinTexture(), scale));
      }
    });
  }

  // ── Diamond sword: 3D extruded item held by the handle (like Minecraft's
  //    item-in-hand rendering). A thin box with the sword texture on the front
  //    and back faces; the texture is flipped so the HANDLE is at the top
  //    (where Steve grips) and the blade points down/away.
  function createSword(scale) {
    var g = new THREE.Group();
    var swTex = loader.load(BASE + 'textures/items/diamond-sword.png');
    swTex.magFilter = THREE.NearestFilter; swTex.minFilter = THREE.NearestFilter;
    swTex.generateMipmaps = false; swTex.colorSpace = THREE.SRGBColorSpace;
    // flip V so the handle (bottom of the item texture) lands at the top of the box
    swTex.repeat.set(1, -1); swTex.offset.set(0, 1);
    var swordMat = new THREE.MeshBasicMaterial({ map: swTex, transparent: true, alphaTest: 0.5 });
    var edgeMat = new THREE.MeshBasicMaterial({ color: 0x5a3a1a }); // stick/handle edge color
    var swW = 0.26 * scale, swH = 0.9 * scale, swD = 0.045 * scale;
    // 6 materials: +X,-X,+Y,-Y,+Z(front),-Z(back) — front+back show the sword
    var blade = new THREE.Mesh(
      new THREE.BoxGeometry(swW, swH, swD),
      [edgeMat, edgeMat, edgeMat, edgeMat, swordMat, swordMat]
    );
    // top of the sword box sits at the hand (arm bottom = y -0.75), blade hangs below
    blade.position.set(0, -0.75 * scale - swH / 2 + 0.05 * scale, 0.14 * scale);
    g.add(blade);
    g.userData.swordTex = swTex;
    return g;
  }

  // ═══ ANIMATIONS ═══
  // Idle: gentle breathing bob + head sway (persistent)
  function setIdleAnim(model) {
    var t0 = performance.now();
    var P = model.userData.parts;
    model.userData.animate = function (now) {
      var t = (now - t0) / 1000;
      model.position.y = Math.sin(t * 1.8) * 0.025;
      if (P.head) P.head.rotation.z = Math.sin(t * 1.8 + 0.5) * 0.03;
      if (P.armR) P.armR.rotation.x = -0.05 + Math.sin(t * 1.8) * 0.04;
      if (P.armL) P.armL.rotation.x = -0.05 - Math.sin(t * 1.8) * 0.04;
    };
  }

  // Walk: legs & arms swing oppositely. Returns {stop} that resets limbs.
  function startWalkAnim(model, speed) {
    speed = speed || 9;
    var t0 = performance.now();
    var P = model.userData.parts;
    function reset() {
      P.legR.rotation.x = 0; P.legL.rotation.x = 0;
      P.armR.rotation.x = -0.05; P.armL.rotation.x = -0.05;
    }
    model.userData.animate = function (now) {
      var t = (now - t0) / 1000;
      var sw = Math.sin(t * speed) * 0.85;
      P.legR.rotation.x = sw;
      P.legL.rotation.x = -sw;
      P.armR.rotation.x = -0.05 - sw * 0.6;
      P.armL.rotation.x = -0.05 + sw * 0.6;
    };
    return { stop: function () { reset(); model.userData.animate = null; } };
  }

  // Attack sequence: approach → wind-up (raise sword) → slash → recover.
  // onImpact called at the hit moment. onDone called when fully recovered.
  function playAttackSequence(steve, startX, endX, onImpact, onDone) {
    var P = steve.userData.parts;
    var t0 = performance.now();
    var phase = 'approach';
    steve.userData.animate = function (now) {
      var t = (now - t0) / 1000;
      if (phase === 'approach') {
        var p = Math.min(t / 0.75, 1);
        var e = 1 - Math.pow(1 - p, 2);
        steve.position.x = startX + (endX - startX) * e;
        var sw = Math.sin(t * 11) * 0.9;
        P.legR.rotation.x = sw; P.legL.rotation.x = -sw;
        P.armR.rotation.x = -0.05 - sw * 0.5; P.armL.rotation.x = -0.05 + sw * 0.5;
        if (p >= 1) { phase = 'windup'; t0 = now; }
      } else if (phase === 'windup') {
        var pw = Math.min(t / 0.42, 1);
        // raise sword arm forward & up (rotation.x negative = forward/up)
        P.armR.rotation.x = -0.05 - pw * 2.5;
        P.legR.rotation.x = -0.22; P.legL.rotation.x = 0.28; // small stance
        if (pw >= 1) { phase = 'slash'; t0 = now; if (onImpact) onImpact(); }
      } else if (phase === 'slash') {
        var ps = Math.min(t / 0.22, 1);
        // swing hard from raised (-2.55) down past vertical to +0.35
        P.armR.rotation.x = -2.55 + ps * 2.9;
        if (ps >= 1) { phase = 'recover'; t0 = now; }
      } else if (phase === 'recover') {
        var pr = Math.min(t / 0.4, 1);
        P.armR.rotation.x = 0.3 * (1 - pr) - 0.05 * pr;
        P.legR.rotation.x *= (1 - pr); P.legL.rotation.x *= (1 - pr);
        if (pr >= 1) {
          P.armR.rotation.x = -0.05; P.armL.rotation.x = -0.05;
          P.legR.rotation.x = 0; P.legL.rotation.x = 0;
          steve.userData.animate = null;
          if (onDone) onDone();
        }
      }
    };
  }

  // Death sequence: red flash → fall backward → shrink+fade + particle poof
  function playDeathSequence(mob, group, onDone) {
    var P = mob.userData.parts;
    var mats = mob.userData.lambertMats || [];
    var red = new THREE.Color(0xCC0000);
    mats.forEach(function (m) { m.emissive = red.clone(); m.emissiveIntensity = 0; });
    var t0 = performance.now();
    var phase = 'flash';
    mob.userData.animate = function (now) {
      var t = (now - t0) / 1000;
      if (phase === 'flash') {
        // flash red 4 times over 0.6s
        var fp = t / 0.6;
        var on = Math.floor(fp * 8) % 2 === 0;
        mats.forEach(function (m) { m.emissiveIntensity = on ? 0.85 : 0; });
        if (fp >= 1) {
          mats.forEach(function (m) { m.emissiveIntensity = 0; });
          phase = 'fall'; t0 = now;
        }
      } else if (phase === 'fall') {
        var pf = Math.min(t / 0.45, 1);
        var e = 1 - Math.pow(1 - pf, 2);
        // fall backward (tilt so head goes behind, away from attacker)
        mob.rotation.x = -e * (Math.PI / 2 - 0.08);
        if (pf >= 1) {
          phase = 'poof'; t0 = now;
          spawnDeathParticles(mob, group);
        }
      } else if (phase === 'poof') {
        var pp = Math.min(t / 0.4, 1);
        mob.scale.setScalar(1 - pp * 0.6);
        mats.forEach(function (m) { m.opacity = 1 - pp; });
        if (pp >= 1) {
          mob.visible = false;
          mob.userData.animate = null;
          if (onDone) onDone();
        }
      }
    };
  }

  // Mojang-style death particle burst: small textured cubes fly outward + fade
  function spawnDeathParticles(mob, group) {
    var N = 28;
    var baseY = mob.position.y;
    for (var i = 0; i < N; i++) {
      var sz = 0.06 + Math.random() * 0.08;
      var geo = new THREE.BoxGeometry(sz, sz, sz);
      var col = Math.random() < 0.5 ? 0x9696A0 : 0x1E1E2C;
      var mat = new THREE.MeshBasicMaterial({ color: col, transparent: true, opacity: 1 });
      var m = new THREE.Mesh(geo, mat);
      m.position.set(
        mob.position.x + (Math.random() - 0.5) * 0.5,
        baseY + 0.4 + Math.random() * 1.3,
        (mob.position.z || 0) + (Math.random() - 0.5) * 0.5
      );
      var ang = Math.random() * Math.PI * 2;
      var spd = 1.2 + Math.random() * 2.2;
      var vel = new THREE.Vector3(Math.cos(ang) * spd, 1.8 + Math.random() * 2.6, Math.sin(ang) * spd);
      var life = { t: 0, max: 0.8 + Math.random() * 0.4 };
      (function (m, vel, life) {
        m.userData.animate = function () {
          var dt = 0.016;
          life.t += dt;
          m.position.x += vel.x * dt;
          m.position.y += vel.y * dt;
          m.position.z += vel.z * dt;
          vel.y -= 9.8 * dt; // gravity
          m.rotation.x += dt * 7; m.rotation.z += dt * 5;
          m.material.opacity = Math.max(0, 1 - life.t / life.max);
          if (life.t >= life.max) {
            group.remove(m); m.geometry.dispose(); m.material.dispose();
            m.userData.animate = null;
          }
        };
      })(m, vel, life);
      group.add(m);
    }
  }

  // Small golden "critical hit" sparkle burst at an impact point
  function spawnHitSparkles(point, group) {
    var N = 10;
    for (var i = 0; i < N; i++) {
      var sz = 0.05 + Math.random() * 0.05;
      var geo = new THREE.BoxGeometry(sz, sz, sz);
      var mat = new THREE.MeshBasicMaterial({ color: 0xFFE660, transparent: true, opacity: 1 });
      var m = new THREE.Mesh(geo, mat);
      m.position.copy(point);
      var ang = Math.random() * Math.PI * 2;
      var spd = 1.0 + Math.random() * 1.5;
      var vel = new THREE.Vector3(Math.cos(ang) * spd, 1.2 + Math.random() * 1.6, Math.sin(ang) * spd);
      var life = { t: 0, max: 0.45 };
      (function (m, vel, life) {
        m.userData.animate = function () {
          var dt = 0.016;
          life.t += dt;
          m.position.addScaledVector(vel, dt);
          vel.y -= 7 * dt;
          m.material.opacity = Math.max(0, 1 - life.t / life.max);
          if (life.t >= life.max) {
            group.remove(m); m.geometry.dispose(); m.material.dispose();
            m.userData.animate = null;
          }
        };
      })(m, vel, life);
      group.add(m);
    }
  }

  // Fallback: simple box character (used if skin fails to load)
  function makeBoxCharacter(colors, scale) {
    var g = new THREE.Group();
    var mkMat = (c) => new THREE.MeshLambertMaterial({ color: c, transparent: true, opacity: 1 });
    var head = new THREE.Mesh(new THREE.BoxGeometry(0.5*scale, 0.5*scale, 0.5*scale), mkMat(colors.head));
    head.position.y = 1.5*scale; g.add(head);
    var body = new THREE.Mesh(new THREE.BoxGeometry(0.5*scale, 0.75*scale, 0.25*scale), mkMat(colors.body));
    body.position.y = 0.85*scale; g.add(body);
    var armGeo = new THREE.BoxGeometry(0.2*scale, 0.75*scale, 0.2*scale);
    var armL = new THREE.Mesh(armGeo, mkMat(colors.arms)); armL.position.set(-0.35*scale, 0.85*scale, 0); g.add(armL);
    var armR = new THREE.Mesh(armGeo, mkMat(colors.arms)); armR.position.set(0.35*scale, 0.85*scale, 0); g.add(armR);
    var legGeo = new THREE.BoxGeometry(0.2*scale, 0.75*scale, 0.2*scale);
    var legL = new THREE.Mesh(legGeo, mkMat(colors.legs)); legL.position.set(-0.15*scale, 0.15*scale, 0); g.add(legL);
    var legR = new THREE.Mesh(legGeo, mkMat(colors.legs)); legR.position.set(0.15*scale, 0.15*scale, 0); g.add(legR);
    return g;
  }

  // Create a REAL textured Minecraft chest (normal.png, 64×64) with opening lid.
  // UV regions per the vanilla chest texture layout. Lid is hinged at the
  // back-top edge and rotates open around X.
  function makeChestTextured() {
    var g = new THREE.Group();
    var chestTex = loader.load(BASE + 'textures/entity/chest/normal.png');
    chestTex.magFilter = THREE.NearestFilter;
    chestTex.minFilter = THREE.NearestFilter;
    chestTex.generateMipmaps = false;
    chestTex.colorSpace = THREE.SRGBColorSpace;

    var mat = new THREE.MeshLambertMaterial({ map: chestTex, transparent: true });
    var s = 64;

    // BODY: 14×10×14 px → 1.4 × 1.0 × 1.4 units (texture offset 0,19 per ModelChest)
    var bodyGeo = new THREE.BoxGeometry(1.4, 1.0, 1.4);
    setFaceUV(bodyGeo, 4, 14, 33, 28, 43, s);  // front (lock face)
    setFaceUV(bodyGeo, 5, 42, 33, 56, 43, s);  // back
    setFaceUV(bodyGeo, 0, 0, 33, 14, 43, s);   // right
    setFaceUV(bodyGeo, 1, 28, 33, 42, 43, s);  // left
    setFaceUV(bodyGeo, 2, 14, 19, 28, 33, s);  // top (interior, shared w/ lid bottom)
    setFaceUV(bodyGeo, 3, 14, 33, 28, 43, s);  // bottom (reuse front)
    flipSideUVs(bodyGeo);
    var body = new THREE.Mesh(bodyGeo, mat.clone());
    body.position.y = 0.5;
    g.add(body);

    // LID: 14×5×14 px → 1.4 × 0.5 × 1.4 units (texture offset 0,0 per ModelChest)
    var lidGeo = new THREE.BoxGeometry(1.4, 0.5, 1.4);
    setFaceUV(lidGeo, 4, 14, 14, 28, 19, s);   // front (latch)
    setFaceUV(lidGeo, 5, 42, 14, 56, 19, s);   // back
    setFaceUV(lidGeo, 0, 0, 14, 14, 19, s);    // right
    setFaceUV(lidGeo, 1, 28, 14, 42, 19, s);   // left
    setFaceUV(lidGeo, 2, 14, 0, 28, 14, s);    // top (14×14)
    setFaceUV(lidGeo, 3, 14, 19, 28, 33, s);   // bottom (interior, shared)
    flipSideUVs(lidGeo);
    var lid = new THREE.Mesh(lidGeo, mat.clone());
    // offset lid so its back-bottom edge sits at the pivot origin (the hinge)
    lid.position.set(0, 0.25, 0.7);
    var lidPivot = new THREE.Group();
    lidPivot.add(lid);
    // hinge at back-top edge of the body (body top = y1.0, back = z-0.7)
    lidPivot.position.set(0, 1.0, -0.7);
    g.add(lidPivot);
    g.userData.lid = lidPivot;

    // silver lock plate on the front (at the lid/body seam, facing +Z/camera)
    var lockMat = new THREE.MeshBasicMaterial({ color: 0xC0C0C8 });
    var lock = new THREE.Mesh(new THREE.BoxGeometry(0.16, 0.16, 0.04), lockMat);
    lock.position.set(0, 0.95, 0.72); // front face, just below the lid seam
    g.add(lock);
    g.userData.lock = lock;

    return g;
  }

  function makeChest() {
    var g = new THREE.Group();
    // chest body
    var body = new THREE.Mesh(new THREE.BoxGeometry(1.2, 0.8, 0.8),
      new THREE.MeshLambertMaterial({ color: 0x8B4513 }));
    body.position.y = 0.4;
    g.add(body);
    // chest lid (will rotate to open)
    var lid = new THREE.Mesh(new THREE.BoxGeometry(1.2, 0.35, 0.8),
      new THREE.MeshLambertMaterial({ color: 0x6B3410 }));
    lid.position.set(0, 0.975, -0.35); // hinge at back
    g.add(lid);
    g.userData.lid = lid;
    // gold lock
    var lock = new THREE.Mesh(new THREE.BoxGeometry(0.15, 0.15, 0.1),
      new THREE.MeshLambertMaterial({ color: 0xFFD700 }));
    lock.position.set(0, 0.8, 0.41);
    g.add(lock);
    return g;
  }

  // ═══════════════════════════════════════════════════════════════
  //  DISCOVERY FRAMEWORK — each non-craftable item maps to a discovery
  //  type based on where it's actually found in Minecraft:
  //    mob_drop  → Steve kills a mob, item drops (totem/evoker, bone/skeleton…)
  //    mine_tree → Steve chops a tree, log drops (oak-log, birch-log…)
  //    mine_ore  → Steve mines ore, item drops (diamond, iron-ore…)
  //    chest_loot→ chest appears, Steve opens it, item is the prize (default)
  // ═══════════════════════════════════════════════════════════════
  let sceneTree = null;
  let sceneType = 'mob_drop'; // current discovery scene type

  // Priority order: prefer the most iconic/base mob for a drop over variants
  // (e.g. rotten-flesh → zombie, not zombie-horse; bone → skeleton, not tropical-fish)
  var MOB_PRIORITY = ['zombie','skeleton','creeper','enderman','spider','cave-spider',
    'blaze','witch','iron-golem','evoker','vindicator','pillager','husk','stray',
    'drowned','wither-skeleton','bogged','zombie-villager','zombified-piglin',
    'ghast','slime','magma-cube','guardian','elder-guardian','shulker','phantom',
    'vex','ravager','hoglin','zoglin','piglin','piglin-brute','cow','sheep','pig',
    'chicken','horse','wolf','cat','parrot','bee','llama','trader-llama',
    'mooshroom','goat','axolotl','allay','frog','tadpole','sniffer','camel',
    'turtle','dolphin','panda','polar-bear','fox','ocelot','rabbit','bat',
    'strider','hoglin','wandering-trader','villager','tropical-fish','cod',
    'salmon','pufferfish','squid','glow-squid','skeleton-horse','zombie-horse',
    'mule','donkey'];

  function getDiscovery(itemName) {
    var n = (itemName || '').toLowerCase();
    // 1) mob drop — look up the reverse index built from all 81 mob JSONs
    var drops = (window.__itemMobDrops || {});
    if (drops[n] && drops[n].length) {
      // pick the highest-priority mob we have a model for (fallback to first)
      var ranked = drops[n].slice().sort(function (a, b) {
        var pa = MOB_PRIORITY.indexOf(a), pb = MOB_PRIORITY.indexOf(b);
        if (pa < 0) pa = 999; if (pb < 0) pb = 999;
        return pa - pb;
      });
      return { type: 'mob_drop', mob: ranked[0], allMobs: drops[n] };
    }
    // 2) logs / wood → chop a tree
    var logM = n.match(/(oak|birch|spruce|jungle|acacia|dark-oak|mangrove|cherry|crimson|warped)/);
    if (/(^|[-_])log($|-)/.test(n) || /-wood$/.test(n) || /-log$/.test(n)) {
      return { type: 'mine_tree', tree: logM ? logM[1] : 'oak' };
    }
    // 3) ores / minerals
    var oreMap = { 'diamond': 'diamond', 'iron-ore': 'iron', 'raw-iron': 'iron',
      'coal': 'coal', 'coal-ore': 'coal', 'gold-ore': 'gold', 'raw-gold': 'gold',
      'lapis-lazuli': 'lapis', 'redstone': 'redstone', 'redstone-dust': 'redstone',
      'emerald': 'emerald', 'nether-quartz': 'quartz', 'amethyst-shard': 'amethyst' };
    if (oreMap[n]) return { type: 'mine_ore', ore: oreMap[n] };
    // 4) default: chest loot
    return { type: 'chest_loot' };
  }

  // ── Tree model: stacked log trunk + leaf canopy ──
  function createTree(treeType, scale) {
    var g = new THREE.Group();
    var logName = (treeType || 'oak') + '-log';
    var logTex = loader.load(BASE + 'textures/blocks/' + logName + '.png', undefined, undefined, function () {});
    logTex.magFilter = THREE.NearestFilter; logTex.minFilter = THREE.NearestFilter;
    logTex.generateMipmaps = false; logTex.colorSpace = THREE.SRGBColorSpace;
    var logMat = new THREE.MeshLambertMaterial({ map: logTex });
    var leavesTex = loader.load(BASE + 'textures/blocks/leaves.png');
    leavesTex.magFilter = THREE.NearestFilter; leavesTex.minFilter = THREE.NearestFilter;
    leavesTex.generateMipmaps = false; leavesTex.colorSpace = THREE.SRGBColorSpace;
    var leavesMat = new THREE.MeshLambertMaterial({ map: leavesTex });
    var BS = 0.6 * scale; // block size (compact tree)
    // trunk: 4 log blocks stacked (taller than the canopy)
    var trunkBlocks = [];
    for (var i = 0; i < 4; i++) {
      var blk = new THREE.Mesh(new THREE.BoxGeometry(BS, BS, BS), logMat.clone());
      blk.position.set(0, BS / 2 + i * BS, 0);
      g.add(blk); trunkBlocks.push(blk);
    }
    var trunkTopY = BS / 2 + 3 * BS; // top of the 4th block
    // canopy: compact 2-layer plus pattern (proportional to trunk)
    var layer1 = [[BS, trunkTopY - BS * 0.3, 0], [-BS, trunkTopY - BS * 0.3, 0],
                  [0, trunkTopY - BS * 0.3, BS], [0, trunkTopY - BS * 0.3, -BS],
                  [BS, trunkTopY - BS * 0.3, BS], [BS, trunkTopY - BS * 0.3, -BS],
                  [-BS, trunkTopY - BS * 0.3, BS], [-BS, trunkTopY - BS * 0.3, -BS]];
    var layer2 = [[0, trunkTopY + BS * 0.7, 0], [BS * 0.7, trunkTopY + BS * 0.7, 0],
                  [-BS * 0.7, trunkTopY + BS * 0.7, 0], [0, trunkTopY + BS * 0.7, BS * 0.7],
                  [0, trunkTopY + BS * 0.7, -BS * 0.7]];
    var layer3 = [[0, trunkTopY + BS * 1.4, 0]];
    var allLeaves = layer1.concat(layer2).concat(layer3);
    allLeaves.forEach(function (p) {
      var l = new THREE.Mesh(new THREE.BoxGeometry(BS, BS, BS), leavesMat.clone());
      l.position.set(p[0], p[1], p[2]);
      g.add(l);
    });
    g.userData.trunkBlocks = trunkBlocks;
    return g;
  }

  // ── Axe: 3D extruded item held by the handle (for chopping) ──
  function createAxe(scale) {
    var g = new THREE.Group();
    // use the preloaded cached texture (avoids 502); set flip directly (one axe at a time)
    var axTex = mobTexCache['textures/items/diamond-axe.png'];
    if (!axTex) { axTex = loader.load(BASE + 'textures/items/diamond-axe.png'); }
    axTex.magFilter = THREE.NearestFilter; axTex.minFilter = THREE.NearestFilter;
    axTex.generateMipmaps = false; axTex.colorSpace = THREE.SRGBColorSpace;
    axTex.repeat.set(1, -1); axTex.offset.set(0, 1); // handle at top
    var axeMat = new THREE.MeshBasicMaterial({ map: axTex, transparent: true, alphaTest: 0.5 });
    var edgeMat = new THREE.MeshBasicMaterial({ color: 0x5a3a1a });
    var aW = 0.32 * scale, aH = 0.9 * scale, aD = 0.05 * scale;
    var blade = new THREE.Mesh(
      new THREE.BoxGeometry(aW, aH, aD),
      [edgeMat, edgeMat, edgeMat, edgeMat, axeMat, axeMat]
    );
    blade.position.set(0, -0.75 * scale - aH / 2 + 0.06 * scale, 0.16 * scale);
    g.add(blade);
    return g;
  }

  // ── Build a 3D drop-item mesh: a full cube for block textures, or a thin
  //    extruded box for item textures (like Minecraft's dropped-item rendering).
  //    `isBlock` = true → cube (texture on all 6 faces); false → thin box
  //    (texture on front/back, brown edges), flat-ish but with real Z depth.
  function makeDropItemMesh(tex, isBlock) {
    tex.magFilter = THREE.NearestFilter; tex.minFilter = THREE.NearestFilter;
    tex.generateMipmaps = false; tex.colorSpace = THREE.SRGBColorSpace;
    var mat = new THREE.MeshBasicMaterial({ map: tex, transparent: true, alphaTest: 0.5 });
    var mesh;
    if (isBlock) {
      mesh = new THREE.Mesh(new THREE.BoxGeometry(0.55, 0.55, 0.55),
        [mat, mat, mat, mat, mat, mat]);
    } else {
      var edgeMat = new THREE.MeshBasicMaterial({ color: 0x4a4a4a, transparent: true, alphaTest: 0.5 });
      mesh = new THREE.Mesh(new THREE.BoxGeometry(0.5, 0.5, 0.05),
        [edgeMat, edgeMat, edgeMat, edgeMat, mat, mat]);
    }
    mesh.visible = false; // hidden until the drop animation reveals it
    return mesh;
  }

  // Load a drop item: try blocks/ first (3D cube), then items/ (extruded sprite).
  // Sets sceneItemMesh + adds it to sceneGroup.
  function loadDropItem(itemName, group) {
    var blockUrl = BASE + 'textures/blocks/' + itemName + '.png';
    var itemUrl = BASE + 'textures/items/' + itemName + '.png';
    function onBlock(tex) {
      sceneItemMesh = makeDropItemMesh(tex, true);
      group.add(sceneItemMesh);
    }
    function onItem(tex) {
      sceneItemMesh = makeDropItemMesh(tex, false);
      group.add(sceneItemMesh);
    }
    loader.load(blockUrl, onBlock, undefined, function () {
      loader.load(itemUrl, onItem, undefined, function () {
        // both failed — leave sceneItemMesh null (openChest has a fallback)
      });
    });
  }

  // ── Block-break particle burst (Mojang-style: small cubes fly + fade) ──
  function spawnBreakParticles(point, color, group, n) {
    n = n || 14;
    for (var i = 0; i < n; i++) {
      var sz = 0.08 + Math.random() * 0.1;
      var geo = new THREE.BoxGeometry(sz, sz, sz);
      var mat = new THREE.MeshBasicMaterial({ color: color, transparent: true, opacity: 1 });
      var m = new THREE.Mesh(geo, mat);
      m.position.copy(point);
      var ang = Math.random() * Math.PI * 2;
      var spd = 0.8 + Math.random() * 1.6;
      var vel = new THREE.Vector3(Math.cos(ang) * spd, 1.2 + Math.random() * 2.0, Math.sin(ang) * spd);
      var life = { t: 0, max: 0.6 + Math.random() * 0.3 };
      (function (m, vel, life) {
        m.userData.animate = function () {
          var dt = 0.016; life.t += dt;
          m.position.x += vel.x * dt; m.position.y += vel.y * dt; m.position.z += vel.z * dt;
          vel.y -= 9 * dt;
          m.rotation.x += dt * 6; m.rotation.z += dt * 4;
          m.material.opacity = Math.max(0, 1 - life.t / life.max);
          if (life.t >= life.max) { group.remove(m); m.geometry.dispose(); m.material.dispose(); m.userData.animate = null; }
        };
      })(m, vel, life);
      group.add(m);
    }
  }

  // ── Scene slide transition: slide current group out left, build new scene
  //    sliding in from the right. Self-contained (uses its own rAF so it
  //    works even though the render loop only traverses `sceneGroup`).
  function slideTransition(onMidSwap) {
    if (!sceneGroup) { onMidSwap(); return; }
    var oldGroup = sceneGroup;
    sceneGroup = null;
    scene.add(oldGroup); // keep visible during slide-out
    var ot0 = performance.now();
    var inAnim = true;
    // cache original opacities so we can restore them if needed
    var setOpacity = function (o, op) {
      if (!o.material) return;
      var mats = Array.isArray(o.material) ? o.material : [o.material];
      mats.forEach(function (m) { m.transparent = true; m.opacity = op; });
    };
    oldGroup.traverse(function (o) { if (o.material) { o.userData._op = 1; setOpacity(o, 1); } });
    function slideOut() {
      if (!inAnim) return;
      requestAnimationFrame(slideOut);
      var t = Math.min((performance.now() - ot0) / 450, 1);
      oldGroup.position.x = -t * 8;
      oldGroup.traverse(function (o) { setOpacity(o, (o.userData._op || 1) * (1 - t)); });
      if (t >= 1) {
        inAnim = false;
        scene.remove(oldGroup);
        oldGroup.traverse(function (o) { if (o.geometry) o.geometry.dispose(); if (o.material) { var mats = Array.isArray(o.material) ? o.material : [o.material]; mats.forEach(function(m){ if (m.map) m.map.dispose(); m.dispose(); }); } });
      }
    }
    slideOut();
    // at ~65% of the slide-out, build the new scene + slide it in from the right
    setTimeout(function () {
      onMidSwap();
      if (sceneGroup) {
        sceneGroup.position.x = 8;
        var nt0 = performance.now();
        var inAnim2 = true;
        sceneGroup.traverse(function (o) { if (o.material) { o.userData._op = 1; setOpacity(o, 0); } });
        function slideIn() {
          if (!inAnim2) return;
          requestAnimationFrame(slideIn);
          var t = Math.min((performance.now() - nt0) / 450, 1);
          sceneGroup.position.x = 8 - t * 8;
          sceneGroup.traverse(function (o) { setOpacity(o, (o.userData._op || 1) * t); });
          if (t >= 1) {
            inAnim2 = false;
            sceneGroup.position.x = 0;
            sceneGroup.traverse(function (o) { setOpacity(o, (o.userData._op || 1)); });
          }
        }
        slideIn();
      }
    }, 300);
  }

  // ── MINE TREE discovery scene (oak/birch/spruce logs + wood) ──
  // Scene 0: tree + Steve(axe). Scene 1: chop trunk bottom-up, log drops.
  // Scene 2: slide → chest. Scene 3: open chest, log is the prize.
  function startMineTreeScene(itemName, treeType) {
    clearScene(); clearItems();
    sceneType = 'mine_tree';
    sceneGroup = new THREE.Group();
    scene.add(sceneGroup);
    sceneTree = createTree(treeType, 1);
    sceneTree.position.set(1.0, 0, 0);
    sceneGroup.add(sceneTree);
    // grass ground
    var ground = new THREE.Mesh(new THREE.CircleGeometry(4.5, 48),
      new THREE.MeshBasicMaterial({ color: 0x2d5a1f, transparent: true, opacity: 0.5 }));
    ground.rotation.x = -Math.PI / 2; ground.position.y = -0.02;
    sceneGroup.add(ground);
    // Steve with axe
    createPlayerModel(BASE + 'textures/steve.png', 1).then(function (model) {
      sceneSteve = model;
      sceneSteve.position.set(-1.3, 0, 0.4);
      sceneSteve.rotation.y = Math.PI / 2 - 0.5;
      sceneGroup.add(sceneSteve);
      sceneSteve.userData.parts.armR.add(createAxe(1));
      setIdleAnim(sceneSteve);
    });
    // dropped item (3D cube for blocks, extruded sprite for items)
    loadDropItem(itemName, sceneGroup);
    tableBlock.visible = false;
    sceneState = 0;
    camTo(0, 2.6, 7.5, 0, 0.9, 0);
    var btn = document.getElementById('sceneNextBtn');
    if (btn) { btn.textContent = '🪓 برش درخت ←'; btn.hidden = false; }
    var sb = document.getElementById('sceneBtns'); if (sb) sb.hidden = false;
  }

  // The chop sequence: Steve walks to tree, swings axe, trunk breaks bottom-up.
  function playChopSequence(onDone) {
    if (!sceneSteve || !sceneTree) { setTimeout(function () { playChopSequence(onDone); }, 120); return; }
    sceneSteve.userData.animate = null;
    var P = sceneSteve.userData.parts;
    var startX = sceneSteve.position.x;
    var treeX = sceneTree.position.x;
    var t0 = performance.now();
    var phase = 'approach';
    var chops = 0;
    var MAX_CHOPS = 3;
    sceneSteve.userData.animate = function (now) {
      var t = (now - t0) / 1000;
      if (phase === 'approach') {
        var p = Math.min(t / 0.6, 1);
        sceneSteve.position.x = startX + (treeX - 1.0 - startX) * (1 - Math.pow(1 - p, 2));
        var sw = Math.sin(t * 11) * 0.8;
        P.legR.rotation.x = sw; P.legL.rotation.x = -sw;
        P.armR.rotation.x = -0.05 - sw * 0.4; P.armL.rotation.x = -0.05 + sw * 0.4;
        if (p >= 1) { phase = 'chop'; t0 = now; }
      } else if (phase === 'chop') {
        // swing axe: wind up then strike, repeat for MAX_CHOPS
        var cycle = 0.7;
        var ct = t % cycle;
        var ci = Math.floor(t / cycle);
        if (ci > chops) {
          chops = ci;
          // break the next trunk block from the bottom + particles
          var blocks = sceneTree.userData.trunkBlocks;
          var idx = chops - 1;
          if (idx < blocks.length) {
            var blk = blocks[idx];
            var wp = new THREE.Vector3(); blk.getWorldPosition(wp);
            spawnBreakParticles(wp, 0x6b4a1f, sceneGroup, 12);
            sceneTree.remove(blk);
          }
          if (chops >= MAX_CHOPS) { phase = 'done'; t0 = now; }
        }
        // axe swing animation within each cycle
        var cp = ct / cycle;
        P.armR.rotation.x = -0.05 - (Math.sin(cp * Math.PI * 2) * 0.5 + 0.5) * 2.0;
        P.legR.rotation.x = -0.15; P.legL.rotation.x = 0.15;
        if (phase === 'done') {
          // drop the log item from the tree base.
          // If the texture failed to load (502 etc.), make a fallback 3D log cube.
          if (!sceneItemMesh) {
            var fbTex = loader.load(BASE + 'textures/blocks/' + itemName + '.png');
            fbTex.magFilter = THREE.NearestFilter; fbTex.minFilter = THREE.NearestFilter;
            fbTex.generateMipmaps = false; fbTex.colorSpace = THREE.SRGBColorSpace;
            var fbMat = new THREE.MeshBasicMaterial({ map: fbTex });
            sceneItemMesh = new THREE.Mesh(new THREE.BoxGeometry(0.55, 0.55, 0.55),
              [fbMat, fbMat, fbMat, fbMat, fbMat, fbMat]);
            sceneGroup.add(sceneItemMesh);
          }
          if (sceneItemMesh) {
            sceneItemMesh.visible = true;
            sceneItemMesh.position.set(treeX - 0.2, 2.0, 0);
            sceneItemMesh.rotation.set(0, 0, 0);
            sceneItemMesh.scale.set(1, 1, 1);
            if (window.__craft3D) window.__craft3D._totemX = treeX - 0.2;
            var dropStart = performance.now();
            sceneItemMesh.userData.animate = function (now2) {
              var dt2 = Math.min((now2 - dropStart) / 800, 1);
              var e2 = 1 - Math.pow(1 - dt2, 3);
              sceneItemMesh.position.y = 2.0 + (0.32 - 2.0) * e2;
              sceneItemMesh.rotation.y = (1 - dt2) * Math.PI * 2; // spin around Y (3D cube)
              if (dt2 >= 1) {
                var bob = performance.now();
                sceneItemMesh.userData.animate = function (n3) {
                  var tt = (n3 - bob) / 1000;
                  sceneItemMesh.position.y = 0.32 + Math.sin(tt * 2.5) * 0.05;
                  sceneItemMesh.rotation.y = tt * 1.0; // slow spin
                };
              }
            };
          }
        }
      } else if (phase === 'done') {
        if (t > 0.9) {
          sceneSteve.userData.animate = null;
          setIdleAnim(sceneSteve);
          if (onDone) onDone();
        }
      }
    };
  }

  // ── Default CHEST LOOT scene: just a chest that falls + opens ──
  function startChestLootScene(itemName) {
    clearScene(); clearItems();
    sceneType = 'chest_loot';
    sceneGroup = new THREE.Group();
    scene.add(sceneGroup);
    var ground = new THREE.Mesh(new THREE.CircleGeometry(4.5, 48),
      new THREE.MeshBasicMaterial({ color: 0x16161E, transparent: true, opacity: 0.55 }));
    ground.rotation.x = -Math.PI / 2; ground.position.y = -0.02;
    sceneGroup.add(ground);
    loadDropItem(itemName, sceneGroup);
    tableBlock.visible = false;
    sceneState = 0;
    // chest already on the ground (no fall), Steve walks up to open it
    camTo(0, 3.0, 5.5, 0, 1.0, 0);
    sceneChest = makeChestTextured();
    sceneChest.position.set(0, 0, 0);
    sceneGroup.add(sceneChest);
    sceneChestLid = sceneChest.userData.lid;
    if (window.__craft3D) window.__craft3D._totemX = 0;
    var btn = document.getElementById('sceneNextBtn');
    if (btn) { btn.textContent = '📦 باز کردن چست ←'; btn.hidden = false; }
    var sb = document.getElementById('sceneBtns'); if (sb) sb.hidden = false;
  }

  // ═══ MOB DROP DISCOVERY ANIMATION (Mojang-style) ═══
  // Scene 0: Steve (sword) vs Evoker face off, idle breathing, camera intro
  // Scene 1: Steve walks in → sword swing → Evoker flashes red, falls, poofs into particles; totem drops glowing
  // Scene 2: zoom on totem
  // Scene 3: chest falls from sky + bounce
  // Scene 4: chest opens, golden glow, totem rises as prize
  function startMobScene(itemName, mobId) {
    clearScene();
    clearItems();
    sceneType = 'mob_drop';
    sceneMobId = mobId || 'evoker';
    sceneGroup = new THREE.Group();
    scene.add(sceneGroup);

    // subtle ground disc so the fall feels grounded
    var groundGeo = new THREE.CircleGeometry(4.5, 48);
    var groundMat = new THREE.MeshBasicMaterial({ color: 0x16161E, transparent: true, opacity: 0.55 });
    var ground = new THREE.Mesh(groundGeo, groundMat);
    ground.rotation.x = -Math.PI / 2;
    ground.position.y = -0.02;
    sceneGroup.add(ground);

    // ── STEVE (real skin model + sword in right hand) ──
    createPlayerModel(BASE + 'textures/steve.png', 1).then(function (model) {
      sceneSteve = model;
      sceneSteve.position.set(-1.7, 0, 0);
      // face +X (toward Evoker), angled ~22° toward camera so the face is visible
      sceneSteve.rotation.y = Math.PI / 2 - 0.42;
      sceneGroup.add(sceneSteve);
      // attach diamond sword to right hand
      var sword = createSword(1);
      sceneSteve.userData.parts.armR.add(sword);
      sceneSteve.userData.sword = sword;
      setIdleAnim(sceneSteve);
    }).catch(function (err) {
      console.error('[craft3D] Steve model failed:', err);
      sceneSteve = makeBoxCharacter({ head: 0xF0C8A0, body: 0x00AAAA, arms: 0x4488CC, legs: 0x4444AA }, 1);
      sceneSteve.position.set(-1.7, 0, 0);
      sceneSteve.rotation.y = Math.PI / 2 - 0.42;
      sceneGroup.add(sceneSteve);
      setIdleAnim(sceneSteve);
    });

    // ── MOB (real entity model dispatched by mob id) ──
    createMobModel(sceneMobId, 1).then(function (model) {
      sceneMob = model;
      sceneMob.position.set(1.7, 0, 0);
      sceneMob.rotation.y = -Math.PI / 2 + 0.72; // face -X (toward Steve), angled ~41° toward camera so the face/nose is visible
      sceneGroup.add(sceneMob);
      // blaze has its own float idle; illagers use the crossed-arm idle;
      // others use the breathing idle
      if (sceneMob.userData.idle) {
        var idleFn = sceneMob.userData.idle;
        sceneMob.userData.animate = function (now) { idleFn(now); };
      } else if (sceneMob.userData.isIllager) {
        setIdleIllagerAnim(sceneMob);
      } else {
        setIdleAnim(sceneMob);
      }
    });

    // ── load the drop item (3D cube for blocks, extruded sprite for items) ──
    loadDropItem(itemName, sceneGroup);

    // hide crafting table
    tableBlock.visible = false;

    // Scene 0: camera intro — front elevated view of both fighters
    sceneState = 0;
    camera.position.set(0, 3.0, 6.5);
    camTargetY = 3.0; camTargetZ = 6.5;
    camera.position.x = 0;
    camAnimating = true;

    var btn = document.getElementById('sceneNextBtn');
    if (btn) { btn.textContent = '⚔ حمله استیو ←'; btn.hidden = false; }
    var sb = document.getElementById('sceneBtns');
    if (sb) sb.hidden = false;
  }

  function advanceScene() {
    sceneState++;
    // ── dispatch by discovery type ──
    if (sceneType === 'chest_loot') {
      // Scene 1: open the chest, item rises as prize
      if (sceneState === 1) {
        var btn = document.getElementById('sceneNextBtn');
        if (btn) { btn.textContent = '✓ تمام'; btn.hidden = true; }
        openChest();
      } else if (sceneState >= 2) {
        returnToCraftingTable();
      }
      return;
    }
    if (sceneType === 'mine_tree') {
      if (sceneState === 1) {
        // chop the tree → log drops
        var btn = document.getElementById('sceneNextBtn');
        if (btn) btn.hidden = true;
        playChopSequence(function () {
          if (sceneState === 1) {
            var b2 = document.getElementById('sceneNextBtn');
            if (b2) { b2.textContent = 'کشف در چست ←'; b2.hidden = false; }
          }
        });
      } else if (sceneState === 2) {
        // slide transition → chest scene
        var btn = document.getElementById('sceneNextBtn');
        if (btn) btn.hidden = true;
        slideTransition(function () {
          // build the chest scene (reuse spawnChest's chest setup, no fall)
          sceneTree = null; sceneSteve = null;
          sceneChest = makeChestTextured();
          sceneChest.position.set(0, 0, 0);
          sceneGroup.add(sceneChest);
          sceneChestLid = sceneChest.userData.lid;
          if (window.__craft3D) window.__craft3D._totemX = 0;
          camTo(0, 2.9, 3.4, 0, 1.0, 0);
          var b2 = document.getElementById('sceneNextBtn');
          if (b2) { b2.textContent = 'باز شدن چست ←'; b2.hidden = false; }
        });
      } else if (sceneState === 3) {
        var btn = document.getElementById('sceneNextBtn');
        if (btn) { btn.textContent = '✓ تمام'; btn.hidden = true; }
        openChest();
      } else if (sceneState >= 4) {
        returnToCraftingTable();
      }
      return;
    }
    // ── default: mob_drop ──
    if (sceneState === 1) {
      // Auto-play the attack + death + totem drop
      var btn = document.getElementById('sceneNextBtn');
      if (btn) btn.hidden = true; // hide during auto-play
      playAttackScene();
    } else if (sceneState === 2) {
      // Zoom on the dropped totem — move camera to the totem and look at it
      var btn = document.getElementById('sceneNextBtn');
      if (btn) { btn.textContent = 'افتادن چست ←'; btn.hidden = false; }
      var tx = (window.__craft3D && window.__craft3D._totemX) || 1.6;
      camTo(tx + 0.35, 0.85, 1.15, tx, 0.32, 0);
    } else if (sceneState === 3) {
      var btn = document.getElementById('sceneNextBtn');
      if (btn) btn.textContent = 'باز شدن چست ←';
      spawnChest();
    } else if (sceneState === 4) {
      var btn = document.getElementById('sceneNextBtn');
      if (btn) { btn.textContent = '✓ تمام'; btn.hidden = true; }
      openChest();
    } else if (sceneState >= 5) {
      returnToCraftingTable();
    }
  }

  // The full attack → death → totem-drop sequence (auto-plays on scene 1)
  function playAttackScene() {
    if (!sceneSteve || !sceneMob) {
      // models not ready yet (Steve still loading) — retry shortly
      setTimeout(playAttackScene, 120);
      return;
    }
    // stop idle anims
    sceneSteve.userData.animate = null;
    sceneMob.userData.animate = null;

    var steveStartX = sceneSteve.position.x;
    var steveFaceX = sceneSteve.rotation.y; // keep facing
    // Steve walks from -1.7 toward the Evoker but stops ~0.35 (sword reach),
    // leaving the Evoker clearly visible to the camera (no overlap).
    var approachEnd = 0.35;

    playAttackSequence(sceneSteve, steveStartX, approachEnd, function onImpact() {
      // impact moment: hit sparkles at the Evoker's torso + trigger death
      var p = new THREE.Vector3(sceneMob.position.x - 0.4, 1.1, 0);
      spawnHitSparkles(p, sceneGroup);
      playDeathSequence(sceneMob, sceneGroup, function onDead() {
        // totem drops from where the Evoker was, glowing green
        var totemX = sceneMob.position.x - 0.1;
        if (window.__craft3D) window.__craft3D._totemX = totemX;
        if (sceneItemMesh) {
          sceneItemMesh.visible = true;
          sceneItemMesh.position.set(totemX, 1.4, 0);
          sceneItemMesh.rotation.set(0, 0, 0);
          sceneItemMesh.scale.set(1, 1, 1);
          // green glow light (totem of undying)
          var glow = new THREE.PointLight(0x35FF66, 1.6, 4);
          glow.position.set(sceneMob.position.x - 0.1, 0.7, 0);
          sceneGroup.add(glow);
          var dropStart = performance.now();
          sceneItemMesh.userData.animate = function (now) {
            var t = Math.min((now - dropStart) / 900, 1);
            var eased = 1 - Math.pow(1 - t, 3);
            sceneItemMesh.position.y = 1.4 + (0.32 - 1.4) * eased;
            sceneItemMesh.rotation.y = (1 - t) * Math.PI * 3; // spin around Y (3D)
            // gentle bob after landing
            if (t >= 1) {
              var bobStart = performance.now();
              sceneItemMesh.userData.animate = function (now2) {
                var tt = (now2 - bobStart) / 1000;
                sceneItemMesh.position.y = 0.32 + Math.sin(tt * 2.5) * 0.05;
                sceneItemMesh.rotation.y = tt * 1.0;
              };
            }
          };
        }
        // after the drop settles, reveal the "zoom" button
        setTimeout(function () {
          if (sceneState === 1) {
            var btn = document.getElementById('sceneNextBtn');
            if (btn) { btn.textContent = 'زوم روی آیتم ←'; btn.hidden = false; }
          }
        }, 1100);
      });
    }, function onAttackDone() {
      // Steve holds his pose after the strike
      setIdleAnim(sceneSteve);
    });
  }

  function spawnChest() {
    // Remove mob + Steve (mob already poofed, Steve leaves the scene)
    if (sceneMob) { sceneGroup.remove(sceneMob); sceneMob = null; }
    if (sceneSteve) { sceneGroup.remove(sceneSteve); sceneSteve = null; }
    // hide the dropped totem while the chest falls (it'll reappear as the prize)
    if (sceneItemMesh) {
      sceneItemMesh.userData.animate = null;
      sceneItemMesh.visible = false;
    }

    // Create real textured chest
    sceneChest = makeChestTextured();
    sceneChest.position.set(0, 5, 0); // start above
    sceneGroup.add(sceneChest);
    sceneChestLid = sceneChest.userData.lid;

    // Camera moves to watch chest fall (reset to center on the chest at origin)
    camTo(0, 2.6, 4.2, 0, 0.6, 0);

    // Animate chest falling
    var startTime = performance.now();
    sceneChest.userData.animate = function(now) {
      var t = Math.min((now - startTime) / 1000, 1);
      var eased = t * t; // accelerate (gravity feel)
      sceneChest.position.y = 5 + (0 - 5) * eased;
      if (t >= 1) {
        // Bounce
        var bounceStart = performance.now();
        sceneChest.userData.animate = function(now2) {
          var t2 = Math.min((now2 - bounceStart) / 300, 1);
          sceneChest.position.y = Math.sin(t2 * Math.PI) * 0.3 * (1 - t2);
          if (t2 >= 1) {
            sceneChest.position.y = 0;
            sceneChest.userData.animate = null;
          }
        };
      }
    };
  }

  function openChest() {
    if (!sceneChest || !sceneChestLid) return;

    // Animate lid opening
    var startTime = performance.now();
    sceneChestLid.userData.animate = function(now) {
      var t = Math.min((now - startTime) / 500, 1);
      // Rotate lid back (hinge at back-bottom)
      sceneChestLid.rotation.x = -t * Math.PI * 0.4; // open ~72°
      if (t >= 1) {
        sceneChestLid.userData.animate = null;
        // Item pops out as prize — if the item texture failed to load, use a
        // glowing golden gift cube as a fallback so the scene is never empty.
        if (!sceneItemMesh) {
          sceneItemMesh = new THREE.Mesh(new THREE.BoxGeometry(0.5, 0.5, 0.5),
            new THREE.MeshBasicMaterial({ color: 0xFFD633, transparent: true, opacity: 0.95 }));
          sceneGroup.add(sceneItemMesh);
        }
        if (sceneItemMesh) {
          var popStart = performance.now();
          sceneItemMesh.position.set(0, 0.8, 0);
          sceneItemMesh.rotation.set(0, 0, 0); // upright, facing the camera
          sceneItemMesh.visible = true;
          // glow halo behind the prize so it's clearly visible
          var halo = new THREE.Mesh(new THREE.PlaneGeometry(1.6, 1.6),
            new THREE.MeshBasicMaterial({ color: 0xFFE680, transparent: true, opacity: 0.35, depthWrite: false }));
          halo.position.set(0, 0.8, -0.3);
          sceneChest.add(halo);
          var popDur = 700;
          sceneItemMesh.userData.animate = function(now2) {
            var t2 = Math.min((now2 - popStart) / popDur, 1);
            var e = 1 - Math.pow(1 - t2, 2);
            sceneItemMesh.position.y = 0.8 + e * 1.7; // rise up
            sceneItemMesh.rotation.y = t2 * Math.PI * 2; // spin (Y, since upright)
            var scale = 0.9 + e * 0.7;
            sceneItemMesh.scale.set(scale, scale, scale);
            halo.position.y = 0.8 + e * 1.7;
            if (t2 >= 1) {
              // gentle float + spin as the prize
              var floatStart = performance.now();
              sceneItemMesh.userData.animate = function(now3) {
                var tt = (now3 - floatStart) / 1000;
                sceneItemMesh.position.y = 2.5 + Math.sin(tt * 2) * 0.12;
                sceneItemMesh.rotation.y = tt * 1.5;
                halo.position.y = 2.5 + Math.sin(tt * 2) * 0.12;
              };
            }
          };
          // Camera frames chest + rising totem prize
          camTo(0, 2.9, 3.4, 0, 1.5, 0);
        }
      }
    };

    // Golden glow effect (subtle, so it doesn't blow out the close camera)
    var glow = new THREE.PointLight(0xFFD700, 1.0, 4);
    glow.position.set(0, 1.2, 0);
    sceneChest.add(glow);
  }

  function returnToCraftingTable() {
    clearScene();
    tableBlock.visible = true;
    camTargetY = 6.5;
    camTargetZ = 3.5;
    camAnimating = true;
    var sb = document.getElementById('sceneBtns');
    if (sb) sb.hidden = true;
  }

  function createItemPlane(texture, slotIdx) {
    const mat = new THREE.MeshBasicMaterial({ map: texture, transparent: true, alphaTest: 0.5 });
    const geo = new THREE.PlaneGeometry(0.58, 0.58);
    const mesh = new THREE.Mesh(geo, mat);
    // Grid layout EXACTLY aligned with the crafting table's 3x3 pattern
    // The crafting table texture has grid lines at 5/16 and 10/16
    // Each cell is ~5.33/16 of the block width = 5.33/16 * 2 = 0.667 units
    // Center the grid: offset by -0.667 so the grid is centered on the block
    const col = slotIdx % 3;
    const row = Math.floor(slotIdx / 3);
    const cellSize = 0.62;  // matches the grid cell size on the texture
    const offset = -cellSize; // center the 3x3 grid
    mesh.position.set(
      offset + col * cellSize,
      3, // start above, will animate down
      offset + row * cellSize
    );
    mesh.rotation.x = -Math.PI / 2;
    itemGroup.add(mesh);

    // Animate falling onto table
    const startY = 3;
    const endY = 1.06;
    const duration = 600;
    const startTime = performance.now();
    mesh.userData.animate = function(now) {
      const t = Math.min((now - startTime) / duration, 1);
      const eased = 1 - Math.pow(1 - t, 3);
      mesh.position.y = startY + (endY - startY) * eased;
      if (t >= 1) mesh.userData.animate = null;
    };
  }

  // Render loop — NO table rotation, items locked to table
  function render(now) {
    requestAnimationFrame(render);
    // Camera animation only (no block rotation)
    if (camAnimating) {
      camera.position.x += (camTargetX - camera.position.x) * 0.08;
      camera.position.y += (camTargetY - camera.position.y) * 0.08;
      camera.position.z += (camTargetZ - camera.position.z) * 0.08;
      // smoothly interpolate the lookAt target too
      var clx = camera._lookX || 0, cly = camera._lookY || 0.3, clz = camera._lookZ || 0;
      clx += (camLookX - clx) * 0.08;
      cly += (camLookY - cly) * 0.08;
      clz += (camLookZ - clz) * 0.08;
      camera._lookX = clx; camera._lookY = cly; camera._lookZ = clz;
      camera.lookAt(clx, cly, clz);
      if (Math.abs(camera.position.y - camTargetY) < 0.01 &&
          Math.abs(camera.position.x - camTargetX) < 0.01 &&
          Math.abs(camera.position.z - camTargetZ) < 0.01) camAnimating = false;
    }
    // Animate falling items (recipe drops)
    itemGroup.children.forEach(mesh => {
      if (mesh.userData.animate) mesh.userData.animate(now);
    });
    // Animate scene objects (mob/chest/prize)
    if (sceneGroup) {
      sceneGroup.traverse(obj => {
        if (obj.userData && obj.userData.animate) obj.userData.animate(now);
      });
    }
    renderer.render(scene, camera);
  }
  render(0);

  // Resize handler
  function onResize() {
    const w = canvas.clientWidth;
    const h = canvas.clientHeight;
    if (w === 0 || h === 0) return;
    camera.aspect = w / h;
    camera.updateProjectionMatrix();
    renderer.setSize(w, h, false);
  }
  window.addEventListener('resize', onResize);
  setTimeout(onResize, 100);

