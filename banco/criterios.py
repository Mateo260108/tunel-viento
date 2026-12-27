"""Los casos del examen y sus límites. Se fijaron antes de medir (notas/criterios.md): no se cambian para que un caso salga."""


def _c(id, punto, tipo, valor=None, margen=None, **k):
    return dict(id=id, punto=punto, tipo=tipo, **({} if valor is None else dict(valor=valor, margen=margen)), **k)


CRITERIOS = [
    # 1. Capa límite. Sustentación del 4412 a Re = 800 000: NACA TN 1945, figura 12(a), liso, entre Re = 0,7 y 1,0 millones
    _c("4412 a -4: sustentación", 1, "abs", 0.01, 0.05),
    _c("4412 a 0: sustentación", 1, "abs", 0.37, 0.05),
    _c("4412 a 4: sustentación", 1, "rel", 0.74, 0.05),
    _c("4412 a 8: sustentación", 1, "rel", 1.01, 0.05),
    _c("4412: sustentación máxima", 1, "rango", min=1.35, max=1.65),
    _c("4412: ángulo del máximo", 1, "rango", min=12, max=18),
    _c("Cilindro a Re 22 000: resistencia", 1, "rel", 1.2, 0.15),
    _c("Esfera a Re 100: resistencia", 1, "rel", 1.0917, 0.05),
    _c("0024 a 0: sustentación", 1, "abs", 0.0, 0.02),
    _c("Suelo a 0,8 cuerdas: carga frente a ideal", 1, "rel", 1.0, 0.10),
    _c("Suelo a 0,42 cuerdas: carga frente a ideal", 1, "rel", 1.0, 0.10),
    # 3. Detalles menores que una celda. Storms y Jang: aumento medio a 1, 5 y 9 grados
    _c("Labio del 1 %: aumento medio", 3, "rel", 0.3713, 0.15),
    _c("Labio del 2 %: aumento medio", 3, "rel", 0.5307, 0.15),
    _c("Canto romo a 1: cambio", 3, "abs", 0.0, 0.04),
    _c("Canto romo a 5: cambio", 3, "abs", 0.0, 0.04),
    _c("Canto romo a 9: cambio", 3, "abs", 0.0, 0.04),
    _c("Cilindro de 2 mm: resistencia", 3, "rel", 1.0, 0.25),
    _c("Segundos por posición, el peor de estos casos", 3, "max", max=300),
    # 4. Transición: NeuralFoil 0.4.6 (xxxlarge). Resistencia: NACA TN 1945, figura 12(c), liso
    _c("4412 a 0: transición arriba", 4, "abs", 0.646, 0.10),
    _c("4412 a 4: transición arriba", 4, "abs", 0.471, 0.10),
    _c("4412 a 8: transición arriba", 4, "abs", 0.164, 0.10),
    _c("4412 a 0: resistencia", 4, "rel", 0.0080, 0.15),
    _c("4412 a 4: resistencia", 4, "rel", 0.0084, 0.15),
    _c("4412 a 8: resistencia", 4, "rel", 0.0132, 0.15),
    # Prueba final, de un solo uso: no se mide hasta tener la receta congelada
    _c("0012 a 10, Re 6 millones: sustentación", 5, "rel", 1.063, 0.05),
    _c("0012 a 10, Re 6 millones: resistencia", 5, "rel", 0.0117, 0.15),
]

# Solo para comparar: no dan ni quitan el aprobado
INFORMATIVO = {   # sustentación del 4412 en cada ángulo
    "Abbott y von Doenhoff, Re de 3 a 9 millones: 0,105 (ángulo + 3,9)": {-4: -0.01, 0: 0.41, 4: 0.83, 8: 1.25},
    "Ostowari y Naik (SERI/STR-217-2559), Re = 0,75 millones": {0: 0.25, 4: 0.62, 8: 0.96},
    "NeuralFoil, Re = 0,8 millones, transición libre": {0: 0.481, 4: 0.917, 8: 1.295},
}
