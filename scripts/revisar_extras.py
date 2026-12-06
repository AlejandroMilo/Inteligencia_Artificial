#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Revisa la carpeta `extras/` antes de subirla a Colab para reentrenar.

Comprueba:
  - que existan extras/tabaco y extras/otra
  - cuántas fotos hay de cada clase
  - que todas las imágenes se puedan abrir
  - resolución (avisa si son muy pequeñas)
  - duplicados exactos dentro de extras
  - fotos repetidas entre extras/tabaco y extras/otra
  - (opcional) fotos que ya están en TPDD -> fuga de datos

Uso:
    python scripts/revisar_extras.py --extras extras
    python scripts/revisar_extras.py --extras extras --tla datasets/originales/TPDD_TLA/TLA
"""

from __future__ import annotations

import argparse
import hashlib
from collections import Counter
from pathlib import Path

from PIL import Image, ImageOps

EXTENSIONES = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}
MINIMO_RECOMENDADO = 20
LADO_MINIMO = 400


def listar(carpeta: Path) -> list[Path]:
    if not carpeta.is_dir():
        return []
    return sorted(p for p in carpeta.rglob("*") if p.suffix.lower() in EXTENSIONES)


def huella(ruta: Path) -> str:
    return hashlib.md5(ruta.read_bytes()).hexdigest()


def revisar_grupo(nombre: str, carpeta: Path) -> tuple[list[Path], list[str]]:
    print(f"\n[{nombre}] {carpeta}")
    fotos = listar(carpeta)
    avisos: list[str] = []

    if not fotos:
        print("  (vacía)")
        avisos.append(f"{nombre}: no hay fotos")
        return fotos, avisos

    tamanos: list[tuple[int, int]] = []
    ilegibles: list[str] = []
    pequenas: list[str] = []

    for ruta in fotos:
        try:
            with Image.open(ruta) as im:
                im = ImageOps.exif_transpose(im)
                ancho, alto = im.size
                im.verify()
            tamanos.append((ancho, alto))
            if min(ancho, alto) < LADO_MINIMO:
                pequenas.append(ruta.name)
        except Exception:  # noqa: BLE001
            ilegibles.append(ruta.name)

    print(f"  fotos: {len(fotos)}")

    if tamanos:
        lados = [min(t) for t in tamanos]
        print(f"  resolución mínima: {min(lados)} px | máxima: {max(lados)} px")

    if len(fotos) < MINIMO_RECOMENDADO:
        avisos.append(
            f"{nombre}: solo {len(fotos)} fotos (se recomiendan {MINIMO_RECOMENDADO}+)"
        )
        print(f"  AVISO: pocas fotos ({len(fotos)} < {MINIMO_RECOMENDADO})")

    if pequenas:
        avisos.append(f"{nombre}: {len(pequenas)} fotos con lado < {LADO_MINIMO} px")
        print(f"  AVISO: {len(pequenas)} fotos pequeñas: {', '.join(pequenas[:5])}")

    if ilegibles:
        avisos.append(f"{nombre}: {len(ilegibles)} archivos ilegibles")
        print(f"  ERROR: no se pudieron abrir: {', '.join(ilegibles[:5])}")

    return fotos, avisos


def main() -> None:
    parser = argparse.ArgumentParser(description="Revisa extras/ antes de reentrenar")
    parser.add_argument("--extras", type=Path, default=Path("extras"))
    parser.add_argument("--tla", type=Path, default=None,
                        help="Carpeta TPDD/TLA para detectar fotos duplicadas")
    args = parser.parse_args()

    print("=" * 66)
    print("REVISION DE extras/ — AgroIA")
    print("=" * 66)

    tabaco, avisos_t = revisar_grupo("tabaco", args.extras / "tabaco")
    otra, avisos_o = revisar_grupo("otra", args.extras / "otra")
    avisos = avisos_t + avisos_o

    # Duplicados dentro de cada grupo
    for nombre, fotos in (("tabaco", tabaco), ("otra", otra)):
        hashes = Counter(huella(p) for p in fotos)
        repetidas = {h: n for h, n in hashes.items() if n > 1}
        if repetidas:
            avisos.append(f"{nombre}: {len(repetidas)} fotos duplicadas")
            print(f"\n  AVISO {nombre}: {len(repetidas)} grupos de fotos idénticas")

    # Misma foto en las dos clases (error grave)
    hashes_t = {huella(p): p for p in tabaco}
    hashes_o = {huella(p): p for p in otra}
    cruzadas = set(hashes_t) & set(hashes_o)
    if cruzadas:
        avisos.append(f"{len(cruzadas)} fotos están en tabaco y en otra")
        print("\n  ERROR: la misma foto está en las dos clases:")
        for h in list(cruzadas)[:5]:
            print(f"    {hashes_t[h].name}")

    # Fuga con TPDD
    if args.tla:
        print(f"\n[control] Comparando con TPDD: {args.tla}")
        hashes_tpdd = {huella(p) for p in listar(args.tla)}
        print(f"  fotos TPDD indexadas: {len(hashes_tpdd)}")
        for nombre, fotos in (("tabaco", tabaco), ("otra", otra)):
            fuga = [p for p in fotos if huella(p) in hashes_tpdd]
            if fuga:
                avisos.append(f"{nombre}: {len(fuga)} fotos ya están en TPDD")
                print(f"  AVISO {nombre}: {len(fuga)} fotos duplicadas de TPDD")

    print()
    print("=" * 66)
    if avisos:
        print("AVISOS")
        print("-" * 66)
        for aviso in avisos:
            print(f"  * {aviso}")
    else:
        print("TODO CORRECTO")
    print("=" * 66)

    if tabaco or otra:
        print("\nSiguiente paso (en PowerShell, desde la raíz del proyecto):")
        print('  Compress-Archive -Path "extras\\*" -DestinationPath "extras.zip" -Force')
        print("\nY en Colab, al entrenar:")
        print("  !python entrenar_gate_colab.py \\")
        print("    --tla /content/tla \\")
        print("    --plantvillage /content/plantvillage_segmented \\")
        print("    --extras /content/extras \\")
        print("    --repetir-extras 3 \\")
        print("    --salida /content/gate_salida")


if __name__ == "__main__":
    main()
