"""Genera los datos del proyecto (sintéticos y deterministas) y crea la base SQLite.
Uso: python build_db.py        -> crea data/*.csv y data/proyecto.db
Las mismas fórmulas se usan para cargar PostgreSQL (validar_postgres.py), así que
los resultados son idénticos en cualquier motor."""
import csv, os, sqlite3
from datetime import date, timedelta
AQUI = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(AQUI, "data"); os.makedirs(DATA, exist_ok=True)
CIUDADES = ["Concepción del Uruguay", "Paraná", "Rosario", "Córdoba", "Buenos Aires"]
CATEGORIAS = ["Electrónica", "Hogar", "Indumentaria", "Deportes"]
N_CLI, N_PRO, N_26, N_25 = 20000, 200, 300000, 200000

def precio(id_p): return 20 + (id_p * 37) % 480

def filas():
    clientes = [(i, f"Cliente {i}", CIUDADES[i % 5], (date(2024, 1, 1) + timedelta(days=i % 700)).isoformat())
                for i in range(1, N_CLI + 1)]
    productos = [(i, f"Producto {i}", CATEGORIAS[i % 4], precio(i)) for i in range(1, N_PRO + 1)]
    o26 = []
    for n in range(1, N_26 + 1):
        p = (n * 11) % 190 + 1; q = 1 + n % 5
        c = (n * 7) % 18000 + 1
        if c % 10 == 0: c += 1          # los clientes con id múltiplo de 10 no compran en 2026 (fuga)
        o26.append((n, c, p, (date(2026, 1, 1) + timedelta(days=n % 356)).isoformat(), q, q * precio(p)))
    o25 = []
    for n in range(1, N_25 + 1):
        p = (n * 17) % 180 + 1; q = 1 + n % 4
        o25.append((n, (n * 13) % 17000 + 1, p, (date(2025, 1, 1) + timedelta(days=n % 365)).isoformat(), q, q * precio(p)))
    return {"clientes": clientes, "productos": productos, "ordenes_2025": o25, "ordenes_2026": o26}

COLS = {"clientes": "id_cliente,nombre,ciudad,fecha_alta", "productos": "id_producto,nombre,categoria,precio",
        "ordenes_2025": "id_orden,id_cliente,id_producto,fecha_orden,cantidad,monto",
        "ordenes_2026": "id_orden,id_cliente,id_producto,fecha_orden,cantidad,monto"}
DDL = {
"clientes": "CREATE TABLE clientes (id_cliente INTEGER PRIMARY KEY, nombre TEXT, ciudad TEXT, fecha_alta TEXT)",
"productos": "CREATE TABLE productos (id_producto INTEGER PRIMARY KEY, nombre TEXT, categoria TEXT, precio INTEGER)",
"ordenes_2025": "CREATE TABLE ordenes_2025 (id_orden INTEGER, id_cliente INTEGER, id_producto INTEGER, fecha_orden TEXT, cantidad INTEGER, monto INTEGER)",
"ordenes_2026": "CREATE TABLE ordenes_2026 (id_orden INTEGER, id_cliente INTEGER, id_producto INTEGER, fecha_orden TEXT, cantidad INTEGER, monto INTEGER)"}

def main():
    datos = filas()
    for t, rows in datos.items():
        with open(os.path.join(DATA, f"{t}.csv"), "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f); w.writerow(COLS[t].split(",")); w.writerows(rows)
    ruta = os.path.join(DATA, "proyecto.db")
    if os.path.exists(ruta): os.remove(ruta)
    con = sqlite3.connect(ruta)
    for t, rows in datos.items():
        con.execute(DDL[t])
        con.executemany(f"INSERT INTO {t} VALUES ({','.join('?' * len(COLS[t].split(',')))})", rows)
    con.commit(); con.execute("ANALYZE"); con.commit(); con.close()
    print({t: len(r) for t, r in datos.items()}, "->", ruta)

if __name__ == "__main__":
    main()
