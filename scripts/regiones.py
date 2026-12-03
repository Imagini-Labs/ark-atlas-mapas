#!/usr/bin/env python3
"""
Arma las regiones (provincias/estados) de un país a partir de sus límites de OpenStreetMap.

Entrada: límites exportados por `osmium export -f geojsonseq` (solo relaciones admin_level=N del país).
Salida (en la carpeta de trabajo):
  - extract.json   configuración para `osmium extract -c` (un polígono por región, con margen de ~5 km);
  - regiones.json  datos de cada región para el catálogo (nombre, código, polígono simplificado, recuadro).

Uso: python3 regiones.py <limites.geojsonseq> <pais_id> <admin_level> <carpeta_salida> [todas]
"todas": sin filtrar por código ISO (territorios y extractos con varios países, p. ej. Guam + Marianas + Samoa).
"""
import json
import re
import sys
import unicodedata
from pathlib import Path

from shapely.geometry import mapping, shape
from shapely.ops import unary_union

MARGEN_GRADOS = 0.05      # ~5 km: que las ciudades de frontera entren completas
SIMPLIFICAR_GRADOS = 0.01  # polígono del catálogo (~1 km): solo para saber en qué región está "mi lugar"


def slug(texto: str) -> str:
    t = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", t.lower()).strip("-")


def main() -> None:
    entrada, pais, nivel, salida = sys.argv[1], sys.argv[2], str(sys.argv[3]), Path(sys.argv[4]).resolve()
    todas = len(sys.argv) > 5 and sys.argv[5] == "todas"
    salida.mkdir(parents=True, exist_ok=True)
    (salida / "poligonos").mkdir(exist_ok=True)

    por_region: dict[str, dict] = {}
    with open(entrada, encoding="utf-8") as f:
        for linea in f:
            linea = linea.strip().lstrip("\x1e")
            if not linea:
                continue
            feat = json.loads(linea)
            props = feat.get("properties") or {}
            # Solo el nivel pedido: el filtro de osmium también trae límites más chicos (barrios, departamentos).
            if props.get("boundary") != "administrative" or str(props.get("admin_level", "")) != nivel:
                continue
            iso = props.get("ISO3166-2", "")
            # Solo regiones de este país (el archivo de Geofabrik trae pedazos de países vecinos).
            if not todas and iso and not iso.upper().startswith(pais.upper() + "-"):
                continue
            nombre = props.get("name:es") or props.get("name") or ""
            if not nombre:
                continue
            geom = shape(feat["geometry"])
            if not geom.is_valid:
                geom = geom.buffer(0)
            # Modo "todas" (territorios): solo la relación del territorio, que tiene código ISO3166-1;
            # descarta municipios sueltos (p. ej. Rota, de las Marianas, etiquetado al mismo nivel).
            if todas and not props.get("ISO3166-1"):
                continue
            clave = props.get("ISO3166-1") if todas else (iso or nombre)
            if clave in por_region:
                por_region[clave]["geom"] = unary_union([por_region[clave]["geom"], geom])
            else:
                por_region[clave] = {"iso": iso, "nombre": nombre, "nombre_en": props.get("name:en") or nombre, "geom": geom,
                                     "pais": (props.get("ISO3166-1") or pais).upper() if todas else pais.upper()}

    if not por_region:
        sys.exit("No se encontraron regiones: revisar admin_level o el archivo de límites.")
    # Si el país usa códigos ISO 3166-2, lo que no tiene código son islotes o errores de etiquetado
    # (p. ej. "Cayo Ratón" o "Isla de la Plata" marcados como provincia): se descartan.
    if not todas and any(r["iso"] for r in por_region.values()):
        sueltos = [r["nombre"] for r in por_region.values() if not r["iso"]]
        if sueltos:
            print("Sin código ISO, se descartan:", ", ".join(sueltos))
        por_region = {k: r for k, r in por_region.items() if r["iso"]}

    extractos, regiones = [], []
    for r in sorted(por_region.values(), key=lambda r: slug(r["nombre"])):
        rid = f"{pais}-{slug(r['nombre'])}"
        recorte = r["geom"].buffer(MARGEN_GRADOS)
        poly_file = salida / "poligonos" / f"{rid}.geojson"
        poly_file.write_text(json.dumps({"type": "Feature", "properties": {}, "geometry": mapping(recorte)}))
        extractos.append({
            "output": f"{rid}.osm.pbf",
            "polygon": {"file_name": str(poly_file), "file_type": "geojson"},
        })
        simple = r["geom"].simplify(SIMPLIFICAR_GRADOS, preserve_topology=True)
        partes = list(simple.geoms) if simple.geom_type == "MultiPolygon" else [simple]
        # Solo el borde exterior de cada parte, con 3 decimales (~100 m): alcanza para "¿en qué provincia estoy?".
        anillos = [[[round(x, 3), round(y, 3)] for x, y in p.exterior.coords] for p in partes if p.area > 1e-5]
        minx, miny, maxx, maxy = r["geom"].bounds
        regiones.append({
            "id": rid,
            "pais": r["pais"],
            "nombre": r["nombre"],
            "nombre_en": r["nombre_en"],
            "iso": r["iso"],
            "recuadro": [round(miny, 3), round(minx, 3), round(maxy, 3), round(maxx, 3)],
            "anillos": anillos,
        })

    (salida / "extract.json").write_text(json.dumps({"directory": str(salida / "pbf"), "extracts": extractos}, indent=1))
    (salida / "regiones.json").write_text(json.dumps(regiones, ensure_ascii=False))
    print(f"{len(regiones)} regiones:", ", ".join(r["nombre"] for r in regiones))


if __name__ == "__main__":
    main()
