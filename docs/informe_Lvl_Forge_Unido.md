# Informe de rendimiento: Lvl_Forge_Unido

Generado con `Tools/forge_report.py`. Cuenta lo que hay en el nivel; no mide FPS.

## Resumen

| Dato | Valor |
|---|---|
| Piezas | 24.653 |
| Mallas distintas | 17 |
| Grupos de dibujo | 53 |
| Triángulos de las piezas | 5.090.778 |
| Triángulos del terreno | 86.400 |

## Qué revisar

| Gravedad | Problema | Qué hacer |
|---|---|---|
| Media | `SM_Forge_Grass_A`: 1.920.480 triángulos sin LODs ni Nanite | Crear LODs, bajar `Density` o separar más las piezas. |
| Media | `SM_Forge_Grass_B`: 1.024.870 triángulos sin LODs ni Nanite | Crear LODs, bajar `Density` o separar más las piezas. |
| Media | `SM_Forge_Flowers`: 592.884 triángulos sin LODs ni Nanite | Crear LODs, bajar `Density` o separar más las piezas. |

## Detalle por malla

| Malla | Piezas | Triángulos por pieza | Total | LODs | Nanite | Materiales | Sombra | Colisión |
|---|--:|--:|--:|--:|---|--:|---|---|
| `SM_Forge_Grass_A` | 12.003 | 160 | 1.920.480 | 1 | No | 1 | No | No |
| `SM_Forge_Grass_B` | 9.317 | 110 | 1.024.870 | 1 | No | 1 | No | No |
| `SM_Forge_Flowers` | 2.298 | 258 | 592.884 | 1 | No | 1 | No | No |
| `SM_Env_Bush_Large_Round` | 74 | 4.966 | 367.484 | 1 | No | 1 | Sí | No |
| `SM_Env_Tree_Medium_Oak_Green` | 21 | 16.232 | 340.872 | 1 | No | 2 | Sí | No |
| `SM_Env_Bush_Small_Flowered` | 133 | 2.456 | 326.648 | 1 | No | 1 | Sí | No |
| `SM_Env_Tree_Medium_Oak_Dark_Green` | 15 | 16.232 | 243.480 | 1 | No | 2 | Sí | No |
| `SM_Env_Tree_Small_Birch_Thin_Green` | 22 | 3.392 | 74.624 | 1 | No | 2 | Sí | No |
| `SM_Env_Rock_Small_Flat` | 350 | 192 | 67.200 | 1 | No | 1 | Sí | No |
| `SM_Env_Rock_Flat` | 71 | 768 | 54.528 | 1 | No | 1 | Sí | No |
| `SM_Env_Rock_Small` | 61 | 768 | 46.848 | 1 | No | 1 | Sí | No |
| `SM_Env_Fence_Medium_Wood` | 70 | 196 | 13.720 | 1 | No | 1 | Sí | No |
| `SM_Env_Rock_Medium_Round` | 65 | 192 | 12.480 | 1 | No | 1 | Sí | No |
| `SM_Forge_Bridge_Deck` | 43 | 48 | 2.064 | 1 | No | 1 | Sí | Sí |
| `SM_Forge_Bridge_Rail` | 86 | 24 | 2.064 | 1 | No | 1 | Sí | Sí |
| `SM_Forge_Bridge_Post` | 22 | 24 | 528 | 1 | No | 1 | Sí | Sí |
| `Plane` | 2 | 2 | 4 | 1 | No | 1 | No | No |

Umbrales: 500.000 triángulos por malla sin LODs, 2.000 piezas con colisión, 2 materiales por malla y 200.000 triángulos por terreno. Se cambian al principio del script.
