out: banco/nota.py
test: tests/test_nota.py
---
Write a Python module with two functions. Standard library only.

def nota(criterios: list[dict], resultados: dict[str, float]) -> list[dict]
def tabla(filas: list[dict]) -> str

Each criterion has "id" and "tipo". There are four types:
- "rel": keys valor, margen. desvio = medido / valor - 1. Pass if abs(desvio) <= margen.
- "abs": keys valor, margen. desvio = medido - valor. Pass if abs(desvio) <= margen.
- "rango": keys min, max. Pass if min <= medido <= max. desvio = 0 inside, medido - max above, medido - min below.
- "max": key max. Pass if medido <= max. desvio = 0 if it passes, else medido - max.

Rules for nota:
1. Return one dict per criterion, in the same order: a copy of the criterion plus the keys medido, desvio, estado.
2. estado is "APRUEBA", "SUSPENDE" or "SIN MEDIR".
3. If the id is not in resultados: medido is None, desvio is None, estado is "SIN MEDIR".
4. If the measured value is nan or infinite: estado is "SUSPENDE" and desvio is None.
5. A value exactly at the limit passes. Use a tolerance of 1e-9 in every comparison, because 0.84 / 0.8 - 1 is a bit more than 0.05.
6. Raise ValueError if: a tipo is unknown, two criteria have the same id, resultados has an id that is not in criterios, or a "rel" criterion has valor 0. Check this before anything else.

Rules for tabla. It returns a Markdown table as text, lines joined with "\n":
1. Line 1 is "| Caso | Medido | Desvío | Límite | |". Line 2 is "|---|---|---|---|---|".
2. Then one line per row: "| id | medido | desvio | limite | estado |".
3. Numbers use format(x, ".4g") and then "." is replaced by ",". So 0.88 is "0,88", 0.0 is "0", 300 is "300".
4. desvio for type "rel" is a percentage with sign and one decimal: 0.1 is "+10,0 %". For the other types it is format(x, "+.4g") with a comma: 0 is "+0".
5. If medido is None write "-". If desvio is None write "-".
6. limite: for "rel" it is "0,8 ± 5 %" (margen as a percentage, with format(100 * margen, ".4g")). For "abs" it is "0 ± 0,02". For "rango" it is "de 1,35 a 1,65". For "max" it is "hasta 300".
7. The last line is "Aprueba 2 de 4; suspende 1; sin medir 1." with the real counts.
