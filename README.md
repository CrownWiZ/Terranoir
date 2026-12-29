<div align="center">

![Terranoir](docs/img/portada.jpg)

![Unreal Engine](https://img.shields.io/badge/Unreal_Engine-5.9-0E1128?style=for-the-badge&logo=unrealengine&logoColor=white)
![PCG](https://img.shields.io/badge/PCG-Procedural-2E8B57?style=for-the-badge)
![Python](https://img.shields.io/badge/Python-Editor-3776AB?style=for-the-badge&logo=python&logoColor=white)
![Rendimiento](https://img.shields.io/badge/1080p-60_FPS-F28C28?style=for-the-badge)

**Un actor, un panel de controles y un entorno completo: montañas, ríos, caminos, puentes y bosque.**

[Qué hace](#-qué-hace) · [Pruébalo](#-pruébalo) · [Galería](#-galería) · [Cómo funciona](#-cómo-funciona) · [Rendimiento](#-rendimiento) · [Uso y créditos](#-uso-y-créditos)

</div>

> [!IMPORTANT]
> **Este repositorio es una muestra de portfolio.** Lo publico solo para enseñar mis habilidades como Technical Artist. Puedes descargarlo y probarlo, pero no es un producto, no tiene soporte y no se permite redistribuirlo ni venderlo.
> Los packs de arte de terceros **no están incluidos**, así que al descargarlo faltarán árboles, rocas, vallas, el filtro de dibujo y el personaje. El suelo y el puente usan texturas propias más sencillas.

---

## 🌿 Qué hace

**Forge** es una herramienta para artistas. Se arrastra `BP_Forge` al nivel y se ajusta desde el panel de detalles, sin abrir ningún grafo.

| | |
|---|---|
| 🎨 **Cuatro ambientes** | Bosque, otoño, cerezos y noche con un solo control |
| 🧩 **Terrenos que encajan** | Se marcan los lados conectables, y colinas, caminos y ríos continúan en el terreno vecino |
| 🛤️ **Caminos y ríos** | Dibujados a mano, automáticos o por partes: inicio, curvatura y final |
| 🌉 **Puentes automáticos** | Donde un río corta un camino aparece un puente que sigue su curva |
| 🎲 **Resultado repetible** | La misma semilla y los mismos ajustes dan el mismo entorno |
| ⚡ **Respuesta inmediata** | Se regenera solo al cambiar un ajuste, en unos 2 segundos por terreno |

<div align="center">

![Cambio de ambiente](docs/img/ambientes.gif)

*El mismo terreno, cambiando solo el ambiente*

</div>

## 🚀 Pruébalo

**[⬇️ Descargar Terranoir v1.0](https://github.com/CrownWiZ/Terranoir/releases/latest)** · necesita Unreal Engine 5.9

1. Descarga `Terranoir-v1.0.zip` y descomprímelo. No uses «Source code»: no trae los assets.
2. Abre `Terranoir.uproject`. La primera vez tarda, y Unreal avisará de que faltan archivos: son los packs de terceros.
3. Selecciona el actor `Forge` y cambia `Seed`, `HillHeight`, `RiverCount` o `PathCount`. `Lvl_Forge_Unido` tiene los terrenos unidos y el puente.

<details>
<summary><b>Así se ve la descarga, sin los packs</b></summary>
<br>

![](docs/img/demo_sin_packs.jpg)

</details>

## 📷 Galería

| Puente automático | Cruzándolo en juego |
|:---:|:---:|
| ![](docs/img/puente_rio.jpg) | ![](docs/img/puente_jugando.jpg) |
| **Tres terrenos unidos** | **Un camino que pasa de un terreno a otro** |
| ![](docs/img/unido_planta.jpg) | ![](docs/img/unido_camino.jpg) |
| **Río con islas** | **Varios caminos y ríos** |
| ![](docs/img/rio_islas.jpg) | ![](docs/img/varios_caminos_y_rios.jpg) |

<details>
<summary><b>De dónde partió: el primer prototipo</b></summary>
<br>

| Primer prototipo | Resultado |
|:---:|:---:|
| ![](docs/img/fase2_bosque.jpg) | ![](docs/img/rio.jpg) |

</details>

## 🔧 Cómo funciona

![Flujo de Forge: los controles y los trazados a mano alimentan el grafo, que genera el terreno, la vegetación, los ríos y los puentes](docs/img/flujo.svg)

| Pieza | Función |
|---|---|
| `Content/Forge/BP_Forge` | Actor con todos los controles |
| `Content/Forge/PCG_Forge` | Relieve, reparto de piezas, caminos, ríos y puentes |
| `Tools/forge_grass.py` | Crea por código la hierba, las flores, las piezas del puente y los materiales |
| `Tools/forge_test*.py` | 89 comprobaciones automáticas: semilla, apoyos, uniones, puentes y colisión |
| `Tools/forge_report.py` | Informe de solo lectura: piezas, triángulos, sombras y colisiones, con qué revisar ([ejemplo](docs/informe_Lvl_Forge_Unido.md)) |

**Un problema interesante: unir terrenos sin escalón.** Cerca de un lado conectado, la altura deja de depender de cada terreno y pasa a depender solo de la posición en el mundo. Así los dos vecinos calculan lo mismo sin comunicarse. La mayor diferencia medida en una unión es de 0,5 cm.

## 📈 Rendimiento

Tres terrenos unidos a 1080p en una RTX 4060 Laptop, con vista fija y en modo juego desde el editor:

| Paso | Fotograma | FPS |
|---|:---:|:---:|
| Punto de partida | 34 ms | 29 |
| Sombras de la vegetación en caché | 24 ms | 41 |
| Resolución interna al 75 % con TSR | **15 ms** | **65** |

El viento de los árboles invalidaba sus sombras virtuales en cada fotograma. Aislé la causa comparando variantes del mismo nivel, y fijar esas sombras bajó su coste de 12,6 a 2,2 ms. El control `MovingShadows` devuelve el movimiento cuando importa más que el rendimiento.

## 📄 Uso y créditos

- **© CrownWiZ. Todos los derechos reservados.** Puedes ver el contenido y probarlo para valorar mi trabajo; para cualquier otro uso, pregúntame antes.
- **Arte de terceros, visible en las capturas y no incluido aquí.** Pertenece a sus autores:
  - Vegetación, rocas y vallas: *Stylized Forest*, de [SilverSet Studios](https://www.fab.com/sellers/SilverSet%20Studios).
  - Filtro de dibujo: [*Stylized Toon Shader*](https://www.fab.com/listings/150bf056-1900-4ca0-8e75-e615ab354023), de Paraminder Dhiman.
- **Personaje:** plantilla Third Person de Epic Games, tampoco incluida.
- Unreal Engine es una marca de Epic Games. Este proyecto no está afiliado a Epic Games.
