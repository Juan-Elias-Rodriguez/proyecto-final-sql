"""Validación cruzada (opcional): corre los MISMOS scripts en PostgreSQL y guarda checksums y tiempos.
Requiere un PostgreSQL accesible y psycopg2. Variables: PGHOST, PGUSER, PGDATABASE (por defecto /tmp, postgres, proyecto)."""
import json, os, statistics, time, psycopg2
from sqlutil import leer_script, checksum, AQUI
con = psycopg2.connect(host=os.environ.get("PGHOST", "/tmp"), user=os.environ.get("PGUSER", "postgres"),
                       dbname=os.environ.get("PGDATABASE", "proyecto"))
con.autocommit = True; cur = con.cursor()
cur.execute("DROP TABLE IF EXISTS ordenes_2025, ordenes_2026, clientes, productos CASCADE")
cur.execute("CREATE TABLE clientes (id_cliente INT PRIMARY KEY, nombre TEXT, ciudad TEXT, fecha_alta DATE)")
cur.execute("CREATE TABLE productos (id_producto INT PRIMARY KEY, nombre TEXT, categoria TEXT, precio INT)")
for t in ("ordenes_2025", "ordenes_2026"):
    cur.execute(f"CREATE TABLE {t} (id_orden INT, id_cliente INT, id_producto INT, fecha_orden DATE, cantidad INT, monto INT)")
for t in ("clientes", "productos", "ordenes_2025", "ordenes_2026"):
    with open(os.path.join(AQUI, "data", f"{t}.csv"), encoding="utf-8") as f:
        cur.copy_expert(f"COPY {t} FROM STDIN WITH CSV HEADER", f)
cur.execute("ANALYZE")
res = {"motor": None, "consultas": {}, "optimizacion": {}}
cur.execute("SHOW server_version"); res["motor"] = "PostgreSQL " + cur.fetchone()[0].split()[0]
for archivo in ("01_joins_ventas.sql", "02_anti_joins.sql", "03_unions.sql"):
    for qid, desc, sql in leer_script(archivo):
        cur.execute(sql); filas = cur.fetchall()
        res["consultas"][qid] = {"desc": desc, "filas": len(filas), "checksum": checksum(filas)}
def tiempo_plan(sql):
    cur.execute("EXPLAIN (ANALYZE, FORMAT JSON) " + sql); p = cur.fetchone()[0][0]
    return p["Execution Time"], p["Plan"]["Node Type"]
def medir(sql, n=15):
    ts = [tiempo_plan(sql)[0] for _ in range(n)]
    cur.execute("EXPLAIN " + sql); plan = "\n".join(r[0] for r in cur.fetchall())
    return {"ms_mediana": round(statistics.median(ts), 2), "ms_min": round(min(ts), 2), "ms_max": round(max(ts), 2), "plan": plan}
consultas_o = {q: sql for q, _, sql in leer_script("04_optimizacion.sql")}
IDX = ["CREATE INDEX idx_o26_cliente_fecha ON ordenes_2026 (id_cliente, fecha_orden)", "CREATE INDEX idx_o26_fecha ON ordenes_2026 (fecha_orden)"]
def sin_indices(): [cur.execute(f"DROP INDEX IF EXISTS {n}") for n in ("idx_o26_cliente_fecha", "idx_o26_fecha")]; cur.execute("ANALYZE")
def con_indices(): [cur.execute(x) for x in IDX]; cur.execute("ANALYZE")
def plan_de(sql):
    cur.execute("EXPLAIN " + sql); return "\n".join(r[0] for r in cur.fetchall())
def medir(sql, n=15):
    return statistics.median(tiempo_plan(sql)[0] for _ in range(n))
RONDAS = 5
rond = {q: {"antes": [], "despues": []} for q in consultas_o}
for r in range(RONDAS):      # se alternan las condiciones para no confundir el efecto con la variación de la máquina
    sin_indices()
    for q, sql in consultas_o.items(): rond[q]["antes"].append(medir(sql))
    con_indices()
    for q, sql in consultas_o.items(): rond[q]["despues"].append(medir(sql))
sin_indices()
for q, sql in consultas_o.items(): res["optimizacion"][q] = {"antes": {"plan": plan_de(sql)}}
con_indices()
for q, sql in consultas_o.items(): res["optimizacion"][q]["despues"] = {"plan": plan_de(sql)}
for q in consultas_o:
    for k in ("antes", "despues"):
        x = rond[q][k]
        res["optimizacion"][q][k].update(ms_mediana=round(statistics.median(x), 2), ms_min=round(min(x), 2), ms_max=round(max(x), 2), rondas=[round(t, 2) for t in x])
json.dump(res, open(os.path.join(AQUI, "validacion_postgres.json"), "w"), indent=1, ensure_ascii=False)
print(res["motor"]); print({k: v["checksum"] for k, v in res["consultas"].items()})
for q, v in res["optimizacion"].items(): print(q, v["antes"]["ms_mediana"], "->", v["despues"]["ms_mediana"], "ms", v["antes"]["rondas"], v["despues"]["rondas"])
