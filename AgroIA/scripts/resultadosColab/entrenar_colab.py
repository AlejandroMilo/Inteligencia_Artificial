"""
Entrenamiento en Google Colab para AgroIA
==========================================
Sistema móvil offline para identificación de enfermedades del tabaco.

Instrucciones:
1. Sube este archivo y la carpeta datasets/ a Google Colab
2. Cambia el runtime a GPU (Runtime > Cambiar tipo de runtime > GPU)
3. Ejecuta: %run entrenar_colab.py
4. Descarga los resultados de modelos/ y resultados/
"""

import os
import csv
import datetime
from pathlib import Path

import numpy as np
from PIL import Image

import tensorflow as tf
from tensorflow import keras
from tensorflow.keras import layers
from tensorflow.keras.applications import MobileNetV2
from tensorflow.keras.callbacks import EarlyStopping, ModelCheckpoint, ReduceLROnPlateau
from sklearn.metrics import classification_report, confusion_matrix
import matplotlib.pyplot as plt

# ============================================================================
# CONFIGURACIÓN
# ============================================================================
SEED = 42
IMG_SIZE = (256, 256)
BATCH_SIZE = 32
EPOCHS = 50
LEARNING_RATE = 1e-4
NUM_CLASSES = 16

# En Colab, los archivos se suben manteniendo la estructura relativa
# Asumimos que este script está en la raíz del proyecto
PROJECT_ROOT = Path.cwd()
DATASET_BASE = PROJECT_ROOT / "datasets" / "originales" / "TPDD_TLA" / "TLA"
PARTICIONES_CSV = PROJECT_ROOT / "datasets" / "particiones" / "particion_dataset.csv"
MODELO_DIR = PROJECT_ROOT / "modelos" / "entrenamiento"
METRICAS_DIR = PROJECT_ROOT / "resultados" / "metricas"
GRAFICOS_DIR = PROJECT_ROOT / "resultados" / "graficos"

CLASES = [
    "anthracnose", "black_shank", "brown_spot", "cmv", "frog_eye",
    "genetic_abnormality", "healthy", "nematodes", "potato_tuber_moth",
    "pvy", "sunscald", "target_spot", "tmv", "tswv",
    "weather_fleck", "wildfire",
]

ETIQUETAS_ESPANOL = {
    "anthracnose": "Antracnosis",
    "black_shank": "Pie negro",
    "brown_spot": "Mancha parda",
    "cmv": "Virus del mosaico del pepino",
    "frog_eye": "Mancha ojo de rana",
    "genetic_abnormality": "Alteración genética",
    "healthy": "Hoja sana",
    "nematodes": "Daño asociado a nematodos",
    "potato_tuber_moth": "Daño asociado a polilla del tubérculo",
    "pvy": "Virus Y de la papa",
    "sunscald": "Quemadura solar",
    "target_spot": "Mancha objetivo",
    "tmv": "Virus del mosaico del tabaco",
    "tswv": "Virus de la marchitez manchada",
    "weather_fleck": "Moteado por ozono",
    "wildfire": "Tizón bacteriano del tabaco",
}

# ============================================================================
# FUNCIONES
# ============================================================================

def set_seed(seed=SEED):
    os.environ["PYTHONHASHSEED"] = str(seed)
    np.random.seed(seed)
    tf.random.set_seed(seed)

def cargar_particiones(csv_path):
    items = {"train": [], "val": [], "test": []}
    with open(csv_path, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            split = row["split"]
            if split in items:
                items[split].append(row)
    return items["train"], items["val"], items["test"]

def cargar_imagen(item):
    ruta_completa = PROJECT_ROOT / item["archivo"]
    imagen = Image.open(ruta_completa).convert("RGB")
    imagen = imagen.resize(IMG_SIZE, Image.LANCZOS)
    array = np.array(imagen, dtype=np.float32)
    array = (array / 127.5) - 1.0
    etiqueta = CLASES.index(item["clase"])
    return array, etiqueta

def crear_dataset(items, batch_size=BATCH_SIZE, shuffle=False):
    def generador():
        indices = list(range(len(items)))
        if shuffle:
            np.random.shuffle(indices)
        for idx in indices:
            item = items[idx]
            imagen, etiqueta = cargar_imagen(item)
            yield imagen, etiqueta

    dataset = tf.data.Dataset.from_generator(
        generador,
        output_signature=(
            tf.TensorSpec(shape=(IMG_SIZE[0], IMG_SIZE[1], 3), dtype=tf.float32),
            tf.TensorSpec(shape=(), dtype=tf.int32),
        )
    )
    if shuffle:
        dataset = dataset.shuffle(buffer_size=len(items), seed=SEED)
    dataset = dataset.batch(batch_size)
    dataset = dataset.prefetch(tf.data.AUTOTUNE)
    return dataset

def construir_modelo():
    base_model = MobileNetV2(
        input_shape=(IMG_SIZE[0], IMG_SIZE[1], 3),
        include_top=False,
        weights="imagenet",
        pooling="avg",
    )
    base_model.trainable = False

    entradas = keras.Input(shape=(IMG_SIZE[0], IMG_SIZE[1], 3))
    x = base_model(entradas, training=False)
    x = layers.Dropout(0.3)(x)
    salidas = layers.Dense(NUM_CLASSES, activation="softmax")(x)

    modelo = keras.Model(entradas, salidas)
    modelo.compile(
        optimizer=keras.optimizers.Adam(learning_rate=LEARNING_RATE),
        loss="sparse_categorical_crossentropy",
        metrics=["accuracy"],
    )
    return modelo

def main():
    print("=" * 60)
    print("ENTRENAMIENTO EN COLAB — AgroIA")
    print("=" * 60)
    set_seed(SEED)

    print(f"\nDirectorio de trabajo: {PROJECT_ROOT}")
    print(f"TensorFlow version: {tf.__version__}")
    print(f"GPU disponible: {tf.config.list_physical_devices('GPU')}")

    print("\n[1/6] Cargando particiones...")
    items_train, items_val, items_test = cargar_particiones(PARTICIONES_CSV)
    print(f"  Train: {len(items_train)} | Val: {len(items_val)} | Test: {len(items_test)}")

    print("\n[2/6] Creando datasets de TensorFlow...")
    train_ds = crear_dataset(items_train, shuffle=True)
    val_ds = crear_dataset(items_val, shuffle=False)
    test_ds = crear_dataset(items_test, shuffle=False)

    print("\n[3/6] Construyendo modelo MobileNetV2...")
    modelo = construir_modelo()
    modelo.summary()

    print("\n[4/6] Entrenando modelo...")
    callbacks = [
        EarlyStopping(monitor="val_loss", patience=10, restore_best_weights=True, verbose=1),
        ReduceLROnPlateau(monitor="val_loss", factor=0.5, patience=5, min_lr=1e-7, verbose=1),
        ModelCheckpoint(
            filepath=str(MODELO_DIR / "mejor_modelo.keras"),
            monitor="val_loss", save_best_only=True, verbose=1,
        ),
    ]

    MODELO_DIR.mkdir(parents=True, exist_ok=True)
    METRICAS_DIR.mkdir(parents=True, exist_ok=True)
    GRAFICOS_DIR.mkdir(parents=True, exist_ok=True)

    historial = modelo.fit(
        train_ds, validation_data=val_ds, epochs=EPOCHS,
        callbacks=callbacks, verbose=1,
    )

    print("\n[5/6] Evaluando en conjunto de test...")
    y_true, y_pred = [], []
    for imagenes, etiquetas in test_ds:
        predicciones = modelo.predict(imagenes, verbose=0)
        y_pred.extend(np.argmax(predicciones, axis=1))
        y_true.extend(etiquetas.numpy())

    y_true = np.array(y_true)
    y_pred = np.array(y_pred)
    accuracy = np.mean(y_true == y_pred)
    print(f"  Accuracy en test: {accuracy:.4f}")

    reporte = classification_report(
        y_true, y_pred,
        target_names=[ETIQUETAS_ESPANOL[c] for c in CLASES],
        output_dict=True, zero_division=0,
    )
    matriz = confusion_matrix(y_true, y_pred)

    # Guardar modelo
    modelo.save(str(MODELO_DIR / "modelo_base_agroia.keras"))
    print(f"\nModelo guardado en: {MODELO_DIR / 'modelo_base_agroia.keras'}")

    # Guardar métricas
    lineas = [
        "=" * 60,
        "MÉTRICAS DE ENTRENAMIENTO — AgroIA",
        "=" * 60,
        f"Fecha: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        f"Semilla: {SEED}",
        f"Imagen tamaño: {IMG_SIZE}",
        f"Clases: {NUM_CLASSES}",
        f"Accuracy en test: {accuracy:.4f}",
        "",
        "Métricas por clase:",
        "-" * 60,
    ]
    for clase in CLASES:
        nombre = ETIQUETAS_ESPANOL[clase]
        met = reporte[nombre]
        lineas.append(
            f"  {nombre:<40} prec={met['precision']:.3f} "
            f"rec={met['recall']:.3f} f1={met['f1-score']:.3f} "
            f"soporte={met['support']}"
        )
    lineas.append("")
    lineas.append(
        f"Macro avg: f1={reporte['macro avg']['f1-score']:.3f} | "
        f"Weighted avg: f1={reporte['weighted avg']['f1-score']:.3f}"
    )

    with open(METRICAS_DIR / "metricas_entrenamiento.md", "w", encoding="utf-8") as f:
        f.write("\n".join(lineas))
    print(f"Métricas guardadas en: {METRICAS_DIR / 'metricas_entrenamiento.md'}")

    # Matriz de confusión
    plt.figure(figsize=(12, 10))
    matriz_norm = matriz.astype("float") / matriz.sum(axis=1)[:, np.newaxis]
    plt.imshow(matriz_norm, interpolation="nearest", cmap="Blues")
    plt.title("Matriz de Confusión (normalizada por fila)")
    plt.colorbar()
    ticks = np.arange(NUM_CLASSES)
    plt.xticks(ticks, [ETIQUETAS_ESPANOL[c] for c in CLASES], rotation=45, ha="right")
    plt.yticks(ticks, [ETIQUETAS_ESPANOL[c] for c in CLASES])
    plt.ylabel("Etiqueta real")
    plt.xlabel("Etiqueta predicha")
    plt.tight_layout()
    plt.savefig(GRAFICOS_DIR / "matriz_confusion.png", dpi=150, bbox_inches="tight")
    plt.close()
    print(f"Matriz guardada en: {GRAFICOS_DIR / 'matriz_confusion.png'}")

    print("\n" + "=" * 60)
    print("ENTRENAMIENTO COMPLETADO")
    print("=" * 60)

if __name__ == "__main__":
    main()