/* model3d.js - battle models in WebGL2, trimmed from the toolkit's viewer3d.js,
   with skeletal animation, and several models side by side in one view.

   The rules that matter, from viewer3d.js:
   * geometry is the M2GT payload: JSON header + raw arrays, indices global
     into one vertex pool, one face range per group; a skinned mesh adds two
     weights and two bone indices a vertex (into header.bones);
   * groups sharing a name are variants of one part: draw one per part, and
     hide the passive shield and the sheathed secondary;
   * the texture is main + attachment glued side by side, the UVs address
     that pair, so u is scaled by uscale (0.5 or 1.0) and everything REPEATs;
   * models are left-handed, so X is mirrored - AFTER skinning, which happens
     in the game's own space.

   Animation (casanim's view: per bone a parent, a pivot, rotation keys x y z w
   and position keys that are offsets from the pivot, keys at `times`): the bind
   pose is the pivots added up with no rotation, so a bone's skin matrix is
   world(t) * translate(-bindWorld). Mesh bones the body skeleton lacks are the
   weapon and shield bones: they ride the right and left hand. The root plays
   in place (no forward travel) at its height above standing.

   A row: every model is laid out left to right in the order given, each in an
   equal slot; one camera, one animation clock and one pose drive all of them,
   each model mapping the pose onto its own bones. */
'use strict';

const M3_MAX_BONES = 64;

function m3Parse(buf){
  const view = new DataView(buf);
  const magic = String.fromCharCode(view.getUint8(0), view.getUint8(1), view.getUint8(2), view.getUint8(3));
  if(magic !== 'M2GT') throw new Error('not model geometry');
  const hlen = view.getUint32(4, true);
  const head = JSON.parse(new TextDecoder().decode(new Uint8Array(buf, 8, hlen)));
  let at = 8 + hlen;
  const n = head.vertices;
  head.positions = new Float32Array(buf, at, n*3); at += n*12;
  if(head.has_normals){ head.normals = new Float32Array(buf, at, n*3); at += n*12; }
  if(head.has_uvs){ head.uvs = new Float32Array(buf, at, n*2); at += n*8; }
  if(head.skinned){ head.weights = new Float32Array(buf, at, n*2); at += n*8; }
  const total = head.groups.reduce((s,g) => s + g.count, 0);
  head.indices = new Uint16Array(buf, at, total); at += total*2;
  if(head.skinned){ head.joints = new Uint8Array(buf, at, n*2); at += n*2; }
  return head;
}

/* column-major 4x4 helpers */
function m3Ident(){ return [1,0,0,0, 0,1,0,0, 0,0,1,0, 0,0,0,1]; }
function m3Mul(a, b){
  const o = new Array(16).fill(0);
  for(let c=0;c<4;c++) for(let r=0;r<4;r++)
    for(let k=0;k<4;k++) o[c*4+r] += a[k*4+r]*b[c*4+k];
  return o;
}
function m3Persp(fovY, aspect, near, far){
  const f = 1/Math.tan(fovY/2), d = near - far;
  return [f/aspect,0,0,0, 0,f,0,0, 0,0,(far+near)/d,-1, 0,0,2*far*near/d,0];
}
function m3View(yaw, pitch, dist, ctr){
  const cy=Math.cos(yaw), sy=Math.sin(yaw), cp=Math.cos(pitch), sp=Math.sin(pitch);
  const eye=[ctr[0]+dist*cp*sy, ctr[1]+dist*sp, ctr[2]+dist*cp*cy];
  const z=norm([eye[0]-ctr[0],eye[1]-ctr[1],eye[2]-ctr[2]]);
  const x=norm(cross([0,1,0],z)), y=cross(z,x);
  return [x[0],y[0],z[0],0, x[1],y[1],z[1],0, x[2],y[2],z[2],0,
          -dot(x,eye),-dot(y,eye),-dot(z,eye),1];
  function cross(a,b){ return [a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0]]; }
  function dot(a,b){ return a[0]*b[0]+a[1]*b[1]+a[2]*b[2]; }
  function norm(a){ const L=Math.hypot(a[0],a[1],a[2])||1; return [a[0]/L,a[1]/L,a[2]/L]; }
}
/* translate(p) * rotate(q), q = x y z w */
function m3TR(p, q){
  const [x,y,z,w] = q;
  const xx=x*x, yy=y*y, zz=z*z, xy=x*y, xz=x*z, yz=y*z, wx=w*x, wy=w*y, wz=w*z;
  return [1-2*(yy+zz), 2*(xy+wz), 2*(xz-wy), 0,
          2*(xy-wz), 1-2*(xx+zz), 2*(yz+wx), 0,
          2*(xz+wy), 2*(yz-wx), 1-2*(xx+yy), 0,
          p[0], p[1], p[2], 1];
}
function m3Slerp(a, b, f){
  let d = a[0]*b[0]+a[1]*b[1]+a[2]*b[2]+a[3]*b[3];
  const s = d < 0 ? -1 : 1; d *= s;
  let k0, k1;
  if(d > 0.9995){ k0 = 1-f; k1 = f; }
  else { const th = Math.acos(d), sn = Math.sin(th); k0 = Math.sin((1-f)*th)/sn; k1 = Math.sin(f*th)/sn; }
  const o = [k0*a[0]+s*k1*b[0], k0*a[1]+s*k1*b[1], k0*a[2]+s*k1*b[2], k0*a[3]+s*k1*b[3]];
  const L = Math.hypot(o[0],o[1],o[2],o[3]) || 1;
  return [o[0]/L, o[1]/L, o[2]/L, o[3]/L];
}

const M3_VS = `#version 300 es
in vec3 aPos; in vec3 aNrm; in vec2 aUv; in vec2 aWeight; in vec2 aJoint;
uniform mat4 uMvp; uniform float uUScale; uniform mat4 uBones[${M3_MAX_BONES}]; uniform bool uSkin;
uniform vec3 uOff;
out vec3 vN; out vec2 vUv;
void main(){
  vec4 p = vec4(aPos, 1.0); vec3 n = aNrm;
  if(uSkin){
    float s = aWeight.x + aWeight.y;
    mat4 m = s > 0.001 ? (uBones[int(aJoint.x)] * aWeight.x + uBones[int(aJoint.y)] * aWeight.y) / s : mat4(1.0);
    p = m * p; n = mat3(m) * n;
  }
  vN = vec3(-n.x, n.y, n.z); vUv = vec2(aUv.x*uUScale, aUv.y);
  gl_Position = uMvp * vec4(-p.x + uOff.x, p.y + uOff.y, p.z + uOff.z, 1.0);
}`;
const M3_FS = `#version 300 es
precision mediump float;
in vec3 vN; in vec2 vUv; uniform sampler2D uTex; uniform bool uHasTex; uniform float uLight;
out vec4 o;
void main(){
  vec4 c = uHasTex ? texture(uTex, vUv) : vec4(0.62,0.60,0.56,1.0);
  if(uHasTex && c.a < 0.5) discard;
  vec3 n = normalize(vN); vec3 l = normalize(vec3(0.4,0.8,0.6));
  float d = abs(dot(n,l))*0.75 + 0.35;
  o = vec4(min(c.rgb*d*uLight, vec3(1.0)), 1.0);
}`;

class Model3D {
  constructor(canvas){
    this.cv = canvas;
    this.gl = canvas.getContext('webgl2', {antialias:true});
    if(!this.gl) throw new Error('WebGL2 is not available in this browser');
    const gl = this.gl;
    const sh = (t, s) => { const o = gl.createShader(t); gl.shaderSource(o, s); gl.compileShader(o);
      if(!gl.getShaderParameter(o, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(o)); return o; };
    this.prog = gl.createProgram();
    gl.attachShader(this.prog, sh(gl.VERTEX_SHADER, M3_VS));
    gl.attachShader(this.prog, sh(gl.FRAGMENT_SHADER, M3_FS));
    ['aPos','aNrm','aUv','aWeight','aJoint'].forEach((n, i) => gl.bindAttribLocation(this.prog, i, n));
    gl.linkProgram(this.prog);
    if(!gl.getProgramParameter(this.prog, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(this.prog));
    const U = n => gl.getUniformLocation(this.prog, n);
    this.u = {mvp: U('uMvp'), us: U('uUScale'), tex: U('uTex'), has: U('uHasTex'), bones: U('uBones'),
              skin: U('uSkin'), off: U('uOff'), light: U('uLight')};
    this.light = 1;   // brightness multiplier (the Light slider)
    this.yaw = 0.5; this.pitch = 0.15; this.dist = 3; this.ctr = [0,1,0];
    this.items = []; this.anim = null; this.playing = false; this.speed = 1; this.t = 0; this._last = 0;
    this.onTime = null;
    let drag = null;
    canvas.addEventListener('pointerdown', e => { drag = [e.clientX, e.clientY]; canvas.setPointerCapture(e.pointerId); });
    canvas.addEventListener('pointerup', () => { drag = null; });
    canvas.addEventListener('pointermove', e => {
      if(!drag) return;
      this.yaw -= (e.clientX-drag[0])*0.01;
      this.pitch = Math.max(-1.4, Math.min(1.4, this.pitch + (e.clientY-drag[1])*0.01));
      drag = [e.clientX, e.clientY]; this.draw();
    });
    canvas.addEventListener('wheel', e => { e.preventDefault(); this.dist *= Math.exp(e.deltaY*0.001); this.draw(); }, {passive:false});
    new ResizeObserver(() => this.draw()).observe(canvas);
  }

  get geo(){ return this.items.length ? this.items[0].geo : null; }

  _build(buf){
    const gl = this.gl, g = m3Parse(buf);
    const vao = gl.createVertexArray(); gl.bindVertexArray(vao);
    const attr = (i, arr, size, type) => { const b = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, b);
      gl.bufferData(gl.ARRAY_BUFFER, arr, gl.STATIC_DRAW); gl.enableVertexAttribArray(i);
      gl.vertexAttribPointer(i, size, type || gl.FLOAT, false, 0, 0); };
    attr(0, g.positions, 3);
    if(g.normals) attr(1, g.normals, 3); else { gl.disableVertexAttribArray(1); gl.vertexAttrib3f(1, 0, 1, 0); }
    if(g.uvs) attr(2, g.uvs, 2); else { gl.disableVertexAttribArray(2); gl.vertexAttrib2f(2, 0, 0); }
    if(g.skinned){ attr(3, g.weights, 2); attr(4, g.joints, 2, gl.UNSIGNED_BYTE); }
    else { gl.disableVertexAttribArray(3); gl.vertexAttrib2f(3, 0, 0);
           gl.disableVertexAttribArray(4); gl.vertexAttrib2f(4, 0, 0); }
    const ib = gl.createBuffer(); gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, ib);
    gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, g.indices, gl.STATIC_DRAW);
    gl.bindVertexArray(null);
    // one variant per part; the passive shield and sheathed secondary hidden
    const seen = new Set(), draws = [];
    g.groups.forEach(gr => {
      const key = (gr.name || '').toLowerCase();
      if(seen.has(key)) return; seen.add(key);
      if(key.startsWith('shieldpassive') || key.startsWith('secondaryactive')) return;
      draws.push([gr.start, gr.count]);
    });
    return {geo: g, vao, draws, tex: null, uscale: 0.5, off: [0,0,0], map: null, bones: null};
  }

  /* Several models in one row, left to right in the order given. A null
     buffer keeps an empty slot (a missing mesh) so captions stay in order. */
  setItems(bufs){
    const gl = this.gl;
    this.items.forEach(it => { it && it.vao && gl.deleteVertexArray(it.vao); it && it.tex && gl.deleteTexture(it.tex); });
    this.items = bufs.map(b => b ? this._build(b) : null);
    const live = this.items.filter(Boolean);
    if(!live.length){ this.items = []; this.draw(); return; }
    // slot width = the widest model, plus a gap
    const w = Math.max(...live.map(it => it.geo.max[0] - it.geo.min[0]), 0.5);
    const slot = w * 1.25 + 0.3;
    const n = this.items.length;
    let ylo = Infinity, yhi = -Infinity, zlo = Infinity, zhi = -Infinity;
    this.items.forEach((it, i) => {
      if(!it) return;
      const lo = it.geo.min, hi = it.geo.max;
      const x = (i - (n - 1) / 2) * slot;
      // mirrored x: the model's centre is -(lo+hi)/2, put it at x
      it.off = [x + (lo[0] + hi[0]) / 2, 0, 0];
      ylo = Math.min(ylo, lo[1]); yhi = Math.max(yhi, hi[1]);
      zlo = Math.min(zlo, lo[2]); zhi = Math.max(zhi, hi[2]);
    });
    this.ctr = [0, (ylo + yhi) / 2, (zlo + zhi) / 2];
    // fit the row to the canvas: wide enough for every slot, tall enough for the tallest
    const aspect = Math.max(0.5, (this.cv.clientWidth || 4) / (this.cv.clientHeight || 3));
    const t = 2 * Math.tan(0.35);
    const byW = (n * slot * 1.05) / (t * aspect), byH = ((yhi - ylo) * 1.25) / t;
    this.dist = Math.max(byW, byH, (zhi - zlo) * 1.5) || 3;
    this.yaw = n > 1 ? 0 : 0.5;
    this.slot = slot;
    this.setAnimation(this._animSrc || null);
    return live.map(it => it.geo);
  }

  /* one model (kept for callers that show a single model) */
  setGeometry(buf){ return this.setItems([buf])[0]; }

  setTexture(i, img, uscale){
    if(typeof i !== 'number'){ uscale = img; img = i; i = 0; }   // setTexture(img, uscale)
    const it = this.items[i]; if(!it) return;
    const gl = this.gl;
    it.tex && gl.deleteTexture(it.tex); it.tex = null;
    it.uscale = uscale || 0.5;
    if(img){
      it.tex = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, it.tex);
      gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, false);
      gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, img);
      gl.generateMipmap(gl.TEXTURE_2D);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.REPEAT);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.REPEAT);
    }
    this.draw();
  }

  /* `a` is casanim's view (or null for the bind pose); it drives every model
     in the row. Returns false when none of them has a skin to move. */
  setAnimation(a){
    this.anim = null; this.t = 0; this._animSrc = a;
    const skinned = this.items.filter(it => it && it.geo.skinned);
    if(!a || !skinned.length){ this.items.forEach(it => { if(it) it.map = null; }); this.draw(); return !a; }
    const tracks = a.bones.map(b => ({parent: b.parent, pivot: b.pivot, rot: b.rot, pos: b.pos}));
    const byName = new Map();
    a.bones.forEach((b, i) => byName.set(String(b.name).toLowerCase(), i));
    const bind = [];
    tracks.forEach((t, i) => {
      const p = t.parent >= 0 && t.parent < i ? bind[t.parent] : [0,0,0];
      bind.push([p[0]+t.pivot[0], p[1]+t.pivot[1], p[2]+t.pivot[2]]);
    });
    const rh = byName.get('bone_rhand'), lh = byName.get('bone_lhand');
    this.items.forEach(it => {
      if(!it) return;
      it.map = it.geo.skinned ? it.geo.bones.map(n => {
        const k = String(n).toLowerCase();
        if(byName.has(k)) return byName.get(k);
        if(k.startsWith('bone_shield')) return lh ?? -1;
        if(k.startsWith('bone_weapon')) return rh ?? -1;
        return -1;
      }) : null;
    });
    this.anim = {times: a.times, length: a.times.length ? a.times[a.times.length-1] : 0,
                 tracks, bind, name: a.name, stand: +a.stand_height || 0};
    this._pose();
    this.draw();
    return true;
  }

  play(on){
    this.playing = !!on && !!this.anim;
    this._last = performance.now();
    if(this.playing) this._tick();
  }

  seek(t){ if(!this.anim) return; this.t = Math.max(0, Math.min(t, this.anim.length)); this._pose(); this.draw(); }

  _tick(){
    if(!this.playing) return;
    requestAnimationFrame(now => {
      if(!this.playing || !this.anim) return;
      const dt = (now - this._last) / 1000; this._last = now;
      const L = this.anim.length || 1;
      this.t = (this.t + dt*this.speed) % L;
      this._pose(); this._draw();
      this.onTime && this.onTime(this.t, L);
      this._tick();
    });
  }

  _pose(){
    const A = this.anim; if(!A) return;
    const times = A.times, n = times.length;
    let i = 0;
    while(i < n-2 && times[i+1] <= this.t) i++;
    const span = n > 1 ? (times[i+1] - times[i]) : 1;
    const f = n > 1 ? Math.max(0, Math.min(1, (this.t - times[i]) / (span || 1))) : 0;
    const world = [];
    A.tracks.forEach((tr, k) => {
      let q = [0,0,0,1];
      if(tr.rot.length > 1) q = m3Slerp(tr.rot[Math.min(i, tr.rot.length-1)], tr.rot[Math.min(i+1, tr.rot.length-1)], f);
      else if(tr.rot.length === 1) q = tr.rot[0];
      let off = [0,0,0];
      if(tr.pos.length > 1){
        const a = tr.pos[Math.min(i, tr.pos.length-1)], b = tr.pos[Math.min(i+1, tr.pos.length-1)];
        off = [a[0]+(b[0]-a[0])*f, a[1]+(b[1]-a[1])*f, a[2]+(b[2]-a[2])*f];
      } else if(tr.pos.length === 1) off = tr.pos[0];
      // the root (a child of the scene root) plays in place: no travel, and
      // its height measured from standing, since the mesh stands at the origin
      const root = tr.parent === 0 && k > 0;
      const local = root ? m3TR([tr.pivot[0], tr.pivot[1]+off[1]-A.stand, tr.pivot[2]], q)
                         : m3TR([tr.pivot[0]+off[0], tr.pivot[1]+off[1], tr.pivot[2]+off[2]], q);
      world.push(tr.parent >= 0 && tr.parent < k ? m3Mul(world[tr.parent], local) : local);
    });
    const skins = A.tracks.map((_, k) => {
      const inv = m3Ident(); inv[12] = -A.bind[k][0]; inv[13] = -A.bind[k][1]; inv[14] = -A.bind[k][2];
      return m3Mul(world[k], inv);
    });
    this.items.forEach(it => {
      if(!it || !it.map) return;
      const out = it.bones || new Float32Array(M3_MAX_BONES * 16);
      for(let b = 0; b < M3_MAX_BONES; b++) out.set(m3Ident(), b*16);
      it.map.forEach((k, b) => { if(k >= 0 && b < M3_MAX_BONES) out.set(skins[k], b*16); });
      it.bones = out;
    });
  }

  clear(){ this.items = []; this.anim = null; this._animSrc = null; this.playing = false; this.draw(); }

  draw(){
    if(this._raf || this.playing) return;
    this._raf = requestAnimationFrame(() => { this._raf = 0; this._draw(); });
  }

  _draw(){
    const gl = this.gl, cv = this.cv, dpr = window.devicePixelRatio || 1;
    const w = Math.max(1, Math.round(cv.clientWidth*dpr)), h = Math.max(1, Math.round(cv.clientHeight*dpr));
    if(cv.width !== w || cv.height !== h){ cv.width = w; cv.height = h; }
    gl.viewport(0, 0, w, h);
    gl.clearColor(0,0,0,0); gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
    if(!this.items.length) return;
    gl.enable(gl.DEPTH_TEST); gl.disable(gl.CULL_FACE);
    gl.useProgram(this.prog);
    const mvp = m3Mul(m3Persp(0.7, w/h, this.dist*0.01, this.dist*20), m3View(this.yaw, this.pitch, this.dist, this.ctr));
    gl.uniformMatrix4fv(this.u.mvp, false, new Float32Array(mvp));
    gl.activeTexture(gl.TEXTURE0); gl.uniform1i(this.u.tex, 0);
    gl.uniform1f(this.u.light, this.light);
    this.items.forEach(it => {
      if(!it) return;
      gl.uniform3fv(this.u.off, it.off);
      gl.uniform1f(this.u.us, it.uscale);
      gl.uniform1i(this.u.has, it.tex ? 1 : 0);
      gl.bindTexture(gl.TEXTURE_2D, it.tex);
      const skin = !!(this.anim && it.map && it.bones);
      gl.uniform1i(this.u.skin, skin ? 1 : 0);
      if(skin) gl.uniformMatrix4fv(this.u.bones, false, it.bones);
      gl.bindVertexArray(it.vao);
      it.draws.forEach(([start, count]) => gl.drawElements(gl.TRIANGLES, count, gl.UNSIGNED_SHORT, start*2));
    });
    gl.bindVertexArray(null);
    if(this.onLayout){
      // where each model's feet land on screen, 0..1 across and down, for captions
      this.onLayout(this.items.map(it => {
        if(!it) return null;
        const p = [it.off[0], it.geo.min[1], (it.geo.min[2] + it.geo.max[2]) / 2, 1];
        const c = [0,0,0,0];
        for(let r = 0; r < 4; r++) for(let k = 0; k < 4; k++) c[r] += mvp[k*4+r] * p[k];
        return c[3] > 0 ? [(c[0]/c[3] + 1) / 2, (1 - c[1]/c[3]) / 2] : null;
      }));
    }
  }
}
