/**
 * Inside the BattleBox — WebGL2 CAD Weapon Explorer & 2D Blueprint Fallback
 * Renders procedural combat-robot schematics with studio lighting, CAD crease edges,
 * exploded assembly guide vectors, ray-triangle part picking, collision-free leader
 * labels, keyboard/reduced-motion accessibility, and a 2D canvas fallback.
 */
(function () {
  'use strict';

  const ROLE_LABELS = {
    weapon: 'Weapon system',
    armor: 'Armor & frame',
    drivetrain: 'Drivetrain',
    ground_game: 'Ground game',
    internal: 'Internal drive',
  };

  const CAM_PRESETS = {
    'cam-34': { yaw: -0.78, pitch: 0.42, dist: 4.30 },
    'cam-front': { yaw: 0.0, pitch: 0.22, dist: 4.05 },
    'cam-side': { yaw: -Math.PI * 0.5, pitch: 0.20, dist: 4.35 },
    'cam-top': { yaw: -Math.PI * 0.5, pitch: 1.47, dist: 4.65 },
  };

  // -------------------------------------------------------------------------
  // Column-major 4x4 matrix & 3D vector math
  // -------------------------------------------------------------------------
  function v3Sub(a, b) { return [a[0] - b[0], a[1] - b[1], a[2] - b[2]]; }
  function v3Add(a, b) { return [a[0] + b[0], a[1] + b[1], a[2] + b[2]]; }
  function v3Scale(a, s) { return [a[0] * s, a[1] * s, a[2] * s]; }
  function v3Dot(a, b) { return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]; }
  function v3Cross(a, b) {
    return [
      a[1] * b[2] - a[2] * b[1],
      a[2] * b[0] - a[0] * b[2],
      a[0] * b[1] - a[1] * b[0],
    ];
  }
  function v3Norm(a) {
    const l = Math.hypot(a[0], a[1], a[2]);
    return l > 1e-8 ? [a[0] / l, a[1] / l, a[2] / l] : [0, 0, 1];
  }

  function m4Identity() {
    return new Float32Array([1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1]);
  }

  function m4Mul(a, b) {
    const out = new Float32Array(16);
    for (let c = 0; c < 4; c++) {
      const b0 = b[c * 4], b1 = b[c * 4 + 1], b2 = b[c * 4 + 2], b3 = b[c * 4 + 3];
      out[c * 4] = a[0] * b0 + a[4] * b1 + a[8] * b2 + a[12] * b3;
      out[c * 4 + 1] = a[1] * b0 + a[5] * b1 + a[9] * b2 + a[13] * b3;
      out[c * 4 + 2] = a[2] * b0 + a[6] * b1 + a[10] * b2 + a[14] * b3;
      out[c * 4 + 3] = a[3] * b0 + a[7] * b1 + a[11] * b2 + a[15] * b3;
    }
    return out;
  }

  function m4Translate(x, y, z) {
    const m = m4Identity();
    m[12] = x; m[13] = y; m[14] = z;
    return m;
  }

  function m4RotateAxis(axis, rad) {
    const [x, y, z] = v3Norm(axis);
    const c = Math.cos(rad), s = Math.sin(rad), t = 1 - c;
    return new Float32Array([
      t * x * x + c, t * x * y + s * z, t * x * z - s * y, 0,
      t * x * y - s * z, t * y * y + c, t * y * z + s * x, 0,
      t * x * z + s * y, t * y * z - s * x, t * z * z + c, 0,
      0, 0, 0, 1,
    ]);
  }

  function m4Perspective(fovy, aspect, near, far) {
    const f = 1 / Math.tan(fovy * 0.5);
    const nf = 1 / (near - far);
    return new Float32Array([
      f / aspect, 0, 0, 0,
      0, f, 0, 0,
      0, 0, (far + near) * nf, -1,
      0, 0, 2 * far * near * nf, 0,
    ]);
  }

  function m4LookAt(eye, target, up) {
    const f = v3Norm(v3Sub(target, eye));
    const s = v3Norm(v3Cross(f, up));
    const u = v3Cross(s, f);
    return new Float32Array([
      s[0], u[0], -f[0], 0,
      s[1], u[1], -f[1], 0,
      s[2], u[2], -f[2], 0,
      -v3Dot(s, eye), -v3Dot(u, eye), v3Dot(f, eye), 1,
    ]);
  }

  function m4Invert(m) {
    const inv = new Float32Array(16);
    inv[0] = m[5] * m[10] * m[15] - m[5] * m[11] * m[14] - m[9] * m[6] * m[15] + m[9] * m[7] * m[14] + m[13] * m[6] * m[11] - m[13] * m[7] * m[10];
    inv[4] = -m[4] * m[10] * m[15] + m[4] * m[11] * m[14] + m[8] * m[6] * m[15] - m[8] * m[7] * m[14] - m[12] * m[6] * m[11] + m[12] * m[7] * m[10];
    inv[8] = m[4] * m[9] * m[15] - m[4] * m[11] * m[13] - m[8] * m[5] * m[15] + m[8] * m[7] * m[13] + m[12] * m[5] * m[11] - m[12] * m[7] * m[9];
    inv[12] = -m[4] * m[9] * m[14] + m[4] * m[10] * m[13] + m[8] * m[5] * m[14] - m[8] * m[6] * m[13] - m[12] * m[5] * m[10] + m[12] * m[6] * m[9];
    inv[1] = -m[1] * m[10] * m[15] + m[1] * m[11] * m[14] + m[9] * m[2] * m[15] - m[9] * m[3] * m[14] - m[13] * m[2] * m[11] + m[13] * m[3] * m[10];
    inv[5] = m[0] * m[10] * m[15] - m[0] * m[11] * m[14] - m[8] * m[2] * m[15] + m[8] * m[3] * m[14] + m[12] * m[2] * m[11] - m[12] * m[3] * m[10];
    inv[9] = -m[0] * m[9] * m[15] + m[0] * m[11] * m[13] + m[8] * m[1] * m[15] - m[8] * m[3] * m[13] - m[12] * m[1] * m[11] + m[12] * m[3] * m[9];
    inv[13] = m[0] * m[9] * m[14] - m[0] * m[10] * m[13] - m[8] * m[1] * m[14] + m[8] * m[2] * m[13] + m[12] * m[1] * m[10] - m[12] * m[2] * m[9];
    inv[2] = m[1] * m[6] * m[15] - m[1] * m[7] * m[14] - m[5] * m[2] * m[15] + m[5] * m[3] * m[14] + m[13] * m[2] * m[7] - m[13] * m[3] * m[6];
    inv[6] = -m[0] * m[6] * m[15] + m[0] * m[7] * m[14] + m[4] * m[2] * m[15] - m[4] * m[3] * m[14] - m[12] * m[2] * m[7] + m[12] * m[3] * m[6];
    inv[10] = m[0] * m[5] * m[15] - m[0] * m[7] * m[13] - m[4] * m[1] * m[15] + m[4] * m[3] * m[13] + m[12] * m[1] * m[7] - m[12] * m[3] * m[5];
    inv[14] = -m[0] * m[5] * m[14] + m[0] * m[6] * m[13] + m[4] * m[1] * m[14] - m[4] * m[2] * m[13] - m[12] * m[1] * m[6] + m[12] * m[2] * m[5];
    inv[3] = -m[1] * m[6] * m[11] + m[1] * m[7] * m[10] + m[5] * m[2] * m[11] - m[5] * m[3] * m[10] - m[9] * m[2] * m[7] + m[9] * m[3] * m[6];
    inv[7] = m[0] * m[6] * m[11] - m[0] * m[7] * m[10] - m[4] * m[2] * m[11] + m[4] * m[3] * m[10] + m[8] * m[2] * m[7] - m[8] * m[3] * m[6];
    inv[11] = -m[0] * m[5] * m[11] + m[0] * m[7] * m[9] + m[4] * m[1] * m[11] - m[4] * m[3] * m[9] - m[8] * m[1] * m[7] + m[8] * m[3] * m[5];
    inv[15] = m[0] * m[5] * m[10] - m[0] * m[6] * m[9] - m[4] * m[1] * m[10] + m[4] * m[2] * m[9] + m[8] * m[1] * m[6] - m[8] * m[2] * m[5];
    let det = m[0] * inv[0] + m[1] * inv[4] + m[2] * inv[8] + m[3] * inv[12];
    if (Math.abs(det) < 1e-10) return null;
    det = 1 / det;
    for (let i = 0; i < 16; i++) inv[i] *= det;
    return inv;
  }

  function normalMat3(m) {
    const inv = m4Invert(m);
    if (!inv) return new Float32Array([1, 0, 0, 0, 1, 0, 0, 0, 1]);
    return new Float32Array([
      inv[0], inv[4], inv[8],
      inv[1], inv[5], inv[9],
      inv[2], inv[6], inv[10],
    ]);
  }

  function transformVec3(m, p) {
    const w = m[3] * p[0] + m[7] * p[1] + m[11] * p[2] + m[15];
    const iw = Math.abs(w) > 1e-7 ? 1 / w : 1;
    return [
      (m[0] * p[0] + m[4] * p[1] + m[8] * p[2] + m[12]) * iw,
      (m[1] * p[0] + m[5] * p[1] + m[9] * p[2] + m[13]) * iw,
      (m[2] * p[0] + m[6] * p[1] + m[10] * p[2] + m[14]) * iw,
    ];
  }

  function transformDir3(m, d) {
    return [
      m[0] * d[0] + m[4] * d[1] + m[8] * d[2],
      m[1] * d[0] + m[5] * d[1] + m[9] * d[2],
      m[2] * d[0] + m[6] * d[1] + m[10] * d[2],
    ];
  }

  function hexToLinear(hex) {
    const n = parseInt(hex.replace('#', ''), 16);
    const r = ((n >> 16) & 255) / 255;
    const g = ((n >> 8) & 255) / 255;
    const b = (n & 255) / 255;
    return [Math.pow(r, 2.2), Math.pow(g, 2.2), Math.pow(b, 2.2)];
  }

  function b64ToTyped(b64, Ctor) {
    const bin = atob(b64);
    const bytes = new Uint8Array(bin.length);
    for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
    return new Ctor(bytes.buffer);
  }

  function escapeHtml(s) {
    return String(s || '')
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;');
  }

  function rayAabbHit(orig, dir, bmin, bmax) {
    let tmin = -Infinity, tmax = Infinity;
    for (let i = 0; i < 3; i++) {
      if (Math.abs(dir[i]) < 1e-8) {
        if (orig[i] < bmin[i] || orig[i] > bmax[i]) return null;
      } else {
        const inv = 1 / dir[i];
        let t1 = (bmin[i] - orig[i]) * inv;
        let t2 = (bmax[i] - orig[i]) * inv;
        if (t1 > t2) { const tmp = t1; t1 = t2; t2 = tmp; }
        tmin = Math.max(tmin, t1);
        tmax = Math.min(tmax, t2);
        if (tmin > tmax) return null;
      }
    }
    return tmax >= 0 ? Math.max(tmin, 0) : null;
  }

  // Exact Möller–Trumbore ray-triangle intersection in local mesh space
  function rayMeshHit(orig, dir, posArr, idxArr) {
    let bestT = Infinity;
    const ox = orig[0], oy = orig[1], oz = orig[2];
    const dx = dir[0], dy = dir[1], dz = dir[2];
    for (let k = 0; k < idxArr.length; k += 3) {
      const i0 = idxArr[k] * 3, i1 = idxArr[k + 1] * 3, i2 = idxArr[k + 2] * 3;
      const v0x = posArr[i0], v0y = posArr[i0 + 1], v0z = posArr[i0 + 2];
      const e1x = posArr[i1] - v0x, e1y = posArr[i1 + 1] - v0y, e1z = posArr[i1 + 2] - v0z;
      const e2x = posArr[i2] - v0x, e2y = posArr[i2 + 1] - v0y, e2z = posArr[i2 + 2] - v0z;

      const hx = dy * e2z - dz * e2y;
      const hy = dz * e2x - dx * e2z;
      const hz = dx * e2y - dy * e2x;
      const a = e1x * hx + e1y * hy + e1z * hz;
      if (a > -1e-7 && a < 1e-7) continue;

      const f = 1 / a;
      const sx = ox - v0x, sy = oy - v0y, sz = oz - v0z;
      const u = f * (sx * hx + sy * hy + sz * hz);
      if (u < 0 || u > 1) continue;

      const qx = sy * e1z - sz * e1y;
      const qy = sz * e1x - sx * e1z;
      const qz = sx * e1y - sy * e1x;
      const v = f * (dx * qx + dy * qy + dz * qz);
      if (v < 0 || u + v > 1) continue;

      const t = f * (e2x * qx + e2y * qy + e2z * qz);
      if (t > 1e-5 && t < bestT) bestT = t;
    }
    return bestT < Infinity ? bestT : null;
  }

  // -------------------------------------------------------------------------
  // Shaders
  // -------------------------------------------------------------------------
  const ROBOT_VS = `#version 300 es
    precision highp float;
    layout(location = 0) in vec3 aPos;
    layout(location = 1) in vec3 aNrm;
    uniform mat4 uModel;
    uniform mat3 uNormalMat;
    uniform mat4 uViewProj;
    out vec3 vWorldPos;
    out vec3 vNormal;
    void main() {
      vec4 world = uModel * vec4(aPos, 1.0);
      vWorldPos = world.xyz;
      vNormal = uNormalMat * aNrm;
      gl_Position = uViewProj * world;
    }
  `;

  const ROBOT_FS = `#version 300 es
    precision highp float;
    in vec3 vWorldPos;
    in vec3 vNormal;
    uniform vec3 uCameraPos;
    uniform vec3 uColor;
    uniform float uMetalness;
    uniform float uRoughness;
    uniform float uHighlight;
    uniform float uDim;
    out vec4 fragColor;

    void main() {
      vec3 N = normalize(vNormal);
      if (!gl_FrontFacing) N = -N;
      vec3 V = normalize(uCameraPos - vWorldPos);

      // Studio three-point BattleBox lighting
      vec3 L1 = normalize(vec3(2.8, -2.4, 3.6));   // warm key
      vec3 C1 = vec3(1.18, 0.96, 0.74) * 1.48;
      vec3 L2 = normalize(vec3(-3.0, 2.5, 2.2));   // cool steel rim
      vec3 C2 = vec3(0.46, 0.76, 1.06) * 1.22;
      vec3 L3 = normalize(vec3(-1.4, -2.6, 1.3));  // soft front fill
      vec3 C3 = vec3(0.40, 0.48, 0.60) * 0.78;

      float ndv = max(dot(N, V), 0.0);
      vec3 base = uColor;
      vec3 diffColor = base * (1.0 - 0.65 * uMetalness);
      vec3 specColor = mix(vec3(0.07), base, uMetalness);
      float shininess = mix(12.0, 96.0, 1.0 - uRoughness);

      // Hemisphere ambient + subtle ground occlusion
      float hemi = 0.5 + 0.5 * N.z;
      vec3 amb = mix(vec3(0.075, 0.065, 0.062), vec3(0.11, 0.145, 0.195), hemi);
      float ao = mix(0.66, 1.0, smoothstep(-0.02, 0.28, vWorldPos.z + 0.10 * max(N.z, 0.0)));
      vec3 col = base * amb * ao * 2.2;

      // Key light
      float d1 = max(dot(N, L1), 0.0);
      vec3 H1 = normalize(L1 + V);
      float s1 = pow(max(dot(N, H1), 0.0), shininess) * (0.28 + 0.72 * (1.0 - uRoughness));
      col += (diffColor * d1 + specColor * s1 * 1.38) * C1;

      // Cool rim light
      float d2 = max(dot(N, L2), 0.0);
      vec3 H2 = normalize(L2 + V);
      float s2 = pow(max(dot(N, H2), 0.0), shininess * 0.8) * (0.25 + 0.6 * (1.0 - uRoughness));
      col += (diffColor * d2 + specColor * s2) * C2;

      // Soft front fill
      float d3 = max(dot(N, L3), 0.0);
      col += diffColor * d3 * C3;

      // Metallic Fresnel edge sheen
      float fresnel = pow(1.0 - ndv, 3.0);
      col += mix(vec3(0.20, 0.28, 0.38), base * 0.88, uMetalness) * fresnel * 0.40;

      // Interactive hover/selected highlight & sibling dim
      if (uHighlight > 0.01) {
        vec3 hi = vec3(1.0, 0.58, 0.16);
        col += hi * (0.16 + 0.50 * fresnel) * uHighlight;
      }
      if (uDim > 0.01) {
        col *= mix(1.0, 0.68, uDim);
      }

      // Filmic tone mapping + gamma
      col = (col * (2.51 * col + 0.03)) / (col * (2.43 * col + 0.59) + 0.14);
      col = pow(clamp(col, 0.0, 1.0), vec3(1.0 / 2.2));
      fragColor = vec4(col, 1.0);
    }
  `;

  const EDGE_VS = `#version 300 es
    precision highp float;
    layout(location = 0) in vec3 aPos;
    uniform mat4 uModel;
    uniform mat4 uViewProj;
    void main() {
      gl_Position = uViewProj * (uModel * vec4(aPos, 1.0));
    }
  `;

  const EDGE_FS = `#version 300 es
    precision highp float;
    uniform vec4 uEdgeColor;
    out vec4 fragColor;
    void main() {
      fragColor = uEdgeColor;
    }
  `;

  const FLOOR_VS = `#version 300 es
    precision highp float;
    layout(location = 0) in vec2 aXY;
    uniform mat4 uViewProj;
    out vec2 vXY;
    void main() {
      vXY = aXY;
      gl_Position = uViewProj * vec4(aXY, -0.002, 1.0);
    }
  `;

  const FLOOR_FS = `#version 300 es
    precision highp float;
    in vec2 vXY;
    uniform float uExplode;
    out vec4 fragColor;

    void main() {
      float r = length(vXY);
      vec3 bg = vec3(0.0627, 0.0902, 0.1373); // #101723
      vec3 col = vec3(0.095, 0.134, 0.192);

      // Warm / cool BattleBox floor reflections
      float warm = exp(-dot(vXY - vec2(0.75, -0.55), vXY - vec2(0.75, -0.55)) * 0.42);
      float cool = exp(-dot(vXY - vec2(-0.85, 0.65), vXY - vec2(-0.85, 0.65)) * 0.45);
      col += vec3(0.15, 0.08, 0.025) * warm + vec3(0.03, 0.08, 0.14) * cool;

      // Precision grid + concentric BattleBox arena rings
      vec2 g = abs(fract(vXY / 0.35 - 0.5) - 0.5) / fwidth(vXY / 0.35);
      float grid = 1.0 - min(min(g.x, g.y), 1.0);
      float ring1 = 1.0 - smoothstep(0.0, fwidth(r) * 1.4, abs(r - 0.95));
      float ring2 = 1.0 - smoothstep(0.0, fwidth(r) * 1.4, abs(r - 1.55));
      float axisX = 1.0 - smoothstep(0.0, fwidth(vXY.y) * 1.2, abs(vXY.y));
      float axisY = 1.0 - smoothstep(0.0, fwidth(vXY.x) * 1.2, abs(vXY.x));

      col = mix(col, vec3(0.20, 0.28, 0.38), grid * 0.30);
      col = mix(col, vec3(0.26, 0.35, 0.46), max(axisX, axisY) * 0.25);
      col = mix(col, vec3(0.48, 0.35, 0.22), ring1 * 0.45);
      col = mix(col, vec3(0.26, 0.38, 0.50), ring2 * 0.45);

      // Soft ambient contact shadow beneath chassis footprint
      vec2 sh = vXY / vec2(1.05, 0.92);
      float shadow = exp(-dot(sh, sh) * 1.55) * mix(0.62, 0.30, uExplode);
      col *= (1.0 - shadow);

      float fade = 1.0 - smoothstep(1.35, 2.85, r);
      col = mix(bg, col, fade);
      fragColor = vec4(col, 1.0);
    }
  `;

  function compileShader(gl, type, src) {
    const sh = gl.createShader(type);
    gl.shaderSource(sh, src);
    gl.compileShader(sh);
    if (!gl.getShaderParameter(sh, gl.COMPILE_STATUS)) {
      console.error('Shader error:', gl.getShaderInfoLog(sh));
    }
    return sh;
  }

  function createProgram(gl, vsSrc, fsSrc) {
    const p = gl.createProgram();
    gl.attachShader(p, compileShader(gl, gl.VERTEX_SHADER, vsSrc));
    gl.attachShader(p, compileShader(gl, gl.FRAGMENT_SHADER, fsSrc));
    gl.linkProgram(p);
    if (!gl.getProgramParameter(p, gl.LINK_STATUS)) {
      console.error('Link error:', gl.getProgramInfoLog(p));
    }
    return p;
  }

  // -------------------------------------------------------------------------
  // Main Design Lab Engine
  // -------------------------------------------------------------------------
  class DesignLabEngine {
    constructor() {
      this.canvas = null;
      this.fallbackCanvas = null;
      this.gl = null;
      this.webglUnavailable = false;
      this.scene = null;
      this.cache = new Map();
      this.pendingUrl = null;
      this.loadedUrl = null;
      this.rafId = null;
      this.resizeObs = null;

      // Motion / reduced-motion setup
      this.motionQuery = window.matchMedia ? window.matchMedia('(prefers-reduced-motion: reduce)') : null;
      this.osReducedMotion = !!(this.motionQuery && this.motionQuery.matches);
      this.userReducedMotion = null;

      // Interactive state
      this.animEnabled = !this.osReducedMotion;
      this.explodeEnabled = false;
      this.labelsEnabled = true;
      this.edgesEnabled = true;
      this.explodeT = 0;
      this.animTime = 0;
      this.burstTimer = 0;
      this.lastTs = 0;

      // Camera spherical coordinates around target
      this.target = [0.05, 0.0, 0.36];
      this.activeCam = 'cam-34';
      this.yaw = CAM_PRESETS['cam-34'].yaw;
      this.pitch = CAM_PRESETS['cam-34'].pitch;
      this.dist = CAM_PRESETS['cam-34'].dist;
      this.curYaw = this.yaw;
      this.curPitch = this.pitch;
      this.curDist = this.dist;
      this.curTarget = [...this.target];

      this.defaultPartId = null;
      this.hoveredPartId = null;
      this.lockedPartId = null;
      this.isDragging = false;
      this.dragMoved = false;
      this.lastMouse = [0, 0];
      this.pointerNDC = null;

      this.viewProj = m4Identity();
      this.partMatrices = new Map();
      this.width = 640;
      this.height = 440;
      this.dpr = 1;
      this.boundWrap = null;
      this.boundCanvas = null;
      this.boundFallbackCanvas = null;
      this.annotationEls = [];
      this.leaderSvg = null;
      this.leaderNodes = [];
    }

    isReducedMotion() {
      return this.userReducedMotion !== null ? this.userReducedMotion : this.osReducedMotion;
    }

    syncReducedMotionDOM() {
      const lab = document.querySelector('.design-lab');
      if (lab) lab.classList.toggle('lab-reduced-motion', this.isReducedMotion());
    }

    ensureMounted() {
      const canvas = document.getElementById('lab-webgl-canvas');
      const fallback = document.getElementById('lab-fallback');
      this.fallbackCanvas = document.getElementById('lab-fallback-canvas');
      if (!canvas) return false;

      if (this.motionQuery && !this.motionBound) {
        this.motionBound = true;
        const onMotionChange = (e) => {
          this.osReducedMotion = !!e.matches;
          if (this.userReducedMotion === null && this.osReducedMotion) {
            this.animEnabled = false;
            this.burstTimer = 0;
          }
          this.syncReducedMotionDOM();
          this.syncToolbarButtons();
        };
        if (this.motionQuery.addEventListener) this.motionQuery.addEventListener('change', onMotionChange);
      }
      this.syncReducedMotionDOM();

      if (this.canvas === canvas && (this.gl || this.webglUnavailable)) {
        this.bindControls();
        return true;
      }

      this.canvas = canvas;
      let gl = null;
      if (!this.webglUnavailable) {
        try {
          gl = canvas.getContext('webgl2', { antialias: true, alpha: false, powerPreference: 'high-performance' });
        } catch (_) {
          gl = null;
        }
      }

      if (!gl) {
        this.webglUnavailable = true;
        this.gl = null;
        if (fallback) fallback.hidden = false;
        this.bindControls();
        this.observeResize();
        this.startLoop();
        return true;
      }

      this.webglUnavailable = false;
      if (fallback) fallback.hidden = true;
      this.gl = gl;

      canvas.addEventListener('webglcontextlost', (e) => {
        e.preventDefault();
        this.webglUnavailable = true;
        this.gl = null;
        if (fallback) fallback.hidden = false;
      });

      this.progRobot = createProgram(gl, ROBOT_VS, ROBOT_FS);
      this.progEdge = createProgram(gl, EDGE_VS, EDGE_FS);
      this.progFloor = createProgram(gl, FLOOR_VS, FLOOR_FS);

      this.uRobot = {
        model: gl.getUniformLocation(this.progRobot, 'uModel'),
        normalMat: gl.getUniformLocation(this.progRobot, 'uNormalMat'),
        viewProj: gl.getUniformLocation(this.progRobot, 'uViewProj'),
        cameraPos: gl.getUniformLocation(this.progRobot, 'uCameraPos'),
        color: gl.getUniformLocation(this.progRobot, 'uColor'),
        metalness: gl.getUniformLocation(this.progRobot, 'uMetalness'),
        roughness: gl.getUniformLocation(this.progRobot, 'uRoughness'),
        highlight: gl.getUniformLocation(this.progRobot, 'uHighlight'),
        dim: gl.getUniformLocation(this.progRobot, 'uDim'),
      };
      this.uEdge = {
        model: gl.getUniformLocation(this.progEdge, 'uModel'),
        viewProj: gl.getUniformLocation(this.progEdge, 'uViewProj'),
        edgeColor: gl.getUniformLocation(this.progEdge, 'uEdgeColor'),
      };
      this.uFloor = {
        viewProj: gl.getUniformLocation(this.progFloor, 'uViewProj'),
        explode: gl.getUniformLocation(this.progFloor, 'uExplode'),
      };

      // Floor VAO
      this.floorVAO = gl.createVertexArray();
      gl.bindVertexArray(this.floorVAO);
      const fb = gl.createBuffer();
      gl.bindBuffer(gl.ARRAY_BUFFER, fb);
      gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-3.2, -3.2, 3.2, -3.2, 3.2, 3.2, -3.2, -3.2, 3.2, 3.2, -3.2, 3.2]), gl.STATIC_DRAW);
      gl.enableVertexAttribArray(0);
      gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0);

      // Explode guide vectors VAO
      this.guideVAO = gl.createVertexArray();
      gl.bindVertexArray(this.guideVAO);
      this.guideBuf = gl.createBuffer();
      gl.bindBuffer(gl.ARRAY_BUFFER, this.guideBuf);
      gl.enableVertexAttribArray(0);
      gl.vertexAttribPointer(0, 3, gl.FLOAT, false, 0, 0);

      gl.bindVertexArray(null);

      this.bindControls();
      this.observeResize();
      this.startLoop();
      return true;
    }

    startLoop() {
      if (this.rafId) return;
      this.lastTs = performance.now();
      const tick = (ts) => {
        this.renderFrame(ts);
        this.rafId = requestAnimationFrame(tick);
      };
      this.rafId = requestAnimationFrame(tick);
    }

    observeResize() {
      const host = document.getElementById('lab-canvas-wrap') || document.getElementById('lab-viewport-wrap');
      if (!host) return;
      const updateSize = () => {
        const rect = host.getBoundingClientRect();
        const dpr = Math.min(window.devicePixelRatio || 1, 2);
        const w = Math.max(240, Math.round(rect.width));
        const h = Math.max(300, Math.round(rect.height));
        this.width = w;
        this.height = h;
        this.dpr = dpr;
        if (this.canvas) {
          this.canvas.width = Math.round(w * dpr);
          this.canvas.height = Math.round(h * dpr);
        }
        if (this.fallbackCanvas) {
          this.fallbackCanvas.width = Math.round(w * dpr);
          this.fallbackCanvas.height = Math.round(h * dpr);
        }
        if (this.leaderSvg) {
          this.leaderSvg.setAttribute('viewBox', `0 0 ${w} ${h}`);
        }
      };
      updateSize();
      if (this.resizeObs) this.resizeObs.disconnect();
      if (window.ResizeObserver) {
        this.resizeObs = new ResizeObserver(updateSize);
        this.resizeObs.observe(host);
      } else {
        window.addEventListener('resize', updateSize);
      }
    }

    attachPointerAndKeyEvents(targetEl) {
      if (!targetEl) return;
      targetEl.addEventListener('pointerdown', (e) => {
        this.isDragging = true;
        this.dragMoved = false;
        this.lastMouse = [e.clientX, e.clientY];
        try { targetEl.setPointerCapture(e.pointerId); } catch (_) {}
      });

      targetEl.addEventListener('pointermove', (e) => {
        const rect = targetEl.getBoundingClientRect();
        if (rect.width > 0 && rect.height > 0) {
          const nx = ((e.clientX - rect.left) / rect.width) * 2 - 1;
          const ny = -(((e.clientY - rect.top) / rect.height) * 2 - 1);
          this.pointerNDC = [nx, ny];
        }
        if (this.isDragging) {
          const dx = e.clientX - this.lastMouse[0];
          const dy = e.clientY - this.lastMouse[1];
          if (Math.hypot(dx, dy) > 2) {
            this.dragMoved = true;
            this.activeCam = null;
            this.syncToolbarButtons();
          }
          this.lastMouse = [e.clientX, e.clientY];
          this.yaw -= dx * 0.0085;
          this.pitch = Math.max(0.06, Math.min(1.48, this.pitch + dy * 0.0075));
        }
      });

      const endDrag = (e) => {
        if (this.isDragging && !this.dragMoved) {
          if (this.hoveredPartId) {
            this.lockedPartId = this.lockedPartId === this.hoveredPartId ? null : this.hoveredPartId;
          } else {
            this.lockedPartId = null;
          }
          this.updateInspectorUI();
        }
        this.isDragging = false;
        try { targetEl.releasePointerCapture(e.pointerId); } catch (_) {}
      };
      targetEl.addEventListener('pointerup', endDrag);
      targetEl.addEventListener('pointercancel', () => { this.isDragging = false; });
      targetEl.addEventListener('pointerleave', () => {
        this.pointerNDC = null;
        if (this.hoveredPartId) {
          this.hoveredPartId = null;
          this.updateInspectorUI();
        }
      });

      targetEl.addEventListener('wheel', (e) => {
        e.preventDefault();
        const factor = Math.exp(e.deltaY * 0.0011);
        this.dist = Math.max(1.60, Math.min(6.20, this.dist * factor));
        this.activeCam = null;
        this.syncToolbarButtons();
      }, { passive: false });

      targetEl.addEventListener('keydown', (e) => {
        const k = e.key;
        if (k === 'ArrowLeft') { e.preventDefault(); this.yaw += 0.18; this.activeCam = null; this.syncToolbarButtons(); }
        else if (k === 'ArrowRight') { e.preventDefault(); this.yaw -= 0.18; this.activeCam = null; this.syncToolbarButtons(); }
        else if (k === 'ArrowUp') { e.preventDefault(); this.pitch = Math.min(1.48, this.pitch + 0.12); this.activeCam = null; this.syncToolbarButtons(); }
        else if (k === 'ArrowDown') { e.preventDefault(); this.pitch = Math.max(0.06, this.pitch - 0.12); this.activeCam = null; this.syncToolbarButtons(); }
        else if (k === '+' || k === '=') { e.preventDefault(); this.zoomBy(0.84); }
        else if (k === '-' || k === '_') { e.preventDefault(); this.zoomBy(1.19); }
        else if (k === '0' || k === 'r' || k === 'R') { e.preventDefault(); this.applyPreset('cam-34'); }
        else if (k === ' ') { e.preventDefault(); this.toggleAnim(); }
        else if (k === 'e' || k === 'E') { e.preventDefault(); this.explodeEnabled = !this.explodeEnabled; this.syncToolbarButtons(); this.updateInspectorUI(); }
        else if (k === 'Escape' && this.lockedPartId) { e.preventDefault(); this.lockedPartId = null; this.updateInspectorUI(); }
      });
    }

    bindControls() {
      if (this.canvas && this.boundCanvas !== this.canvas) {
        this.boundCanvas = this.canvas;
        this.attachPointerAndKeyEvents(this.canvas);
      }
      if (this.fallbackCanvas && this.boundFallbackCanvas !== this.fallbackCanvas) {
        this.boundFallbackCanvas = this.fallbackCanvas;
        this.attachPointerAndKeyEvents(this.fallbackCanvas);
      }

      const wrap = document.getElementById('lab-viewport-wrap');
      if (wrap && this.boundWrap !== wrap) {
        this.boundWrap = wrap;

        wrap.addEventListener('click', (e) => {
          const actBtn = e.target.closest('[data-lab-action]');
          if (actBtn) {
            const act = actBtn.getAttribute('data-lab-action');
            if (CAM_PRESETS[act]) this.applyPreset(act);
            else if (act === 'cam-reset') this.applyPreset('cam-34');
            else if (act === 'zoom-in') this.zoomBy(0.84);
            else if (act === 'zoom-out') this.zoomBy(1.19);
            else if (act === 'toggle-anim') this.toggleAnim();
            else if (act === 'fire-weapon') this.firePulse();
            else if (act === 'toggle-explode') {
              this.explodeEnabled = !this.explodeEnabled;
              this.syncToolbarButtons();
              this.updateInspectorUI();
            } else if (act === 'reveal-internal') {
              this.explodeEnabled = true;
              this.syncToolbarButtons();
              this.updateInspectorUI();
            } else if (act === 'toggle-labels') {
              this.labelsEnabled = !this.labelsEnabled;
              this.syncToolbarButtons();
            } else if (act === 'toggle-edges') {
              this.edgesEnabled = !this.edgesEnabled;
              this.syncToolbarButtons();
            } else if (act === 'toggle-reduced-motion') {
              const next = !this.isReducedMotion();
              this.userReducedMotion = next === this.osReducedMotion ? null : next;
              if (next) {
                this.animEnabled = false;
                this.burstTimer = 0;
              }
              this.syncReducedMotionDOM();
              this.syncToolbarButtons();
            } else if (act === 'clear-part') {
              this.lockedPartId = null;
              this.updateInspectorUI();
            }
            return;
          }

          const partBtn = e.target.closest('[data-lab-part]');
          if (partBtn) {
            const pid = partBtn.getAttribute('data-lab-part');
            this.lockedPartId = this.lockedPartId === pid ? null : pid;
            this.updateInspectorUI();
          }
        });

        wrap.addEventListener('mouseover', (e) => {
          const partBtn = e.target.closest('[data-lab-part]');
          if (partBtn) {
            const pid = partBtn.getAttribute('data-lab-part');
            if (this.hoveredPartId !== pid) {
              this.hoveredPartId = pid;
              this.updateInspectorUI();
            }
          }
        });
        wrap.addEventListener('mouseout', (e) => {
          const partBtn = e.target.closest('[data-lab-part]');
          if (partBtn && (!e.relatedTarget || !partBtn.contains(e.relatedTarget))) {
            if (this.hoveredPartId === partBtn.getAttribute('data-lab-part')) {
              this.hoveredPartId = null;
              this.updateInspectorUI();
            }
          }
        });
      }
      this.syncToolbarButtons();
    }

    applyPreset(key) {
      const p = CAM_PRESETS[key] || CAM_PRESETS['cam-34'];
      this.yaw = p.yaw;
      this.pitch = p.pitch;
      this.dist = p.dist;
      this.activeCam = key;
      if (this.isReducedMotion()) {
        this.curYaw = this.yaw;
        this.curPitch = this.pitch;
        this.curDist = this.dist;
      }
      this.syncToolbarButtons();
    }

    zoomBy(factor) {
      this.dist = Math.max(1.60, Math.min(6.20, this.dist * factor));
      this.activeCam = null;
      if (this.isReducedMotion()) this.curDist = this.dist;
      this.syncToolbarButtons();
    }

    toggleAnim() {
      this.animEnabled = !this.animEnabled;
      if (this.animEnabled) this.burstTimer = 0;
      this.syncToolbarButtons();
    }

    firePulse() {
      if (this.isReducedMotion()) {
        this.animTime += 0.35;
        this.burstTimer = 0;
      } else {
        this.burstTimer = 1.65;
      }
      this.syncToolbarButtons();
    }

    syncToolbarButtons() {
      const setPressed = (action, val) => {
        const el = document.querySelector(`[data-lab-action="${action}"]`);
        if (el) el.setAttribute('aria-pressed', val ? 'true' : 'false');
      };
      for (const camKey of Object.keys(CAM_PRESETS)) {
        setPressed(camKey, this.activeCam === camKey);
      }
      setPressed('toggle-explode', this.explodeEnabled);
      setPressed('toggle-labels', this.labelsEnabled);
      setPressed('toggle-edges', this.edgesEnabled);
      setPressed('toggle-reduced-motion', this.isReducedMotion());

      const animBtn = document.querySelector('[data-lab-action="toggle-anim"]');
      if (animBtn) {
        animBtn.textContent = this.animEnabled ? '⏸ Pause' : '▶ Play';
        animBtn.setAttribute('aria-label', this.animEnabled ? 'Pause weapon animation' : 'Play weapon animation');
        animBtn.classList.toggle('is-playing', this.animEnabled);
      }
    }

    async loadScene(state) {
      if (!state || !state.modelUrl) return;
      this.defaultPartId = state.defaultPartId || null;
      this.ensureMounted();
      const url = state.modelUrl;
      if (this.loadedUrl === url && this.scene) {
        this.setLoading(false);
        this.updateInspectorUI();
        return;
      }
      this.pendingUrl = url;
      let raw = this.cache.get(url);
      if (!raw) {
        const loadingTimer = setTimeout(() => {
          if (this.pendingUrl === url) this.setLoading(true);
        }, 120);
        try {
          const res = await fetch(url);
          if (!res.ok) {
            clearTimeout(loadingTimer);
            this.setLoading(false);
            this.updateInspectorUI();
            return;
          }
          raw = await res.json();
          this.cache.set(url, raw);
        } catch (err) {
          console.error('Failed to fetch 3D schematic:', err);
          clearTimeout(loadingTimer);
          this.setLoading(false);
          this.updateInspectorUI();
          return;
        }
        clearTimeout(loadingTimer);
      }
      if (this.pendingUrl !== url) return;
      this.setLoading(false);
      this.activateScene(raw, url);
    }

    setLoading(active) {
      const el = document.getElementById('lab-loading');
      if (el) el.hidden = !active;
    }

    activateScene(raw, url) {
      if (this.gl && this.scene) {
        for (const p of this.scene.parts) this.disposeGpuMesh(p.gpu);
        for (const l of this.scene.links) this.disposeGpuMesh(l.gpu);
      }
      const parts = raw.parts.map((p) => {
        const posArr = b64ToTyped(p.mesh.pos, Float32Array);
        const nrmArr = b64ToTyped(p.mesh.nrm, Float32Array);
        const idxArr = b64ToTyped(p.mesh.idx, Uint16Array);
        const edgArr = p.mesh.eCount > 0 ? b64ToTyped(p.mesh.edg, Float32Array) : new Float32Array(0);
        const gpu = this.gl ? this.uploadMesh(posArr, nrmArr, idxArr, edgArr, p.mesh.eCount) : null;
        return {
          ...p,
          colorLin: hexToLinear(p.color),
          posArr,
          nrmArr,
          idxArr,
          edgArr,
          gpu,
          bounds: p.mesh.bounds,
        };
      });
      const byId = new Map(parts.map((p) => [p.id, p]));
      const links = (raw.links || []).map((l) => {
        const posArr = b64ToTyped(l.mesh.pos, Float32Array);
        const nrmArr = b64ToTyped(l.mesh.nrm, Float32Array);
        const idxArr = b64ToTyped(l.mesh.idx, Uint16Array);
        const edgArr = l.mesh.eCount > 0 ? b64ToTyped(l.mesh.edg, Float32Array) : new Float32Array(0);
        const gpu = this.gl ? this.uploadMesh(posArr, nrmArr, idxArr, edgArr, l.mesh.eCount) : null;
        return {
          ...l,
          colorLin: hexToLinear(l.color),
          posArr,
          idxArr,
          edgArr,
          gpu,
        };
      });
      this.scene = { ...raw, parts, byId, links };
      this.loadedUrl = url || null;
      this.hoveredPartId = null;
      this.lockedPartId = null;
      if (!this.defaultPartId) {
        const wp = parts.find((p) => p.role === 'weapon') || parts[0];
        this.defaultPartId = wp ? wp.id : null;
      }
      this.buildAnnotationNodes();
      this.updateInspectorUI();
    }

    uploadMesh(posArr, nrmArr, idxArr, edgArr, eCount) {
      const gl = this.gl;
      const vao = gl.createVertexArray();
      gl.bindVertexArray(vao);

      const pb = gl.createBuffer();
      gl.bindBuffer(gl.ARRAY_BUFFER, pb);
      gl.bufferData(gl.ARRAY_BUFFER, posArr, gl.STATIC_DRAW);
      gl.enableVertexAttribArray(0);
      gl.vertexAttribPointer(0, 3, gl.FLOAT, false, 0, 0);

      const nb = gl.createBuffer();
      gl.bindBuffer(gl.ARRAY_BUFFER, nb);
      gl.bufferData(gl.ARRAY_BUFFER, nrmArr, gl.STATIC_DRAW);
      gl.enableVertexAttribArray(1);
      gl.vertexAttribPointer(1, 3, gl.FLOAT, false, 0, 0);

      const ib = gl.createBuffer();
      gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, ib);
      gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, idxArr, gl.STATIC_DRAW);

      let edgeVao = null;
      let eb = null;
      if (edgArr.length > 0) {
        edgeVao = gl.createVertexArray();
        gl.bindVertexArray(edgeVao);
        eb = gl.createBuffer();
        gl.bindBuffer(gl.ARRAY_BUFFER, eb);
        gl.bufferData(gl.ARRAY_BUFFER, edgArr, gl.STATIC_DRAW);
        gl.enableVertexAttribArray(0);
        gl.vertexAttribPointer(0, 3, gl.FLOAT, false, 0, 0);
      }

      gl.bindVertexArray(null);
      return { vao, pb, nb, ib, iCount: idxArr.length, edgeVao, eb, eCount };
    }

    disposeGpuMesh(gpu) {
      const gl = this.gl;
      if (!gl || !gpu) return;
      gl.deleteVertexArray(gpu.vao);
      gl.deleteBuffer(gpu.pb);
      gl.deleteBuffer(gpu.nb);
      gl.deleteBuffer(gpu.ib);
      if (gpu.edgeVao) gl.deleteVertexArray(gpu.edgeVao);
      if (gpu.eb) gl.deleteBuffer(gpu.eb);
    }

    buildAnnotationNodes() {
      const layer = document.getElementById('lab-annotations');
      if (!layer) return;
      layer.innerHTML = '';
      this.annotationEls = [];
      this.leaderNodes = [];
      if (!this.scene) return;

      const svgNS = 'http://www.w3.org/2000/svg';
      const svg = document.createElementNS(svgNS, 'svg');
      svg.setAttribute('class', 'lab-leaders');
      svg.setAttribute('aria-hidden', 'true');
      svg.setAttribute('viewBox', `0 0 ${this.width} ${this.height}`);
      layer.appendChild(svg);
      this.leaderSvg = svg;

      for (const p of this.scene.parts) {
        if (!p.showLabel) continue;
        const line = document.createElementNS(svgNS, 'line');
        line.setAttribute('class', 'lab-leader-line');
        const dot = document.createElementNS(svgNS, 'circle');
        dot.setAttribute('class', 'lab-leader-dot');
        dot.setAttribute('r', '4');
        svg.appendChild(line);
        svg.appendChild(dot);

        const el = document.createElement('button');
        el.type = 'button';
        el.className = 'lab-pin';
        el.innerHTML = `<span class="lab-pin-dot"></span><span class="lab-pin-text">${escapeHtml(p.name)}</span>`;
        el.addEventListener('mouseenter', () => {
          this.hoveredPartId = p.id;
          this.updateInspectorUI();
        });
        el.addEventListener('mouseleave', () => {
          if (this.hoveredPartId === p.id) this.hoveredPartId = null;
          this.updateInspectorUI();
        });
        el.addEventListener('click', (e) => {
          e.stopPropagation();
          this.lockedPartId = this.lockedPartId === p.id ? null : p.id;
          this.updateInspectorUI();
        });
        layer.appendChild(el);
        this.annotationEls.push({ part: p, el, line, dot });
      }
    }

    updateInspectorUI() {
      const box = document.getElementById('lab-part-inspector');
      const activeId = this.lockedPartId || this.hoveredPartId;

      // Sync #lab-parts-list buttons
      const partBtns = document.querySelectorAll('#lab-parts-list [data-lab-part]');
      partBtns.forEach((btn) => {
        const pid = btn.getAttribute('data-lab-part');
        const isLocked = this.lockedPartId === pid;
        const isHot = activeId === pid;
        btn.classList.toggle('active', isHot);
        btn.setAttribute('aria-pressed', isLocked ? 'true' : 'false');
      });

      // Sync floating 3D pins & leaders
      for (const item of this.annotationEls) {
        const isHot = item.part.id === activeId;
        item.el.classList.toggle('active', isHot);
        item.line.classList.toggle('active', isHot);
        item.dot.classList.toggle('active', isHot);
      }

      if (!box) return;
      let partData = null;
      // Keep the details and their actions stable while the pointer leaves a preview.
      const lookupId = this.lockedPartId || this.defaultPartId;
      if (lookupId && this.scene && this.scene.byId.has(lookupId)) {
        const p = this.scene.byId.get(lookupId);
        partData = {
          id: p.id,
          name: p.name,
          role: ROLE_LABELS[p.role] || 'Component',
          roleKey: p.role,
          description: p.description,
        };
      } else if (lookupId) {
        const btn = document.querySelector(`#lab-parts-list [data-lab-part="${CSS.escape(lookupId)}"]`);
        if (btn) {
          partData = {
            id: lookupId,
            name: btn.getAttribute('data-part-name'),
            role: btn.getAttribute('data-part-role'),
            roleKey: btn.getAttribute('data-part-role-key'),
            description: btn.getAttribute('data-part-desc'),
          };
        }
      }

      if (!partData) {
        box.innerHTML = '<div class="lab-inspector-empty">Select any modeled component below or click a part on the 3D model to inspect its function.</div>';
        return;
      }

      const statusText = this.lockedPartId
        ? 'PINNED COMPONENT'
        : 'FEATURED COMPONENT';
      const revealBtn = (partData.roleKey === 'internal' && !this.explodeEnabled)
        ? '<button type="button" class="lab-inspector-action" data-lab-action="reveal-internal">Reveal internal parts</button>'
        : '';
      const unpinBtn = this.lockedPartId
        ? '<button type="button" class="lab-inspector-unpin" data-lab-action="clear-part" aria-label="Clear pinned component">Clear pin</button>'
        : '';

      box.innerHTML = `
        <div class="lab-part-head">
          <div class="lab-part-badges">
            <span class="lab-part-role">${escapeHtml(partData.role)}</span>
            <span class="lab-part-status">${statusText}</span>
          </div>
          <div class="lab-part-actions">${revealBtn}${unpinBtn}</div>
        </div>
        <strong>${escapeHtml(partData.name)}</strong>
        <p>${escapeHtml(partData.description)}</p>
      `;
    }

    evalOscillation(anim, t) {
      const phase = (t * (anim.freq || 0.8)) % 1.0;
      let u = 0;
      if (anim.curve === 'snap') {
        if (phase < 0.34) u = 0;
        else if (phase < 0.48) u = Math.sin(((phase - 0.34) / 0.14) * Math.PI * 0.5);
        else if (phase < 0.62) u = 1;
        else u = 0.5 * (1 + Math.cos(((phase - 0.62) / 0.38) * Math.PI));
      } else if (anim.curve === 'punch') {
        if (phase < 0.38) u = 0;
        else if (phase < 0.52) u = Math.sin(((phase - 0.38) / 0.14) * Math.PI * 0.5);
        else if (phase < 0.60) u = 1;
        else u = 0.5 * (1 + Math.cos(((phase - 0.60) / 0.40) * Math.PI));
      } else {
        u = 0.5 * (1 - Math.cos(phase * 2 * Math.PI));
      }
      return u;
    }

    computeLocalAnim(part, t) {
      const a = part.anim;
      if (!a) return m4Identity();
      if (a.type === 'spin') {
        const angle = t * (a.speed || 12) * 0.42;
        const p = part.pivot;
        return m4Mul(m4Translate(p[0], p[1], p[2]), m4Mul(m4RotateAxis(a.axis, angle), m4Translate(-p[0], -p[1], -p[2])));
      }
      if (a.type === 'oscillate_rot') {
        const u = this.evalOscillation(a, t);
        const deg = a.min_deg + (a.max_deg - a.min_deg) * u;
        const rad = (deg * Math.PI) / 180;
        const p = part.pivot;
        return m4Mul(m4Translate(p[0], p[1], p[2]), m4Mul(m4RotateAxis(a.axis, rad), m4Translate(-p[0], -p[1], -p[2])));
      }
      if (a.type === 'oscillate_slide') {
        const u = this.evalOscillation(a, t);
        const d = (a.dist || 0.35) * u;
        return m4Translate(a.dir[0] * d, a.dir[1] * d, a.dir[2] * d);
      }
      return m4Identity();
    }

    computePartMatrix(part, t, expT) {
      if (this.partMatrices.has(part.id)) return this.partMatrices.get(part.id);
      const localAnim = this.computeLocalAnim(part, t);
      let mat;
      if (part.parent && this.scene.byId.has(part.parent)) {
        const parent = this.scene.byId.get(part.parent);
        const parentMat = this.computePartMatrix(parent, t, expT);
        const dx = (part.explode[0] - parent.explode[0]) * expT;
        const dy = (part.explode[1] - parent.explode[1]) * expT;
        const dz = (part.explode[2] - parent.explode[2]) * expT;
        mat = m4Mul(parentMat, m4Mul(m4Translate(dx, dy, dz), localAnim));
      } else {
        const ex = part.explode[0] * expT;
        const ey = part.explode[1] * expT;
        const ez = part.explode[2] * expT;
        mat = m4Mul(m4Translate(ex, ey, ez), localAnim);
      }
      this.partMatrices.set(part.id, mat);
      return mat;
    }

    computeLinkMatrix(link, expT) {
      let p0;
      if (link.fromPart && this.partMatrices.has(link.fromPart)) {
        p0 = transformVec3(this.partMatrices.get(link.fromPart), link.fromPt);
      } else {
        p0 = [
          link.fromPt[0] + link.explode[0] * expT,
          link.fromPt[1] + link.explode[1] * expT,
          link.fromPt[2] + link.explode[2] * expT,
        ];
      }
      let p1;
      if (link.toPart && this.partMatrices.has(link.toPart)) {
        p1 = transformVec3(this.partMatrices.get(link.toPart), link.toPt);
      } else {
        p1 = link.toPt;
      }
      const dv = v3Sub(p1, p0);
      const len = Math.max(Math.hypot(dv[0], dv[1], dv[2]), 1e-4);
      const ez = v3Scale(dv, 1 / len);
      const ref = Math.abs(ez[2]) < 0.9 ? [0, 0, 1] : [1, 0, 0];
      const ex = v3Norm(v3Cross(ref, ez));
      const ey = v3Norm(v3Cross(ez, ex));
      return new Float32Array([
        ex[0], ex[1], ex[2], 0,
        ey[0], ey[1], ey[2], 0,
        ez[0] * len, ez[1] * len, ez[2] * len, 0,
        p0[0], p0[1], p0[2], 1,
      ]);
    }

    updatePicking() {
      if (!this.scene || !this.pointerNDC || this.isDragging) return;
      const invVP = m4Invert(this.viewProj);
      if (!invVP) return;
      const [nx, ny] = this.pointerNDC;
      const pNear = transformVec3(invVP, [nx, ny, -1]);
      const pFar = transformVec3(invVP, [nx, ny, 1]);
      const worldDir = v3Norm(v3Sub(pFar, pNear));

      let bestT = Infinity;
      let bestId = null;
      for (const part of this.scene.parts) {
        const m = this.partMatrices.get(part.id);
        if (!m) continue;
        const invM = m4Invert(m);
        if (!invM) continue;
        const locOrig = transformVec3(invM, pNear);
        const locDir = v3Norm(transformDir3(invM, worldDir));
        const boxT = rayAabbHit(locOrig, locDir, part.bounds[0], part.bounds[1]);
        if (boxT === null || boxT >= bestT) continue;
        const triT = rayMeshHit(locOrig, locDir, part.posArr, part.idxArr);
        if (triT !== null && triT < bestT) {
          bestT = triT;
          bestId = part.id;
        }
      }
      if (bestId !== this.hoveredPartId) {
        this.hoveredPartId = bestId;
        const targetCanvas = this.webglUnavailable ? this.fallbackCanvas : this.canvas;
        if (targetCanvas) targetCanvas.style.cursor = bestId ? 'pointer' : 'grab';
        this.updateInspectorUI();
      }
    }

    computePartAnchorMatrix(part, t, expT) {
      const isSpin = part.anim && part.anim.type === 'spin';
      const localAnim = isSpin ? m4Identity() : this.computeLocalAnim(part, t);
      if (part.parent && this.scene.byId.has(part.parent)) {
        const parent = this.scene.byId.get(part.parent);
        const parentMat = this.computePartAnchorMatrix(parent, t, expT);
        const dx = (part.explode[0] - parent.explode[0]) * expT;
        const dy = (part.explode[1] - parent.explode[1]) * expT;
        const dz = (part.explode[2] - parent.explode[2]) * expT;
        return m4Mul(parentMat, m4Mul(m4Translate(dx, dy, dz), localAnim));
      }
      return m4Mul(m4Translate(part.explode[0] * expT, part.explode[1] * expT, part.explode[2] * expT), localAnim);
    }

    updateAnnotations() {
      if (!this.annotationEls || !this.scene) return;
      const layer = document.getElementById('lab-annotations');
      if (layer) layer.style.display = this.labelsEnabled ? 'block' : 'none';
      if (!this.labelsEnabled) return;

      const W = this.width;
      const H = this.height;
      const vp = this.viewProj;
      const padX = 12;
      const padY = 12;

      const placed = [];
      for (const item of this.annotationEls) {
        const { part, el, line, dot } = item;
        const m = this.computePartAnchorMatrix(part, this.animTime, this.explodeT);
        const wp = transformVec3(m, part.anchor);
        const cw = vp[3] * wp[0] + vp[7] * wp[1] + vp[11] * wp[2] + vp[15];
        if (cw <= 0.05) {
          el.style.opacity = '0';
          line.style.opacity = '0';
          dot.style.opacity = '0';
          continue;
        }
        const cx = (vp[0] * wp[0] + vp[4] * wp[1] + vp[8] * wp[2] + vp[12]) / cw;
        const cy = (vp[1] * wp[0] + vp[5] * wp[1] + vp[9] * wp[2] + vp[13]) / cw;
        const ax = (cx * 0.5 + 0.5) * W;
        const ay = (-cy * 0.5 + 0.5) * H;
        const inBounds = ax > -20 && ax < W + 20 && ay > -20 && ay < H + 20;
        if (!inBounds) {
          el.style.opacity = '0';
          line.style.opacity = '0';
          dot.style.opacity = '0';
          continue;
        }

        const pinW = Math.min(el.offsetWidth || 140, W - padX * 2);
        const pinH = el.offsetHeight || 28;
        // Place pill cleanly outside the surface anchor dot so the leader line is always visible
        const dx = ax - W * 0.5;
        const dy = ay - H * 0.52;
        const mag = Math.hypot(dx, dy) || 1;
        const ux = dx / mag;
        const uy = dy / mag;
        const radialOffsetX = pinW * 0.5 + 24;
        const radialOffsetY = pinH * 0.5 + 22;
        let bx = ax + ux * radialOffsetX - pinW * 0.5;
        let by = ay + uy * radialOffsetY - pinH * 0.5;
        bx = Math.max(padX, Math.min(W - pinW - padX, bx));
        by = Math.max(padY, Math.min(H - pinH - padY, by));

        placed.push({ item, ax, ay, bx, by, w: pinW, h: pinH });
      }

      // Iterative 2D repulsion so floating pills never overlap each other
      const gap = 8;
      for (let iter = 0; iter < 10; iter++) {
        for (let i = 0; i < placed.length; i++) {
          for (let j = i + 1; j < placed.length; j++) {
            const a = placed[i], b = placed[j];
            const ox = Math.min(a.bx + a.w + gap, b.bx + b.w + gap) - Math.max(a.bx, b.bx);
            const oy = Math.min(a.by + a.h + gap, b.by + b.h + gap) - Math.max(a.by, b.by);
            if (ox > 0 && oy > 0) {
              if (oy <= ox) {
                const push = oy * 0.55;
                if (a.by + a.h * 0.5 <= b.by + b.h * 0.5) { a.by -= push; b.by += push; }
                else { a.by += push; b.by -= push; }
              } else {
                const push = ox * 0.55;
                if (a.bx + a.w * 0.5 <= b.bx + b.w * 0.5) { a.bx -= push; b.bx += push; }
                else { a.bx += push; b.bx -= push; }
              }
              a.bx = Math.max(padX, Math.min(W - a.w - padX, a.bx));
              a.by = Math.max(padY, Math.min(H - a.h - padY, a.by));
              b.bx = Math.max(padX, Math.min(W - b.w - padX, b.bx));
              b.by = Math.max(padY, Math.min(H - b.h - padY, b.by));
            }
          }
        }
      }

      for (const p of placed) {
        const { el, line, dot } = p.item;
        el.style.opacity = '1';
        el.style.transform = `translate(${p.bx.toFixed(1)}px, ${p.by.toFixed(1)}px)`;

        // Connect leader line from exact 3D anchor dot to closest point on pill box
        const lx = Math.max(p.bx, Math.min(p.bx + p.w, p.ax));
        const ly = Math.max(p.by, Math.min(p.by + p.h, p.ay));
        dot.setAttribute('cx', p.ax.toFixed(1));
        dot.setAttribute('cy', p.ay.toFixed(1));
        dot.style.opacity = '1';
        line.setAttribute('x1', p.ax.toFixed(1));
        line.setAttribute('y1', p.ay.toFixed(1));
        line.setAttribute('x2', lx.toFixed(1));
        line.setAttribute('y2', ly.toFixed(1));
        line.style.opacity = '1';
      }
    }

    drawExplodeGuides(gl) {
      if (this.explodeT < 0.02 || !this.scene) return;
      const verts = [];
      for (const p of this.scene.parts) {
        const exMag = Math.hypot(p.explode[0], p.explode[1], p.explode[2]);
        if (exMag < 0.05) continue;
        const bmin = p.bounds[0], bmax = p.bounds[1];
        const cx = 0.5 * (bmin[0] + bmax[0]);
        const cy = 0.5 * (bmin[1] + bmax[1]);
        const cz = 0.5 * (bmin[2] + bmax[2]);
        const pCur = transformVec3(this.partMatrices.get(p.id), [cx, cy, cz]);
        const homeMat = this.computePartMatrixAt(p, this.animTime, 0.0);
        const pHome = transformVec3(homeMat, [cx, cy, cz]);
        // Build dashed segments between home and exploded position
        const segs = 7;
        for (let s = 0; s < segs; s += 2) {
          const t0 = s / segs, t1 = Math.min(1, (s + 1) / segs);
          verts.push(
            pHome[0] + (pCur[0] - pHome[0]) * t0,
            pHome[1] + (pCur[1] - pHome[1]) * t0,
            pHome[2] + (pCur[2] - pHome[2]) * t0,
            pHome[0] + (pCur[0] - pHome[0]) * t1,
            pHome[1] + (pCur[1] - pHome[1]) * t1,
            pHome[2] + (pCur[2] - pHome[2]) * t1
          );
        }
      }
      if (!verts.length) return;
      gl.enable(gl.BLEND);
      gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA);
      gl.useProgram(this.progEdge);
      gl.uniformMatrix4fv(this.uEdge.viewProj, false, this.viewProj);
      gl.uniformMatrix4fv(this.uEdge.model, false, m4Identity());
      gl.uniform4fv(this.uEdge.edgeColor, [1.0, 0.62, 0.20, 0.52 * this.explodeT]);
      gl.bindVertexArray(this.guideVAO);
      gl.bindBuffer(gl.ARRAY_BUFFER, this.guideBuf);
      gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(verts), gl.DYNAMIC_DRAW);
      gl.drawArrays(gl.LINES, 0, verts.length / 3);
      gl.disable(gl.BLEND);
    }

    computePartMatrixAt(part, t, expT) {
      const localAnim = this.computeLocalAnim(part, t);
      if (part.parent && this.scene.byId.has(part.parent)) {
        const parent = this.scene.byId.get(part.parent);
        const parentMat = this.computePartMatrixAt(parent, t, expT);
        const dx = (part.explode[0] - parent.explode[0]) * expT;
        const dy = (part.explode[1] - parent.explode[1]) * expT;
        const dz = (part.explode[2] - parent.explode[2]) * expT;
        return m4Mul(parentMat, m4Mul(m4Translate(dx, dy, dz), localAnim));
      }
      return m4Mul(m4Translate(part.explode[0] * expT, part.explode[1] * expT, part.explode[2] * expT), localAnim);
    }

    render2DFallback(eye) {
      const canvas = this.fallbackCanvas;
      if (!canvas) return;
      const ctx2d = canvas.getContext('2d');
      if (!ctx2d) return;

      const W = canvas.width;
      const H = canvas.height;
      ctx2d.setTransform(1, 0, 0, 1, 0, 0);
      ctx2d.fillStyle = '#101723';
      ctx2d.fillRect(0, 0, W, H);
      ctx2d.scale(this.dpr, this.dpr);

      const cw = this.width, ch = this.height;
      // Subtle floor grid rings in 2D
      ctx2d.strokeStyle = 'rgba(130, 165, 200, 0.14)';
      ctx2d.lineWidth = 1;
      for (const rad of [0.95, 1.55]) {
        ctx2d.beginPath();
        const steps = 48;
        for (let i = 0; i <= steps; i++) {
          const a = (i / steps) * Math.PI * 2;
          const pt = this.projectToScreen([rad * Math.cos(a), rad * Math.sin(a), 0], cw, ch);
          if (!pt) continue;
          if (i === 0) ctx2d.moveTo(pt[0], pt[1]);
          else ctx2d.lineTo(pt[0], pt[1]);
        }
        ctx2d.stroke();
      }

      if (!this.scene) return;
      const activeId = this.lockedPartId || this.hoveredPartId;

      // Collect depth-sorted triangles across all parts for clean painter's rendering
      const tris = [];
      const lightDir = v3Norm([1.8, -1.6, 2.5]);
      for (const part of this.scene.parts) {
        const m = this.partMatrices.get(part.id);
        if (!m) continue;
        const pos = part.posArr;
        const idx = part.idxArr;
        const isHi = activeId === part.id;
        const isDim = activeId && activeId !== part.id;

        for (let k = 0; k < idx.length; k += 3) {
          const i0 = idx[k] * 3, i1 = idx[k + 1] * 3, i2 = idx[k + 2] * 3;
          const w0 = transformVec3(m, [pos[i0], pos[i0 + 1], pos[i0 + 2]]);
          const w1 = transformVec3(m, [pos[i1], pos[i1 + 1], pos[i1 + 2]]);
          const w2 = transformVec3(m, [pos[i2], pos[i2 + 1], pos[i2 + 2]]);
          const s0 = this.projectToScreen(w0, cw, ch);
          const s1 = this.projectToScreen(w1, cw, ch);
          const s2 = this.projectToScreen(w2, cw, ch);
          if (!s0 || !s1 || !s2) continue;

          // Backface cull in screen space
          const cross2d = (s1[0] - s0[0]) * (s2[1] - s0[1]) - (s1[1] - s0[1]) * (s2[0] - s0[0]);
          if (cross2d >= 0) continue;

          const n = v3Norm(v3Cross(v3Sub(w1, w0), v3Sub(w2, w0)));
          const ndl = 0.35 + 0.65 * Math.max(0, v3Dot(n, lightDir));
          const depth = (s0[2] + s1[2] + s2[2]) / 3;
          tris.push({ s0, s1, s2, depth, ndl, color: part.color, isHi, isDim });
        }
      }

      tris.sort((a, b) => b.depth - a.depth);
      for (const t of tris) {
        const hex = t.color.replace('#', '');
        const num = parseInt(hex, 16);
        let r = ((num >> 16) & 255) * t.ndl;
        let g = ((num >> 8) & 255) * t.ndl;
        let b = (num & 255) * t.ndl;
        if (t.isHi) {
          r = Math.min(255, r + 70);
          g = Math.min(255, g + 35);
        } else if (t.isDim) {
          r *= 0.65; g *= 0.65; b *= 0.65;
        }
        ctx2d.fillStyle = `rgb(${r | 0},${g | 0},${b | 0})`;
        ctx2d.beginPath();
        ctx2d.moveTo(t.s0[0], t.s0[1]);
        ctx2d.lineTo(t.s1[0], t.s1[1]);
        ctx2d.lineTo(t.s2[0], t.s2[1]);
        ctx2d.closePath();
        ctx2d.fill();
        if (this.edgesEnabled) {
          ctx2d.strokeStyle = t.isHi ? 'rgba(255,175,80,0.65)' : 'rgba(200,220,240,0.16)';
          ctx2d.lineWidth = t.isHi ? 1.1 : 0.55;
          ctx2d.stroke();
        }
      }
    }

    projectToScreen(wp, W, H) {
      const vp = this.viewProj;
      const cw = vp[3] * wp[0] + vp[7] * wp[1] + vp[11] * wp[2] + vp[15];
      if (cw <= 0.05) return null;
      const cx = (vp[0] * wp[0] + vp[4] * wp[1] + vp[8] * wp[2] + vp[12]) / cw;
      const cy = (vp[1] * wp[0] + vp[5] * wp[1] + vp[9] * wp[2] + vp[13]) / cw;
      const cz = (vp[2] * wp[0] + vp[6] * wp[1] + vp[10] * wp[2] + vp[14]) / cw;
      return [(cx * 0.5 + 0.5) * W, (-cy * 0.5 + 0.5) * H, cz];
    }

    renderFrame(ts) {
      const dt = Math.min(0.05, Math.max(0.0, (ts - this.lastTs) / 1000));
      this.lastTs = ts;

      if (this.isReducedMotion()) {
        this.curYaw = this.yaw;
        this.curPitch = this.pitch;
        this.curDist = this.dist;
        this.explodeT = this.explodeEnabled ? 1.0 : 0.0;
      } else {
        const lerp = 1 - Math.exp(-dt * 12);
        this.curYaw += (this.yaw - this.curYaw) * lerp;
        this.curPitch += (this.pitch - this.curPitch) * lerp;
        this.curDist += (this.dist - this.curDist) * lerp;
        const targetExp = this.explodeEnabled ? 1.0 : 0.0;
        this.explodeT += (targetExp - this.explodeT) * (1 - Math.exp(-dt * 7.5));
      }

      if (this.animEnabled) {
        this.animTime += dt;
      } else if (this.burstTimer > 0) {
        this.burstTimer = Math.max(0, this.burstTimer - dt);
        this.animTime += dt * 1.1;
      }

      const cp = Math.cos(this.curPitch), sp = Math.sin(this.curPitch);
      const cy = Math.cos(this.curYaw), sy = Math.sin(this.curYaw);
      const frameTarget = [
        this.curTarget[0],
        this.curTarget[1],
        this.curTarget[2] + 0.16 * this.explodeT,
      ];
      const frameDist = this.curDist + 0.42 * this.explodeT;
      const eye = [
        frameTarget[0] + frameDist * cp * cy,
        frameTarget[1] + frameDist * cp * sy,
        frameTarget[2] + frameDist * sp,
      ];
      const view = m4LookAt(eye, frameTarget, [0, 0, 1]);
      const proj = m4Perspective(0.60, this.width / Math.max(1, this.height), 0.1, 30.0);
      this.viewProj = m4Mul(proj, view);

      if (this.scene) {
        this.partMatrices.clear();
        for (const p of this.scene.parts) {
          this.computePartMatrix(p, this.animTime, this.explodeT);
        }
        this.updatePicking();
      }

      if (this.webglUnavailable || !this.gl) {
        this.render2DFallback(eye);
        if (this.scene) this.updateAnnotations();
        return;
      }

      const gl = this.gl;
      if (!this.canvas) return;
      gl.viewport(0, 0, this.canvas.width, this.canvas.height);
      gl.clearColor(0.0627, 0.0902, 0.1373, 1.0);
      gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
      gl.enable(gl.DEPTH_TEST);
      gl.depthFunc(gl.LEQUAL);

      // 1. Arena Floor
      gl.useProgram(this.progFloor);
      gl.uniformMatrix4fv(this.uFloor.viewProj, false, this.viewProj);
      gl.uniform1f(this.uFloor.explode, this.explodeT);
      gl.bindVertexArray(this.floorVAO);
      gl.drawArrays(gl.TRIANGLES, 0, 6);

      if (!this.scene) return;
      const activeId = this.lockedPartId || this.hoveredPartId;

      // 2. Solid shaded CAD parts
      gl.enable(gl.POLYGON_OFFSET_FILL);
      gl.polygonOffset(1.0, 1.0);
      gl.useProgram(this.progRobot);
      gl.uniformMatrix4fv(this.uRobot.viewProj, false, this.viewProj);
      gl.uniform3fv(this.uRobot.cameraPos, eye);

      for (const p of this.scene.parts) {
        if (!p.gpu) continue;
        const model = this.partMatrices.get(p.id);
        const nmat = normalMat3(model);
        const isHi = activeId === p.id ? 1.0 : 0.0;
        const isDim = activeId && activeId !== p.id ? 1.0 : 0.0;
        gl.uniformMatrix4fv(this.uRobot.model, false, model);
        gl.uniformMatrix3fv(this.uRobot.normalMat, false, nmat);
        gl.uniform3fv(this.uRobot.color, p.colorLin);
        gl.uniform1f(this.uRobot.metalness, p.metalness);
        gl.uniform1f(this.uRobot.roughness, p.roughness);
        gl.uniform1f(this.uRobot.highlight, isHi);
        gl.uniform1f(this.uRobot.dim, isDim);
        gl.bindVertexArray(p.gpu.vao);
        gl.drawElements(gl.TRIANGLES, p.gpu.iCount, gl.UNSIGNED_SHORT, 0);
      }

      // Dynamic links (springs / actuator rods)
      const linkMatrices = [];
      for (const l of this.scene.links) {
        if (!l.gpu) continue;
        const model = this.computeLinkMatrix(l, this.explodeT);
        linkMatrices.push({ l, model });
        gl.uniformMatrix4fv(this.uRobot.model, false, model);
        gl.uniformMatrix3fv(this.uRobot.normalMat, false, normalMat3(model));
        gl.uniform3fv(this.uRobot.color, l.colorLin);
        gl.uniform1f(this.uRobot.metalness, l.metalness);
        gl.uniform1f(this.uRobot.roughness, l.roughness);
        gl.uniform1f(this.uRobot.highlight, 0.0);
        gl.uniform1f(this.uRobot.dim, activeId ? 0.8 : 0.0);
        gl.bindVertexArray(l.gpu.vao);
        gl.drawElements(gl.TRIANGLES, l.gpu.iCount, gl.UNSIGNED_SHORT, 0);
      }
      gl.disable(gl.POLYGON_OFFSET_FILL);

      // 3. Exploded assembly guide lines
      this.drawExplodeGuides(gl);

      // 4. Crisp CAD crease edges overlay
      if (this.edgesEnabled) {
        gl.enable(gl.BLEND);
        gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA);
        gl.useProgram(this.progEdge);
        gl.uniformMatrix4fv(this.uEdge.viewProj, false, this.viewProj);

        for (const p of this.scene.parts) {
          if (!p.gpu || !p.gpu.edgeVao) continue;
          const isHi = activeId === p.id;
          gl.uniformMatrix4fv(this.uEdge.model, false, this.partMatrices.get(p.id));
          gl.uniform4fv(
            this.uEdge.edgeColor,
            isHi ? [1.0, 0.68, 0.28, 0.85] : [0.80, 0.88, 0.96, 0.20]
          );
          gl.bindVertexArray(p.gpu.edgeVao);
          gl.drawArrays(gl.LINES, 0, p.gpu.eCount);
        }
        for (const { l, model } of linkMatrices) {
          if (!l.gpu || !l.gpu.edgeVao) continue;
          gl.uniformMatrix4fv(this.uEdge.model, false, model);
          gl.uniform4fv(this.uEdge.edgeColor, [0.80, 0.88, 0.96, 0.16]);
          gl.bindVertexArray(l.gpu.edgeVao);
          gl.drawArrays(gl.LINES, 0, l.gpu.eCount);
        }
        gl.disable(gl.BLEND);
      }

      gl.bindVertexArray(null);
      this.updateAnnotations();
    }
  }

  const engine = new DesignLabEngine();

  window.BattleBoxLab = {
    update(state) {
      if (!state) return;
      if (!document.getElementById('lab-webgl-canvas')) {
        requestAnimationFrame(() => window.BattleBoxLab.update(state));
        return;
      }
      engine.loadScene(state);
    },
    // Exposed for automated verification and programmatic inspection
    getState() {
      return {
        webglUnavailable: engine.webglUnavailable,
        animEnabled: engine.animEnabled,
        reducedMotion: engine.isReducedMotion(),
        explodeEnabled: engine.explodeEnabled,
        labelsEnabled: engine.labelsEnabled,
        edgesEnabled: engine.edgesEnabled,
        activeCam: engine.activeCam,
        yaw: engine.yaw,
        pitch: engine.pitch,
        dist: engine.dist,
        lockedPartId: engine.lockedPartId,
        hoveredPartId: engine.hoveredPartId,
        partsCount: engine.scene ? engine.scene.parts.length : 0,
        sceneFamily: engine.scene ? engine.scene.family : null,
        sceneVariant: engine.scene ? engine.scene.variant : null,
        loadedUrl: engine.loadedUrl,
        pendingUrl: engine.pendingUrl,
      };
    },
  };
})();
