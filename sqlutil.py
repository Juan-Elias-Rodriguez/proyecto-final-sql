"""Utilidades: lee los scripts SQL (bloques marcados con '-- @Q id descripción') y calcula checksums."""
import hashlib, json, os, re
AQUI = os.path.dirname(os.path.abspath(__file__))

def leer_script(nombre):
    """Devuelve una lista de (id, descripción, sql) para un archivo de sql/."""
    texto = open(os.path.join(AQUI, "sql", nombre), encoding="utf-8").read()
    bloques = re.split(r"^-- @Q ", texto, flags=re.M)[1:]
    out = []
    for b in bloques:
        cabecera, _, cuerpo = b.partition("\n")
        qid, _, desc = cabecera.partition(" ")
        sql = "\n".join(l for l in cuerpo.splitlines() if not l.strip().startswith("--")).strip().rstrip(";")
        out.append((qid, desc.strip(), sql))
    return out

def checksum(filas):
    """Checksum estable de un resultado (lista de tuplas), independiente del motor."""
    norm = [[(int(v) if isinstance(v, (int, float)) and float(v).is_integer() else str(v)) for v in f] for f in filas]
    return hashlib.sha256(json.dumps(norm, ensure_ascii=False).encode()).hexdigest()[:16]
