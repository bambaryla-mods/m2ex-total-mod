# blender -b -P render_card.py -- job.json
# job: {"out": png, "yaw": deg, "pitch": deg, "size": px, "key": energy, "world": strength,
#       "parts": [{"glb": path, "action": substr, "frac": 0..1, "offset": [x,y,z] (M2 coords),
#                  "yaw": deg (M2, about up)}]}
# Several jobs: a JSON list. Renders each on a transparent film, ortho camera.
import bpy, sys, math, json, mathutils

argv = sys.argv[sys.argv.index("--") + 1:]
jobs = json.load(open(argv[0], encoding="utf-8"))
if isinstance(jobs, dict):
    jobs = [jobs]


def m2_to_blender(v):
    # toolkit glTF export mirrors x; glTF (x, y-up, z) -> Blender (x, -z, y)
    x, y, z = v
    return mathutils.Vector((-x, -z, y))


def render(job):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    arms = []
    focus_arm, focus_objs = None, []
    for part in job["parts"]:
        before_o, before_a = set(bpy.data.objects), set(bpy.data.actions)
        bpy.ops.import_scene.gltf(filepath=part["glb"])
        new_o = [o for o in bpy.data.objects if o not in before_o]
        new_a = [a for a in bpy.data.actions if a not in before_a]
        for o in [o for o in new_o if o.type == "MESH" and o.name.startswith("Icosphere")]:
            new_o.remove(o)
            bpy.data.objects.remove(o, do_unlink=True)
        roots = [o for o in new_o if o.parent is None]
        off = m2_to_blender(part.get("offset", [0, 0, 0]))
        carry = None
        if part.get("carry"):
            # a row-major 4x4 in glTF space -> Blender space: C G C^-1
            G = mathutils.Matrix(part["carry"])
            C = mathutils.Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
            carry = C @ G @ C.inverted()
        for r in roots:
            if carry is not None:
                r.matrix_world = carry @ r.matrix_world
            r.location = r.location + off
            if part.get("yaw"):
                r.rotation_mode = "XYZ"
                r.rotation_euler.z += math.radians(part["yaw"])
        arm = next((o for o in new_o if o.type == "ARMATURE"), None)
        if part.get("focus") and focus_arm is None and not focus_objs:
            focus_arm, focus_objs = arm, [o for o in new_o if o.type == "MESH"]
        if arm is not None and new_a:
            act = next((a for a in new_a if part.get("action", "") in a.name), new_a[0])
            arm.animation_data_create()
            arm.animation_data.action = act
            arms.append((arm, act, part.get("frac", 0.5)))
    # one frame for all parts: each action sampled at its own fraction
    # (actions differ in length, so set the scene frame per armature via NLA-free eval)
    for arm, act, frac in arms:
        f0, f1 = act.frame_range
        arm.animation_data.action_extrapolation = "HOLD" if hasattr(arm.animation_data, "action_extrapolation") else None
    if arms:
        arm, act, frac = arms[0]
        f0, f1 = act.frame_range
        frame = int(round(f0 + (f1 - f0) * frac))
        # shift the other actions so they show their own fraction at this frame
        for a2, act2, frac2 in arms[1:]:
            g0, g1 = act2.frame_range
            want = g0 + (g1 - g0) * frac2
            tr = a2.animation_data.nla_tracks.new()
            strip = tr.strips.new(act2.name, int(g0), act2)
            strip.frame_start = frame - (want - g0)
            strip.extrapolation = "HOLD"
            a2.animation_data.action = None
        scene.frame_set(frame)
    for m in bpy.data.materials:
        if hasattr(m, "blend_method"):
            m.blend_method = "CLIP"
        if not m.node_tree:
            continue
        for n in m.node_tree.nodes:
            if n.type == "BSDF_PRINCIPLED":
                n.inputs["Roughness"].default_value = 0.8
                if "Specular IOR Level" in n.inputs:
                    n.inputs["Specular IOR Level"].default_value = 0.2

    if job.get("clay"):
        # untextured comparison: one grey material on everything, so only the geometry shows
        clay = bpy.data.materials.new("clay")
        clay.use_nodes = True
        bs = clay.node_tree.nodes.get("Principled BSDF")
        bs.inputs["Base Color"].default_value = (0.62, 0.6, 0.57, 1)
        bs.inputs["Roughness"].default_value = 0.7
        for o in scene.objects:
            if o.type == "MESH":
                o.data.materials.clear()
                o.data.materials.append(clay)

    dg = bpy.context.evaluated_depsgraph_get()

    def mesh_pts(objs):
        pts = []
        for o in objs:
            if o.type == "MESH":
                e = o.evaluated_get(dg)
                me = e.to_mesh()
                pts += [e.matrix_world @ v.co for v in me.vertices]
                e.to_mesh_clear()
        return pts

    pts = mesh_pts(scene.objects)
    lo = mathutils.Vector([min(p[i] for p in pts) for i in range(3)])
    hi = mathutils.Vector([max(p[i] for p in pts) for i in range(3)])
    ctr = (lo + hi) / 2
    size = hi - lo
    frame = job.get("frame") or {}
    W_, H_ = job.get("res", [900, 900])
    ortho = max(size.x, size.y, size.z) * 1.5
    if frame.get("mode") == "bust" and focus_arm is not None:
        pb = {b.name.lower(): b for b in focus_arm.pose.bones}
        head = pb.get("bone_head") or pb.get("bone_eyebrow")
        pelv = pb.get("bone_pelvis")
        if head is not None:
            hw = focus_arm.matrix_world @ head.head
            pw = focus_arm.matrix_world @ pelv.head if pelv is not None else hw
            # big bodies (trolls, minotaurs, ushabti): the man-sized crop showed only a face, so scale it by the
            # rest head-pelvis distance (men 0.57-0.66, gors 0.81 look fine; only > 0.85 is scaled)
            rb = {b.name.lower(): b for b in focus_arm.data.bones}
            hb, pb_ = rb.get(head.name.lower()), rb.get("bone_pelvis")
            torso = (hb.head_local - pb_.head_local).length if hb is not None and pb_ is not None else 0.66
            s = torso / 0.66 if torso > 0.85 else 1.0
            top = hw.z + frame.get("above", 0.3) * s
            H = frame.get("H", 1.25) * s
            if s > 1.0 and focus_objs:
                # hunched trolls carry head and shoulders above the head bone: start from the body's real top
                top = max(top, max(p.z for p in mesh_pts(focus_objs)) + 0.05 * s)
            sh = mathutils.Vector(frame.get("shift", [0, 0, 0]))
            ctr = mathutils.Vector(((hw.x + pw.x) / 2, (hw.y + pw.y) / 2, top - H / 2)) + sh
            ortho = H * max(1.0, W_ / H_)
    elif frame.get("mode") == "focus" and focus_objs:
        fp = mesh_pts(focus_objs)
        # the engine's core: 3rd-97th percentile per axis, so a cannonball pile
        # or a loose prop at the side does not shrink the engine
        q = frame.get("trim", 0.03)
        flo, fhi = mathutils.Vector(), mathutils.Vector()
        for i in range(3):
            vs = sorted(p[i] for p in fp)
            flo[i] = vs[int(q * (len(vs) - 1))]
            fhi[i] = vs[int((1 - q) * (len(vs) - 1))]
        ctr = (flo + fhi) / 2
        fs = fhi - flo
        ortho = max(fs.x, fs.y, fs.z) * frame.get("scale", 1.0) * max(1.0, W_ / H_)
    yaw = math.radians(job.get("yaw", 30))
    pitch = math.radians(job.get("pitch", 4))
    if frame.get("mode") == "fit":
        # the whole scene (engine + crew) seen from the camera: fit its projection into the frame,
        # `margin` = empty share left around it; `anchor` 0..1 = where the slack goes vertically (1 = feet down)
        fwd = mathutils.Vector((-math.sin(yaw) * math.cos(pitch), math.cos(yaw) * math.cos(pitch), -math.sin(pitch)))
        right = fwd.cross(mathutils.Vector((0, 0, 1))).normalized()
        up = right.cross(fwd).normalized()
        xs = [p.dot(right) for p in pts]
        ys = [p.dot(up) for p in pts]
        x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
        m = 1.0 + frame.get("margin", 0.08)
        w, h = (x1 - x0) * m, (y1 - y0) * m
        # `zoom` > 1 crops the sideways overflow only (a tall engine - trebuchet - is never cut); `shift_x` moves the
        # view sideways (share of frame width)
        h_frame = max(h, w * H_ / W_ / frame.get("zoom", 1.0))
        cy = (y0 + y1) / 2 + (h_frame - h) / 2 * frame.get("anchor", 1.0)
        cx = (x0 + x1) / 2 + frame.get("shift_x", 0.0) * h_frame * W_ / H_
        dz = ctr.dot(fwd)
        ctr = right * cx + up * cy + fwd * dz
        ortho = h_frame * max(1.0, W_ / H_) if W_ >= H_ else h_frame
    cam_data = bpy.data.cameras.new("cam")
    cam_data.type = "ORTHO"
    cam_data.ortho_scale = ortho
    cam = bpy.data.objects.new("cam", cam_data)
    scene.collection.objects.link(cam)
    d = 20
    cam.location = ctr + mathutils.Vector((math.sin(yaw) * math.cos(pitch) * d,
                                           -math.cos(yaw) * math.cos(pitch) * d,
                                           math.sin(pitch) * d))
    cam.rotation_euler = (ctr - cam.location).to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam
    if W_ < H_:
        cam_data.sensor_fit = "VERTICAL"   # portrait: ortho_scale is the frame's height

    def sun(name, rot, energy):
        l = bpy.data.lights.new(name, "SUN"); l.energy = energy
        o = bpy.data.objects.new(name, l); o.rotation_euler = [math.radians(a) for a in rot]
        scene.collection.objects.link(o)
    sun("key", (50, 0, -35 + math.degrees(yaw) - 30), job.get("key", 6.0))
    sun("fill", (70, 0, 140), 2.0)
    sun("rim", (60, 0, 180), 3.0)
    world = bpy.data.worlds.new("w"); scene.world = world
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[1].default_value = job.get("world", 1.2)

    engines = [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items]
    scene.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in engines else "BLENDER_EEVEE"
    scene.render.film_transparent = True
    scene.render.resolution_x, scene.render.resolution_y = W_, H_
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.view_settings.view_transform = "Standard"
    scene.render.filepath = job["out"]
    bpy.ops.render.render(write_still=True)


for job in jobs:
    try:
        render(job)
        print("CARD_OK", job["out"])
    except Exception as exc:  # keep the batch going
        print("CARD_FAIL", job["out"], repr(exc))
