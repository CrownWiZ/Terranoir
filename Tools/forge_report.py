"""Informe de rendimiento del nivel abierto. Solo lee: no cambia ni guarda ningún asset.

Uso: abrir el nivel y elegir Tools > Execute Python Script > Tools/forge_report.py.
Escribe docs/informe_<nivel>.md. No mide FPS: señala dónde mirar antes de medir."""
import os
import unreal

# Umbrales orientativos, pensados para 60 FPS a 1080p en una RTX 4060 Laptop
MAX_TRIANGLES_WITHOUT_LOD = 500000  # suma de una malla en todo el nivel
MAX_COLLIDING_INSTANCES = 2000
MAX_MATERIALS = 2
MAX_TERRAIN_TRIANGLES = 200000  # por terreno


def moves(material):
    """El material desplaza vértices (viento), lo que obliga a rehacer sus sombras."""
    base = material.get_base_material() if material else None
    return bool(base and unreal.MaterialEditingLibrary.get_material_property_input_node(base, unreal.MaterialProperty.MP_WORLD_POSITION_OFFSET))


def collect():
    meshes, terrains = {}, []
    tools = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
    for actor in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors():
        for c in actor.get_components_by_class(unreal.DynamicMeshComponent):
            terrains.append((actor.get_actor_label(), c.get_dynamic_mesh().get_triangle_count()))
        for c in actor.get_components_by_class(unreal.StaticMeshComponent):
            mesh = c.static_mesh
            if not mesh or mesh.get_path_name().startswith("/Engine/EditorMeshes/"):  # iconos del editor, como el de la cámara
                continue
            count = c.get_instance_count() if isinstance(c, unreal.InstancedStaticMeshComponent) else 1
            m = meshes.setdefault(mesh.get_name(), {
                "instances": 0, "groups": 0, "colliding": 0, "live_shadows": 0, "shadows": False, "triangles": mesh.get_num_triangles(0), "lods": mesh.get_num_lods(),
                "nanite": tools.get_nanite_settings(mesh).enabled, "materials": len(set(c.get_materials())), "solid": tools.get_simple_collision_count(mesh) + tools.get_convex_collision_count(mesh) > 0
                or mesh.get_editor_property("body_setup").get_editor_property("collision_trace_flag") == unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE})
            m["instances"] += count
            m["groups"] += 1
            m["shadows"] |= c.get_editor_property("cast_shadow")
            if c.get_collision_enabled() != unreal.CollisionEnabled.NO_COLLISION:
                m["colliding"] += count
            fixed = (unreal.ShadowCacheInvalidationBehavior.RIGID, unreal.ShadowCacheInvalidationBehavior.STATIC)
            if c.get_editor_property("cast_shadow") and c.get_editor_property("shadow_cache_invalidation_behavior") not in fixed and any(moves(x) for x in c.get_materials()):
                m["live_shadows"] += count
    return meshes, terrains


def number(n):
    return "{:,}".format(n).replace(",", ".")


def review(meshes, terrains):
    """Lista de (gravedad, problema, qué revisar)."""
    found = []
    for name, m in sorted(meshes.items(), key=lambda item: -item[1]["instances"] * item[1]["triangles"]):
        total = m["instances"] * m["triangles"]
        if m["live_shadows"]:
            found.append(("Alta", "`%s`: %s piezas con viento rehacen su sombra en cada fotograma" % (name, number(m["live_shadows"])), "Desmarcar `MovingShadows` en Forge, o quitarles la sombra."))
        if total > MAX_TRIANGLES_WITHOUT_LOD and m["lods"] == 1 and not m["nanite"]:
            found.append(("Media", "`%s`: %s triángulos sin LODs ni Nanite" % (name, number(total)), "Crear LODs, bajar `Density` o separar más las piezas."))
        if m["colliding"] > MAX_COLLIDING_INSTANCES and m["solid"]:
            found.append(("Media", "`%s`: %s piezas con colisión" % (name, number(m["colliding"])), "Dejar la colisión solo donde el jugador la note."))
        if m["materials"] > MAX_MATERIALS:
            found.append(("Baja", "`%s`: %d materiales" % (name, m["materials"]), "Unir materiales: cada uno añade una llamada de dibujo por grupo."))
        if m["colliding"] and not m["solid"]:
            found.append(("Baja", "`%s`: colisión activada, pero la malla no tiene forma de colisión" % name, "El personaje la atraviesa. Añadir una forma simple si debe ser sólida; si no, desactivarla."))
    for label, triangles in terrains:
        if triangles > MAX_TERRAIN_TRIANGLES:
            found.append(("Media", "Terreno de `%s`: %s triángulos" % (label, number(triangles)), "Reducir el tamaño de la zona."))
    return sorted(found, key=lambda f: ("Alta", "Media", "Baja").index(f[0]))


def write(level, meshes, terrains, found):
    yes = lambda value: "Sí" if value else "No"
    props = sum(m["instances"] * m["triangles"] for m in meshes.values())
    out = ["# Informe de rendimiento: %s" % level, "", "Generado con `Tools/forge_report.py`. Cuenta lo que hay en el nivel; no mide FPS.", "", "## Resumen", "", "| Dato | Valor |", "|---|---|",
           "| Piezas | %s |" % number(sum(m["instances"] for m in meshes.values())), "| Mallas distintas | %d |" % len(meshes), "| Grupos de dibujo | %d |" % sum(m["groups"] for m in meshes.values()),
           "| Triángulos de las piezas | %s |" % number(props), "| Triángulos del terreno | %s |" % number(sum(t for _, t in terrains)), "", "## Qué revisar", ""]
    out += (["| Gravedad | Problema | Qué hacer |", "|---|---|---|"] + ["| %s | %s | %s |" % f for f in found]) if found else ["Nada supera los umbrales."]
    out += ["", "## Detalle por malla", "", "| Malla | Piezas | Triángulos por pieza | Total | LODs | Nanite | Materiales | Sombra | Colisión |", "|---|--:|--:|--:|--:|---|--:|---|---|"]
    for name, m in sorted(meshes.items(), key=lambda item: -item[1]["instances"] * item[1]["triangles"]):
        shadow = "Con viento" if m["live_shadows"] else yes(m["shadows"])
        collision = "Sin forma" if m["colliding"] and not m["solid"] else yes(m["colliding"])
        out.append("| `%s` | %s | %s | %s | %d | %s | %d | %s | %s |" % (name, number(m["instances"]), number(m["triangles"]), number(m["instances"] * m["triangles"]), m["lods"], yes(m["nanite"]), m["materials"], shadow, collision))
    out += ["", "Umbrales: %s triángulos por malla sin LODs, %s piezas con colisión, %d materiales por malla y %s triángulos por terreno. Se cambian al principio del script." % (number(MAX_TRIANGLES_WITHOUT_LOD), number(MAX_COLLIDING_INSTANCES), MAX_MATERIALS, number(MAX_TERRAIN_TRIANGLES)), ""]
    path = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()), "docs", "informe_%s.md" % level)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(out))
    return path


def main():
    meshes, terrains = collect()
    found = review(meshes, terrains)
    level = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world().get_name()
    path = write(level, meshes, terrains, found)
    for f in found:
        unreal.log("FORGE INFORME [%s] %s. %s" % f)
    unreal.log("FORGE INFORME %d avisos. Escrito en %s" % (len(found), path))
    return meshes, terrains, found


if __name__ == "__main__":
    main()
