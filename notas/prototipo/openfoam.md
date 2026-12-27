# OpenFOAM para la cifra definitiva del alerón (pedido por Mateo el 25-12-2026)
**Por qué.** Nuestro túnel no aprueba el examen de cantos romos y labios (`notas/canto.md`), y casi todas las piezas del alerón acaban en un canto de 1 mm. Mateo ha autorizado descargar OpenFOAM para medir el alerón si de verdad es mejor. El nuestro se queda para el botón «Medir el aire» del taller, que contesta en 3 minutos.
**Intocable:** la forma sigue saliendo solo de Sculta. OpenFOAM únicamente mide los GLB.
**Descarga autorizada:** `OpenFOAM-v2606-windows-mingw.exe`, 203 083 004 bytes, enlazado desde openfoam.com y alojado en SourceForge. Huella MD5 publicada por SourceForge: `9837e8f0c61a2996980aa2235190114a`. Vive en `openfoam/`, fuera del repositorio.
## Criterio, fijado el 25-12-2026 antes de instalarlo
Es el mismo examen que pasó nuestro túnel, con los mismos límites, y con el mismo tipo de malla que llevaría el alerón (`snappyHexMesh`, funciones de pared, k-omega SST): un examen con una malla más cuidada que la del alerón no diría nada del alerón. Reynolds 800 000. Dos finuras de celda en la superficie: 1/128 de la cuerda (plano principal) y 1/64 (aletas), con las aristas un nivel más finas.
| Prueba | Límite | El nuestro |
|---|---|---|
| 1. NACA 4412 a -4 y 0 grados | ±0,08 de sustentación | aprueba |
| 2. NACA 4412 a 4 y 8 grados | ±10 % | suspende |
| 3. NACA 0024 a 0 grados | ±0,02 | aprueba |
| 4. Efecto suelo a 0,8 y 0,42 cuerdas | ±10 % del ideal | aprueba |
| 5. Labio Gurney del 1 y el 2 % a 1, 5 y 9 grados | aumento medio ±25 % del ensayo | suspende |
| 6. Canto romo del 0,25 % | cambia ≤ 0,04 frente al filo en cada ángulo | según la regla |
| 7. Desprendimiento del 4412 | la sustentación deja de subir antes de 20 grados y su máximo no pasa de 1,8 (el real, 1,5) | suspende |

La resistencia se publica sin nota, como en el nuestro: los ensayos dan 0,006-0,011 con el aire pegado. La esfera y el cilindro no se repiten: son para piezas sueltas y para la bicicleta, que se quedan como están.
- **Sustituye al nuestro en el alerón** si aprueba de la 1 a la 6 con 1/128, y de la 1 a la 3, la 5 y la 6 con 1/64. La 7 no es condición: si suspende, se dice.
- **Si falla alguna**, se admite corregir errores de montaje demostrables (malla mal hecha, condición de contorno mal puesta, cálculo sin converger), nunca probar modelos o constantes hasta que salga. Si aun así falla, se queda el nuestro con su horquilla.
- Un caso vale si la sustentación de las últimas 200 iteraciones varía menos de un 1 %, o de 0,005 si es casi nula.
## Resultado
(pendiente)
