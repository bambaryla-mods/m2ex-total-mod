"""WTW library unit "Ogre Bonecrushers": fitted to the orc rig, smooth shading, sharper sheets of its own (2026-12-13).

    <toolkit>/runtime/python.exe wtw_ogre_bonecrushers.py [--stage | --remove]

It plays Warhammer_orc_scale1.4_sword_Slow, whose knees, elbows, wrists and ankles sit 15-25 cm from the mesh's, and its
hips hung on the chest bone. Segments are moved onto the rig's joints (bulk kept), joints get two-bone weights, then the
normals are smoothed and the two 254 px skins / two clubs go onto sheets only this entry names (see
wtw_knights_of_tyr.py for those two steps). The original mesh is kept as *.before_smooth.
"""
import shutil
import sys
from array import array
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import wtw_knights_of_tyr as K  # noqa: E402
from unit_models.wtw_refit import lerpx, step  # noqa: E402

ENTRY = "ogre_bonecrushers"
MESH = K.DATA / "unit_models/_Units/warcraft/ogre/ogre_bonecrushers_lod0.mesh"
KEEP = MESH.with_name(MESH.name + ".before_smooth")
STAGE = K.HERE / "_stage_ogre"
NELF, OGRE = "unit_models/_Units/warcraft/nelf/textures/", "unit_models/_Units/warcraft/ogre/textures/"
SWAP = [(NELF + "night_elf_body4", OGRE + "ogre_bonecrushers_body"),
        (NELF + "night_elf_weapons4", OGRE + "ogre_bonecrushers_weapons")]
SHEET = (2048, 1024)                                           # two patches side by side, about 4x their old size
GRIP = np.array([[1.50, .700, -.060]])                         # middle of the right fist
CLUB = 1.0


def torso_map(p):
    x, y, z = p.T
    ny = lerpx(y, [-.33, .10, .67, .875], [-.33, .12, .735, .865])
    kx = np.interp(y, [.10, .50, .67, .90], [1.0, 1.08, 1.20, 1.0])
    return np.stack([x * kx, ny, z + np.interp(y, [.45, .875], [.0, .07])], 1)


def arm_map(p):
    x, y, z = p.T
    s, sg = np.abs(x), np.sign(x)
    sk = [.39, .81, 1.265, 1.73]
    ns = lerpx(s, sk, [.39 * 1.20, 1.0, 1.495, 1.93])
    ty = np.interp(s, sk, [.735, .780, .780, .770]) - np.interp(s, sk, [.671, .692, .712, .700])
    tz = np.interp(s, sk, [-.030, -.053, -.020, -.010]) - np.interp(s, sk, [-.025, -.093, -.080, -.060])
    return np.stack([sg * ns, y + ty, z + tz], 1)


def leg_map(p):
    x, y, z = p.T
    yk = [-1.32, -1.046, -.71, -.33]
    ny = lerpx(y, yk, [-1.335, -1.125, -.665, -.33])
    dx = np.interp(y, yk, [.225, .225, .190, .020])            # the rig stands with its knees apart
    dz = np.interp(y, yk, [.020, .025, -.020, .0])
    return np.stack([x + np.clip(x / .03, -1, 1) * dx, ny, z + dz], 1)


def head_map(p):
    return p + np.array([.0, -.010, .070])


def fit(m):
    n = m.vertices
    P = np.array(m.positions, "f8").reshape(-1, 3)
    N = np.array(m.normals, "f8").reshape(-1, 3)
    W = np.array(m.weights, "f8").reshape(-1, 2)
    raw = np.frombuffer(m.bone_ids, "u1").reshape(-1, 4).copy()
    low = [b.lower() for b in m.bones]
    bone = {b: i for i, b in enumerate(low)}
    main = np.array(low)[np.where((W[:, 0] >= W[:, 1]) | (raw[:, 1] == 255), raw[:, 2], raw[:, 1])]
    club = np.zeros(n, bool)
    for g in m.groups:
        if g.name.lower().startswith("primary"):
            club[np.array(g.indices, int)] = True
    has = lambda *k: np.any([np.char.find(main, b) >= 0 for b in k], 0)
    arm_, leg_, head_ = has("arm", "elbow", "hand"), has("thigh", "leg", "foot"), has("head", "jaw")
    uv = np.array(m.uvs, "f8").reshape(-1, 2)                  # the loincloth is the top left corner of the skin
    cloth = np.zeros(n, bool)
    for g in m.groups:
        if not g.name.lower().startswith("primary"):
            v = np.unique(np.array(g.indices, int))
            q = uv[v] - uv[v].min(0)
            cloth[v] = (q[:, 0] < .058) & (q[:, 1] < .058) & (np.abs(P[v, 0]) < .25) & (P[v, 2] > .30) & (P[v, 1] < -.25)

    def move(p):
        s = np.abs(p[:, 0])
        q = torso_map(p)
        a = np.where(arm_, step(s, .30, .46), np.where(~leg_ & ~head_ & (p[:, 1] > .40), step(s, .36, .50), 0))[:, None]
        q = q * (1 - a) + arm_map(p) * a
        h = np.where(head_, 1, np.where(~arm_ & ~leg_, step(p[:, 1], .80, .95), 0))[:, None]
        q = q * (1 - h) + head_map(p) * h
        q = np.where((leg_ & ~cloth)[:, None], leg_map(p), q)
        return np.where(club[:, None], (p - GRIP) * CLUB + arm_map(GRIP), q)

    Q = move(P)
    e = 1e-4
    J = np.stack([(move(P + e * np.eye(3)[i]) - move(P - e * np.eye(3)[i])) / (2 * e) for i in range(3)], 2)
    N = np.einsum("nji,nj->ni", np.linalg.inv(J), N)
    N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)

    x, y, z = Q.T
    s = np.abs(x)
    side = np.where(x >= 0, "r", "l")
    w = np.zeros((n, len(low)))

    def add(sel, name, v):
        for sd in "rl" if "?" in name else " ":
            c = sel & (side == sd) if sd != " " else sel
            w[c, bone[name.replace("?", sd)]] += np.broadcast_to(v, n)[c]

    tor = ~arm_ & ~leg_ & ~head_ & ~club & ~cloth
    up1, up2 = step(y, .02, .34), step(y, .34, .74)            # pelvis -> stomach -> chest
    arm = step(s, .36, .70)
    neck = step(y, .78, .98)
    hip = np.where(leg_, np.maximum(1 - step(y, -.46, -.16), .5), (1 - step(y, -.40, -.05)) * step(s, .05, .20))
    add(tor, "bone_pelvis", (1 - up1) * (1 - hip))
    add(tor, "bone_?thigh", (1 - up1) * hip)
    add(tor, "bone_abs", up1 * (1 - up2))
    add(tor, "bone_torso", up1 * up2 * (1 - arm) * (1 - neck))
    add(tor, "bone_?upperarm", up1 * up2 * arm)
    add(tor, "bone_head", up1 * up2 * (1 - arm) * neck)
    a = arm_ & ~club
    el, wr = step(s, 1.0 - .11, 1.0 + .11), step(s, 1.495 - .06, 1.495 + .06)
    add(a, "bone_torso", 1 - arm)
    add(a, "bone_?upperarm", arm * (1 - el))
    add(a, "bone_?elbow", arm * el * (1 - wr))
    add(a, "bone_?hand", arm * wr)
    l = leg_ & ~cloth
    kn, an = 1 - step(y, -.665 - .11, -.665 + .10), 1 - step(y, -1.125 - .05, -1.125 + .06)
    add(l, "bone_pelvis", 1 - hip)
    add(l, "bone_?thigh", hip * (1 - kn))
    add(l, "bone_?lowerleg", hip * kn * (1 - an))
    add(l, "bone_?foot", hip * kn * an)
    add(head_, "bone_head", np.maximum(step(y, .74, .92), .35))
    add(head_, "bone_torso", 1 - np.maximum(step(y, .74, .92), .35))
    hang = step(-y, .36, .80) * .40                            # loincloth: lifts a little with the knees
    mid = s < .02
    add(cloth & ~mid, "bone_pelvis", 1 - hang)
    add(cloth & ~mid, "bone_?thigh", hang)
    low_mid = mid & ((cloth & (y < -.70)) | leg_)
    w[low_mid] = 0
    w[low_mid, bone["bone_rthigh"]] = w[low_mid, bone["bone_lthigh"]] = .5
    add(cloth & mid & ~low_mid, "bone_pelvis", 1)
    c = w.sum(1) > 0
    order = np.argsort(-w, 1)[:, :2]
    v = np.take_along_axis(w, order, 1)
    v /= np.maximum(v.sum(1, keepdims=True), 1e-9)
    one = v[:, 1] < .02
    v[one] = (1, 0)
    raw[c, 2], raw[c, 1], W[c] = order[c, 0], np.where(one, 255, order[:, 1])[c], v[c]
    m.positions, m.normals = array("f", Q.ravel().tolist()), array("f", N.ravel().tolist())
    m.weights, m.bone_ids = array("f", W.ravel().tolist()), raw.tobytes()


def sheets(m):
    uv = np.array(m.uvs, "f8").reshape(-1, 2)
    for k, (old, _new) in enumerate(SWAP):                     # k = 0 body (u 0..1), 1 weapons (u 1..2)
        img, hdr = K.texio.load(str(K.DATA / (old + ".texture")))
        nrm, nhdr = K.texio.load(str(K.DATA / (old + "_normal.texture")))
        img, nrm = img.convert("RGBA"), nrm.convert("RGBA")
        wh = np.array(img.size)
        sheet, flat = Image.new("RGBA", SHEET, (96, 80, 60, 255)), Image.new(
            "RGBA", SHEET, tuple(int(v) for v in np.median(np.asarray(nrm).reshape(-1, 4), 0)))
        at = 0
        for g in m.groups:
            v = np.unique(np.array(g.indices, int))
            if int(uv[v, 0].min()) != k:
                continue
            q = uv[v] - (k, 0)
            lo, hi = np.floor(q.min(0) * wh).astype(int) - 4, np.ceil(q.max(0) * wh).astype(int) + 4
            lo, hi = np.maximum(lo, 0), np.minimum(hi, wh)
            f = min(SHEET[0] / 2 / (hi - lo)[0], SHEET[1] / (hi - lo)[1])
            size = tuple(int(d * f) for d in hi - lo)
            box = (*lo.tolist(), *hi.tolist())
            c = img.crop(box)
            up = Image.merge("RGBA", (*K.resize(K.esrgan(c), size).split(), c.getchannel("A").resize(size, Image.LANCZOS)))
            sheet.paste(up, (at, 0))
            flat.paste(K.resize(nrm.crop(box), size), (at, 0))
            uv[v] = ((q * wh - lo) * np.array(size) / (hi - lo) + (at, 0)) / SHEET + (k, 0)
            print(f"  {g.name}: {tuple((hi - lo).tolist())} px -> {size}")
            at += SHEET[0] // 2
        K.save_texture(STAGE / f"{k}.texture", sheet, hdr)
        K.save_texture(STAGE / f"{k}_normal.texture", flat, nhdr)
    m.uvs = array("f", uv.ravel().tolist())


def main():
    if "--remove" in sys.argv:
        if KEEP.exists():
            shutil.copy2(KEEP, MESH)
            KEEP.unlink()
        for old, new in SWAP:
            print("lines back:", K.retarget(new, old, ENTRY))
            for suf in (".texture", "_normal.texture"):
                (K.DATA / (new + suf)).unlink(missing_ok=True)
        return
    STAGE.mkdir(exist_ok=True)
    m = K.mesh.read_mesh(KEEP if KEEP.exists() else MESH, layout=True)
    fit(m)
    K.smooth(m, 72)
    sheets(m)
    K.mesh.write_mesh(m, STAGE / "ogre.mesh")
    if "--stage" in sys.argv:
        return
    if not KEEP.exists():
        shutil.copy2(MESH, KEEP)
    (K.DATA / OGRE).mkdir(exist_ok=True)
    for k, (old, new) in enumerate(SWAP):
        for suf in (".texture", "_normal.texture"):
            shutil.copy2(STAGE / f"{k}{suf}", K.DATA / (new + suf))
        print("texture lines changed:", K.retarget(old, new, ENTRY))
    shutil.copy2(STAGE / "ogre.mesh", MESH)


if __name__ == "__main__":
    main()
