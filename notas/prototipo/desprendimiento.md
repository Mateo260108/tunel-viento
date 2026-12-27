# ¿Se despegaría el aire de alguna aleta en la realidad?
El túnel no ve desprendimientos (`notas/tunel-comparacion.md`): da carga aunque el aire real ya se hubiera despegado. Aquí se comprueba aparte, con las presiones que el propio túnel mide sobre cada pieza.
**Para qué le sirve a Mateo:** dice si la carga publicada del alerón es creíble o si alguna aleta está pidiendo más de lo que el aire aguanta, y cuál.
## Método
`tunel/desprende.py`: corta el alerón en planos paralelos al viento; en cada pieza toma la presión del túnel desde el punto de remanso hasta el borde de salida y calcula la capa límite: laminar (Thwaites) hasta la transición (Michel, o el despegue laminar) y turbulenta después (arrastre de Head, relaciones de Cebeci y Bradshaw, roce de Ludwieg y Tillmann). El aire se despega donde el factor de forma llega a H = 2,4 (el intervalo habitual es 1,8-2,4; cerca del despegue crece tan deprisa que da casi igual).
## Criterio, fijado el 25-12-2026 antes de programarlo
**Examen del método**, en la NACA 4412 a Re = 800 000 con las presiones del túnel (60 celdas), que es lo que usará en el alerón:
1. A 4 y 8 grados (el perfil real va pegado) no puede despegar antes del 85 % de la cuerda.
2. Hacia los 14-16 grados el perfil real llega a su máximo con el despegue cerca del 80 % de la cuerda (estudio de la RAE, «a un 20 % del borde de salida»). El método debe pasar por el 80 % entre 10 y 18 grados.
3. A 20 grados debe despegar antes del 70 %.

Si falla uno, no se usa para juzgar el alerón y se dice. No se retoca H ni ninguna constante para aprobar.
**Lectura en el alerón**, por pieza y corte: *pegada* si llega al 90 % de la cuerda; *al límite* entre el 70 y el 90 %; *despegada* antes del 70 %. Se publica qué parte de la carga del alerón sale de cortes despegados.
**Robustez:** las dos finuras (3,5 y 2,5 mm) deben coincidir en el veredicto de cada grupo de piezas; donde no coincidan se publica «no se sabe».
**Lo que no ve:** es un cálculo por rebanadas. No cuenta el flujo a lo ancho de la aleta, los torbellinos de las puntas (que suelen mantener el aire pegado) ni la estela de la pieza de delante (que lo empeora). Es un indicio, no una medida.
## Resultado (25-12-2026)
**El método aprueba su examen, y el alerón, el suyo: el aire iría pegado en casi todo.**
| NACA 4412, grados | 4 | 8 | 10 | 14 | 16 | 18 | 20 |
|---|---|---|---|---|---|---|---|
| Despega al (% de la cuerda) | llega al final | 97 | 95 | 86 | 80 | 74 | 68 |

- Las tres condiciones: pegado a 4 y 8 grados ✔; pasa por el 80 % a 15,9 grados, dentro de 10-18 ✔ (el perfil real llega a su máximo hacia los 14-16); despegado antes del 70 % a 20 ✔. Presiones del túnel con 60 celdas y U = 0,07 (`desprende.py examen --U 0.07`). Antes de poder pasarlo hubo que arreglar un fallo del programa: leía las presiones sin haberlas promediado.
- **Alerón, dos mallas con U = 0,1 y la regla de la esquina** (`notas/pared.md`). La regla de robustez se cumple: las dos dan «pegada» en los cuatro grupos.
| Carga que sale de cortes pegados, % | 2,5 mm | 3,5 mm | 2,5 mm, aire revuelto | 3,5 mm, aire revuelto |
|---|---|---|---|---|
| Plano principal | 98 | 100 | 96 | 100 |
| Segundo plano | 100 | 100 | **91** | 100 |
| Aletas | 98 | 100 | 98 | 100 |
| Cascada | 99 | 100 | 96 | 100 |
| **Todo** | **98** | **100** | 96 | 100 |

- El punto más delicado es el segundo plano junto al centro (y = 312 mm): con el aire ya revuelto (`--turbulenta`) y la malla fina se despegaría al 31 % de la cuerda, y ese corte es el 9 % de la carga del grupo. Con U = 0,07 y sin la regla ya apuntaba al mismo sitio (y = 312-338).
- El corte de la aleta 1 en y = 738, que con 2,5 mm sale despegado al 2 %, es una lectura suelta: en el corte vecino (y = 712) va pegado, y con 3,5 mm también. Se deja contado en contra.
- Sigue siendo un cálculo por rebanadas: indicio, no medida.
