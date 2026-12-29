"""Fuente de las matas 3D, del material del terreno y de los materiales teñibles de Forge. Crea en /Game/Forge/Meshes y /Game/Forge/Materials lo que falte; para rehacer una pieza, bórrala antes.
Ejecutar con: -ExecCmds="py <ruta>/Tools/forge_grass.py"
"""
import math
import random

import unreal

MESHES, MATERIALS = "/Game/Forge/Meshes/", "/Game/Forge/Materials/"
WHITE, YELLOW = (1.0, 0.95, 0.85), (1.0, 0.55, 0.03)
PACK = "/Game/StylizedForest/Materials/"
# Luminancia media de las texturas por familia: conserva que unas hojas sean más claras que otras
LEAVES = {"Green_leaves": 0.141, "Dark_Green_leaves": 0.141, "Yellow_leaves": 0.457, "Red_leaves": 0.457, "Orange_leaves": 0.457, "Bush_": 0.204, "flower_bush": 0.204}
PROPS = ("M_Env_Fence_Medium_White_Mat", "M_Env_Fence_Medium_Wood_BaseColor_Mat", "M_Env_Rock_Flat_BaseColor_Mat", "M_Env_Rock_Medium_Round_BaseColor_Mat", "M_Env_Rock_Small_BaseColor_Mat")
GROUND_LUMINANCE = 0.2360  # media de T_Base_Ground__BaseColor
ROCK_LUMINANCE = 0.26  # media de la parte útil de T_Env_Rock_Small_BaseColor
WOOD_LUMINANCE = 0.124  # zona de tabla de T_Env_Fence_Medium_Wood_BaseColor
GRASS_LUMINANCE = 0.18  # entre Root y Tip
LEAF = (0.0, 0.0, 0.0, 1.0)  # alfa 1 = color de hoja del material; alfa 0 = color de vértice


class Clump:
    def __init__(self, seed):
        self.rng, self.v, self.n, self.uv, self.c, self.t = random.Random(seed), [], [], [], [], []

    def add(self, points, normal, heights, color, tris):
        """Añade la pieza por ambas caras con la misma normal: así el reverso no se oscurece."""
        for flip in (False, True):
            base = len(self.v)
            self.v += [unreal.Vector(*p) for p in points]
            self.n += [unreal.Vector(*normal)] * len(points)
            self.uv += [unreal.Vector2D(0.5, h) for h in heights]
            self.c += [unreal.LinearColor(*color)] * len(points)
            self.t += [unreal.IntVector(base + a, base + (c if flip else b), base + (b if flip else c)) for a, b, c in tris]

    def blade(self, x, y, yaw, height, width, bend):
        """Brizna de 5 triángulos que se estrecha y se curva hacia yaw. Devuelve la punta."""
        dx, dy = math.cos(yaw), math.sin(yaw)
        points, heights = [], []
        for t in (0.0, 0.4, 0.75):
            w = width * (1 - 0.55 * t) / 2
            px, py, pz = x + dx * bend * t * t, y + dy * bend * t * t, height * t
            points += [(px - dy * w, py + dx * w, pz), (px + dy * w, py - dx * w, pz)]
            heights += [t, t]
        tip = (x + dx * bend, y + dy * bend, height * 0.97)
        self.add(points + [tip], (dx * 0.3, dy * 0.3, 0.95), heights + [1.0], LEAF,
                 [(0, 1, 2), (1, 3, 2), (2, 3, 4), (3, 5, 4), (4, 5, 6)])
        return tip

    def leaves(self, count, radius, low, high, width):
        for i in range(count):
            yaw = 2 * math.pi * i / count + self.rng.uniform(-0.5, 0.5)
            r = radius * math.sqrt(self.rng.random())
            h = self.rng.uniform(low, high)
            self.blade(r * math.cos(yaw), r * math.sin(yaw), yaw, h, width * self.rng.uniform(0.8, 1.2), h * self.rng.uniform(0.2, 0.55))

    def flower(self, x, y, height, size, petal, center):
        yaw = self.rng.uniform(0, 2 * math.pi)
        cx, cy, cz = self.blade(x, y, yaw, height, 5, height * 0.15)
        for i in range(5):
            a = yaw + 2 * math.pi * i / 5
            ring = [(cx + size * k * math.cos(a + o), cy + size * k * math.sin(a + o), cz + size * z)
                    for k, o, z in ((0.6, -0.5, 0.15), (1.0, 0.0, 0.3), (0.6, 0.5, 0.15))]
            self.add([(cx, cy, cz)] + ring, (0, 0, 1), [1.0] * 4, petal + (0.0,), [(0, 1, 2), (0, 2, 3)])
        disc = [(cx + size * 0.28 * math.cos(math.pi * i / 3), cy + size * 0.28 * math.sin(math.pi * i / 3), cz + size * 0.2) for i in range(6)]
        self.add([(cx, cy, cz + size * 0.3)] + disc, (0, 0, 1), [1.0] * 7, center + (0.0,), [(0, 1 + i, 1 + (i + 1) % 6) for i in range(6)])

    def save(self, name, material):
        if unreal.EditorAssetLibrary.does_asset_exist(MESHES + name):
            return
        buffers = unreal.GeometryScriptSimpleMeshBuffers()
        for prop, value in (("vertices", self.v), ("normals", self.n), ("uv0", self.uv), ("vertex_colors", self.c), ("triangles", self.t)):
            buffers.set_editor_property(prop, value)
        mesh = unreal.DynamicMesh()
        unreal.GeometryScript_MeshEdits.append_buffers_to_mesh(mesh, buffers)
        options = unreal.GeometryScriptCreateNewStaticMeshAssetOptions()
        options.set_editor_property("enable_recompute_normals", False)
        options.set_editor_property("enable_collision", False)
        asset = unreal.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(mesh, MESHES + name, options)
        asset = asset[0] if isinstance(asset, tuple) else asset
        asset.set_material(0, material)
        unreal.EditorAssetLibrary.save_loaded_asset(asset, False)
        unreal.log("FORGE malla %s: %d triángulos" % (name, asset.get_num_triangles(0)))


class Planks(Clump):
    """Piezas del puente: cajas con la veta de la tabla grande de la textura de la valla."""

    def box(self, center, half, along):
        """along = eje (0, 1 o 2) que sigue la veta."""
        u0 = self.rng.uniform(0.02, 0.46)
        for axis in range(3):
            a, b = [i for i in range(3) if i != axis]
            if b == along:
                a, b = b, a  # la veta corre a lo largo de a; si no aparece es la testa
            for sign in (-1, 1):
                base = len(self.v)
                normal = [0, 0, 0]
                normal[axis] = sign
                for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                    p = list(center)
                    p[axis] += sign * half[axis]
                    p[a] += i * half[a]
                    p[b] += j * half[b]
                    self.v.append(unreal.Vector(*p))
                    self.n.append(unreal.Vector(*normal))
                    self.uv.append(unreal.Vector2D(u0 + 0.05 * (j + 1), 0.58 + i * min(0.36, half[a] / 150)))
                    self.c.append(unreal.LinearColor(1, 1, 1, 1))
                right = (1 if (a + 1) % 3 == b else -1) * sign > 0  # unreal dibuja la cara en sentido horario
                for x, y, z in ((0, 1, 2), (0, 2, 3)):
                    self.t.append(unreal.IntVector(base + x, base + (z if right else y), base + (y if right else z)))

    def save(self, name, material):
        super().save(name, material)
        mesh = unreal.load_asset(MESHES + name)
        body = mesh.get_editor_property("body_setup")
        if body.get_editor_property("collision_trace_flag") != unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE:
            body.set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
            unreal.EditorAssetLibrary.save_loaded_asset(mesh, False)


def add_tint(m, source, output, luminance, x=-600, y=-900):
    """Color por instancia (datos 0-2, los envía PCG_Forge). Blanco = original; cuanto más saturado, más sustituye al color de la textura."""
    lib = unreal.MaterialEditingLibrary

    def node(cls, dx, dy, inputs=(), **props):
        n = lib.create_material_expression(m, cls, x + dx, y + dy)
        for k, v in props.items():
            n.set_editor_property(k, v)
        for pin, a, out in inputs:
            if not lib.connect_material_expressions(a, out, n, pin):
                raise RuntimeError("no se pudo conectar %s.%s" % (n.get_name(), pin))
        return n

    mul, high, low, append = (unreal.MaterialExpressionMultiply, unreal.MaterialExpressionMax,
                              unreal.MaterialExpressionMin, unreal.MaterialExpressionAppendVector)
    r, g, b = (node(unreal.MaterialExpressionPerInstanceCustomData, 0, 110 * i, data_index=i, const_default_value=1.0) for i in range(3))
    rgb = node(append, 350, 0, [("A", node(append, 200, 0, [("A", r, ""), ("B", g, "")]), ""), ("B", b, "")])
    top = node(high, 350, 150, [("A", node(high, 200, 150, [("A", r, ""), ("B", g, "")]), ""), ("B", b, "")])
    bottom = node(low, 350, 270, [("A", node(low, 200, 270, [("A", r, ""), ("B", g, "")]), ""), ("B", b, "")])
    saturation = node(unreal.MaterialExpressionDivide, 650, 200, [
        ("A", node(unreal.MaterialExpressionSubtract, 500, 200, [("A", top, ""), ("B", bottom, "")]), ""),
        ("B", node(high, 500, 300, [("A", top, "")], const_b=0.001), "")])
    amount = node(unreal.MaterialExpressionSaturate, 950, 200, [("", node(mul, 800, 200, [("A", saturation, "")], const_b=1.3), "")])
    gray = node(unreal.MaterialExpressionDesaturation, 350, 450, [
        ("", source, output), ("Fraction", node(unreal.MaterialExpressionConstant, 200, 550, r=1.0), "")])
    detail = node(mul, 500, 450, [("A", gray, "")], const_b=1.0 / luminance)
    painted = node(unreal.MaterialExpressionSaturate, 800, 450, [("", node(mul, 650, 450, [("A", detail, ""), ("B", rgb, "")]), "")])
    original = node(mul, 650, 0, [("A", source, output), ("B", rgb, "")])
    return node(unreal.MaterialExpressionLinearInterpolate, 1100, 100, [("A", original, ""), ("B", painted, ""), ("Alpha", amount, "")])


def add_wind(m):
    """Balanceo: una ola recorre el prado. La base queda fija y la punta se mueve GrassWind cm (altura al cuadrado; dato de instancia 4; el color ocupa del 0 al 3).

    No usa SimpleGrassWind porque gira cada vértice por separado y deforma las briznas.
    """
    lib = unreal.MaterialEditingLibrary

    def node(cls, x, y, inputs=(), **props):
        n = lib.create_material_expression(m, cls, x, y)
        for k, v in props.items():
            n.set_editor_property(k, v)
        for pin, source in inputs:
            if not lib.connect_material_expressions(source, "", n, pin):
                raise RuntimeError("no se pudo conectar %s.%s" % (n.get_name(), pin))
        return n

    mul, add, mask, scalar = (unreal.MaterialExpressionMultiply, unreal.MaterialExpressionAdd,
                              unreal.MaterialExpressionComponentMask, unreal.MaterialExpressionScalarParameter)
    time = node(mul, -1300, 500, [("A", node(unreal.MaterialExpressionTime, -1500, 500)),
                                  ("B", node(scalar, -1500, 600, parameter_name="WindSpeed", default_value=0.35))])
    ground = node(mask, -1500, 750, [("", node(unreal.MaterialExpressionWorldPosition, -1700, 750))], r=True, g=True, b=False, a=False)
    place = node(unreal.MaterialExpressionDotProduct, -1300, 750, [
        ("A", ground), ("B", node(unreal.MaterialExpressionConstant2Vector, -1500, 900, r=0.0013, g=0.0008))])
    wave = node(unreal.MaterialExpressionSine, -950, 600, [("", node(add, -1100, 600, [("A", time), ("B", place)]))], period=1.0)
    height = node(mask, -1300, 1000, [("", node(unreal.MaterialExpressionTextureCoordinate, -1500, 1000))], r=False, g=True, b=False, a=False)
    bend = node(mul, -1100, 1000, [("A", height), ("B", height)])
    reach = node(mul, -900, 1000, [("A", bend), ("B", node(unreal.MaterialExpressionPerInstanceCustomData, -1100, 1150, data_index=4, const_default_value=10.0))])
    sway = node(mul, -700, 700, [("A", wave), ("B", reach)])
    offset = node(mul, -500, 700, [("A", sway), ("B", node(unreal.MaterialExpressionConstant3Vector, -700, 850, constant=unreal.LinearColor(0.85, 0.52, 0, 0)))])
    if not lib.connect_material_property(offset, "", unreal.MaterialProperty.MP_WORLD_POSITION_OFFSET):
        raise RuntimeError("no se pudo conectar el viento")


def fill_material(m):
    lib, prop = unreal.MaterialEditingLibrary, unreal.MaterialProperty
    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_TWO_SIDED_FOLIAGE)

    def node(cls, x, y, **props):
        n = lib.create_material_expression(m, cls, x, y)
        for k, v in props.items():
            n.set_editor_property(k, v)
        return n

    def link(a, out, b, pin):
        if not lib.connect_material_expressions(a, out, b, pin):
            raise RuntimeError("no se pudo conectar %s con %s.%s" % (a.get_name(), b.get_name(), pin))

    uv = node(unreal.MaterialExpressionTextureCoordinate, -1100, 0)
    height = node(unreal.MaterialExpressionComponentMask, -950, 0, r=False, g=True, b=False, a=False)
    root = node(unreal.MaterialExpressionVectorParameter, -950, -400, parameter_name="Root", default_value=unreal.LinearColor(0.03, 0.12, 0.015, 1))
    tip = node(unreal.MaterialExpressionVectorParameter, -950, -200, parameter_name="Tip", default_value=unreal.LinearColor(0.22, 0.42, 0.06, 1))
    leaf = node(unreal.MaterialExpressionLinearInterpolate, -650, -250)
    vertex = node(unreal.MaterialExpressionVertexColor, -650, 0)
    color = node(unreal.MaterialExpressionLinearInterpolate, -350, -100)
    link(uv, "", height, "")
    link(root, "", leaf, "A"), link(tip, "", leaf, "B"), link(height, "", leaf, "Alpha")
    link(vertex, "", color, "A"), link(add_tint(m, leaf, "", GRASS_LUMINANCE, -1900), "", color, "B"), link(vertex, "A", color, "Alpha")
    lib.connect_material_property(color, "", prop.MP_BASE_COLOR)
    glow = node(unreal.MaterialExpressionMultiply, -150, 150, const_b=0.4)
    link(color, "", glow, "A")
    lib.connect_material_property(glow, "", prop.MP_SUBSURFACE_COLOR)
    lib.connect_material_property(node(unreal.MaterialExpressionConstant, -150, 0, r=0.95), "", prop.MP_ROUGHNESS)
    lib.connect_material_property(node(unreal.MaterialExpressionConstant, -150, 80, r=0.0), "", prop.MP_SPECULAR)
    add_wind(m)
    lib.set_material_usage(m, unreal.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES)
    lib.recompile_material(m)
    unreal.EditorAssetLibrary.save_loaded_asset(m, False)


def make_material():
    if unreal.EditorAssetLibrary.does_asset_exist(MATERIALS + "M_Forge_Grass"):
        return unreal.load_asset(MATERIALS + "M_Forge_Grass")
    lib, tools = unreal.MaterialEditingLibrary, unreal.AssetToolsHelpers.get_asset_tools()
    m = tools.create_asset("M_Forge_Grass", MATERIALS[:-1], unreal.Material, unreal.MaterialFactoryNew())
    fill_material(m)
    mi = tools.create_asset("MI_Forge_Grass_Autumn", MATERIALS[:-1], unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    lib.set_material_instance_parent(mi, m)
    lib.set_material_instance_vector_parameter_value(mi, "Root", unreal.LinearColor(0.12, 0.10, 0.015, 1))
    lib.set_material_instance_vector_parameter_value(mi, "Tip", unreal.LinearColor(0.55, 0.32, 0.05, 1))
    lib.update_material_instance(mi)
    unreal.EditorAssetLibrary.save_loaded_asset(mi, False)
    return m


def make_leaves():
    """Copia los materiales de hojas del pack y les añade el tinte; los originales no se tocan."""
    lib, prop = unreal.MaterialEditingLibrary, unreal.MaterialProperty
    for name, luminance in LEAVES.items():
        path = MATERIALS + "M_Forge_" + name
        if unreal.EditorAssetLibrary.does_asset_exist(path):
            continue
        m = unreal.EditorAssetLibrary.duplicate_asset(PACK + "M_" + name + "_Mat", path)
        source = lib.get_material_property_input_node(m, prop.MP_BASE_COLOR)
        output = lib.get_material_property_input_node_output_name(m, prop.MP_BASE_COLOR)
        lib.connect_material_property(add_tint(m, source, output, luminance, -1900), "", prop.MP_BASE_COLOR)
        lib.set_material_usage(m, unreal.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES)
        lib.recompile_material(m)
        unreal.EditorAssetLibrary.save_loaded_asset(m, False)


def make_terrain():
    """Material único del terreno: el camino se pinta sobre el suelo y sigue el relieve, sin juntas ni esquinas.

    Lo que manda BP_Forge_Terrain: color de vértice R = distancia al camino / ancho del camino (0.5 = borde),
    UV1 = irregularidad y desgaste, UV2 y UV3.x = color del suelo, UV3.y y UV0 = color del camino,
    UV4.x = coseno de la pendiente en que empieza la roca, UV4.y y UV5 = color de la roca.
    """
    if unreal.EditorAssetLibrary.does_asset_exist(MATERIALS + "M_Forge_Terrain"):
        return
    lib, prop, tools = unreal.MaterialEditingLibrary, unreal.MaterialProperty, unreal.AssetToolsHelpers.get_asset_tools()
    m = tools.create_asset("M_Forge_Terrain", MATERIALS[:-1], unreal.Material, unreal.MaterialFactoryNew())
    count, textures = [0], "/Game/StylizedForest/Textures/Ground_Textures/"

    def node(name, *inputs, **props):
        n = lib.create_material_expression(m, getattr(unreal, "MaterialExpression" + name), -2600 + 220 * (count[0] // 6), 200 * (count[0] % 6))
        count[0] += 1
        for k, v in props.items():
            n.set_editor_property(k, v)
        for pin, source in inputs:
            source, out = source if isinstance(source, tuple) else (source, "")
            if not lib.connect_material_expressions(source, out, n, pin):
                raise RuntimeError("no se pudo conectar %s.%s" % (name, pin))
        return n

    def mul(a, b):
        return node("Multiply", ("A", a), ("B", b)) if not isinstance(b, float) else node("Multiply", ("A", a), const_b=b)

    def add(a, b):
        return node("Add", ("A", a), ("B", b)) if not isinstance(b, float) else node("Add", ("A", a), const_b=b)

    def clamp(a):
        return node("Saturate", ("", a))

    def noise(size, levels, low, high):
        return node("Noise", ("", place), scale=1.0 / size, levels=levels, output_min=low, output_max=high, turbulence=False,
                    noise_function=unreal.NoiseFunction.NOISEFUNCTION_GRADIENT_TEX)

    def uv(channel, first):
        return node("ComponentMask", ("", node("TextureCoordinate", coordinate_index=channel)), r=first, g=not first, b=False, a=False)

    def color(r, g, b):
        return node("AppendVector", ("A", node("AppendVector", ("A", r), ("B", g))), ("B", b))

    def mix(a, b, alpha):
        return node("LinearInterpolate", ("A", a), ("B", b), ("Alpha", alpha))

    def tint(rgb):
        return node("Constant3Vector", constant=unreal.LinearColor(*rgb))

    place = node("WorldPosition")
    tile = node("Divide", ("A", node("ComponentMask", ("", place), r=True, g=True, b=False, a=False)), const_b=550.0)
    irregular, wear = uv(1, True), uv(1, False)
    # Suelo: detalle gris del pack x color elegido en Forge
    detail = node("Desaturation", ("", (node("TextureSample", ("UVs", tile), texture=unreal.load_asset(textures + "T_Base_Ground__BaseColor")), "RGB")), ("Fraction", node("Constant", r=1.0)))
    ground = mul(color(uv(2, True), uv(2, False), uv(3, True)), node("Divide", ("A", detail), const_b=GROUND_LUMINANCE))
    # Roca en las pendientes: textura de las piedras x color, proyectada en las paredes por X y por Y
    normal = node("VertexNormalWS")

    def axis(source, name):
        return node("ComponentMask", ("", source), r=name == "r", g=name == "g", b=name == "b", a=False)

    def stone(side):
        # La textura solo tiene roca en su parte izquierda: se repite en espejo dentro de esa zona para que no haya juntas
        wall = node("Divide", ("A", node("AppendVector", ("A", axis(place, side)), ("B", axis(place, "b")))), const_b=1300.0)
        mirror = node("Abs", ("", add(mul(node("Frac", ("", wall)), 2.0), -1.0)))
        area = node("Add", ("A", node("Multiply", ("A", mirror), ("B", node("Constant2Vector", r=0.52, g=0.84)))), ("B", node("Constant2Vector", r=0.05, g=0.08)))
        return node("TextureSample", ("UVs", area), texture=unreal.load_asset("/Game/StylizedForest/Textures/Env_Rock_Small/T_Env_Rock_Small_BaseColor")), "R"

    facing = clamp(add(mul(node("Subtract", ("A", node("Abs", ("", axis(normal, "r")))), ("B", node("Abs", ("", axis(normal, "g"))))), 4.0), 0.5))
    grain = node("Min", ("A", node("Power", ("Base", node("Divide", ("A", mix(stone("r"), stone("g"), facing)), const_b=ROCK_LUMINANCE)), const_exponent=2.2)), const_b=1.12)  # el tope apaga las vetas: en sombra parecían agua
    strata = node("Noise", ("", node("Multiply", ("A", place), ("B", tint((0.12, 0.12, 1.0, 1))))), scale=1.0 / 75.0, levels=2, output_min=-1.0, output_max=1.0,
                  turbulence=False, noise_function=unreal.NoiseFunction.NOISEFUNCTION_GRADIENT_TEX)
    strata = add(mul(clamp(mul(strata, 6.0)), 0.42), 0.68)
    steep = node("Subtract", ("A", uv(4, True)), ("B", add(axis(normal, "b"), noise(130.0, 2, -0.07, 0.07))))
    rock = mul(mul(color(uv(4, False), uv(5, True), uv(5, False)), grain), strata)
    # Reborde: franja oscura donde la hierba se corta y empieza la pared
    lip = mul(rock, 0.5)
    ground = mix(mix(ground, lip, clamp(mul(add(steep, 0.05), 40.0))), rock, clamp(mul(steep, 40.0)))
    # Borde: ondas de unos 2 m más un mordisqueo fino; tiende hacia dentro para no invadir la vegetación
    wobble = add(add(noise(210.0, 2, -0.42, 0.42), noise(38.0, 1, -0.09, 0.09)), -0.08)
    inside = node("Subtract", ("A", add(mul(wobble, irregular), 1.0)), ("B", mul((node("VertexColor"), "R"), 2.0)))
    # Desperfectos: calvas donde asoma el suelo; con desgaste 0 el umbral no se alcanza nunca
    hole = node("Subtract", ("A", node("LinearInterpolate", ("Alpha", wear), const_a=1.1, const_b=-0.05)), ("B", noise(85.0, 2, -1.0, 1.0)))
    path = clamp(add(node("Min", ("A", mul(inside, 40.0)), ("B", mul(hole, 40.0))), 0.5))
    border = clamp(add(node("Min", ("A", mul(add(inside, 0.07), 40.0)), ("B", mul(hole, 40.0))), 0.5))
    # Camino: textura del pack x color, zonas de tierra pisada y cerco oscuro alrededor de cada calva
    base = mul((node("TextureSample", ("UVs", tile), texture=unreal.load_asset(textures + "T_Path_BaseColor")), "RGB"), color(uv(3, False), uv(0, True), uv(0, False)))
    trodden = clamp(mul(add(noise(300.0, 2, -1.0, 1.0), 0.05), 5.0))
    rim = clamp(add(mul(hole, -6.0), 1.3))
    dirt = mul(clamp(add(mul(trodden, 0.7), mul(rim, 0.8))), clamp(mul(wear, 1.6)))
    road = mix(base, mul(base, tint((0.62, 0.48, 0.34, 1))), dirt)
    edge = mul(base, tint((0.5, 0.38, 0.26, 1)))
    lib.connect_material_property(mix(mix(ground, edge, border), road, path), "", prop.MP_BASE_COLOR)
    lib.connect_material_property(node("Constant", r=0.95), "", prop.MP_ROUGHNESS)
    lib.connect_material_property(node("Constant", r=0.0), "", prop.MP_SPECULAR)
    lib.recompile_material(m)
    unreal.EditorAssetLibrary.save_loaded_asset(m, False)


def allow_instances(m):
    """Sin este permiso el editor se ve bien, pero al jugar la pieza sale con el material gris por defecto."""
    unreal.MaterialEditingLibrary.set_material_usage(m, unreal.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES)


def make_props():
    """Copias de los materiales de vallas y piedras del pack, que no traen el permiso de instancias. Los originales no se tocan."""
    for name in PROPS:
        target = MATERIALS + "M_Forge_" + name.replace("M_Env_", "").replace("_BaseColor_Mat", "").replace("_Mat", "")
        if not unreal.EditorAssetLibrary.does_asset_exist(target):
            m = unreal.EditorAssetLibrary.duplicate_asset(PACK + name, target)
            allow_instances(m)
            unreal.MaterialEditingLibrary.recompile_material(m)
            unreal.EditorAssetLibrary.save_loaded_asset(m, False)


def make_bridge():
    """Puente por tramos de 40 cm que PCG_Forge repite a lo largo del camino. El tablero mide 1 m de ancho y se estira al del camino."""
    lib, prop, path = unreal.MaterialEditingLibrary, unreal.MaterialProperty, MATERIALS + "M_Forge_Bridge"
    if not unreal.EditorAssetLibrary.does_asset_exist(path):
        m = unreal.EditorAssetLibrary.duplicate_asset(PACK + "M_Env_Fence_Medium_Wood_BaseColor_Mat", path)
        source, output = lib.get_material_property_input_node(m, prop.MP_BASE_COLOR), lib.get_material_property_input_node_output_name(m, prop.MP_BASE_COLOR)
        lib.connect_material_property(add_tint(m, source, output, WOOD_LUMINANCE, -1900), "", prop.MP_BASE_COLOR)
        allow_instances(m)
        lib.recompile_material(m)
        unreal.EditorAssetLibrary.save_loaded_asset(m, False)
    wood = unreal.load_asset(path)
    deck = Planks(5)
    deck.box((-10.2, 0.6, 0.5), (9.2, 55, 3.5), 1)
    deck.box((10.0, -0.8, 1.3), (9.0, 54, 3.5), 1)
    for y in (-42, 42):
        deck.box((0, y, -11), (21, 2.5, 8), 0)
    deck.save("SM_Forge_Bridge_Deck", wood)
    rail = Planks(6)
    rail.box((0, 0, 92), (21, 6, 4), 0)
    rail.box((0, 0, 50), (21, 2.5, 5), 0)
    rail.save("SM_Forge_Bridge_Rail", wood)
    post = Planks(7)
    post.box((0, 0, -157), (7, 7, 262), 2)  # llega al fondo del río
    post.box((0, 0, 108), (9.5, 9.5, 3.5), 0)
    post.save("SM_Forge_Bridge_Post", wood)


def make_water():
    """Agua plana de dibujo. La espuma sale de comparar la altura del agua con la de lo que hay detrás:
    donde el fondo, una piedra o un personaje quedan a pocos centímetros de la superficie, se pinta la línea blanca.

    Datos por instancia: 0-2 color, 4 ancho de la espuma en cm, 5 cantidad de ondas, 6 velocidad.
    """
    if unreal.EditorAssetLibrary.does_asset_exist(MATERIALS + "M_Forge_Water"):
        return
    lib, prop, tools = unreal.MaterialEditingLibrary, unreal.MaterialProperty, unreal.AssetToolsHelpers.get_asset_tools()
    m = tools.create_asset("M_Forge_Water", MATERIALS[:-1], unreal.Material, unreal.MaterialFactoryNew())
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    m.set_editor_property("translucency_lighting_mode", unreal.TranslucencyLightingMode.TLM_SURFACE_PER_PIXEL_LIGHTING)
    count = [0]

    def node(name, *inputs, **props):
        n = lib.create_material_expression(m, getattr(unreal, "MaterialExpression" + name), -2600 + 220 * (count[0] // 6), 200 * (count[0] % 6))
        count[0] += 1
        for k, v in props.items():
            n.set_editor_property(k, v)
        for pin, source in inputs:
            if not lib.connect_material_expressions(source, "", n, pin):
                raise RuntimeError("no se pudo conectar %s.%s" % (name, pin))
        return n

    def math(name, a, b):
        return node(name, ("A", a), ("B", b)) if not isinstance(b, float) else node(name, ("A", a), const_b=b)

    def mul(a, b):
        return math("Multiply", a, b)

    def add(a, b):
        return math("Add", a, b)

    def sub(a, b):
        return math("Subtract", a, b)

    def clamp(a):
        return node("Saturate", ("", a))

    def data(index, default):
        return node("PerInstanceCustomData", data_index=index, const_default_value=default)

    def height(a):
        return node("ComponentMask", ("", a), r=False, g=False, b=True, a=False)

    def rgb(r, g, b):
        return node("Constant3Vector", constant=unreal.LinearColor(r, g, b, 1.0))

    place, time = node("WorldPosition"), mul(node("Time"), data(6, 1.0))

    def noise(size, drift, levels=1):
        """Ruido de -1 a 1 que cambia de forma con el tiempo: así las ondas se mueven sin una dirección fija."""
        moved = add(place, mul(rgb(0.35, 0.2, 1.0), mul(time, drift)))
        return node("Noise", ("", moved), scale=1.0 / size, levels=levels, output_min=-1.0, output_max=1.0, turbulence=False,
                    noise_function=unreal.NoiseFunction.NOISEFUNCTION_GRADIENT_TEX)

    # Profundidad vertical: altura del agua menos la del punto que se ve a través de ella
    camera = node("CameraPositionWS")
    ray = mul(sub(place, camera), node("Divide", ("A", node("SceneDepth")), ("B", node("PixelDepth"))))
    depth = node("Max", ("A", sub(height(place), height(add(camera, ray)))), const_b=0.0)
    wide = data(4, 9.0)
    wobble = noise(45.0, 22.0)
    shore = add(depth, mul(mul(wobble, wide), 0.45))
    line = clamp(mul(sub(wide, shore), 1.0))
    # Segunda línea, más fina y rota, que late hacia la orilla
    pulse = add(mul(wide, 2.3), mul(mul(node("Sine", ("", add(time, mul(noise(260.0, 6.0), 3.0))), period=6.2832), wide), 0.5))
    ring = sub(mul(wide, 0.22), node("Abs", ("", sub(shore, pulse))))
    ring = mul(clamp(ring), clamp(mul(add(noise(70.0, 10.0), 0.15), 6.0)))
    # Ondas: curvas de nivel de un ruido lento, a trozos
    waves = data(5, 0.5)
    curve = node("Subtract", ("B", node("Abs", ("", noise(150.0, 16.0)))), const_a=0.045)
    wave = mul(clamp(mul(curve, 45.0)), clamp(mul(add(noise(190.0, 9.0), add(waves, -0.62)), 8.0)))
    foam = clamp(add(add(line, ring), mul(wave, 0.75)))
    color = node("AppendVector", ("A", node("AppendVector", ("A", data(0, 0.05)), ("B", data(1, 0.32)))), ("B", data(2, 0.42)))
    # Dos tonos planos, orilla clara y centro oscuro, con el corte ondulado
    deep = clamp(mul(sub(shore, 42.0), 0.12))
    shallow = add(mul(color, 1.5), rgb(0.05, 0.12, 0.10))
    water = node("LinearInterpolate", ("A", shallow), ("B", color), ("Alpha", deep))
    white = node("LinearInterpolate", ("A", water), ("B", rgb(0.9, 0.97, 1.0)), ("Alpha", foam))
    clear = node("LinearInterpolate", ("Alpha", deep), const_a=0.62, const_b=0.9)
    lib.connect_material_property(white, "", prop.MP_BASE_COLOR)
    # Sin fondo a menos de 6 m no hay río: es el plano asomando por fuera de la zona
    bottom = clamp(mul(node("Subtract", ("B", depth), const_a=600.0), 0.02))
    lib.connect_material_property(mul(node("Max", ("A", clear), ("B", foam)), bottom), "", prop.MP_OPACITY)
    allow_instances(m)
    lib.connect_material_property(node("Constant", r=0.6), "", prop.MP_ROUGHNESS)
    lib.connect_material_property(node("Constant", r=0.15), "", prop.MP_SPECULAR)
    lib.recompile_material(m)
    unreal.EditorAssetLibrary.save_loaded_asset(m, False)


def main():
    make_leaves()
    make_terrain()
    make_water()
    make_props()
    make_bridge()
    material = make_material()
    a = Clump(1)
    a.leaves(16, 34, 70, 135, 11)
    a.save("SM_Forge_Grass_A", material)
    b = Clump(2)
    b.leaves(11, 28, 100, 170, 9)
    b.save("SM_Forge_Grass_B", material)
    f = Clump(3)
    f.leaves(9, 32, 50, 95, 11)
    for x, y, h in ((-18, 8, 120), (14, 20, 95), (10, -20, 135), (-8, -26, 85)):
        f.flower(x, y, h, 17, WHITE, YELLOW)
    f.save("SM_Forge_Flowers", material)
    t = Clump(4)
    t.leaves(8, 18, 45, 80, 10)
    for x, y, h in ((-10, 4, 115), (9, 9, 90), (4, -12, 135)):
        t.flower(x, y, h, 15, YELLOW, (0.45, 0.12, 0.01))
    t.save("SM_Forge_Flowers_Tall", material)


main()
