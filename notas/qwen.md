# La rama `qwen`: qué hace Qwen4 cuando no trabaja Claude (28-12-2026)
**Reparto.** `main`: la física, los ajustes, los exámenes y las decisiones (Claude). `qwen`: traducir el prototipo a WGSL y Rust, pieza a pieza (Qwen4, solo). Carpeta aparte, `Proyectos/tunel-viento-qwen`, del mismo repositorio.
**Por qué traducir y no investigar.** Al traducir hay una verdad con la que comparar: el prototipo. Con la física no la hay, y lo fácil sería ajustar números hasta aprobar, justo lo que la ficha prohíbe.
## Usarlo
- Arrancar: `.\fondo tunel-viento-qwen --hasta 21:30` desde `Claude/modo-a-fondo` (de 22:00 a 7:00, con `--sin-horario`). Parar: `.\fondo parar`. Solo cabe una idea de Qwen4 en la gráfica.
- Repasar: `python herramientas/revisa_qwen.py`; traer lo bueno, `--trae sa.wgsl`. No se fusiona la rama: se cogen piezas sueltas, después de leerlas al lado del original.
- Si `main` cambia el prototipo o el árbitro: `python herramientas/revisa_qwen.py --al-dia`. Las traducciones que dependan de ella volverán a suspender, que es lo que se quiere.
## Contra el amaño, por mecanismo y no por consejo
1. **Datos al azar en cada pase** (`arbitro/dif.py`): una simulación pequeña con pieza, ángulo, posición y paso al azar, todo movido un 2 % y con casos raros. No hay valor que aprenderse.
2. **La tolerancia no se elige:** es lo que cambia el propio prototipo al mover sus entradas en el último decimal. Una traducción perfecta aprobó 952 de 952 exámenes, y no hacer nada suspende siempre.
3. **Auditoría** (`arbitro/comprobar.py`): todo número de 4 cifras o más tiene que estar en el prototipo; nada de archivos ajenos ni de leer el entorno o el disco desde Rust.
4. **No puede escribir** en el árbitro, los tests, el prototipo, `main` ni el historial de git (comprobado en su jaula). Puede leerlos, y por eso el examen no guarda secretos.
5. **El juez final es el árbitro de `main`**, con datos nuevos, y una lectura de Claude.
6. Las normas (`TASK.md`, en su rama) le dicen qué hacer cuando no sale: apuntarlo en `notes/stuck.md` y seguir. Lo que le parezca un fallo del prototipo, a `notes/doubts.md`, sin arreglarlo.
## Lo que esto no garantiza
- Que las piezas encajen entre sí: cada una se examina suelta. Unirlas en Rust es de Claude.
- Que el prototipo esté bien: una traducción exacta copia también sus fallos.
- **Sin probar con el modelo encendido.** El alerón que hizo solo otro modelo local (GPT-OSS 20B) salió mal; Qwen4 no se ha medido en una tarea larga como esta. Mirar las primeras piezas antes de dejarle varias noches.

## Celdas tapadas (28-12-2026)
Con mallas anidadas, casi todas las celdas de pared de la gruesa quedan tapadas por la fina, y `suaviza_pared` dividía ahí entre cero. Warp y la gráfica no tratan igual ese resultado, y por eso la traducción fiel de Qwen4 suspendía. Ahora esas celdas dan cero. El aire y las celdas activas salen idénticos bit a bit, así que ningún resultado anterior cambia. En el examen, 7 de cada 8 escenas de ala se descartaban por esto; ahora ninguna.
