/**
 * Inside the BattleBox — WebGL2 CAD Design Lab Viewport
 * Renders procedural combat-robot schematics with metallic studio lighting,
 * sharp CAD edge overlays, animated mechanisms, exploded assemblies,
 * dynamic linkages, and 3D part inspection.
 */
(function () {
  'use strict';

  const ROLE_LABELS = {
    weapon: 'WEAPON SYSTEM',
    armor: 'ARMOR & FRAME',
    drivetrain: 'DRIVETRAIN',
    ground_game: 'GROUND GAME',
    internal: 'INTERNAL DRIVE',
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
    // Inverse-transpose of upper 3x3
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
      vec3 C1 = vec3(1.15, 0.94, 0.72) * 1.45;
      vec3 L2 = normalize(vec3(-3.0, 2.5, 2.2));   // cool steel rim
      vec3 C2 = vec3(0.45, 0.74, 1.05) * 1.15;
      vec3 L3 = normalize(vec3(-1.4, -2.6, 1.3));  // soft front fill
      vec3 C3 = vec3(0.36, 0.44, 0.56) * 0.72;

      float ndv = max(dot(N, V), 0.0);
      vec3 base = uColor;
      vec3 diffColor = base * (1.0 - 0.68 * uMetalness);
      vec3 specColor = mix(vec3(0.06), base, uMetalness);
      float shininess = mix(12.0, 96.0, 1.0 - uRoughness);

      // Hemisphere ambient + subtle ground occlusion
      float hemi = 0.5 + 0.5 * N.z;
      vec3 amb = mix(vec3(0.055, 0.045, 0.042), vec3(0.085, 0.115, 0.155), hemi);
      float ao = mix(0.62, 1.0, smoothstep(-0.02, 0.28, vWorldPos.z + 0.10 * max(N.z, 0.0)));
      vec3 col = base * amb * ao * 2.2;

      // Key light
      float d1 = max(dot(N, L1), 0.0);
      vec3 H1 = normalize(L1 + V);
      float s1 = pow(max(dot(N, H1), 0.0), shininess) * (0.28 + 0.72 * (1.0 - uRoughness));
      col += (diffColor * d1 + specColor * s1 * 1.35) * C1;

      // Cool rim light
      float d2 = max(dot(N, L2), 0.0);
      vec3 H2 = normalize(L2 + V);
      float s2 = pow(max(dot(N, H2), 0.0), shininess * 0.8) * (0.25 + 0.6 * (1.0 - uRoughness));
      col += (diffColor * d2 + specColor * s2) * C2;

      // Soft front fill
      float d3 = max(dot(N, L3), 0.0);
      col += diffColor * d3 * C3;

      // Metallic Fresnel edge sheen
      float fresnel = pow(1.0 - ndv, 3.2);
      col += mix(vec3(0.18, 0.25, 0.34), base * 0.85, uMetalness) * fresnel * 0.36;

      // Interactive hover highlight / sibling dim
      if (uHighlight > 0.01) {
        vec3 hi = vec3(1.0, 0.56, 0.14);
        col += hi * (0.14 + 0.45 * fresnel) * uHighlight;
      }
      if (uDim > 0.01) {
        col *= mix(1.0, 0.72, uDim);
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
      vec3 col = vec3(0.095, 0.132, 0.188);

      // Warm / cool BattleBox floor reflections
      float warm = exp(-dot(vXY - vec2(0.75, -0.55), vXY - vec2(0.75, -0.55)) * 0.42);
      float cool = exp(-dot(vXY - vec2(-0.85, 0.65), vXY - vec2(-0.85, 0.65)) * 0.45);
      col += vec3(0.14, 0.075, 0.025) * warm + vec3(0.03, 0.075, 0.13) * cool;

      // Subtle precision grid + concentric BattleBox rings
      vec2 g = abs(fract(vXY / 0.35 - 0.5) - 0.5) / fwidth(vXY / 0.35);
      float grid = 1.0 - min(min(g.x, g.y), 1.0);
      float ring1 = 1.0 - smoothstep(0.0, fwidth(r) * 1.4, abs(r - 0.95));
      float ring2 = 1.0 - smoothstep(0.0, fwidth(r) * 1.4, abs(r - 1.55));
      float axisX = 1.0 - smoothstep(0.0, fwidth(vXY.y) * 1.2, abs(vXY.y));
      float axisY = 1.0 - smoothstep(0.0, fwidth(vXY.x) * 1.2, abs(vXY.x));

      col = mix(col, vec3(0.20, 0.28, 0.37), grid * 0.30);
      col = mix(col, vec3(0.26, 0.35, 0.46), max(axisX, axisY) * 0.25);
      col = mix(col, vec3(0.45, 0.34, 0.22), ring1 * 0.45);
      col = mix(col, vec3(0.25, 0.37, 0.49), ring2 * 0.45);

      // Soft ambient contact shadow beneath chassis footprint
      vec2 sh = vXY / vec2(1.05, 0.92);
      float shadow = exp(-dot(sh, sh) * 1.55) * mix(0.62, 0.32, uExplode);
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
      this.gl = null;
      this.scene = null;
      this.cache = new Map();
      this.pendingUrl = null;
      this.rafId = null;

      // Interactive state
      this.animEnabled = true;
      this.explodeEnabled = false;
      this.labelsEnabled = true;
      this.edgesEnabled = true;
      this.explodeT = 0;
      this.animTime = 0;
      this.burstTimer = 0; // triggers crisp one-shot cycle when "Fire" clicked
      this.lastTs = 0;

      // Camera spherical coordinates around target
      this.target = [0.05, 0.0, 0.36];
      this.yaw = -0.78;
      this.pitch = 0.42;
      this.dist = 4.15;
      this.curYaw = this.yaw;
      this.curPitch = this.pitch;
      this.curDist = this.dist;
      this.curTarget = [...this.target];

      this.hoveredPartId = null;
      this.lockedPartId = null;
      this.isDragging = false;
      this.dragMoved = false;
      this.lastMouse = [0, 0];
      this.pointerNDC = null;

      this.viewProj = m4Identity();
      this.partMatrices = new Map();
      this.width = 640;
      this.height = 460;
      this.bound = false;
    }

    ensureMounted() {
      const canvas = document.getElementById('lab-webgl-canvas');
      if (!canvas) return false;
      if (this.canvas === canvas && this.gl) return true;

      this.canvas = canvas;
      const gl = canvas.getContext('webgl2', { antialias: true, alpha: false, powerPreference: 'high-performance' });
      const fallback = document.getElementById('lab-fallback');
      if (!gl) {
        if (fallback) fallback.hidden = false;
        return false;
      }
      if (fallback) fallback.hidden = true;
      this.gl = gl;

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
      gl.bindVertexArray(null);

      this.bindControls();
      this.observeResize();
      if (!this.rafId) {
        this.lastTs = performance.now();
        const tick = (ts) => {
          this.renderFrame(ts);
          this.rafId = requestAnimationFrame(tick);
        };
        this.rafId = requestAnimationFrame(tick);
      }
      return true;
    }

    observeResize() {
      const host = document.getElementById('lab-viewport-wrap');
      if (!host) return;
      const updateSize = () => {
        const rect = host.getBoundingClientRect();
        const dpr = Math.min(window.devicePixelRatio || 1, 2);
        const w = Math.max(200, Math.round(rect.width));
        const h = Math.max(320, Math.round(rect.height));
        this.width = w;
        this.height = h;
        if (this.canvas) {
          this.canvas.width = Math.round(w * dpr);
          this.canvas.height = Math.round(h * dpr);
        }
      };
      updateSize();
      if (window.ResizeObserver) {
        new ResizeObserver(updateSize).observe(host);
      } else {
        window.addEventListener('resize', updateSize);
      }
    }

    bindControls() {
      if (this.bound) return;
      this.bound = true;
      const canvas = this.canvas;

      canvas.addEventListener('pointerdown', (e) => {
        this.isDragging = true;
        this.dragMoved = false;
        this.lastMouse = [e.clientX, e.clientY];
        canvas.setPointerCapture(e.pointerId);
      });

      canvas.addEventListener('pointermove', (e) => {
        const rect = canvas.getBoundingClientRect();
        const nx = ((e.clientX - rect.left) / rect.width) * 2 - 1;
        const ny = -(((e.clientY - rect.top) / rect.height) * 2 - 1);
        this.pointerNDC = [nx, ny];

        if (this.isDragging) {
          const dx = e.clientX - this.lastMouse[0];
          const dy = e.clientY - this.lastMouse[1];
          if (Math.hypot(dx, dy) > 2) this.dragMoved = true;
          this.lastMouse = [e.clientX, e.clientY];
          this.yaw -= dx * 0.0085;
          this.pitch = Math.max(0.06, Math.min(1.48, this.pitch + dy * 0.0075));
        }
      });

      const endDrag = (e) => {
        if (this.isDragging && !this.dragMoved) {
          // Click selects/pins hovered part
          if (this.hoveredPartId) {
            this.lockedPartId = this.lockedPartId === this.hoveredPartId ? null : this.hoveredPartId;
          } else {
            this.lockedPartId = null;
          }
          this.updateInspectorUI();
        }
        this.isDragging = false;
        try { canvas.releasePointerCapture(e.pointerId); } catch (_) {}
      };
      canvas.addEventListener('pointerup', endDrag);
      canvas.addEventListener('pointercancel', () => { this.isDragging = false; });
      canvas.addEventListener('pointerleave', () => { this.pointerNDC = null; this.hoveredPartId = null; this.updateInspectorUI(); });

      canvas.addEventListener('wheel', (e) => {
        e.preventDefault();
        const factor = Math.exp(e.deltaY * 0.0011);
        this.dist = Math.max(1.55, Math.min(6.2, this.dist * factor));
      }, { passive: false });

      // Toolbar buttons delegated at viewport wrap
      const wrap = document.getElementById('lab-viewport-wrap');
      if (wrap) {
        wrap.addEventListener('click', (e) => {
          const btn = e.target.closest('[data-lab-action]');
          if (!btn) return;
          const act = btn.getAttribute('data-lab-action');
          if (act === 'cam-34') this.setCamera(-0.78, 0.42, 4.15);
          else if (act === 'cam-front') this.setCamera(0.0, 0.24, 3.95);
          else if (act === 'cam-side') this.setCamera(-Math.PI * 0.5, 0.22, 4.25);
          else if (act === 'cam-top') this.setCamera(-0.001, 1.46, 4.45);
          else if (act === 'cam-reset') this.setCamera(-0.78, 0.42, 4.15);
          else if (act === 'toggle-anim') {
            this.animEnabled = !this.animEnabled;
            if (this.animEnabled) this.burstTimer = 0;
            this.syncToolbarButtons();
          } else if (act === 'fire-weapon') {
            this.burstTimer = 1.65;
            this.syncToolbarButtons();
          } else if (act === 'toggle-explode') {
            this.explodeEnabled = !this.explodeEnabled;
            this.syncToolbarButtons();
          } else if (act === 'toggle-labels') {
            this.labelsEnabled = !this.labelsEnabled;
            this.syncToolbarButtons();
          } else if (act === 'toggle-edges') {
            this.edgesEnabled = !this.edgesEnabled;
            this.syncToolbarButtons();
          } else if (act === 'clear-part') {
            this.lockedPartId = null;
            this.updateInspectorUI();
          }
        });
      }
      this.syncToolbarButtons();
    }

    setCamera(yaw, pitch, dist) {
      this.yaw = yaw;
      this.pitch = pitch;
      this.dist = dist;
    }

    syncToolbarButtons() {
      const setPressed = (action, val) => {
        const el = document.querySelector(`[data-lab-action="${action}"]`);
        if (el) el.setAttribute('aria-pressed', val ? 'true' : 'false');
      };
      setPressed('toggle-anim', this.animEnabled);
      setPressed('toggle-explode', this.explodeEnabled);
      setPressed('toggle-labels', this.labelsEnabled);
      setPressed('toggle-edges', this.edgesEnabled);
      const animBtn = document.querySelector('[data-lab-action="toggle-anim"]');
      if (animBtn) animBtn.textContent = this.animEnabled ? '⏸ Pause' : '▶ Animate';
    }

    async loadScene(state) {
      if (!state || !state.modelUrl) return;
      this.ensureMounted();
      const url = state.modelUrl;
      this.pendingUrl = url;
      let raw = this.cache.get(url);
      if (!raw) {
        try {
          const res = await fetch(url);
          if (!res.ok) return;
          raw = await res.json();
          this.cache.set(url, raw);
        } catch (err) {
          console.error('Failed to fetch 3D schematic:', err);
          return;
        }
      }
      if (this.pendingUrl !== url) return;
      this.activateScene(raw);
    }

    activateScene(raw) {
      if (!this.gl) return;
      // Release old GPU buffers cleanly
      if (this.scene) {
        for (const p of this.scene.parts) this.disposeGpuMesh(p.gpu);
        for (const l of this.scene.links) this.disposeGpuMesh(l.gpu);
      }
      const parts = raw.parts.map((p) => ({
        ...p,
        colorLin: hexToLinear(p.color),
        gpu: this.uploadMesh(p.mesh),
        bounds: p.mesh.bounds,
      }));
      const byId = new Map(parts.map((p) => [p.id, p]));
      const links = (raw.links || []).map((l) => ({
        ...l,
        colorLin: hexToLinear(l.color),
        gpu: this.uploadMesh(l.mesh),
      }));
      this.scene = { ...raw, parts, byId, links };
      this.hoveredPartId = null;
      this.lockedPartId = null;
      this.buildAnnotationNodes();
      this.updateInspectorUI();
    }

    uploadMesh(mesh) {
      const gl = this.gl;
      const posArr = b64ToTyped(mesh.pos, Float32Array);
      const nrmArr = b64ToTyped(mesh.nrm, Float32Array);
      const idxArr = b64ToTyped(mesh.idx, Uint16Array);
      const edgArr = mesh.eCount > 0 ? b64ToTyped(mesh.edg, Float32Array) : new Float32Array(0);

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
      return { vao, pb, nb, ib, iCount: idxArr.length, edgeVao, eb, eCount: mesh.eCount };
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
      if (!this.scene) return;
      this.annotationEls = [];
      for (const p of this.scene.parts) {
        if (!p.showLabel) continue;
        const el = document.createElement('button');
        el.type = 'button';
        el.className = 'lab-pin';
        el.innerHTML = `<span class="lab-pin-dot"></span><span class="lab-pin-text">${p.name}</span>`;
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
        this.annotationEls.push({ part: p, el });
      }
    }

    updateInspectorUI() {
      const box = document.getElementById('lab-part-popover');
      if (!box || !this.scene) return;
      const activeId = this.lockedPartId || this.hoveredPartId;
      const part = activeId ? this.scene.byId.get(activeId) : null;
      if (!part) {
        box.classList.remove('visible');
        return;
      }
      const roleLabel = ROLE_LABELS[part.role] || 'COMPONENT';
      box.innerHTML = `
        <div class="lab-part-head">
          <span class="lab-part-role">${roleLabel}</span>
          ${this.lockedPartId ? '<button type="button" class="lab-part-close" data-lab-action="clear-part" aria-label="Unpin part">×</button>' : ''}
        </div>
        <strong>${part.name}</strong>
        <p>${part.description}</p>
      `;
      box.classList.add('visible');

      if (this.annotationEls) {
        for (const item of this.annotationEls) {
          item.el.classList.toggle('active', item.part.id === activeId);
        }
      }
    }

    evalOscillation(anim, t) {
      const phase = (t * (anim.freq || 0.8)) % 1.0;
      let u = 0;
      if (anim.curve === 'snap') {
        // Rest -> sharp launch -> brief hold -> smooth return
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
        // Visually crisp demo RPM so tooth geometry remains legible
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
        const locDir = transformDir3(invM, worldDir);
        const t = rayAabbHit(locOrig, locDir, part.bounds[0], part.bounds[1]);
        if (t !== null && t < bestT) {
          bestT = t;
          bestId = part.id;
        }
      }
      if (bestId !== this.hoveredPartId) {
        this.hoveredPartId = bestId;
        if (this.canvas) this.canvas.style.cursor = bestId ? 'pointer' : 'grab';
        this.updateInspectorUI();
      }
    }

    computePartAnchorMatrix(part, t, expT) {
      // Keep labels stable on spinning rotors (skip spin rotation, preserve parent hinge/slide & explode)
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

      for (const { part, el } of this.annotationEls) {
        const m = this.computePartAnchorMatrix(part, this.animTime, this.explodeT);
        const wp = transformVec3(m, part.anchor);
        const vp = this.viewProj;
        const cw = vp[3] * wp[0] + vp[7] * wp[1] + vp[11] * wp[2] + vp[15];
        if (cw <= 0.05) {
          el.style.opacity = '0';
          continue;
        }
        const cx = (vp[0] * wp[0] + vp[4] * wp[1] + vp[8] * wp[2] + vp[12]) / cw;
        const cy = (vp[1] * wp[0] + vp[5] * wp[1] + vp[9] * wp[2] + vp[13]) / cw;
        const rawX = (cx * 0.5 + 0.5) * this.width;
        const rawY = (-cy * 0.5 + 0.5) * this.height;
        const pinW = el.offsetWidth || 120;
        const sx = Math.max(14, Math.min(this.width - pinW - 14, rawX));
        const sy = Math.max(54, Math.min(this.height - 54, rawY));
        const inBounds = rawX > -20 && rawX < this.width + 20 && rawY > 0 && rawY < this.height;
        el.style.opacity = inBounds ? '1' : '0';
        el.style.transform = `translate(${sx.toFixed(1)}px, ${sy.toFixed(1)}px)`;
      }
    }

    renderFrame(ts) {
      const dt = Math.min(0.05, Math.max(0.0, (ts - this.lastTs) / 1000));
      this.lastTs = ts;

      // Smooth camera damping & explode transition
      const lerp = 1 - Math.exp(-dt * 12);
      this.curYaw += (this.yaw - this.curYaw) * lerp;
      this.curPitch += (this.pitch - this.curPitch) * lerp;
      this.curDist += (this.dist - this.curDist) * lerp;
      const targetExp = this.explodeEnabled ? 1.0 : 0.0;
      this.explodeT += (targetExp - this.explodeT) * (1 - Math.exp(-dt * 7.5));

      if (this.animEnabled) {
        this.animTime += dt;
      } else if (this.burstTimer > 0) {
        this.burstTimer = Math.max(0, this.burstTimer - dt);
        this.animTime += dt * 1.1;
      }

      const gl = this.gl;
      if (!gl || !this.canvas) return;
      gl.viewport(0, 0, this.canvas.width, this.canvas.height);
      gl.clearColor(0.0627, 0.0902, 0.1373, 1.0);
      gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
      gl.enable(gl.DEPTH_TEST);
      gl.depthFunc(gl.LEQUAL);

      const cp = Math.cos(this.curPitch), sp = Math.sin(this.curPitch);
      const cy = Math.cos(this.curYaw), sy = Math.sin(this.curYaw);
      const eye = [
        this.curTarget[0] + this.curDist * cp * cy,
        this.curTarget[1] + this.curDist * cp * sy,
        this.curTarget[2] + this.curDist * sp,
      ];
      const view = m4LookAt(eye, this.curTarget, [0, 0, 1]);
      const proj = m4Perspective(0.60, this.width / Math.max(1, this.height), 0.1, 30.0);
      this.viewProj = m4Mul(proj, view);

      // 1. Arena Floor
      gl.useProgram(this.progFloor);
      gl.uniformMatrix4fv(this.uFloor.viewProj, false, this.viewProj);
      gl.uniform1f(this.uFloor.explode, this.explodeT);
      gl.bindVertexArray(this.floorVAO);
      gl.drawArrays(gl.TRIANGLES, 0, 6);

      if (!this.scene) return;

      // 2. Compute hierarchical kinematics for all parts & links
      this.partMatrices.clear();
      for (const p of this.scene.parts) {
        this.computePartMatrix(p, this.animTime, this.explodeT);
      }
      this.updatePicking();

      const activeId = this.lockedPartId || this.hoveredPartId;

      // 3. Draw solid shaded CAD parts (with polygon offset so crisp CAD edges never z-fight)
      gl.enable(gl.POLYGON_OFFSET_FILL);
      gl.polygonOffset(1.0, 1.0);
      gl.useProgram(this.progRobot);
      gl.uniformMatrix4fv(this.uRobot.viewProj, false, this.viewProj);
      gl.uniform3fv(this.uRobot.cameraPos, eye);

      for (const p of this.scene.parts) {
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

      // 4. Crisp CAD crease edges overlay
      if (this.edgesEnabled) {
        gl.enable(gl.BLEND);
        gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA);
        gl.useProgram(this.progEdge);
        gl.uniformMatrix4fv(this.uEdge.viewProj, false, this.viewProj);

        for (const p of this.scene.parts) {
          if (!p.gpu.edgeVao) continue;
          const isHi = activeId === p.id;
          gl.uniformMatrix4fv(this.uEdge.model, false, this.partMatrices.get(p.id));
          gl.uniform4fv(
            this.uEdge.edgeColor,
            isHi ? [1.0, 0.68, 0.28, 0.82] : [0.80, 0.88, 0.96, 0.20]
          );
          gl.bindVertexArray(p.gpu.edgeVao);
          gl.drawArrays(gl.LINES, 0, p.gpu.eCount);
        }
        for (const { l, model } of linkMatrices) {
          if (!l.gpu.edgeVao) continue;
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
      // Wait for React DOM paint if called very early
      if (!document.getElementById('lab-webgl-canvas')) {
        requestAnimationFrame(() => window.BattleBoxLab.update(state));
        return;
      }
      engine.loadScene(state);
    },
  };
})();
