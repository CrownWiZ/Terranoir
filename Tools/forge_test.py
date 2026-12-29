"""Prueba de Forge. Ejecutar con el editor cerrado, desde la raíz del proyecto:
UnrealEditor-Cmd.exe <ruta>/Terranoir.uproject -ExecCmds="py <ruta>/Tools/forge_test.py" -nullrhi -unattended
Resultado: líneas "FORGE" en el log. No guarda nada: los actores se crean en un nivel vacío.
"""
import math
import time
import traceback

import unreal

TIMEOUT = 90.0
CASES = {
    "base": {},
    "repetido": {},
    "movido": {},
    "otra_seed": {"Seed": 2},
    "densidad_0": {"Density": 0.0},
    "densidad_1": {"Density": 1.0},
    "variacion_0": {"Variation": 0.0},
    "otono": {"Biome": 1},
    "cerezos": {"Biome": 2},
    "noche": {"Biome": 3},
    "zona_grande": {"ZoneMargin": 28.0},
    "sin_caminos": {"PathCount": 0},
    "cuatro_caminos": {"PathCount": 4},
    "tres_rios": {"RiverCount": 3},
    "roca": {"RockSlope": 60.0, "RockColor": unreal.LinearColor(0.1, 0.2, 0.4, 1.0)},
    "sin_escalones": {"CliffAmount": 0.0},
    "sin_valla": {"FenceAmount": 0.0},
    "valla_entera": {"FenceAmount": 1.0, "FenceDisorder": 0.0},
    "camino_ancho": {"PathWidth": 6.0, "Density": 1.0},
    "viento": {"GrassWind": 25.0},
    "escalas": {"TreeScale": 1.5, "Variation": 0.0},
    "borde_limpio": {"PathIrregularity": 0.0, "PathEdgeAmount": 0.0, "PathWear": 0.0},
    "cruce": {"Shape": 1, "Density": 1.0},
    "bifurcacion": {"Shape": 2, "Density": 1.0},
    "claro": {"Shape": 3, "Density": 1.0},
    "claro_cruce": {"Shape": 4, "Density": 1.0, "ClearingRadius": 9.0, "ShapePosition": 0.3},
    "separados": {"Density": 1.0, "TreeSpacing": 9.0},
    "llano": {"HillHeight": 0.0, "RimHeight": 0.0},
    "variacion_5": {"Variation": 5.0},
    "variacion_1": {"Variation": 1.0},
    "spline_corta": {},
    "curva": {"Density": 1.0},
}
MOVED = unreal.Vector(5000, 3000, 0)
SPLINES = {
    "spline_corta": [(0, 0), (10, 0)],
    "curva": [(0, 0), (2000, 0), (2000, 1200), (0, 1200)],
}
actors, terrain, state = {}, {}, {"phase": "spawn"}


class Terrain:
    """Malla del terreno de un Forge: rejilla de celdas cuadradas, en coordenadas del actor. La zona cambia de tamaño con los caminos."""

    def __init__(self, actor):
        meshes = actor.get_components_by_class(unreal.DynamicMeshComponent)
        self.count, self.collision = len(meshes), meshes and str(meshes[0].get_collision_profile_name())
        mesh = meshes[0].get_dynamic_mesh()

        def read(result, kind):
            return next(x for x in result if isinstance(x, kind))

        self.points = [p.to_tuple() for p in unreal.GeometryScript_List.convert_vector_list_to_array(
            read(unreal.GeometryScript_MeshQueries.get_all_vertex_positions(mesh, False), unreal.GeometryScriptVectorList))]
        self.z = [p[2] for p in self.points]
        self.x0, self.y0 = self.points[0][:2]
        self.cell = self.points[1][0] - self.x0
        self.NX = round((self.points[-1][0] - self.x0) / self.cell) + 1
        self.NY = len(self.points) // self.NX
        self.size = (self.NX - 1) * self.cell / 100, (self.NY - 1) * self.cell / 100
        self.edge = [c.r for c in unreal.GeometryScript_List.convert_color_list_to_array(
            read(unreal.GeometryScript_VertexColors.get_mesh_per_vertex_colors(mesh), unreal.GeometryScriptColorList))]
        uv = [unreal.GeometryScript_List.convert_uv_list_to_array(read(unreal.GeometryScript_UVs.get_mesh_per_vertex_u_vs(mesh, i), unreal.GeometryScriptUVList))[0]
              for i in range(6)]
        self.irregularity, self.wear = round(uv[1].x, 2), round(uv[1].y, 2)
        self.ground = [round(v, 2) for v in (uv[2].x, uv[2].y, uv[3].x)]
        self.rock = [round(v, 2) for v in (uv[4].x, uv[4].y, uv[5].x, uv[5].y)]
        # Vértices de camino: a menos de medio ancho del eje
        self.path = [(round(p[0]), round(p[1])) for p, e in zip(self.points, self.edge) if e < 0.5]

    def sample(self, values, x, y):
        fx, fy = (x - self.x0) / self.cell, (y - self.y0) / self.cell
        ix, iy = min(max(int(fx), 0), self.NX - 2), min(max(int(fy), 0), self.NY - 2)
        fx, fy, i = fx - ix, fy - iy, ix + iy * self.NX
        return (values[i] * (1 - fx) + values[i + 1] * fx) * (1 - fy) + (values[i + self.NX] * (1 - fx) + values[i + self.NX + 1] * fx) * fy

    def height(self, x, y):
        return self.sample(self.z, x, y)

    def slope(self, x, y):
        """Pendiente en grados."""
        return math.degrees(math.atan(math.hypot(self.height(x + 25, y) - self.height(x - 25, y), self.height(x, y + 25) - self.height(x, y - 25)) / 50))

    def road(self, x, y):
        """Distancia al eje del camino más cercano dividida por su ancho: 0.5 es el borde."""
        return self.sample(self.edge, x, y)


def snapshot(actor):
    """Vértices de camino y filas (malla, materiales, transformación) de la valla y la vegetación, relativas al actor."""
    fence, scatter = [], []
    origin = actor.get_actor_location()
    for c in actor.get_components_by_class(unreal.InstancedStaticMeshComponent):
        if "Bridge" in c.static_mesh.get_name():  # el puente va en alto: lo comprueba forge_test_union.py
            continue
        mesh, mats = c.static_mesh.get_name(), tuple(m.get_name() for m in c.get_materials())
        for i in range(c.get_instance_count()):
            t = c.get_instance_transform(i, True)
            row = (mesh, mats) + tuple(
                round(v, 1) for v in (t.translation - origin).to_tuple()) + (round(t.scale3d.x, 3),)
            if not (mesh == "SM_Env_Rock_Small_Flat" and row[-1] < 0.35):  # piedrecitas que van sobre el camino
                (fence if "Fence" in mesh else scatter).append(row)
    return terrain[actor].path, sorted(fence), sorted(scatter)


def same(a, b):
    return len(a) == len(b) and all(x[:2] == y[:2] and all(abs(p - q) < 0.5 for p, q in zip(x[2:], y[2:])) for x, y in zip(a, b))


def ground(actor):
    """Color de suelo que Forge envía al material del terreno."""
    return terrain[actor].ground


def color(actor, name):
    return [round(v, 2) for v in actor.get_editor_property(name).to_tuple()][:3]


def instance_data(actor, text):
    """Datos por instancia distintos que reciben las mallas cuyo nombre contiene text."""
    found = set()
    for c in actor.get_components_by_class(unreal.InstancedStaticMeshComponent):
        if text in c.static_mesh.get_name() and c.get_instance_count():
            data, size = list(c.get_editor_property("per_instance_sm_custom_data")), c.get_editor_property("num_custom_data_floats")
            found |= {tuple(round(v, 2) for v in data[i:i + size]) for i in range(0, len(data), size)} if size else {()}
    return found


def axis_distance(actor, row):
    """Distancia con signo de una pieza al eje del camino; el signo indica el lado."""
    spline = actor.get_component_by_class(unreal.SplineComponent)
    point, space = unreal.Vector(*row[2:5]), unreal.SplineCoordinateSpace.WORLD
    delta = point - spline.find_location_closest_to_world_location(point, space)
    side = spline.find_right_vector_closest_to_world_location(point, space)
    return delta.x * side.x + delta.y * side.y


def crumbs(actor):
    """Piedrecitas sobre el camino."""
    return sum(c.get_instance_transform(i, True).scale3d.x < 0.35 for c in actor.get_components_by_class(unreal.InstancedStaticMeshComponent)
               if c.static_mesh.get_name() == "SM_Env_Rock_Small_Flat" for i in range(c.get_instance_count()))


def nearest(rows, others):
    return min((math.dist(a[2:4], b[2:4]) for a in rows for b in others), default=0)


def tree_gap(rows):
    trees = [x[2:4] for x in rows if "Tree" in x[0]]
    return min((math.dist(a, b) for i, a in enumerate(trees) for b in trees[:i]), default=0)


def places(rows):
    return sorted(r[2:4] for r in rows)


def pcg(actor):
    return actor.get_component_by_class(unreal.PCGComponent)


def spawn():
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).new_level("/Temp/ForgeTest")
    cls = unreal.load_asset("/Game/Forge/BP_Forge").generated_class()
    for name, props in CASES.items():
        a = unreal.get_editor_subsystem(unreal.EditorActorSubsystem).spawn_actor_from_class(cls, MOVED if name == "movido" else unreal.Vector())
        for k, v in {"RiverCount": 0, **props}.items():  # sin río salvo en los casos que lo piden
            if k in ("Biome", "Shape"):  # los enum de usuario no aceptan un int
                v = type(a.get_editor_property(k)).cast(v)
            a.set_editor_property(k, v)
        if name in SPLINES:
            a.get_component_by_class(unreal.SplineComponent).set_spline_points(
                [unreal.Vector(x, y, 0) for x, y in SPLINES[name]], unreal.SplineCoordinateSpace.LOCAL)
        pcg(a).call_method("Generate", (True,))
        actors[name] = a


def check(label, ok, detail=""):
    state["fail"] = state.get("fail", 0) + (not ok)
    unreal.log("FORGE %s %s %s" % ("OK   " if ok else "FALLO", label, detail))


def verify():
    for a in actors.values():
        terrain[a] = Terrain(a)
    r = {n: snapshot(a) for n, a in actors.items()}
    path, fence, veg = ({k: v[i] for k, v in r.items()} for i in range(3))
    unreal.log("FORGE instancias (camino, valla, vegetación): %s" % {k: tuple(len(x) for x in v) for k, v in r.items()})
    base = terrain[actors["base"]]
    check("un terreno con colisión por Forge", all((t.count, t.collision, len(t.points)) == (1, "BlockAll", t.NX * t.NY) for t in terrain.values()))
    check("rejilla bien cosida", all(abs(p[0] - base.x0 - i % base.NX * base.cell) < 1 and abs(p[1] - base.y0 - i // base.NX * base.cell) < 1 for i, p in enumerate(base.points)))
    still = [n for n in r if n != "movido"]
    gap = sorted((abs(x[4] - terrain[actors[n]].height(x[2], x[3])), n, x[0]) for n in still for x in fence[n] + veg[n] if x[0] != "Plane")
    loose = gap[-1]
    check("todo apoya en el terreno", gap[len(gap) * 99 // 100][0] < 20 and loose[0] < 90, "99 %% a menos de %.0f cm; la peor, a %.0f (%s, %s)" % (gap[len(gap) * 99 // 100][:1] + loose))
    big = terrain[actors["zona_grande"]]
    check("la zona crece con ZoneMargin", all(abs(b - a - 12) < 3 for a, b in zip(base.size, big.size)), "de %.0f x %.0f a %.0f x %.0f m" % (base.size + big.size))
    for name, t in (("base", base), ("zona_grande", big)):
        wide, deep = (t.NX - 1) * t.cell / 4, (t.NY - 1) * t.cell / 4
        full = {(int((x[2] - t.x0) // wide), int((x[3] - t.y0) // deep)) for x in veg[name]}
        trees = sum("Tree" in x[0] for x in veg[name])
        check("%s: vegetación en toda la zona" % name, len(full) == 16, "%d árboles, %d piezas" % (trees, len(veg[name])))
    keep = {x[2:4] for x in veg["zona_grande"]}
    inner = [x[2:4] for x in veg["base"] if "Grass" in x[0] and terrain[actors["base"]].road(x[2], x[3]) < 1]
    same_place = sum(p in keep for p in inner) / len(inner)
    check("ampliar la zona no baraja el bosque", same_place > 0.9, "%.0f %% de la hierba junto al camino sigue igual" % (same_place * 100))
    lost = sum(base.slope(x[2], x[3]) > 50 for x in veg["base"]) / len(veg["base"])
    trees = max(base.slope(x[2], x[3]) for x in veg["base"] if "Tree" in x[0])
    check("la roca queda despejada", lost < 0.05 and trees < 50, "%.1f %% de las piezas en pared, al pie o al borde; árboles hasta %.0f grados" % (lost * 100, trees))
    def cliff(t):
        return sum(t.slope(p[0], p[1]) > 50 for p in t.points[::3])
    check("CliffAmount levanta paredes", cliff(base) > 1.4 * cliff(terrain[actors["sin_escalones"]]), "%d y %d" % (cliff(base), cliff(terrain[actors["sin_escalones"]])))
    check("RockSlope y RockColor llegan al material", terrain[actors["roca"]].rock == [0.5, 0.1, 0.2, 0.4], str(terrain[actors["roca"]].rock))
    wet = {n: sum("Plane" in x[0] for x in veg[n]) for n in r}
    check("RiverCount: sin ríos no hay agua y con tres hay un solo plano", {n for n in wet if wet[n]} == {"tres_rios"} and wet["tres_rios"] == 1)
    low = [p for p in terrain[actors["tres_rios"]].points if p[2] < -60]
    check("RiverCount 3 = tres cauces", all(any(abs(p[0] - x) < 700 for p in low) for x in (600, 2600, 3600)), "%d vértices" % len(low))
    check("PathCount 0 = sin camino ni valla, con bosque", not path["sin_caminos"] and not fence["sin_caminos"] and len(veg["sin_caminos"]) > len(veg["base"]))
    check("PathCount 4 añade caminos", len(path["cuatro_caminos"]) > 1.8 * len(path["base"]), "de %d a %d vértices" % (len(path["base"]), len(path["cuatro_caminos"])))
    try:
        actors["base"].set_editor_property("TreeColorForest", unreal.LinearColor())
        hidden = False
    except Exception:
        hidden = True
    check("los colores de los presets no se editan en el actor", hidden)
    tilt, slope = 0, 0
    for c in actors["base"].get_components_by_class(unreal.InstancedStaticMeshComponent):
        for i in range(c.get_instance_count() if "Fence" in c.static_mesh.get_name() else 0):
            t = c.get_instance_transform(i, True)
            slope = max(slope, abs(t.rotation.rotator().pitch))
            for x in (-110, 110):
                end = t.transform_location(unreal.Vector(x, 0, 0))
                tilt = max(tilt, abs(end.z - base.height(end.x, end.y)))
    check("la valla sigue la pendiente", tilt < 15 and slope > 1, "extremo a %.1f cm con hasta %.0f grados" % (tilt, slope))
    spread = [max(t.z) - min(t.z) for t in (base, terrain[actors["llano"]])]
    rim = min(z for p, z in zip(base.points, base.z) if (p[0] in (base.x0, base.points[-1][0]) or p[1] in (base.y0, base.points[-1][1])))
    check("relieve, y llano con todo a 0", spread[0] > 500 and spread[1] < 1, "%.0f y %.0f cm" % tuple(spread))
    check("las colinas del fondo rodean el bosque", rim > 350, "borde más bajo a %.0f cm" % rim)
    check("camino generado", len(path["base"]) > 100)
    spline = actors["curva"].get_component_by_class(unreal.SplineComponent)
    along = [spline.get_location_at_distance_along_spline(d, unreal.SplineCoordinateSpace.WORLD) for d in range(0, int(spline.get_spline_length()), 25)]
    worst = max(terrain[actors["curva"]].road(p.x, p.y) for p in along)
    check("camino continuo en curva cerrada", worst < 0.3, "%.2f; el borde es 0.5" % worst)
    sides = [axis_distance(actors["base"], x) for x in fence["base"]]
    full = len(fence["valla_entera"])
    check("valla a los dos lados", min(sides) < -150 and max(sides) > 150, "%d y %d piezas" % (sum(d < 0 for d in sides), sum(d > 0 for d in sides)))
    check("valla con huecos", 0 < len(fence["base"]) < 0.6 * full, "%d de %d piezas" % (len(fence["base"]), full))
    check("FenceAmount 0 = sin valla", not fence["sin_valla"])
    wide = min(terrain[actors["camino_ancho"]].road(x[2], x[3]) for x in fence["camino_ancho"] + veg["camino_ancho"])
    check("nada invade un camino de 6 m", wide > 0.47, "%.2f; el borde es 0.5" % wide)
    check("el viento llega a la hierba", {d[4] for d in instance_data(actors["viento"], "Grass")} == {25.0})
    check("TreeScale escala los árboles", {x[-1] for x in veg["escalas"] if "Tree" in x[0]} == {1.5})
    look = {k: (terrain[actors[k]].irregularity, terrain[actors[k]].wear) for k in ("base", "borde_limpio")}
    check("borde y desgaste llegan al camino", look == {"base": (0.5, 0.5), "borde_limpio": (0.0, 0.0)}, str(look))
    check("piedrecitas según el desgaste", crumbs(actors["base"]) > 5 and crumbs(actors["borde_limpio"]) == 0, str(crumbs(actors["base"])))
    for name, both, clearing in (("cruce", True, 0), ("bifurcacion", False, 0), ("claro", None, 800), ("claro_cruce", True, 900)):
        away = [axis_distance(actors[name], (0, 0, x, y, 0)) for x, y in path[name]]
        left, right = min(away) < -900, max(away) > 900
        check("%s: ramales" % name, (left and right) if both else (left != right) if both is False else not (left or right), "de %.0f a %.0f cm" % (min(away), max(away)))
        land = terrain[actors[name]]
        close = [min((land.road(x[2], x[3]) for x in rows), default=1) for rows in (veg[name], fence[name])]
        check("%s: nada invade los caminos" % name, close[0] > 0.47 and close[1] > 0.55, "vegetación %.2f, valla %.2f; el borde es 0.5" % tuple(close))
        if clearing:
            spline = actors[name].get_component_by_class(unreal.SplineComponent)
            center = spline.get_location_at_distance_along_spline(CASES[name].get("ShapePosition", 0.5) * spline.get_spline_length(), unreal.SplineCoordinateSpace.WORLD)
            tall = [x for x in veg[name] + fence[name] if any(k in x[0] for k in ("Tree", "Bush", "Fence", "Rock_Medium"))]
            check("%s: claro despejado" % name, nearest(tall, [(0, 0, center.x, center.y)]) > clearing * 0.95, "lo más cercano a %.0f cm" % nearest(tall, [(0, 0, center.x, center.y)]))
    pebbles = {k: sum(x[0] == "SM_Env_Rock_Small_Flat" for x in veg[k]) for k in ("base", "borde_limpio")}
    check("piedras de borde regulables", pebbles["base"] > 5 and pebbles["borde_limpio"] == 0, str(pebbles))
    check("TreeSpacing separa los árboles", tree_gap(veg["separados"]) > max(850, tree_gap(veg["densidad_1"])), "%.0f cm" % tree_gap(veg["separados"]))
    check("variación limitada a 1", veg["variacion_5"] == veg["variacion_1"])
    check("misma seed = mismo resultado", veg["base"] and r["base"] == r["repetido"])
    check("mover el actor conserva el resultado", same(veg["base"], veg["movido"]) and same(fence["base"], fence["movido"]))
    check("otra seed = otro resultado", veg["base"] != veg["otra_seed"])
    check("la seed no mueve el camino y sí la valla", path["base"] == path["otra_seed"] and fence["base"] != fence["otra_seed"])
    check("densidad 0 = sin vegetación", not veg["densidad_0"] and r["densidad_0"][:2] == r["base"][:2])
    check("densidad 1 > 0.5", len(veg["densidad_1"]) > len(veg["base"]))
    scales = {}
    for x in veg["variacion_0"]:
        scales.setdefault(x[0], set()).add(x[-1])
    check("variación 0 = una escala por malla", scales and all(len(v) == 1 for v in scales.values()))
    ratio = [x[-1] / min(scales[x[0]]) for x in veg["base"] if x[0] in scales]
    check("variación 0.5 = escalas entre 0.7 y 1.3", len(set(ratio)) > 5 and min(ratio) > 0.69 and max(ratio) < 1.31)
    check("el bioma cambia las piezas y conserva las posiciones",
          {x[:2] for x in veg["base"]} != {x[:2] for x in veg["otono"]} and places(veg["base"]) == places(veg["otono"]))
    for name, suffix in (("base", "Forest"), ("otono", "Autumn"), ("cerezos", "Cherry"), ("noche", "Night")):
        actor = actors[name]
        right = ground(actor) == color(actor, "GroundColor" + suffix) and all(
            {list_[:3] for list_ in instance_data(actor, mesh)} == {tuple(color(actor, kind + "Color" + suffix))}
            for kind, mesh in (("Tree", "Tree"), ("Bush", "Bush"), ("Grass", "Grass")))
        check("bioma %s: piezas en su sitio y con sus colores" % suffix, right and places(veg[name]) == places(veg["base"]) and len(fence[name]) == len(fence["base"]))
    gap = tree_gap(veg["curva"])
    check("troncos separados a densidad 1", gap > 250, "distancia mínima %.0f cm" % gap)
    spline = actors["curva"].get_component_by_class(unreal.SplineComponent)
    near = min(math.dist(x[2:4], spline.find_location_closest_to_world_location(
        unreal.Vector(*x[2:5]), unreal.SplineCoordinateSpace.WORLD).to_tuple()[:2]) for x in veg["curva"])
    check("vegetación fuera del camino en curva cerrada", near > 155, "distancia mínima al eje %.0f cm" % near)
    check("spline de 10 cm no falla", len(path["spline_corta"]) < 50)


def verify_river(actor, plane):
    t = terrain[actor] = Terrain(actor)
    water = plane.get_instance_transform(0, True)
    span = [water.scale3d.x, water.scale3d.y]
    check("el agua cubre la zona", all(abs(a - b) < 1 for a, b in zip(span, t.size)), "%s y %s m" % (span, t.size))
    check("BP_Forge_Path añade camino", len(t.path) > state["road"] * 1.2, "de %d a %d vértices" % (state["road"], len(t.path)))
    level = water.translation.z
    wet = [i for i, z in enumerate(t.z) if z < level]
    check("el río excava un cauce", len(wet) > 100 and -150 < min(t.z) < level - 60, "%d vértices bajo el agua, fondo a %.0f cm" % (len(wet), min(t.z)))
    fence, scatter = snapshot(actor)[1:]
    dry = [x for x in fence + scatter if any(k in x[0] for k in ("Tree", "Bush", "Fence", "Grass", "Flowers"))]
    drowned = [x[0] for x in dry if t.height(x[2], x[3]) < level]
    check("nada de tierra crece bajo el agua", not drowned, str(drowned[:5]))
    stones = [x for x in scatter if "Rock" in x[0] and "Small_Flat" not in x[0] and t.height(x[2], x[3]) < level]
    check("piedras en el río y dentro de la zona", len(stones) > 5 and all(t.x0 < x[2] < t.points[-1][0] and t.y0 < x[3] < t.points[-1][1] for x in stones), str(len(stones)))


def tick(_):
    try:
        if state["phase"] == "spawn":
            spawn()
            state.update(phase="generate", t=time.time())
        elif state["phase"] == "generate":
            done = all(pcg(a).generated for a in actors.values())
            if time.time() - state["t"] > TIMEOUT:
                check("generación terminada", False, str({k: pcg(a).generated for k, a in actors.items()}))
                finish()
            elif done and time.time() - state["t"] > 2:
                verify()
                # Camino y río se añaden arrastrando otro actor: Forge debe rehacerse solo, sin llamar a Generate
                world = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
                for name in [n for n in actors if n != "base"]:
                    world.destroy_actor(actors.pop(name))
                state["road"] = len(terrain[actors["base"]].path)
                for asset, x in (("BP_Forge_Path", 1000), ("BP_Forge_River", 3000)):
                    world.spawn_actor_from_class(unreal.load_asset("/Game/Forge/" + asset).generated_class(), unreal.Vector(x, 0, 150))
                state.update(phase="water", t=time.time())
        elif state["phase"] == "water":
            planes = [c for c in actors["base"].get_components_by_class(unreal.InstancedStaticMeshComponent) if c.static_mesh and c.static_mesh.get_name() == "Plane" and c.get_instance_count()]
            if (planes and time.time() - state["t"] > 5 and pcg(actors["base"]).generated) or time.time() - state["t"] > 20:
                check("añadir un río rehace Forge solo", len(planes) == 1 and planes[0].get_instance_count() == 1)
                if planes:
                    verify_river(actors["base"], planes[0])
                actors["base"].set_editor_property("Density", 0.0)  # sin llamar a Generate
                state.update(phase="auto", t=time.time())
        elif state["phase"] == "auto":
            ok = not any("Tree" in x[0] or "Grass" in x[0] for x in snapshot(actors["base"])[2])
            if ok or time.time() - state["t"] > 30:
                check("editar un control regenera solo", ok, "en %.1f s" % (time.time() - state["t"]))
                finish()
    except Exception:
        check("excepción", False, traceback.format_exc())
        finish()


def finish():
    unreal.unregister_slate_post_tick_callback(state["handle"])
    unreal.log("FORGE FIN fallos=%d" % state.get("fail", 0))
    unreal.SystemLibrary.quit_editor()


if __name__ == "__main__":  # forge_test_union.py importa este fichero
    state["handle"] = unreal.register_slate_post_tick_callback(tick)