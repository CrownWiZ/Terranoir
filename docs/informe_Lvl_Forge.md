# Informe de rendimiento: Lvl_Forge

Generado con `Tools/forge_report.py`. Cuenta lo que hay en el nivel; no mide FPS.

## Resumen

| Dato | Valor |
|---|---|
| Piezas | 12.438 |
| Mallas distintas | 13 |
| Grupos de dibujo | 14 |
| Triángulos de las piezas | 2.555.700 |
| Triángulos del terreno | 44.896 |

## Qué revisar

| Gravedad | Problema | Qué hacer |
|---|---|---|
| Media | `SM_Forge_Grass_A`: 980.480 triángulos sin LODs ni Nanite | Crear LODs, bajar `Density` o separar más las piezas. |
| Media | `SM_Forge_Grass_B`: 532.840 triángulos sin LODs ni Nanite | Crear LODs, bajar `Density` o separar más las piezas. |

## Detalle por malla

| Malla | Piezas | Triángulos por pieza | Total | LODs | Nanite | Materiales | Sombra | Colisión |
|---|--:|--:|--:|--:|---|--:|---|---|
| `SM_Forge_Grass_A` | 6.128 | 160 | 980.480 | 1 | No | 1 | No | No |
| `SM_Forge_Grass_B` | 4.844 | 110 | 532.840 | 1 | No | 1 | No | No |
| `SM_Forge_Flowers` | 1.180 | 258 | 304.440 | 1 | No | 1 | No | No |
| `SM_Env_Bush_Large_Round` | 42 | 4.966 | 208.572 | 1 | No | 1 | Sí | No |
| `SM_Env_Bush_Small_Flowered` | 73 | 2.456 | 179.288 | 1 | No | 1 | Sí | No |
| `SM_Env_Tree_Medium_Oak_Green` | 9 | 16.232 | 146.088 | 1 | No | 2 | Sí | No |
| `SM_Env_Tree_Medium_Oak_Dark_Green` | 6 | 16.232 | 97.392 | 1 | No | 2 | Sí | No |
| `SM_Env_Tree_Small_Birch_Thin_Green` | 18 | 3.392 | 61.056 | 1 | No | 2 | Sí | No |
| `SM_Env_Rock_Flat` | 19 | 768 | 14.592 | 1 | No | 1 | Sí | No |
| `SM_Env_Rock_Small_Flat` | 69 | 192 | 13.248 | 1 | No | 1 | Sí | No |
| `SM_Env_Rock_Small` | 14 | 768 | 10.752 | 1 | No | 1 | Sí | No |
| `SM_Env_Rock_Medium_Round` | 26 | 192 | 4.992 | 1 | No | 1 | Sí | No |
| `SM_Env_Fence_Medium_Wood` | 10 | 196 | 1.960 | 1 | No | 1 | Sí | No |

Umbrales: 500.000 triángulos por malla sin LODs, 2.000 piezas con colisión, 2 materiales por malla y 200.000 triángulos por terreno. Se cambian al principio del script.
