"""Entrenamiento del clasificador de 16 clases de AgroIA (EfficientNetB0).

Reconstruccion fiel de la celda 80 del cuaderno original de Colab,
guardado en `docs/cuaderno_entrenamiento_2026-11-12.ipynb`, que se ejecuto
el 2026-11-12 y produjo `modelos/entrenamiento/agroia_efficientnetb0.keras`.

El modelo entregado y sus metricas son los originales: este script no se ha
vuelto a ejecutar. Se incluye para que el entrenamiento sea reproducible.

Dos modos de uso:

1) Preparar las carpetas train/val/test desde la particion definitiva:

    python scripts/entrenar_efficientnet.py --preparar datos_entrenamiento ^
        --csv resultados/metricas/particion_definitiva.csv ^
        --origen datasets/originales/TPDD_TLA/TLA

2) Entrenar (requiere TensorFlow 2.x; en Colab use GPU):

    python scripts/entrenar_efficientnet.py ^
        --datos datos_entrenamiento --salida modelos/entrenamiento

Hiperparametros identicos a los del cuaderno: 224x224, batch 16, semilla 42,
pesos de clase balanceados, aumento moderado, dos fases (15 epocas con el
backbone congelado a 1e-3 y 10 epocas con las ultimas 30 capas a 1e-5).
"""

from __future__ import annotations

import argparse
import csv
import json
import shutil
import sys
from pathlib import Path

IMG_SIZE = (224, 224)
BATCH_SIZE = 16
SEED = 42
NUM_CLASES = 16
EXTENSIONES = {".jpg", ".jpeg", ".png"}


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(
        description="Entrena EfficientNetB0 para las 16 clases de AgroIA."
    )
    p.add_argument("--datos", type=Path,
                   help="Carpeta con subcarpetas train/, val/ y test/.")
    p.add_argument("--salida", type=Path, default=Path("modelos/entrenamiento"),
                   help="Donde guardar el modelo y el historial.")
    p.add_argument("--epocas-fase1", type=int, default=15)
    p.add_argument("--epocas-fase2", type=int, default=10)
    p.add_argument("--lr-fase1", type=float, default=1e-3)
    p.add_argument("--lr-fase2", type=float, default=1e-5)
    p.add_argument("--batch", type=int, default=BATCH_SIZE)
    p.add_argument("--seed", type=int, default=SEED)

    # Modo preparacion de datos
    p.add_argument("--preparar", type=Path,
                   help="Carpeta destino donde materializar el split.")
    p.add_argument("--csv", type=Path,
                   help="particion_definitiva.csv con columnas ruta/clase/split_nuevo.")
    p.add_argument("--origen", type=Path,
                   help="Raiz del dataset TLA (contiene train/, val/, test/).")
    return p.parse_args()


def preparar_datos(destino: Path, csv_path: Path, origen: Path) -> None:
    """Copia cada imagen a destino/<split_nuevo>/<clase>/<archivo>."""
    with open(csv_path, encoding="utf-8", errors="replace", newline="") as f:
        filas = list(csv.DictReader(f))

    copiados = 0
    faltantes = 0
    for fila in filas:
        split = fila["split_nuevo"]
        clase = fila["clase"]
        nombre = fila["archivo"]
        # La columna ruta apunta al split original del dataset.
        ruta = Path(fila["ruta"].replace("\\", "/"))
        partes = ruta.parts
        if "TLA" in partes:
            relativa = Path(*partes[partes.index("TLA") + 1:])
        else:
            relativa = Path(fila["split_original"]) / clase / nombre

        src = origen / relativa
        dst = destino / split / clase / nombre
        if not src.is_file():
            faltantes += 1
            continue
        if dst.exists():
            continue
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
        copiados += 1

    print(f"Imagenes copiadas: {copiados}")
    print(f"No encontradas   : {faltantes}")
    print(f"Destino          : {destino.resolve()}")


def contar_por_clase(carpeta: Path) -> dict[str, int]:
    return {
        sub.name: sum(1 for p in sub.iterdir() if p.suffix.lower() in EXTENSIONES)
        for sub in sorted(carpeta.iterdir())
        if sub.is_dir()
    }


def construir_modelo(tf, num_clases: int):
    aumento = tf.keras.Sequential([
        tf.keras.layers.RandomFlip("horizontal"),
        tf.keras.layers.RandomRotation(0.08),
        tf.keras.layers.RandomZoom(0.10),
        tf.keras.layers.RandomContrast(0.10),
    ], name="aumentacion")

    base = tf.keras.applications.EfficientNetB0(
        include_top=False, weights="imagenet", input_shape=(*IMG_SIZE, 3)
    )
    base.trainable = False

    entradas = tf.keras.Input(shape=(*IMG_SIZE, 3))
    x = aumento(entradas)
    x = base(x, training=False)
    x = tf.keras.layers.GlobalAveragePooling2D()(x)
    x = tf.keras.layers.Dropout(0.35)(x)
    salidas = tf.keras.layers.Dense(num_clases, activation="softmax")(x)

    return tf.keras.Model(entradas, salidas), base


def main() -> int:
    args = parse_args()

    if args.preparar:
        if not args.csv or not args.origen:
            print("ERROR: --preparar necesita --csv y --origen", file=sys.stderr)
            return 2
        preparar_datos(args.preparar, args.csv, args.origen)
        return 0

    if not args.datos:
        print("ERROR: falta --datos (o use --preparar)", file=sys.stderr)
        return 2

    import tensorflow as tf

    tf.keras.utils.set_random_seed(args.seed)

    datos = args.datos
    train_ds = tf.keras.utils.image_dataset_from_directory(
        datos / "train", image_size=IMG_SIZE, batch_size=args.batch,
        label_mode="int", shuffle=True, seed=args.seed,
    )
    val_ds = tf.keras.utils.image_dataset_from_directory(
        datos / "val", image_size=IMG_SIZE, batch_size=args.batch,
        label_mode="int", shuffle=False,
    )
    test_ds = tf.keras.utils.image_dataset_from_directory(
        datos / "test", image_size=IMG_SIZE, batch_size=args.batch,
        label_mode="int", shuffle=False,
    )

    clases = train_ds.class_names
    if len(clases) != NUM_CLASES:
        print(f"ERROR: se esperaban {NUM_CLASES} clases y hay {len(clases)}",
              file=sys.stderr)
        return 1

    autotune = tf.data.AUTOTUNE
    train_ds = train_ds.prefetch(autotune)
    val_ds = val_ds.prefetch(autotune)
    test_ds = test_ds.prefetch(autotune)

    conteos = contar_por_clase(datos / "train")
    total = sum(conteos.values())
    pesos = {i: total / (NUM_CLASES * conteos[c]) for i, c in enumerate(clases)}

    print(f"TensorFlow: {tf.__version__}")
    print(f"GPU: {tf.config.list_physical_devices('GPU')}")
    print(f"Clases ({len(clases)}): {clases}")
    print(f"Train: {total} imagenes")

    args.salida.mkdir(parents=True, exist_ok=True)
    ruta_mejor = args.salida / "mejor_efficientnetb0.keras"

    callbacks = [
        tf.keras.callbacks.ModelCheckpoint(
            filepath=str(ruta_mejor), monitor="val_accuracy",
            save_best_only=True, mode="max", verbose=1,
        ),
        tf.keras.callbacks.EarlyStopping(
            monitor="val_loss", patience=5, restore_best_weights=True, verbose=1,
        ),
        tf.keras.callbacks.ReduceLROnPlateau(
            monitor="val_loss", factor=0.3, patience=2, min_lr=1e-7, verbose=1,
        ),
    ]

    modelo, base = construir_modelo(tf, NUM_CLASES)

    modelo.compile(
        optimizer=tf.keras.optimizers.Adam(learning_rate=args.lr_fase1),
        loss="sparse_categorical_crossentropy",
        metrics=["accuracy"],
    )
    print("\n========== FASE 1 (backbone congelado) ==========")
    h1 = modelo.fit(
        train_ds, validation_data=val_ds, epochs=args.epocas_fase1,
        class_weight=pesos, callbacks=callbacks,
    )

    base.trainable = True
    for capa in base.layers[:-30]:
        capa.trainable = False
    for capa in base.layers[-30:]:
        if isinstance(capa, tf.keras.layers.BatchNormalization):
            capa.trainable = False

    modelo.compile(
        optimizer=tf.keras.optimizers.Adam(learning_rate=args.lr_fase2),
        loss="sparse_categorical_crossentropy",
        metrics=["accuracy"],
    )
    print("\n========== FASE 2 (ultimas 30 capas) ==========")
    h2 = modelo.fit(
        train_ds, validation_data=val_ds, epochs=args.epocas_fase2,
        class_weight=pesos, callbacks=callbacks,
    )

    mejor = tf.keras.models.load_model(ruta_mejor)
    resultado = mejor.evaluate(val_ds, verbose=1)
    print(f"\nValidacion: loss={resultado[0]:.4f}  accuracy={resultado[1]:.4f}")

    # Copia con el nombre que usa la app, igual que en el cuaderno.
    destino = args.salida / "agroia_efficientnetb0.keras"
    shutil.copy2(ruta_mejor, destino)

    historial = []
    for fase, h in ((1, h1), (2, h2)):
        for i in range(len(h.history.get("accuracy", []))):
            historial.append({
                "fase": fase,
                "epoch": i,
                "accuracy": h.history["accuracy"][i],
                "loss": h.history["loss"][i],
                "val_accuracy": h.history["val_accuracy"][i],
                "val_loss": h.history["val_loss"][i],
            })
    with open(args.salida / "historial_efficientnetb0.csv", "w",
              encoding="utf-8", newline="") as f:
        escritor = csv.DictWriter(f, fieldnames=list(historial[0].keys()))
        escritor.writeheader()
        escritor.writerows(historial)

    with open(args.salida / "clases.json", "w", encoding="utf-8") as f:
        json.dump(clases, f, ensure_ascii=False, indent=4)

    print(f"\nModelo : {ruta_mejor}")
    print(f"Copia  : {destino}")
    print(f"Historial: {args.salida / 'historial_efficientnetb0.csv'}")
    print(f"Test disponible para evaluar con {len(list((datos / 'test').glob('*/*')))} imagenes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
