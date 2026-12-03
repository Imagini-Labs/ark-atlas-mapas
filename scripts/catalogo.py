#!/usr/bin/env python3
"""
Actualiza catalogo.json con los mapas recién generados de un país.

catalogo.json es lo que lee la app (raw.githubusercontent.com/.../main/catalogo.json):
  {"version": 1, "actualizado": "AAAA-MM-DD", "regiones": [ {id, pais, nombre, nombre_en, iso, url, bytes,
   fecha, recuadro [sur, oeste, norte, este], anillos [[[lon, lat], ...], ...]} ]}

Uso: python3 catalogo.py <catalogo.json> <regiones.json> <carpeta_mapas> <url_base_release>
"""
import datetime
import json
import sys
from pathlib import Path


def main() -> None:
    cat_path, reg_path, mapas, base = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]), sys.argv[4].rstrip("/")
    hoy = datetime.date.today().isoformat()
    cat = json.loads(cat_path.read_text()) if cat_path.exists() else {"version": 1, "regiones": []}
    nuevas = json.loads(reg_path.read_text())
    # Se reemplaza por id de región (un extracto puede traer varios países, p. ej. Guam + Samoa).
    ids = {r["id"].split("-")[0] for r in nuevas}
    paises = {r["pais"] for r in nuevas}
    otras = [r for r in cat["regiones"] if r["id"].split("-")[0] not in ids]
    hechas = []
    for r in nuevas:
        archivo = mapas / f"{r['id']}.map"
        if not archivo.exists():
            print("Falta el mapa de", r["nombre"], "- queda fuera del catálogo")
            continue
        r.update(url=f"{base}/{archivo.name}", bytes=archivo.stat().st_size, fecha=hoy)
        hechas.append(r)
    cat["regiones"] = sorted(otras + hechas, key=lambda r: (r["pais"], r["id"]))
    cat["actualizado"] = hoy
    cat_path.write_text(json.dumps(cat, ensure_ascii=False, separators=(",", ":")))
    print(f"Catálogo: {len(cat['regiones'])} regiones ({len(hechas)} de {', '.join(sorted(paises))})")


if __name__ == "__main__":
    main()
