# Rust y wgpu
## fieldcraft, según su documentación (27-12-2026, rama `develop`; el código no se ha leído todavía)
- MIT o Apache-2.0 (menos los iconos, que tienen licencia aparte). 26 módulos; los nuestros serían `lbm`, `lbm-gpu` y `gpu`. wgpu 30.
- D3Q19 con las poblaciones guardadas como f - w, igual que aquí. Choques: TRT, regularizado, MRT e híbrido recursivo. Paso AA (un solo búfer, 152 B por celda) o A-B (304 B). Sin números de 16 bits.
- **No tiene mallas anidadas** («One uniform grid: no local refinement»), ni ley de pared sobre la superficie exacta que valide: sus intentos figuran como «Void» y «Not reproduced». Paredes en escalera por defecto; Bouzidi opcional.
- Tiene Spalart-Allmaras (`crates/lbm/src/sa_law.rs`, `sa_layer.rs`) y buenos tests: Poiseuille, Couette, Taylor-Green.
## Decisión
**Núcleo propio, traducido de `prototipo/`, y no partir de fieldcraft.** Lo que nos distingue (bandas anidadas y pared exacta) es justo lo que no tiene, y su paso AA complica las dos cosas. De él se toman, citándolo: cómo reparte los búferes,
los tests de Couette, Poiseuille y Taylor-Green y, si hace falta, el paso AA. Antes de escribir el núcleo, leer `crates/lbm-gpu/src/lbm.wgsl` y `native.rs`.

**Rehacer la instalación:** `rustup-init` de static.rust-lang.org con `RUSTUP_HOME` y `CARGO_HOME` en `.rust/`, `--no-modify-path`, perfil mínimo.
**Memoria:** Enlace máximo por búfer: 1 GB en la Intel y 2 GB en la NVIDIA, así que una malla grande
  va repartida en varios.
**Geometría** (`rust/arbol`, encargo `encargos/arbol.md`): punto más cercano, rayo y dentro o fuera, en 64 bits. Warp, en 32, da de más la distancia en triángulos muy alargados: hasta 0,16 mm en el cilindro de 30 mm (el 5 % de los puntos pasa de 0,002 mm) y 0,01 mm en el ala. Al comparar con el prototipo, contar con ello. Las vueltas usan el dipolo a partir de 6 radios: con 3, 0,023-0,025 de error en una esfera de 80.000 caras; con 6, 0,006 (medido por Qwen4; lo de 3, repetido por Claude).
