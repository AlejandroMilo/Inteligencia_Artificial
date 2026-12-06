#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Evalúa la compuerta tabaco / otra_hoja sobre fotos REALES de celular.

Estructura esperada de --carpeta:
    fotos/
      tabaco/   *.jpg    (hojas de tabaco, varias condiciones)
      otra/     *.jpg    (otras hojas, manos, paredes, suelo...)

También acepta cualquier subcarpeta: las que contengan "tabaco" o "tobacco"
en el nombre se consideran positivas; el resto, negativas.

Uso:
    python evaluar_gate.py \\
        --modelo gate_salida/agroia_gate_float16.tflite \\
        --meta   gate_salida/gate_meta.json \\
        --carpeta fotos_reales \\
        --salida resultados/gate

Requisitos:
    pip install pillow numpy
    # intérprete: tensorflow  o  tflite-runtime
"""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageOps

try:
    from tflite_runtime.interpreter import Interpreter
except ImportError:
    try:
        # LiteRT: funciona en Windows/Linux/macOS sin TensorFlow completo.
        from ai_edge_litert.interpreter import Interpreter
    except ImportError:  # Colab / entorno con TensorFlow
        import tensorflow as tf  # type: ignore

        Interpreter = tf.lite.Interpreter

IMG_SIZE = 224
EXTENSIONES = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}


def cargar_interprete(ruta: Path) -> tuple[Interpreter, int, int]:
    interprete = Interpreter(model_path=str(ruta))
    interprete.allocate_tensors()
    entrada = interprete.get_input_details()[0]
    salida = interprete.get_output_details()[0]
    return interprete, entrada["index"], salida["index"]


def predecir(interprete: Interpreter, indice_entrada: int, indice_salida: int, ruta: Path) -> float | None:
    try:
        imagen = ImageOps.exif_transpose(Image.open(ruta)).convert("RGB")
    except OSError:
        return None

    imagen = imagen.resize((IMG_SIZE, IMG_SIZE), Image.LANCZOS)
    arreglo = np.asarray(imagen, dtype=np.float32)[None, ...]

    interprete.set_tensor(indice_entrada, arreglo)
    interprete.invoke()
    return float(interprete.get_tensor(indice_salida).reshape(-1)[0])


def es_positiva(carpeta: Path) -> bool:
    nombre = carpeta.name.lower()
    return "tabaco" in nombre or "tobacco" in nombre


def main() -> None:
    parser = argparse.ArgumentParser(description="Evalúa la compuerta con fotos reales")
    parser.add_argument("--modelo", type=Path, required=True)
    parser.add_argument("--meta", type=Path, default=None)
    parser.add_argument("--carpeta", type=Path, required=True)
    parser.add_argument("--salida", type=Path, default=Path("resultados_gate"))
    parser.add_argument("--umbral", type=float, default=None)
    args = parser.parse_args()

    umbral = args.umbral
    if umbral is None and args.meta and args.meta.is_file():
        umbral = float(json.loads(args.meta.read_text(encoding="utf-8"))["umbral"])
    if umbral is None:
        umbral = 0.5

    interprete, idx_entrada, idx_salida = cargar_interprete(args.modelo)

    registros: list[dict] = []
    for subcarpeta in sorted(p for p in args.carpeta.iterdir() if p.is_dir()):
        for ruta in sorted(p for p in subcarpeta.rglob("*") if p.suffix.lower() in EXTENSIONES):
            probabilidad = predecir(interprete, idx_entrada, idx_salida, ruta)
            if probabilidad is None:
                continue
            registros.append(
                {
                    "archivo": str(ruta),
                    "grupo": subcarpeta.name,
                    "real_tabaco": int(es_positiva(subcarpeta)),
                    "prob_tabaco": probabilidad,
                    "predicho": int(probabilidad >= umbral),
                }
            )

    if not registros:
        raise SystemExit(f"No se encontraron imágenes en {args.carpeta}")

    args.salida.mkdir(parents=True, exist_ok=True)
    with open(args.salida / "predicciones.csv", "w", newline="", encoding="utf-8") as f:
        escritor = csv.DictWriter(f, fieldnames=list(registros[0].keys()))
        escritor.writeheader()
        escritor.writerows(registros)

    y_true = np.array([r["real_tabaco"] for r in registros])
    y_prob = np.array([r["prob_tabaco"] for r in registros])

    print("=" * 62)
    print("EVALUACIÓN DE LA COMPUERTA — FOTOS REALES")
    print("=" * 62)
    print(f"Umbral: {umbral:.3f}")
    print("")

    print("Por grupo:")
    for grupo in sorted({r["grupo"] for r in registros}):
        del_grupo = [r for r in registros if r["grupo"] == grupo]
        media = float(np.mean([r["prob_tabaco"] for r in del_grupo]))
        aceptados = float(np.mean([r["predicho"] for r in del_grupo])) * 100
        print(f"  {grupo:<24} n={len(del_grupo):>3}  prob_media={media:.3f}  aceptados={aceptados:5.1f}%")

    print("")
    print("Tabla de umbrales:")
    print("  umbral     FAR      FRR    balanced    accuracy")
    for t in np.arange(0.10, 0.91, 0.05):
        pred = y_prob >= t
        far = float(np.mean(pred[y_true == 0])) if np.any(y_true == 0) else 0.0
        frr = float(np.mean(~pred[y_true == 1])) if np.any(y_true == 1) else 0.0
        balanced = 0.5 * ((1 - far) + (1 - frr))
        accuracy = float(np.mean(pred == y_true))
        marca = "  <-- actual" if abs(t - umbral) < 0.026 else ""
        print(
            f"  {t:.2f}    {far * 100:5.1f}%  {frr * 100:5.1f}%   "
            f"{balanced * 100:5.1f}%     {accuracy * 100:5.1f}%{marca}"
        )

    pred = y_prob >= umbral
    print("")
    print("Con el umbral actual:")
    print(f"  accuracy = {np.mean(pred == y_true) * 100:.2f}%")
    if np.any(y_true == 0):
        print(f"  FAR = {np.mean(pred[y_true == 0]) * 100:.2f}%  (otra hoja aceptada como tabaco)")
    if np.any(y_true == 1):
        print(f"  FRR = {np.mean(~pred[y_true == 1]) * 100:.2f}%  (tabaco rechazado)")

    print("")
    print(f"CSV: {args.salida / 'predicciones.csv'}")


if __name__ == "__main__":
    main()
