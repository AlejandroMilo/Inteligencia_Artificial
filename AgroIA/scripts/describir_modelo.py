#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Describe un modelo .keras sin necesidad de TensorFlow.

Un archivo .keras es un ZIP con:
    metadata.json    version de Keras y fecha de guardado
    config.json      arquitectura + configuracion de compilacion
    model.weights.h5 pesos

Este script lo abre y muestra la arquitectura de nivel superior, las capas de
aumento, la cabeza y la configuracion de entrenamiento (optimizador, loss,
metricas). Sirve para documentar un modelo cuyo script de entrenamiento no se
conservo.

Uso:
    python scripts/describir_modelo.py
    python scripts/describir_modelo.py --modelo "modelos/entrenamiento/agroia_efficientnetb0.keras"
"""

from __future__ import annotations

import argparse
import json
import zipfile
from pathlib import Path

RUTA_POR_DEFECTO = Path("modelos") / "entrenamiento" / "agroia_efficientnetb0.keras"


def describir(ruta: Path) -> None:
    if not ruta.is_file():
        raise SystemExit(f"No existe el archivo: {ruta}")

    with zipfile.ZipFile(ruta) as z:
        if "config.json" not in z.namelist():
            raise SystemExit("El archivo no parece un .keras valido (falta config.json)")

        try:
            meta = json.loads(z.read("metadata.json"))
        except KeyError:
            meta = {}

        cfg = json.loads(z.read("config.json"))

    print("=" * 72)
    print(f"MODELO: {ruta}")
    print("=" * 72)
    print(f"  tamano        : {ruta.stat().st_size / 1e6:.2f} MB")
    print(f"  clase Keras   : {cfg.get('class_name')}")
    print(f"  keras_version : {meta.get('keras_version', '?')}")
    print(f"  guardado      : {meta.get('date_saved', '?')}")

    interno = cfg.get("config", {})
    capas = interno.get("layers", [])

    print("\nARQUITECTURA (nivel superior)")
    print("-" * 72)
    for capa in capas:
        clase = capa.get("class_name")
        c = capa.get("config", {})
        nombre = c.get("name", "")
        detalle = []
        if "units" in c:
            detalle.append(f"units={c['units']}")
        if "activation" in c:
            detalle.append(f"activation={c['activation']}")
        if "rate" in c:
            detalle.append(f"rate={c['rate']}")
        if "trainable" in c:
            detalle.append(f"trainable={c['trainable']}")
        if clase == "Functional":
            detalle.append(f"capas_internas={len(c.get('layers', []))}")
        if clase == "Sequential":
            detalle.append(f"subcapas={len(c.get('layers', []))}")
        extra = ("  " + " ".join(detalle)) if detalle else ""
        print(f"  {clase:<24} {nombre}{extra}")

    # Capas de aumento
    for capa in capas:
        if capa.get("class_name") != "Sequential":
            continue
        print("\nAUMENTO DE DATOS (inactivo en inferencia)")
        print("-" * 72)
        for sub in capa.get("config", {}).get("layers", []):
            sc = sub.get("config", {})
            valores = {
                k: sc[k]
                for k in ("factor", "height_factor", "width_factor", "lower", "upper")
                if sc.get(k) is not None
            }
            print(f"  {sub.get('class_name'):<24} {valores}")

    comp = interno.get("compile_config") or cfg.get("compile_config")
    if comp:
        opt = comp.get("optimizer", {})
        print("\nCOMPILACION")
        print("-" * 72)
        print(f"  optimizer : {opt.get('class_name')}")
        lr = opt.get("config", {}).get("learning_rate")
        if lr is not None:
            print(f"  lr        : {lr:g}")
        print(f"  loss      : {comp.get('loss')}")
        print(f"  metrics   : {comp.get('metrics')}")

    print("\nNOTA")
    print("-" * 72)
    print("  El learning rate guardado es el de la ultima fase de entrenamiento,")
    print("  no necesariamente el inicial.")


def main() -> None:
    parser = argparse.ArgumentParser(description="Describe un modelo .keras sin TensorFlow")
    parser.add_argument("--modelo", type=Path, default=RUTA_POR_DEFECTO)
    args = parser.parse_args()
    describir(args.modelo)


if __name__ == "__main__":
    main()
