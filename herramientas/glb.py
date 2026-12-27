"""Lee un GLB de Sculta sin usar Sculta: {pieza: (vertices en mm con Z arriba, triangulos)}. Instancias aparte, con su matriz."""
import json, struct, sys
import numpy as np
T = {5120: "i1", 5121: "u1", 5122: "<i2", 5123: "<u2", 5125: "<u4", 5126: "<f4"}; N = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}

def leer(ruta, normales=False):
    """con normales=True devuelve ademas la normal de cada vertice"""
    b = open(ruta, "rb").read(); n = struct.unpack_from("<I", b, 12)[0]; g = json.loads(b[20:20 + n]); d = b[20 + n + 8:]
    def acc(i):
        a = g["accessors"][i]; v = g["bufferViews"][a["bufferView"]]; t = np.dtype(T[a["componentType"]]); c = N[a["type"]]
        o = v.get("byteOffset", 0) + a.get("byteOffset", 0); s = v.get("byteStride", 0) or t.itemsize * c
        r = np.lib.stride_tricks.as_strided(np.frombuffer(d, t, offset=o, count=(s * (a["count"] - 1)) // t.itemsize + c), (a["count"], c), (s, t.itemsize))
        return r.astype(float) if a["componentType"] == 5126 else r.astype(np.int64)
    def mat(q):
        if "matrix" in q: return np.array(q["matrix"], float).reshape(4, 4).T
        m = np.eye(4); x, y, z, w = q.get("rotation", [0, 0, 0, 1])
        m[:3, :3] = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]) * np.array(q.get("scale", [1, 1, 1]))
        m[:3, 3] = q.get("translation", [0, 0, 0]); return m
    sale = {}
    def baja(i, m):
        q = g["nodes"][i]; m = m @ mat(q)
        if "mesh" in q:
            V, F, O, k = [], [], [], 0
            for p in g["meshes"][q["mesh"]]["primitives"]:
                v = acc(p["attributes"]["POSITION"]); f = acc(p["indices"]).reshape(-1, 3); V.append(v); F.append(f + k); k += len(v); O.append(acc(p["attributes"]["NORMAL"]) if normales else v[:0])
            v = np.vstack(V) @ m[:3, :3].T + m[:3, 3]
            nombre = q.get("name", f"nodo{i}"); 
            while nombre in sale: nombre += "'"
            sale[nombre] = (np.c_[v[:, 0], -v[:, 2], v[:, 1]] * 1000, np.vstack(F))
            if normales: o = np.vstack(O) @ np.linalg.inv(m[:3, :3]); sale[nombre] += (np.c_[o[:, 0], -o[:, 2], o[:, 1]] / np.linalg.norm(o, axis=1)[:, None],)
        for h in q.get("children", []): baja(h, m)
    for r in g["scenes"][g.get("scene", 0)]["nodes"]: baja(r, np.eye(4))
    return sale

def volumen(v, f): a, b, c = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]; return float(np.einsum("ij,ij->i", a, np.cross(b, c)).sum() / 6)

if __name__ == "__main__":
    for n, (v, f) in leer(sys.argv[1]).items(): print(f"{n:28s} tri={len(f):6d} vol={volumen(v, f) / 1000:9.1f} cm3 min={np.round(v.min(0), 1)} max={np.round(v.max(0), 1)}")
