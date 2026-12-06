#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Valida la compuerta sobre un dataset externo de TABACO (positivos).

Pensado para datasets que vienen en .zip con una carpeta de imágenes, como el
de hojas de tabaco en macro con máscaras de manchas.

Comprueba cuántas imágenes acepta la compuerta. Si el modelo funciona, debería
aceptar casi todas: son hojas de tabaco.

Uso:
    python scripts/validar_gate_externo.py ^
        --zip "C:\\Users\\Ale\\Downloads\\archive.zip" ^
        --modelo "app_movil\\assets\\modelo\\agroia_gate_float16.tflite" ^
        --meta "modelos\\compuerta\\gate_meta.json" ^
        --prefijo "data1/data1/imgs/" ^
        --solo-originales ^
        --n 200

Requiere: pillow, numpy, ai-edge-litert (ver requirements.txt)
"""

from __future__ import annotations

import argparse
import io
import json
import random
import zipfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageOps

try:
    from tflite_runtime.interpreter import Interpreter
except ImportError:
    try:
        from ai_edge_litert.interpreter import Interpreter
    except ImportError:  # pragma: no cover
        import tensorflow as tf  # type: ignore

        Interpreter = tf.lite.Interpreter

IMG_SIZE = 224
EXTENSIONES = (".png", ".jpg", ".jpeg", ".webp", ".bmp")
UMBRAL_POR_DEFECTO = 0.59


def cargar_umbral(meta: Path | None) -> float:
    if meta and meta.is_file():
        datos = json.loads(meta.read_text(encoding="utf-8"))
        return float(datos.get("umbral", UMBRAL_POR_DEFECTO))
    return UMBRAL_POR_DEFECTO


def listar_desde_zip(ruta: Path, prefijo: str, solo_originales: bool) -> list[str]:
    with zipfile.ZipFile(ruta) as z:
        nombres = [
            n
            for n in z.namelist()
            if n.startswith(prefijo) and n.lower().endswith(EXTENSIONES)
        ]
    if solo_originales:
        nombres = [
            n for n in nombres
            if not Path(n).name.lower().startswith("augmented")
        ]
    return nombres


def main() -> None:
    parser = argparse.ArgumentParser(description="Valida la compuerta con tabaco externo")
    parser.add_argument("--zip", type=Path, required=True)
    parser.add_argument("--modelo", type=Path, required=True)
    parser.add_argument("--meta", type=Path, default=None)
    parser.add_argument("--prefijo", default="", help="Carpeta dentro del zip")
    parser.add_argument("--solo-originales", action="store_true",
                        help="Excluye archivos que empiecen por 'augmented'")
    parser.add_argument("--n", type=int, default=200)
    parser.add_argument("--umbral", type=float, default=None)
    parser.add_argument("--salida", type=Path, default=None)
    args = parser.parse_args()

    umbral = args.umbral if args.umbral is not None else cargar_umbral(args.meta)

    interprete = Interpreter(model_path=str(args.modelo))
    interprete.allocate_tensors()
    entrada_det = interprete.get_input_details()[0]
    salida_det = interprete.get_output_details()[0]

    nombres = listar_desde_zip(args.zip, args.prefijo, args.solo_originales)
    if not nombres:
        raise SystemExit(f"No hay imágenes en {args.zip} con prefijo '{args.prefijo}'")

    random.Random(3).shuffle(nombres)
    nombres = nombres[: args.n]
    print(f"Imágenes a evaluar: {len(nombres)} (umbral {umbral:.3f})")

    probs: list[float] = []
    with zipfile.ZipFile(args.zip) as z:
        for nombre in nombres:
            try:
                imagen = Image.open(io.BytesIO(z.read(nombre)))
                imagen = ImageOps.exif_transpose(imagen).convert("RGB")
            except Exception as error:  # noqa: BLE001
                print(f"  aviso: {nombre} ({error})")
                continue

            imagen = imagen.resize((IMG_SIZE, IMG_SIZE), Image.LANCZOS)
            arreglo = np.asarray(imagen, dtype=np.float32)[None, ...]
            interprete.set_tensor(entrada_det["index"], arreglo)
            interprete.invoke()
            probs.append(float(interprete.get_tensor(salida_det["index"]).reshape(-1)[0]))

    if not probs:
        raise SystemExit("No se pudo procesar ninguna imagen")

    p = np.array(probs)
    aceptados = float((p >= umbral).mean()) * 100

    print()
    print("=" * 60)
    print("COMPUERTA sobre tabaco externo")
    print("=" * 60)
    print(f"  n            = {len(p)}")
    print(f"  prob media   = {p.mean():.3f}")
    print(f"  prob mediana = {np.median(p):.3f}")
    print(f"  min / max    = {p.min():.3f} / {p.max():.3f}")
    print(f"  aceptados    = {aceptados:.1f}%")
    print()
    print("  umbral   aceptados")
    for t in (0.3, 0.4, 0.5, 0.59, 0.7, 0.8):
        print(f"  {t:.2f}     {float((p >= t).mean()) * 100:5.1f}%")

    if args.salida:
        args.salida.mkdir(parents=True, exist_ok=True)
        with open(args.salida / "probabilidades.csv", "w", encoding="utf-8") as f:
            f.write("archivo,prob_tabaco,aceptado\n")
            for nombre, prob in zip(nombres, probs):
                f.write(f"{nombre},{prob:.6f},{int(prob >= umbral)}\n")
        print(f"\nCSV: {args.salida / 'probabilidades.csv'}")


if __name__ == "__main__":
    main()
