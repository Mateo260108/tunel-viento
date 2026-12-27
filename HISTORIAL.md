# Iteración 1 · Referencias y límites fijados
**Hecho:**
- Encontrado el ensayo del 4412 a su Reynolds: NACA TN 1945 (Re = 0,7 y 1,0 millones). Leídas sustentación, máximo y resistencia. Tabla, dudas y porqués en `notas/criterios.md`.
- Los 26 casos de la ficha, con su límite, en `banco/criterios.py`; `banco/nota.py` los corrige.
- **Cambia el tamaño del problema:** contra este ensayo, el prototipo falla por +27 % a 4 grados y +37 % a 8, no por +14 y +11 %.
- Leídos para el diseño: fieldcraft (`sa.rs`, `sa_law.rs`) y Ponsin y Lozano 2025 (arXiv 2506.03905), con la pared que desliza deducida de la tensión.
**Siguiente:**
1. `notas/capa-limite.md`: el diseño de Spalart-Allmaras con esa pared. Archivos: `prototipo/lbm.py` (`paso`, `enlaces`), `prototipo/anidado.py`, `notas/prototipo/tunel.md` («Lo aprendido»).
2. Encargos a Qwen4 con sus tests en el procesador: fuentes del modelo, transporte, ley de pared, distancia a la pared.
**Preguntas para el usuario:**
- La sustentación se compara ahora con un ensayo a Re = 800 000, donde el 4412 sustenta un 11 % menos a 4 grados y un 19 % menos a 8 que en la recta de Abbott que se usaba. Es la regla que estaba escrita y se mantiene, pero hace más difícil el punto 1:
  XFOIL y NeuralFoil también suspenderían contra él. Si prefieres otra referencia, dilo.

