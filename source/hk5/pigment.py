"""Cycles surface library. Textures in metres; UVs tie water and wear to the road, never the camera."""

import hashlib
import bpy
from .base import STOCK, CACHE, STUDY, read
from tools.hk_pilot import plates

MATERIALS = {}
IMAGES = {}


def bitmap(file, linear=False):
    key = file.name, linear
    if key not in IMAGES:
        im = bpy.data.images.load(str(file))
        if linear:
            im.colorspace_settings.name = "Non-Color"
        IMAGES[key] = im
    return IMAGES[key]


class Graph:
    def __init__(self, m):
        self.m = m
        self.tree = m.node_tree
        self.bs = self.tree.nodes.get("Principled BSDF")
        self.bs.location = (330, 90)
        self.tree.nodes.get("Material Output").location = (740, 100)
        self.pos = self.node("NewGeometry").outputs["Position"]
        co = self.node("TexCoord")
        self.uv = co.outputs["UV"]
        self.obj = co.outputs["Object"]

    def node(self, typ):
        n = self.tree.nodes.new("ShaderNode" + typ)
        i = len(self.tree.nodes) - 3
        n.location = (-2150 + (i % 11) * 205, 900 - (i // 11) * 410)
        return n

    def assign(self, s, a):
        if hasattr(a, "node"):
            self.tree.links.new(a, s)
        elif s.type == "RGBA":
            s.default_value = (
                ([a] * 3 + [1]) if isinstance(a, (float, int)) else (*a[:3], 1)
            )
        elif s.type == "VECTOR":
            s.default_value = [a] * 3 if isinstance(a, (float, int)) else a
        else:
            s.default_value = a

    def set(self, k, v):
        self.assign(self.bs.inputs[k], v)

    def attr(self, k, out="Color"):
        n = self.node("Attribute")
        n.attribute_name = k
        return n.outputs[out]

    def scalar(self, op, a, b=None, c=None, clamp=False):
        n = self.node("Math")
        n.operation = op
        n.use_clamp = clamp
        self.assign(n.inputs[0], a)
        if b is not None:
            self.assign(n.inputs[1], b)
        if c is not None:
            self.assign(n.inputs[2], c)
        return n.outputs[0]

    def mul(self, a, b):
        return self.scalar("MULTIPLY", a, b)

    def add(self, a, b):
        return self.scalar("ADD", a, b)

    def sub(self, a, b):
        return self.scalar("SUBTRACT", a, b)

    def bias(self, x, scale, offset, clamp=False):
        return self.scalar("MULTIPLY_ADD", x, scale, offset, clamp)

    def remap(self, x, a, b, c=0, d=1):
        n = self.node("MapRange")
        for k, v in enumerate((x, a, b, c, d)):
            self.assign(n.inputs[k], v)
        n.clamp = True
        return n.outputs[0]

    def vec(self, op, a, b):
        n = self.node("VectorMath")
        n.operation = op
        self.assign(n.inputs[0], a)
        self.assign(n.inputs[1], b)
        return n.outputs[0]

    def times(self, a, b):
        return self.vec("MULTIPLY", a, b)

    def mix(self, f, a, b):
        n = self.node("MixRGB")
        for j, v in enumerate((f, a, b)):
            self.assign(n.inputs[j], v)
        return n.outputs[0]

    def split(self, v):
        n = self.node("SeparateXYZ")
        self.assign(n.inputs[0], v)
        return tuple(n.outputs)

    def noise(self, x=1, scale=1, detail=3, rough=0.6, distort=0):
        n = self.node("TexNoise")
        for k, v in [
            ("Vector", x),
            ("Scale", scale),
            ("Detail", detail),
            ("Roughness", rough),
            ("Distortion", distort),
        ]:
            self.assign(n.inputs[k], v)
        return n.outputs["Fac"]

    def tex(self, file, coord=None, linear=False, box=0):
        n = self.node("TexImage")
        n.image = bitmap(STOCK / file, linear)
        if box:
            n.projection = "BOX"
            n.projection_blend = box
        self.assign(n.inputs[0], self.uv if coord is None else coord)
        return n.outputs[0]

    def bump(self, v, distance, strength, normal=None):
        n = self.node("Bump")
        self.assign(n.inputs["Height"], v)
        self.assign(n.inputs["Distance"], distance)
        self.assign(n.inputs["Strength"], strength)
        if normal is not None:
            self.assign(n.inputs["Normal"], normal)
        return n.outputs[0]

    def custom(self):
        n = self.node("VectorTransform")
        n.vector_type = "NORMAL"
        n.convert_from = "OBJECT"
        n.convert_to = "WORLD"
        self.assign(n.inputs[0], self.attr("nrm", "Vector"))
        s = self.bias(self.pos.node.outputs["Backfacing"], -2, 1)
        return self.times(n.outputs[0], s)

    def dirt(self, normal, reach=0.27):
        n = self.node("AmbientOcclusion")
        n.samples = 3
        n.inputs["Distance"].default_value = reach
        self.assign(n.inputs["Normal"], normal)
        return n.outputs["AO"]

    def alpha(self, opacity, tint=(1, 1, 1)):
        # mix open sky with painted strokes, or model thin surface clear transmission
        m = self.node("MixShader")
        t = self.node("BsdfTransparent")
        self.assign(t.inputs[0], tint)
        self.assign(m.inputs[0], opacity)
        self.assign(m.inputs[1], t.outputs[0])
        self.assign(m.inputs[2], self.bs.outputs[0])
        self.assign(self.tree.nodes.get("Material Output").inputs[0], m.outputs[0])

    def layout(self):
        # Stagger nodes by dependency depth to keep the packed file editable.
        levels = {}

        def visit(n, d):
            if levels.get(n, -1) >= d:
                return
            levels[n] = d
            for item in n.inputs:
                for link in item.links:
                    visit(link.from_node, d + 1)

        visit(self.tree.nodes.get("Material Output"), 0)
        offset = {}
        for n, d in levels.items():
            row = offset.get(d, 0)
            n.location = (650 - d * 340, 260 - row)
            offset[d] = row + max(
                280, len(n.inputs) * 25 + 120, 430 if n.type == "TEX_IMAGE" else 0
            )


def asphalt(g, kind, ink, N):
    route = g.tex("lane-response.png", linear=True)
    exposure, chips, water = g.split(route)
    uv0 = g.times(g.pos, 0.316)
    uv1 = g.times(g.pos, 0.212)
    small = g.tex("clean_asphalt_diff_2k.jpg", uv0)
    old = g.tex("asphalt_02_diff_2k.jpg", uv1)
    normals = g.tex("clean_asphalt_nor_gl_2k.jpg", uv0, True)
    grain = g.noise(g.pos, 215, 2, 0.63)
    noise = g.noise(g.pos, 4, 3)
    cloud = g.noise(g.pos, 0.42, 4)
    sw = g.remap(cloud, 0.26, 0.71, 0.095, 0.48)
    if kind == "Repair":
        sw = g.mul(sw, 0.32)
    gravel = g.mix(sw, small, old)
    # Sub-centimetre aggregate. Rough granite and binder react independently.
    chips_hi=g.noise(g.pos,89,3,.61)
    wear=g.tex("worn_asphalt_diff_2k.jpg",g.times(g.pos,.361))
    gravel=g.mix(g.remap(noise,.24,.76,.04,.33),gravel,wear)
    granite=g.remap(chips_hi,.52,.77,0,.42)
    gravel = g.times(gravel, g.add(g.bias(grain, 1.51, 0.144),granite))
    # Fresnel from a thin layer over damp aggregate. The dry material remains visible.
    base = g.times(gravel, g.bias(exposure, 1.29, 0.042))
    fac = g.remap(g.add(water, g.bias(noise, 0.17, -0.085)), 0.324, 0.933)
    dry = g.add(g.bias(grain, 0.52, 0.408), g.bias(chips, 0.11, -0.07))
    wet = g.remap(fac, 0.05, 1, 1.0, 0.261)
    rough = g.mul(wet, dry)
    if kind == "Repair":
        base = g.times(g.times(base, ink), (9.1, 9.12, 9.27))
    if kind == "Paint":
        # paint sinks into the voids and splits along the eroded tyre paths
        age = g.add(
            g.bias(chips, 0.57, -0.14), g.add(g.mul(noise, 0.38), g.mul(grain, 0.65))
        )
        f = g.remap(age, 0.748, 0.872, 0.93, 0.02)
        g.alpha(f)
        base = g.times(ink, g.bias(grain, 1.15, 0.202))
        rough = g.bias(rough, 0.81, 0.015)
    if kind == "Puddle":
        water = g.remap(noise, 0.33, 0.65, 0.55, 0.95)
        fac = water
        rough = g.bias(noise, 0.096, 0.011)
        base = g.times(gravel, 0.64)
    g.set("Base Color", g.times(base, g.bias(fac, -0.28, 1.0)))
    g.set("Roughness", rough)
    g.set("IOR", 1.505)
    g.set("Coat Weight", g.mul(fac, 0.866 if kind != "Puddle" else 0.92))
    g.set("Coat IOR", 1.336)
    g.set("Coat Roughness", g.bias(noise, 0.142, 0.034))
    # Blended tangent normal from a registered scan plus larger aggregate relief.
    v = g.vec("ADD", g.times(normals, 2.0), (-1.0, -1.0, -1.0))
    n = g.mix(g.bias(fac, -0.52, 0.68), N, v)
    n = g.bump(g.mix(0.32, old, chips_hi), 0.0047, g.bias(fac, -0.341, 0.755), n)
    g.set("Normal", n)
    g.set("Coat Normal", g.bump(g.mix(.29,noise,chips_hi), 0.0043, 0.34, N))


def material(p):
    if p.colors is None and (not p.photo or p.label in ("PlanD", "Capture", "Label")):
        return plates.material(p)
    kind = p.label
    sha = hashlib.sha256(p.photo).hexdigest() if p.photo else ""
    key = (kind, sha)
    if key in MATERIALS:
        return MATERIALS[key]
    m = bpy.data.materials.new(kind)
    MATERIALS[key] = m
    m.use_nodes = True
    g = Graph(m)
    pbr = p.material["pbrMetallicRoughness"]
    rough = pbr["roughnessFactor"]
    g.set("Roughness", rough)
    g.set("Metallic", pbr["metallicFactor"])
    N = g.custom() if not p.photo else g.pos.node.outputs["Normal"]
    g.set("Normal", N)
    if p.photo:
        path = CACHE / (sha + ".jpg")
        if not path.is_file():
            path.write_bytes(p.photo)
        ink = g.tex(path)
    else:
        ink = g.attr("ink")
    g.set("Base Color", ink)
    if kind in ("Asphalt", "Paint", "Repair", "Puddle"):
        asphalt(g, kind, ink, N)
    elif kind in (
        "Concrete",
        "Stone",
        "Kerb",
        "Brick",
        "Grit",
        "Grime",
        "Terrazzo",
        "Coal",
        "Tar",
        "Bitumen",
    ):
        p = g.times(g.pos, 0.52)
        ref = g.tex("concrete_pavement_diff_1k.jpg", p, False, 0.32)
        grain = g.noise(g.pos, 104, 3, 0.62)
        stain = g.noise(g.pos, 3, 5, 0.64, 0.18)
        c = g.times(
            g.times(
                ink, g.mix(0.51, (0.89, 0.89, 0.888), g.times(ref, (3.84, 4.34, 5.16)))
            ),
            g.bias(stain, 1.64, 0.19),
        )
        if kind in ("Concrete", "Brick", "Kerb", "Stone"):
            dust = g.bias(g.dirt(N, 0.22), 0.678, 0.311)
            c = g.times(c, dust)
        if kind in ("Stone","Kerb","Brick"):
            runoff = g.noise(g.times(g.pos,(2.7,2.7,1.51)),1.5,5,.71)
            crust = g.remap(g.add(runoff,g.bias(grain,.28,-.14)),.307,.603,.52,1.08)
            c = g.times(c,crust)
            g.set("Coat Weight",g.bias(crust,-.46,.53,True))
            g.set("Coat Roughness",g.bias(stain,.312,.104))
        g.set("Base Color", c)
        g.set("Roughness", g.bias(grain, 0.43, rough - 0.24))
        g.set("Normal", g.bump(g.mix(0.63, ref, grain), 0.00377, 0.72, N))
    elif kind in (
        "Steel",
        "Alloy",
        "Copper",
        "Iron",
        "Drain",
        "Garage",
        "Powder",
        "Enamel",
        "PVC",
        "Roller",
    ):
        grain = g.noise(g.pos, 158, 2)
        age = g.noise(g.times(g.pos, (11, 11, 2)), 3, 3)
        d = g.bias(age, 1.04, 0.44)
        g.set("Base Color", g.times(ink, d))
        g.set("Roughness", g.bias(grain, 0.63, rough - 0.29))
        g.set("Normal", g.bump(grain, 0.00055 if kind == "Drain" else 0.00013, 0.44, N))
    elif kind in (
        "Glass",
        "Wall",
        "Tile",
        "Leaf",
        "TimberHK",
        "Bark",
        "MeshScreen",
        "Lamplit",
        "Fruit",
        "Canvas",
        "Cloth",
        "Curtain",
        "Taxi",
        "Tyre",
        "Vinyl",
    ):
        specialist(g, kind, ink, N)
    elif kind in (
        "Fluor",
        "LED",
        "Box",
        "Lit",
        "Sign",
        "Lens",
        "Reflector",
        "Paper",
        "Cabinet",
        "Poster",
        "Face",
    ):
        k = {
            "Fluor": 8.5,
            "LED": 7.2,
            "Lit": 2.95,
            "Box": 0.74,
            "Sign": 0.16,
            "Cabinet": 0.66,
            "Reflector": 0.045,
            "Lens": 0.027,
            "Poster": 0.065,
            "Face": 0.22,
            "Paper": 0.038,
        }[kind]
        g.set("Emission Color", ink)
        g.set("Emission Strength", k)
        if k < 1 and hasattr(m, "cycles"):
            m.cycles.emission_sampling = "NONE"
    g.layout()
    return m


def specialist(g, kind, ink, N):
    if kind == "Glass":
        g.set("IOR", 1.52)
        g.set("Metallic", 0.36)
        g.set("Roughness", 0.069)
        g.set("Coat Weight", 0.85)
        wave = g.noise(g.pos, 2.6, 3, 0.51, 0.32)
        dust = g.noise(g.times(g.pos, (8, 8, 0.56)), 8.1, 4, 0.62)
        g.set("Coat Roughness", g.remap(dust, 0.27, 0.77, 0.026, 0.126))
        g.set("Coat Normal", g.bump(wave, 0.0047, 0.58, N))
        g.set("Normal", g.bump(wave, 0.0064, 0.344, N))
        fresnel = g.node("Fresnel")
        g.assign(fresnel.inputs["IOR"], 1.49)
        g.alpha(g.bias(fresnel.outputs[0], 0.73, 0.29), (0.91, 0.972, 0.969))
    elif kind == "Bark":
        xyz = g.times(g.pos, (1.21, 1.21, 0.631))
        bark = g.tex("bark_willow_02_diff_2k.jpg", xyz, box=0.19)
        tone = g.noise(g.times(g.pos, (4, 4, 1)), 3.7, 5)
        c = g.times(
            g.times(ink, g.times(bark, (4.13, 5.6, 7.19))), g.bias(tone, 1.7, 0.38)
        )
        g.set("Base Color", c)
        g.set("Normal", g.bump(bark, 0.018, 0.64, N))
    elif kind == "Leaf":
        frost = g.noise(g.pos, 25, 1.75)
        c = g.times(ink, g.bias(frost, 0.83, 0.641))
        g.set("Base Color", c)
        g.set("IOR", 1.389)
        g.set("Roughness", g.bias(frost, 0.35, 0.213))
        trans = g.node("BsdfTranslucent")
        g.assign(trans.inputs[0], g.times(ink, (1.52, 1.37, 0.92)))
        g.assign(trans.inputs["Normal"], N)
        joined = g.node("MixShader")
        joined.inputs[0].default_value = 0.39
        g.assign(joined.inputs[1], g.bs.outputs[0])
        g.assign(joined.inputs[2], trans.outputs[0])
        g.assign(g.tree.nodes.get("Material Output").inputs[0], joined.outputs[0])
    elif kind=="Fruit":
        peel=g.noise(g.pos,518,3,.63)
        var=g.noise(g.pos,35,4,.6)
        g.set("Base Color",g.times(ink,g.bias(var,1.102,.484)))
        g.set("Normal",g.bump(peel,.00049,.542,N))
        g.set("Roughness",g.bias(peel,.446,.157))
        g.set("Coat Weight",g.bias(var,.244,.076))
        g.set("Coat Roughness",.212)
        g.set("Subsurface Weight",.058)
        g.set("Subsurface Scale",.0052)
    elif kind == "Taxi":
        g.set("IOR", 1.51)
        g.set("Metallic", 0.357)
        g.set("Roughness", 0.238)
        g.set("Coat Weight", 0.96)
        g.set("Coat IOR", 1.48)
        g.set("Coat Roughness", 0.067)
        g.set("Coat Normal", g.bump(g.noise(g.pos, 181, 2), 0.00006, 0.18, N))
    elif kind in ("Vinyl", "Tyre"):
        grain = g.noise(g.pos, 157, 2)
        dirt = g.noise(g.pos, 14.0, 4, 0.67)
        g.set(
            "Base Color",
            g.times(ink, g.add(g.bias(grain, 1.11, 0.09), g.mul(dirt, 0.739))),
        )
        g.set("Normal", g.bump(grain, 0.00052, 0.53, N))
        g.set("Roughness", g.bias(dirt, 0.4, 0.389))
    elif kind in ("Tile", "Wall"):
        data = g.tex(
            "worn_plaster_wall_diff_2k.jpg",
            g.times(g.pos, (0.199, 0.199, 0.179)),
            box=0.19,
        )
        runoff = g.noise(g.times(g.pos, (1.0, 1.0, 0.078)), 3.11, 5, 0.589, 0.24)
        dry = g.noise(g.pos, 1.27, 4, 0.607)
        scale = g.bias(g.add(g.mul(runoff, 0.76), g.mul(dry, 0.24)), 0.97, 0.528)
        c = g.times(ink, g.mix(0.48, (1, 1, 1), g.times(data, (4.95, 5.65, 6.49))))
        seep = g.remap(runoff, 0.53, 0.81, 0, 0.67)
        c = g.times(c, g.mix(seep, (1, 1, 1), (0.66, 0.573, 0.472)))
        if kind == "Tile":
            # ceramic mosaic: true metre spacing, oriented to the local face normal
            x, y, z = g.split(g.pos)
            nx, ny, nz = g.split(g.pos.node.outputs["True Normal"])
            u = g.sub(g.mul(ny, x), g.mul(nx, y))
            v = g.add(z, g.mul(nz, x))

            def joint(p, f):
                t = g.scalar("FRACT", g.mul(p, f))
                t = g.scalar("MINIMUM", t, g.sub(1.0, t))
                return g.remap(t, 0.007, 0.033)

            gr = g.mul(joint(u, 6.48), joint(v, 12.96))
            grime = g.remap(g.noise(g.pos, 17, 4), 0.27, 0.76, 0.48, 0.711)
            # Fade subpixel grout to its area average to avoid camera-motion moire.
            cam = g.node("CameraData")
            fade = g.remap(cam.outputs["View Distance"], 7.0, 33.0)
            gr = g.mix(fade, gr, 0.945)
            c = g.times(
                c, g.mix(gr, g.times(grime, (0.97, 0.936, 0.864)), (1.0, 1.0, 1.0))
            )
            g.set("Normal", g.bump(gr, 0.0019, 0.48, g.bump(data, 0.0018, 0.206, N)))
            g.set("Roughness", g.bias(runoff, 0.49, 0.117))
        else:
            g.set("Normal", g.bump(data, 0.0062, 0.61, N))
        occlusion = g.dirt(N, 0.31)
        g.set("Base Color", g.times(g.times(c, scale), g.bias(occlusion, 0.59, 0.417)))
    elif kind == "TimberHK":
        grain = g.tex(
            "oak_veneer_01_diff_2k.jpg", g.times(g.pos, (0.34, 0.52, 0.41)), box=0.12
        )
        g.set(
            "Base Color",
            g.times(ink, g.mix(0.639, (1, 1, 1), g.times(grain, (2.63, 4.41, 8.26)))),
        )
        g.set("Normal", g.bump(grain, 0.004, 0.34, N))
        g.set("Roughness", g.remap(grain, 0.06, 0.55, 0.68, 0.32))
    elif kind=="MeshScreen":
        # A diffuse micro-perforated net. Its silhouette, seams and sag are all geometry.
        thread=g.noise(g.pos,246,2.2)
        stripe=g.noise(g.times(g.pos,(1,1,.179)),16,4)
        g.set("Base Color",g.times(ink,g.bias(stripe,1.27,.41)))
        g.set("Normal",g.bump(thread,.00063,.637,N))
        g.set("Sheen Weight",.15)
        g.alpha(g.remap(g.add(stripe,g.mul(.32,thread)),.441,.918,.308,.623),(.869,.945,.94))
    elif kind=="Lamplit":
        fibre=g.noise(g.pos,178,2)
        g.set("Emission Color",g.times(ink,g.bias(fibre,.41,.63)))
        g.set("Emission Strength",.63)
        g.set("Normal",g.bump(fibre,.0009,.33,N))
    elif kind in ("Canvas", "Curtain", "Cloth"):
        cloth = g.noise(g.times(g.pos, (1, 1, 0.1)), 13, 3, 0.55)
        thread = g.noise(g.pos, 330, 1.8)
        g.set("Base Color", g.times(ink, g.bias(cloth, 0.735, 0.641)))
        g.set("Sheen Weight", 0.117)
        g.set("Normal", g.bump(thread, 0.00037, 0.43, N))
        g.set("Roughness", g.bias(thread, 0.29, 0.643))


def fixtures(scene, cat):
    import math

    path = STUDY / "shop-lamps.json"
    if not path.exists():
        return
    lamps = bpy.data.collections.new("內街 · practicals")
    scene.collection.children.link(lamps)
    for i, spec in enumerate(read(path)):
        if spec["power"] <= 0:
            continue
        lamp = bpy.data.lights.new("shop %03d" % i, "AREA")
        lamp.shape = "RECTANGLE"
        lamp.color = spec["rgb"]
        lamp.energy = spec["power"]
        lamp.size = spec["width"]
        lamp.size_y = spec["depth"]
        lamp.spread = math.radians(155)
        ob = bpy.data.objects.new(lamp.name, lamp)
        ob.location = spec["pos"]
        ob.rotation_euler.z = spec["yaw"]
        lamps.objects.link(ob)
