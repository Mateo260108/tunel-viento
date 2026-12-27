import math


def nota(criterios: list[dict], resultados: dict[str, float]) -> list[dict]:
    ids = set()
    for c in criterios:
        if c["tipo"] not in ("rel", "abs", "rango", "max"):
            raise ValueError(f"Unknown tipo: {c['tipo']}")
        if c["id"] in ids:
            raise ValueError(f"Duplicate id: {c['id']}")
        ids.add(c["id"])
        if c["tipo"] == "rel" and c["valor"] == 0:
            raise ValueError(f"Criterion {c['id']}: rel with valor 0")
    for rid in resultados:
        if rid not in ids:
            raise ValueError(f"Result id not in criteria: {rid}")

    out = []
    for c in criterios:
        r = dict(c)
        if c["id"] not in resultados:
            r["medido"] = None
            r["desvio"] = None
            r["estado"] = "SIN MEDIR"
            out.append(r)
            continue

        medido = resultados[c["id"]]
        r["medido"] = medido

        if math.isnan(medido) or math.isinf(medido):
            r["desvio"] = None
            r["estado"] = "SUSPENDE"
            out.append(r)
            continue

        tipo = c["tipo"]
        if tipo == "rel":
            desvio = medido / c["valor"] - 1
            ok = abs(desvio) <= c["margen"] + 1e-9
        elif tipo == "abs":
            desvio = medido - c["valor"]
            ok = abs(desvio) <= c["margen"] + 1e-9
        elif tipo == "rango":
            lo, hi = c["min"], c["max"]
            if medido < lo - 1e-9:
                desvio = medido - lo
                ok = False
            elif medido > hi + 1e-9:
                desvio = medido - hi
                ok = False
            else:
                desvio = 0.0
                ok = True
        else:  # max
            hi = c["max"]
            if medido > hi + 1e-9:
                desvio = medido - hi
                ok = False
            else:
                desvio = 0.0
                ok = True

        r["desvio"] = desvio
        r["estado"] = "APRUEBA" if ok else "SUSPENDE"
        out.append(r)

    return out


def _fmt(x):
    s = format(x, ".4g").replace(".", ",")
    return s


def tabla(filas: list[dict]) -> str:
    lines = [
        "| Caso | Medido | Desvío | Límite | |",
        "|---|---|---|---|---|",
    ]

    aprueba = suspende = sin_medir = 0

    for row in filas:
        rid = row["id"]
        medido = row.get("medido")
        desvio = row.get("desvio")
        estado = row["estado"]
        tipo = row["tipo"]

        if estado == "APRUEBA":
            aprueba += 1
        elif estado == "SUSPENDE":
            suspende += 1
        else:
            sin_medir += 1

        # medido column
        if medido is None:
            med_str = "-"
        else:
            med_str = _fmt(medido)

        # desvio column
        if desvio is None:
            des_str = "-"
        elif tipo == "rel":
            pct = desvio * 100
            sign = "+" if pct >= 0 else ""
            des_str = f"{sign}{pct:.1f}".replace(".", ",") + " %"
        else:
            des_str = format(desvio, "+.4g").replace(".", ",")

        # limite column
        if tipo == "rel":
            v = _fmt(row["valor"])
            m = format(100 * row["margen"], ".4g").replace(".", ",")
            lim_str = f"{v} ± {m} %"
        elif tipo == "abs":
            v = _fmt(row["valor"])
            m = _fmt(row["margen"])
            lim_str = f"{v} ± {m}"
        elif tipo == "rango":
            lo = _fmt(row["min"])
            hi = _fmt(row["max"])
            lim_str = f"de {lo} a {hi}"
        else:  # max
            hi = _fmt(row["max"])
            lim_str = f"hasta {hi}"

        lines.append(f"| {rid} | {med_str} | {des_str} | {lim_str} | {estado} |")

    total = len(filas)
    lines.append(f"Aprueba {aprueba} de {total}; suspende {suspende}; sin medir {sin_medir}.")

    return "\n".join(lines)
