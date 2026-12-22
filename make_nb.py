import nbformat as nbf
nb = nbf.v4.new_notebook(); C = []
md = lambda s: C.append(nbf.v4.new_markdown_cell(s)); code = lambda s: C.append(nbf.v4.new_code_cell(s))
md("""# Proyecto final: integración de ventas, clientes y productos con JOINs y UNIONs
**Alumno:** Juan Elías Rodríguez · **Curso:** Domina SQL: De Consultas Básicas a Joins y Unions Avanzados (Coderhouse)

## 1. Problema y objetivos
Una tienda guarda sus órdenes en dos tablas (una por año: `ordenes_2025` y `ordenes_2026`), y sus clientes y productos en tablas aparte. Se quiere:
1. **Integrar** las tres fuentes con `INNER JOIN` (ventas por ciudad y categoría, mejores clientes).
2. **Detectar ausencias** con `LEFT JOIN ... IS NULL` (clientes sin compras, productos sin ventas, clientes en fuga).
3. **Consolidar períodos** con `UNION ALL` y `UNION` (ventas mensuales 2025 vs 2026, clientes activos).
4. **Optimizar** con índices y **demostrarlo** con planes de ejecución y tiempos repetidos.
5. **Validar** cada resultado de forma independiente (pandas y PostgreSQL).

Los datos son **sintéticos y deterministas** (se generan con `build_db.py`): no hay datos reales ni sensibles.

## 2. Cómo reproducirlo
```
pip install -r requirements.txt
python build_db.py             # genera data/*.csv y data/proyecto.db
jupyter nbconvert --to notebook --execute notebook/analisis_ventas.ipynb
# opcional: python validar_postgres.py   (requiere un PostgreSQL)
```""")
code("""import os, sys, sqlite3, time, statistics, json
import pandas as pd
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
%matplotlib inline
RAIZ = os.path.abspath("..") if os.path.basename(os.getcwd()) == "notebook" else os.getcwd()
sys.path.insert(0, RAIZ); os.chdir(RAIZ)
from sqlutil import leer_script, checksum
if not os.path.exists("data/proyecto.db"):
    import build_db; build_db.main()
os.makedirs("figures", exist_ok=True)
con = sqlite3.connect("data/proyecto.db")
con.execute("PRAGMA automatic_index = OFF")   # evita índices temporales que ocultarían el costo real de no tener índices
pd.set_option("display.width", 140); pd.set_option("display.float_format", "{:,.0f}".format)
def sql(q): return pd.read_sql_query(q, con)
def correr(archivo):
    res = {}
    for qid, desc, q in leer_script(archivo):
        res[qid] = (desc, q, sql(q))
    return res
print("SQLite", sqlite3.sqlite_version)
for t in ["clientes", "productos", "ordenes_2025", "ordenes_2026"]:
    print(f"{t:14s}", f"{con.execute(f'SELECT COUNT(*) FROM {t}').fetchone()[0]:>9,}".replace(",", "."), "filas")""")
md("""## 3. Datos y modelo
- `clientes(id_cliente PK, nombre, ciudad, fecha_alta)` · 20.000 filas
- `productos(id_producto PK, nombre, categoria, precio)` · 200 filas
- `ordenes_2025` y `ordenes_2026` (`id_orden, id_cliente, id_producto, fecha_orden, cantidad, monto`) · sin índices (línea base)

Por construcción: en 2026 no compran los clientes con id múltiplo de 10 ni los mayores a 18.001; en 2025 no compran los clientes con id mayor a 17.000; y los productos 191 a 200 no se venden en 2026. Eso permite comprobar que los `LEFT JOIN` encuentran exactamente lo esperado (y que hay clientes que compraron en 2025 y no volvieron).""")
md("## 4. Script 01: INNER JOIN de tres tablas\nArchivo: `sql/01_joins_ventas.sql`.")
code("""r01 = correr("01_joins_ventas.sql")
print(r01["1A"][1]); display(r01["1A"][2].head(8))""")
code("""# Gráfico 1: ventas 2026 por ciudad y categoría
g = r01["1A"][2].pivot(index="ciudad", columns="categoria", values="ventas")
ax = (g / 1e6).plot(kind="bar", figsize=(9, 4.5), width=0.8)
ax.set_ylabel("Ventas (millones)"); ax.set_xlabel(""); ax.set_title("Ventas 2026 por ciudad y categoría (INNER JOIN de 3 tablas)")
plt.xticks(rotation=20, ha="right"); plt.legend(title="Categoría", ncol=2); plt.tight_layout()
plt.savefig("figures/01_ventas_ciudad_categoria.png", dpi=130); plt.show()""")
code("""# Validación independiente con pandas (sin SQL)
cl = pd.read_csv("data/clientes.csv"); pr = pd.read_csv("data/productos.csv"); o26 = pd.read_csv("data/ordenes_2026.csv")
m = o26[(o26.fecha_orden >= "2026-01-01") & (o26.fecha_orden <= "2026-12-22")].merge(cl, on="id_cliente").merge(pr, on="id_producto")
esperado = m.groupby(["ciudad", "categoria"]).agg(ordenes=("monto", "size"), ventas=("monto", "sum")).reset_index()
esperado = esperado.sort_values(["ventas", "ciudad", "categoria"], ascending=[False, True, True]).reset_index(drop=True)
assert esperado.equals(r01["1A"][2][["ciudad", "categoria", "ordenes", "ventas"]].astype(esperado.dtypes.to_dict())), "1A no coincide"
top = o26.merge(cl, on="id_cliente").groupby(["id_cliente", "nombre", "ciudad"]).agg(ordenes=("monto", "size"), ventas=("monto", "sum")).reset_index()
top = top.sort_values(["ventas", "id_cliente"], ascending=[False, True]).head(10).reset_index(drop=True)
assert top.equals(r01["1B"][2].astype(top.dtypes.to_dict())), "1B no coincide"
print("1A y 1B: coinciden con el cálculo independiente en pandas")
print("Total 2026:", f"{r01['1A'][2].ventas.sum():,}".replace(",", "."), "· órdenes:", f"{r01['1A'][2].ordenes.sum():,}".replace(",", "."))
display(r01["1B"][2])""")
md("## 5. Script 02: LEFT JOIN para encontrar ausencias\nArchivo: `sql/02_anti_joins.sql`. Un `INNER JOIN` nunca devolvería estos casos porque solo muestra coincidencias.")
code("""r02 = correr("02_anti_joins.sql")
for k in ["2A", "2C", "2D"]:
    print(k, r02[k][0], "->", int(r02[k][2].iloc[0, 0]))
print("2B productos sin ventas en 2026:", r02["2B"][2].id_producto.min(), "a", r02["2B"][2].id_producto.max(), f"({len(r02['2B'][2])} productos)")
o25 = pd.read_csv("data/ordenes_2025.csv")
s25, s26 = set(o25.id_cliente), set(o26.id_cliente)
assert int(r02["2A"][2].iloc[0, 0]) == len(set(cl.id_cliente) - s26)
assert int(r02["2C"][2].iloc[0, 0]) == len(s25 - s26)
assert int(r02["2D"][2].iloc[0, 0]) == len(s25 & s26)
assert set(r02["2B"][2].id_producto) == set(pr.id_producto) - set(o26.id_producto)
print("Validación con conjuntos de Python: coincide")""")
code("""# Gráfico 2: retención y fuga de clientes
vals = {"Compraron en 2025\\ny en 2026": int(r02["2D"][2].iloc[0, 0]), "Compraron en 2025\\ny no en 2026 (fuga)": int(r02["2C"][2].iloc[0, 0]),
        "Sin compras\\nen 2026": int(r02["2A"][2].iloc[0, 0])}
fig, ax = plt.subplots(figsize=(7.5, 4))
b = ax.bar(vals.keys(), vals.values(), color=["#0e7c86", "#c0392b", "#7f8c8d"])
ax.bar_label(b, labels=[f"{v:,}".replace(",", ".") for v in vals.values()]); ax.set_ylabel("Clientes"); ax.set_title("Retención y fuga de clientes (LEFT JOIN y INNER JOIN)")
plt.tight_layout(); plt.savefig("figures/02_retencion_fuga.png", dpi=130); plt.show()""")
md("## 6. Script 03: UNION ALL y UNION para consolidar períodos\nArchivo: `sql/03_unions.sql`.")
code("""r03 = correr("03_unions.sql")
mensual = r03["3A"][2]; mensual["anio"] = mensual.mes.str[:4]; mensual["m"] = mensual.mes.str[5:]
print("3B clientes activos (UNION):", int(r03["3B"][2].iloc[0, 0]), "· 3C filas con UNION ALL:", int(r03["3C"][2].iloc[0, 0]))
exp = pd.concat([o25, o26]); exp["mes"] = exp.fecha_orden.str[:7]
exp = exp.groupby("mes").agg(ordenes=("monto", "size"), ventas=("monto", "sum")).reset_index()
assert exp.equals(mensual[["mes", "ordenes", "ventas"]].astype(exp.dtypes.to_dict())), "3A no coincide"
assert int(r03["3B"][2].iloc[0, 0]) == len(s25 | s26) and int(r03["3C"][2].iloc[0, 0]) == len(o25) + len(o26)
print("Validación con pandas: coincide")
fig, ax = plt.subplots(figsize=(9, 4.2))
for a, c in (("2025", "#7f8c8d"), ("2026", "#0e7c86")):
    d = mensual[mensual.anio == a]; ax.plot(d.m, d.ventas / 1e6, marker="o", label=a, color=c)
ax.set_ylabel("Ventas (millones)"); ax.set_xlabel("Mes"); ax.set_title("Ventas mensuales 2025 vs 2026 (UNION ALL de las dos tablas)"); ax.legend(); plt.tight_layout()
plt.savefig("figures/03_ventas_mensuales.png", dpi=130); plt.show()
display(mensual[mensual.anio == "2026"][["mes", "ordenes", "ventas"]].tail(3))""")
md("""**Lectura:** el mes 2026-12 solo llega hasta el día 22 (la fecha de corte de los datos), por eso su venta es menor y no es una caída real. La diferencia entre `UNION` y `UNION ALL` (3B contra 3C) muestra el criterio: para **contar clientes distintos** hace falta `UNION`; para **sumar ventas** hace falta `UNION ALL`, porque `UNION` eliminaría órdenes legítimas repetidas.""")
md("""## 7. Script 04: optimización con índices
Se mide la **misma consulta** antes y después de crear índices. Cada medición es la mediana de **30 corridas**, y se repite en **5 rondas alternando** sin índices y con índices (los índices se borran y se vuelven a crear en cada ronda), para separar la variación de la máquina del efecto real de los índices. También se muestra el plan (`EXPLAIN QUERY PLAN`).""")
code("""consultas = {q: s for q, _, s in leer_script("04_optimizacion.sql")}
IDX = ["CREATE INDEX idx_o26_cliente_fecha ON ordenes_2026 (id_cliente, fecha_orden)", "CREATE INDEX idx_o26_fecha ON ordenes_2026 (fecha_orden)"]
def sin_indices():
    for n in ("idx_o26_cliente_fecha", "idx_o26_fecha"): con.execute(f"DROP INDEX IF EXISTS {n}")
    con.execute("ANALYZE")
def con_indices():
    for x in IDX: con.execute(x)
    con.execute("ANALYZE")
def plan(q): return [r[3] for r in con.execute("EXPLAIN QUERY PLAN " + q)]
def medir(q, n=30):
    con.execute(q).fetchall()  # calentamiento
    ts = []
    for _ in range(n):
        t = time.perf_counter(); con.execute(q).fetchall(); ts.append((time.perf_counter() - t) * 1000)
    return statistics.median(ts)
RONDAS = 5   # se alternan las condiciones: así la variación de la máquina afecta por igual a "antes" y "después"
rondas = {q: {"antes": [], "despues": []} for q in consultas}
for r in range(RONDAS):
    sin_indices()
    for q, s in consultas.items(): rondas[q]["antes"].append(medir(s))
    con_indices()
    for q, s in consultas.items(): rondas[q]["despues"].append(medir(s))
sin_indices(); planes_antes = {q: plan(s) for q, s in consultas.items()}; ck_antes = {q: checksum(con.execute(s).fetchall()) for q, s in consultas.items()}
con_indices(); planes_despues = {q: plan(s) for q, s in consultas.items()}; ck_despues = {q: checksum(con.execute(s).fetchall()) for q, s in consultas.items()}
for q in consultas:
    print(q, "PLAN SIN ÍNDICES:", *planes_antes[q], sep="\\n   "); print(q, "PLAN CON ÍNDICES:", *planes_despues[q], sep="\\n   "); print()
assert ck_antes == ck_despues; print("Los resultados son idénticos antes y después de los índices:", ck_despues)""")
code("""pd.set_option("display.float_format", "{:,.2f}".format)
filas = []
for q in consultas:
    a, d = rondas[q]["antes"], rondas[q]["despues"]
    filas.append({"Consulta": q, "Antes (ms, mediana de rondas)": statistics.median(a), "Después (ms, mediana de rondas)": statistics.median(d),
                  "Mejora (veces)": statistics.median(a) / statistics.median(d),
                  "Rondas antes (ms)": " / ".join("%.2f" % x for x in a), "Rondas después (ms)": " / ".join("%.2f" % x for x in d)})
tabla = pd.DataFrame(filas); display(tabla.drop(columns=["Rondas antes (ms)", "Rondas después (ms)"])); tabla.to_csv("figures/tabla_indices_sqlite.csv", index=False)
print("Variación entre rondas (cada ronda = mediana de 30 corridas):")
display(tabla[["Consulta", "Rondas antes (ms)", "Rondas después (ms)"]])
fig, ax = plt.subplots(figsize=(7.5, 4)); x = range(len(tabla)); w = 0.38
a = ax.bar([i - w/2 for i in x], tabla.iloc[:, 1], w, label="Sin índices", color="#c0392b")
d = ax.bar([i + w/2 for i in x], tabla.iloc[:, 2], w, label="Con índices", color="#0e7c86")
ax.set_yscale("log"); ax.set_xticks(list(x)); ax.set_xticklabels(tabla.Consulta); ax.set_ylabel("ms (escala logarítmica)")
ax.bar_label(a, fmt="%.2f"); ax.bar_label(d, fmt="%.2f"); ax.set_title("Efecto de los índices (SQLite, 5 rondas alternadas)"); ax.legend(); plt.tight_layout()
plt.savefig("figures/04_indices_antes_despues.png", dpi=130); plt.show()""")
md("""### Reducir filas antes del JOIN
La técnica pide filtrar antes de unir. Se prueba reescribiendo O2 con el filtro dentro de una subconsulta, para ver si el motor ya lo hacía solo.""")
code("""o2_manual = '''SELECT p.categoria, COUNT(*) AS ordenes, SUM(o.monto) AS ventas
FROM (SELECT id_producto, monto FROM ordenes_2026 WHERE fecha_orden BETWEEN '2026-12-01' AND '2026-12-07') o
INNER JOIN productos p ON p.id_producto = o.id_producto GROUP BY p.categoria ORDER BY p.categoria'''
assert checksum(con.execute(o2_manual).fetchall()) == checksum(con.execute(consultas["O2"]).fetchall())
r_normal, r_manual = [], []
for _ in range(RONDAS):           # rondas alternadas, con los índices ya creados
    r_normal.append(medir(consultas["O2"])); r_manual.append(medir(o2_manual))
print("O2 escrita normal  (ms por ronda):", " / ".join("%.2f" % x for x in r_normal), "-> mediana %.2f" % statistics.median(r_normal))
print("O2 con subconsulta (ms por ronda):", " / ".join("%.2f" % x for x in r_manual), "-> mediana %.2f" % statistics.median(r_manual))
print("Plan normal:", *plan(consultas["O2"]), sep="\\n  "); print("Plan con subconsulta:", *plan(o2_manual), sep="\\n  ")""")
md("""**Conclusión de esta prueba:** el plan es el mismo con las dos escrituras (el motor aplica el filtro antes del JOIN por su cuenta) y los tiempos de las dos se superponen dentro de la variación entre rondas, así que reescribir a mano no aporta una mejora demostrable. Lo que sí cambia el resultado es el índice sobre la columna filtrada.""")
md("## 8. Validación cruzada en PostgreSQL\nLos mismos scripts (sin modificar) se ejecutaron en PostgreSQL 16 con `validar_postgres.py`. Se compara el checksum de cada resultado contra el de SQLite.")
code("""if os.path.exists("validacion_postgres.json"):
    pg = json.load(open("validacion_postgres.json")); filas = []
    for qid, v in pg["consultas"].items():
        desc, q, df = [r[qid] for r in (r01, r02, r03) if qid in r][0]
        local = checksum(con.execute(q).fetchall())
        filas.append({"Consulta": qid, "Filas": v["filas"], "SQLite": local, pg["motor"]: v["checksum"], "¿Coincide?": "Sí" if local == v["checksum"] else "NO"})
    display(pd.DataFrame(filas)); assert all(f["¿Coincide?"] == "Sí" for f in filas)
    o = pd.DataFrame([{"Consulta": q, "Antes (ms)": v["antes"]["ms_mediana"], "Después (ms)": v["despues"]["ms_mediana"],
                       "Mejora (veces)": v["antes"]["ms_mediana"] / v["despues"]["ms_mediana"]} for q, v in pg["optimizacion"].items()])
    display(o); o.to_csv("figures/tabla_indices_postgres.csv", index=False)
    for q, v in pg["optimizacion"].items(): print(q, "ANTES:\\n", v["antes"]["plan"], "\\n", q, "DESPUÉS:\\n", v["despues"]["plan"], "\\n")
else:
    print("validacion_postgres.json no existe: ejecutar python validar_postgres.py (opcional)")""")
md("""## 9. Otras plataformas (medido en entregas anteriores del curso)
No se vuelven a ejecutar acá; son las mediciones reales del módulo 4 y del laboratorio, sobre otras tablas sintéticas:
| Plataforma | Qué se midió | Resultado |
|---|---|---|
| BigQuery (sandbox) | Filtro por partición, 1.000.000 de filas | 15,26 MB → 5,17 MB procesados (−66 %) con un filtro de 7 de 31 días |
| BigQuery (sandbox) | Laboratorio de JOIN, filtro de 31 de 40 días | 23,65 MB → 18,5 MB (−22 %), coherente con el porcentaje de días |
| Snowflake (prueba) | Descarte de micro-particiones, 30.000.000 de filas | 8 → 2 micro-particiones asignadas (−75 %) |
| Azure Synapse | No ejecutado (exige tarjeta y se cobra) | Solo consultas preparadas |""")
md("""## 10. Conclusiones y decisiones
1. **INNER JOIN para integrar, LEFT JOIN para detectar ausencias.** Los clientes sin compras en 2026, los clientes en fuga y los 10 productos sin ventas solo aparecen con `LEFT JOIN ... IS NULL`.
2. **UNION ALL para sumar, UNION para contar distintos.** Usar el equivocado cambia el resultado (3B contra 3C).
3. **Los índices son la optimización que importa; reescribir el filtro a mano no.** Sobre la columna filtrada o unida, el índice convierte un recorrido completo de la tabla en una búsqueda.
4. **Toda cifra se validó por una segunda vía** (pandas y PostgreSQL), y las consultas de este proyecto corren sin cambios en SQLite y PostgreSQL.
5. **Límites:** datos sintéticos; las medidas de tiempo dependen de la máquina; en SQLite el costo de recorrer tablas depende del caché del sistema operativo. Lo que se debe mirar es la relación antes/después y el plan, no el valor absoluto en milisegundos.""")
nb["cells"] = C; nb["metadata"]["kernelspec"] = {"name": "python3", "display_name": "Python 3", "language": "python"}
nbf.write(nb, "notebook/analisis_ventas.ipynb")
