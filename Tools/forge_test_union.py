"""Prueba de los Forge conectados. Se ejecuta igual que forge_test.py, con el editor cerrado. No guarda nada."""
import os
import sys
import time
import traceback

import unreal

sys.path.insert(0, os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()), "Tools"))
from forge_test import TIMEOUT, Terrain, check, finish, pcg, state

NORTH, EAST, SOUTH, WEST, INSIDE = range(5)
tiles = {}


def tile(name, x, y, **props):
    cls = unreal.load_asset("/Game/Forge/BP_Forge").generated_class()
    a = unreal.get_editor_subsystem(unreal.EditorActorSubsystem).spawn_actor_from_class(cls, unreal.Vector(x, y, 0))
    for k, v in {"ZoneSizeX": 60.0, "ZoneSizeY": 60.0, "PathByParts": True, "RiverByParts": True, "RiverCount": 0, **props}.items():
        if k == "Biome" or k.endswith("Side"):  # los enum de usuario no aceptan un int
            v = type(a.get_editor_property(k)).cast(v)
        a.set_editor_property(k, v)
    tiles[name] = a
    return a


def status(a):
    return str(a.get_editor_property("ConnectStatus"))


def sides(a):
    return {k for k in ("North", "East", "South", "West") if a.get_editor_property("Connect" + k)}


def pieces(a, text):
    return [c.get_instance_transform(i, True) for c in a.get_components_by_class(unreal.InstancedStaticMeshComponent) if text in c.static_mesh.get_name() for i in range(c.get_instance_count())]


def spawn():
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).new_level("/Temp/ForgeUnion")
    # B al norte de A con un río que cruza; C al este de B. Seeds, biomas y relieves distintos a propósito
    a = tile("a", 0, 0, RiverCount=1, River1StartSide=INSIDE, River1MiddleNorth=0.4, River1MiddleEast=0.8, River1EndSide=NORTH, River1EndPosition=0.75, Path1EndPosition=0.35)
    b = tile("b", 6700, 900, ZoneSizeX=0.0, ZoneSizeY=0.0, SeamRim=3.0, Seed=7, Biome=1, HillHeight=6.0, HillSize=15.0, RimHeight=14.0, PathCount=2, Path1StartPosition=0.35,
             Path2StartSide=INSIDE, Path2MiddleNorth=0.6, Path2MiddleEast=0.7, Path2EndSide=EAST, Path2EndPosition=0.6,
             RiverCount=1, River1StartSide=SOUTH, River1StartPosition=0.75, River1EndSide=WEST, River1EndPosition=0.7, River1Curvature=0.9)
    b.call_method("PegarAlVecino")
    check("PegarAlVecino coloca, copia y conecta", b.get_actor_location().to_tuple() == (6000, 0, 0) and b.get_editor_property("ZoneSizeX") == 60 and b.get_editor_property("SeamRim") == 8
          and (sides(a), sides(b)) == ({"North"}, {"South"}))
    c = tile("c", 6000, 6000, ConnectWest=True, Seed=3, Biome=2, Path1StartSide=WEST, Path1StartPosition=0.6)
    b.set_editor_property("ConnectEast", True)
    c.call_method("ComprobarUniones")
    check("sin avisos cuando todo casa", not any(status(x) for x in tiles.values()), str([status(x) for x in tiles.values()]))
    for label, prop, bad, good, text in (("camino que no continúa", "Path1StartPosition", 0.2, 0.6, "no continúa"), ("altura de unión distinta", "SeamHills", 4.0, 1.5, "Seam distintos")):
        c.set_editor_property(prop, bad)
        said = status(c)
        c.set_editor_property(prop, good)
        check("avisa: " + label, text in said and not status(c), said)
    b.set_editor_property("ConnectEast", False)
    c.call_method("ComprobarUniones")
    check("avisa: vecino sin conectar", "no tiene conectado" in status(c), status(c))
    b.set_editor_property("ConnectEast", True)
    c.set_editor_property("ConnectNorth", True)
    check("avisa: lado sin vecino", status(c).startswith("Norte: no hay otro terreno"), status(c))
    c.set_editor_property("ConnectNorth", False)
    c.call_method("ComprobarUniones")
    # Puentes: camino sur-norte y río oeste-este, sueltos y lejos de los demás
    cross = {"RiverCount": 1, "River1StartPosition": 0.5, "River1MiddleNorth": 0.5, "River1EndPosition": 0.5}
    tile("puente", 0, 40000, **cross)
    tile("curvo", 0, 80000, Path1Curvature=1.0, Path1MiddleEast=0.25, Path1EndPosition=0.75, **cross)
    tile("sin_puente", 0, 50000, Bridges=False, MovingShadows=True, **cross)
    tile("plano", 0, 60000, BridgeArch=0.0, BridgeRails=False, PathWidth=5.0, **cross)
    tile("paralelo", 0, 70000, RiverCount=1, River1StartSide=SOUTH, River1StartPosition=0.68, River1MiddleNorth=0.5, River1MiddleEast=0.63, River1EndSide=NORTH, River1EndPosition=0.68)
    for a in tiles.values():
        pcg(a).call_method("Generate", (True,))


def verify_bridges(land):
    a, t = tiles["puente"], land["puente"]
    o = a.get_actor_location()
    deck = sorted((p.translation.x, p) for p in pieces(a, "Bridge_Deck"))
    top = [p.translation.z for _, p in deck]
    check("puente donde el río corta el camino", len(deck) > 20 and max(b[0] - c[0] for c, b in zip(deck, deck[1:])) < 45, "%d tramos" % len(deck))
    ends = [abs(deck[i][1].translation.z - t.height(deck[i][1].translation.x - o.x, deck[i][1].translation.y - o.y)) for i in (0, -1)]
    check("sale del camino sin escalón", max(ends) < 15, "%.0f y %.0f cm" % tuple(ends))
    joints = [abs(c[1].transform_location(unreal.Vector(20, 0, 0)).z - b[1].transform_location(unreal.Vector(-20, 0, 0)).z) for c, b in zip(deck, deck[1:])]
    pitch = max(abs(p.rotation.rotator().pitch) for _, p in deck)
    check("arco continuo y transitable", max(joints) < 6 and pitch < 40 and max(top) - top[0] > 60, "juntas de %.1f cm, hasta %.0f grados, sube %.0f cm" % (max(joints), pitch, max(top) - top[0]))
    check("tablero del ancho del camino", {round(p.scale3d.y, 1) for _, p in deck} == {round(a.get_editor_property("PathWidth") + 0.3, 1)} and {round(p.scale3d.y, 1) for p in pieces(tiles["plano"], "Bridge_Deck")} == {5.3})
    middle = deck[len(deck) // 2][1].translation
    check("río hondo bajo el puente y vado sin él", t.height(middle.x - o.x, middle.y - o.y) < -100 and -100 < land["sin_puente"].height(middle.x - o.x, middle.y - o.y) < -20,
          "%.0f y %.0f cm" % (t.height(middle.x - o.x, middle.y - o.y), land["sin_puente"].height(middle.x - o.x, middle.y - o.y)))
    check("Bridges desmarcado y río en paralelo: sin puente", not pieces(tiles["sin_puente"], "Bridge") and not pieces(tiles["paralelo"], "Bridge"))
    check("BridgeRails quita barandillas y postes", pieces(tiles["plano"], "Bridge_Deck") and not pieces(tiles["plano"], "Bridge_Rail") + pieces(tiles["plano"], "Bridge_Post")
          and len(pieces(a, "Bridge_Rail")) == 2 * len(deck) and len(pieces(a, "Bridge_Post")) > 8)
    bend = sorted((p.translation.to_tuple() for p in pieces(tiles["curvo"], "Bridge_Deck")), key=lambda v: v[0])
    ends = [abs(v[2] - land["curvo"].height(v[0], v[1] - 80000)) for v in (bend[0], bend[-1])] if bend else [999]
    check("puente entero en un camino muy curvo", len(bend) > 25 and max(ends) < 25, "%d tramos, extremos a %s cm" % (len(bend), [round(e) for e in ends]))
    b = tiles["b"].get_actor_location()
    stray = [p for p in pieces(tiles["b"], "Bridge") if p.translation.y - b.y > 900]
    check("un camino que acaba junto al río no hace puente", pieces(tiles["b"], "Bridge_Deck") and not stray, "%d piezas sueltas" % len(stray))
    near = min(((f.translation.x - p.translation.x) ** 2 + (f.translation.y - p.translation.y) ** 2) ** 0.5 for f in pieces(a, "Fence") for _, p in deck)
    check("las vallas se apartan del puente", near > 150, "la más cercana, a %.0f cm" % near)
    middle = deck[len(deck) // 2][1].transform_location(unreal.Vector(10, 0, 0))  # sobre una tabla: en el centro del tramo hay una rendija
    hit = unreal.SystemLibrary.line_trace_single(a, middle + unreal.Vector(0, 0, 300), middle - unreal.Vector(0, 0, 500), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, True, [], unreal.DrawDebugTrace.NONE, False)
    z = hit.to_tuple()[4].z if hit else -1e9
    check("se puede pisar", abs(z - middle.z) < 15, "el rayo toca a %.0f cm del tablero" % abs(z - middle.z))


def verify():
    land = {k: Terrain(a) for k, a in tiles.items()}
    for one, two, axis in (("a", "b", 0), ("b", "c", 1)):
        edges = []
        for k in (one, two):
            o = tiles[k].get_actor_location().to_tuple()
            line = tiles[one].get_actor_location().to_tuple()[axis] + 3000
            edges.append({(round(p[0] + o[0]), round(p[1] + o[1])): (p[2], e) for p, e in zip(land[k].points, land[k].edge) if abs(p[axis] + o[axis] - line) < 1})
        p, q = edges
        gap = max(abs(p[k][0] - q[k][0]) for k in p) if set(p) == set(q) else 1e9
        check("unión %s-%s sin escalón" % (one, two), len(p) == 121 and gap < 1, "peor diferencia: %.2f cm" % gap)
        road = [k for k in p if p[k][1] < 0.45]
        check("unión %s-%s: el camino sigue" % (one, two), len(road) > 3 and all(q[k][1] < 0.55 for k in road), "%d vértices de camino" % len(road))
    verify_bridges(land)
    modes = {n: {c.get_editor_property("shadow_cache_invalidation_behavior") for c in tiles[n].get_components_by_class(unreal.InstancedStaticMeshComponent) if any(k in c.static_mesh.get_name() for k in ("Tree", "Bush"))} for n in ("puente", "sin_puente")}
    kinds = unreal.ShadowCacheInvalidationBehavior
    check("MovingShadows: sombras fijas o con viento", modes == {"puente": {kinds.RIGID}, "sin_puente": {kinds.AUTO}})
    wet = [sum(z < -60 for z in land[k].z) for k in "abc"]
    check("cada casilla con sus propios ríos", wet[0] > 100 and wet[1] > 100 and not wet[2], str(wet))
    out, near = 0, 0
    for a in tiles.values():
        o = a.get_actor_location()
        for comp in a.get_components_by_class(unreal.InstancedStaticMeshComponent):
            for i in range(comp.get_instance_count()):
                p = comp.get_instance_transform(i, True).translation - o
                out += max(abs(p.x), abs(p.y)) > 3010
                near += a == tiles["a"] and p.x > 2900
    check("ninguna pieza fuera de su casilla", out == 0, str(out))
    check("la vegetación llega hasta la unión", near > 50, "%d piezas en el último metro" % near)


def tick(_):
    try:
        if state["phase"] == "spawn":
            spawn()
            state.update(phase="generate", t=time.time())
        elif time.time() - state["t"] > 3 and all(pcg(a).generated for a in tiles.values()):
            verify()
            finish()
        elif time.time() - state["t"] > TIMEOUT:
            check("generación terminada", False)
            finish()
    except Exception:
        check("excepción", False, traceback.format_exc())
        finish()


state["handle"] = unreal.register_slate_post_tick_callback(tick)
