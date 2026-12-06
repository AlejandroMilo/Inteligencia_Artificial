"""
Entrenamiento del modelo base para AgroIA
=========================================
Sistema móvil offline para identificación de enfermedades del tabaco.

Este script:
1. Lee las particiones de datos desde datasets/particiones/particion_dataset.csv
2. Carga y preprocesa imágenes (256x256, RGB, normalización MobileNetV2)
3. Construye un modelo MobileNetV2 con transferencia de aprendizaje (16 clases)
4. Entrena con early stopping y guarda el mejor modelo
5. Evalúa en el conjunto de test y genera métricas + matriz de confusión

Requisitos:
    pip install tensorflow numpy pandas scikit-learn matplotlib pillow

Uso:
    python entrenar_modelo.py
"""

import os
import csv
import json
import datetime
from pathlib import Path

import numpy as np
import pandas as pd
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

# Rutas del proyecto (relativas a la carpeta AgroIA/)
PROJECT_ROOT = Path(__file__).resolve().parent
PARTICIONES_CSV = PROJECT_ROOT / "datasets" / "particiones" / "particion_dataset.csv"
DATASET_BASE = PROJECT_ROOT / "datasets" / "originales" / "TPDD_TLA" / "TLA"
MODELO_ENTRENAMIENTO_DIR = PROJECT_ROOT / "modelos" / "entrenamiento"
METRICAS_DIR = PROJECT_ROOT / "resultados" / "metricas"
GRAFICOS_DIR = PROJECT_ROOT / "resultados" / "graficos"

# Clases (orden alfabético para consistencia con el dataset)
CLASES = [
    "anthracnose",
    "black_shank",
    "brown_spot",
    "cmv",
    "frog_eye",
    "genetic_abnormality",
    "healthy",
    "nematodes",
    "potato_tuber_moth",
    "pvy",
    "sunscald",
    "target_spot",
    "tmv",
    "tswv",
    "weather_fleck",
    "wildfire",
]

# Nombres en español (de clases_agroia.json)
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


def set_seed(seed: int = SEED):
    """Fija la semilla aleatoria para reproducibilidad."""
    os.environ["PYTHONHASHSEED"] = str(seed)
    np.random.seed(seed)
    tf.random.set_seed(seed)


def cargar_particiones(csv_path: Path):
    """
    Lee el archivo particion_dataset.csv y devuelve tres listas:
    (train_items, val_items, test_items)
    Cada item es un dict con: archivo, split, clase, etiqueta_espanol, origen, es_aumentada, es_paste
    """
    items = {"train": [], "val": [], "test": []}
    with open(csv_path, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            split = row["split"]
            if split in items:
                items[split].append(row)
    return items["train"], items["val"], items["test"]


def cargar_imagen_y_etiqueta(item: dict, dataset_base: Path):
    """
    Carga una imagen desde disco y devuelve (imagen_array, etiqueta_int).
    La ruta en el CSV es relativa al proyecto, ejemplo:
    datasets/originales/TPDD_TLA/TLA/train/anthracnose/TV3_4_IMG_0139.jpg
    """
    ruta_relativa = item["archivo"]
    # La ruta ya empieza con datasets/originales/... así que se une con PROJECT_ROOT
    ruta_completa = PROJECT_ROOT / ruta_relativa
    imagen = Image.open(ruta_completa).convert("RGB")
    imagen = imagen.resize(IMG_SIZE, Image.LANCZOS)
    array = np.array(imagen, dtype=np.float32)
    # Normalización MobileNetV2: escala a [-1, 1]
    array = (array / 127.5) - 1.0
    etiqueta = CLASES.index(item["clase"])
    return array, etiqueta


def crear_dataset_generador(items: list, dataset_base: Path, batch_size: int, shuffle: bool = False):
    """
    Crea un tf.data.Dataset a partir de una lista de items del CSV.
    Usa un generador de Python para cargar imágenes bajo demanda (ahorra memoria).
    """
    def generador():
        indices = list(range(len(items)))
        if shuffle:
            np.random.shuffle(indices)
        for idx in indices:
            item = items[idx]
            imagen, etiqueta = cargar_imagen_y_etiqueta(item, dataset_base)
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


def construir_modelo(input_shape=(256, 256, 3), num_classes=NUM_CLASSES, learning_rate=LEARNING_RATE):
    """
    Construye MobileNetV2 con transferencia de aprendizaje.
    - Carga pesos pre-trenados en ImageNet (sin la cima)
    - Congela la base inicialmente
    - Agrega GlobalAveragePooling2D + Dropout + Dense(num_classes, softmax)
    """
    base_model = MobileNetV2(
        input_shape=input_shape,
        include_top=False,
        weights="imagenet",
        pooling="avg",
    )
    base_model.trainable = False  # Congelar base (transferencia de aprendizaje)

    entradas = keras.Input(shape=input_shape)
    x = base_model(entradas, training=False)
    x = layers.Dropout(0.3)(x)
    salidas = layers.Dense(num_classes, activation="softmax")(x)

    modelo = keras.Model(entradas, salidas)
    modelo.compile(
        optimizer=keras.optimizers.Adam(learning_rate=learning_rate),
        loss="sparse_categorical_crossentropy",
        metrics=["accuracy"],
    )
    return modelo, base_model


def entrenar(modelo, train_ds, val_ds, epochs=EPOCHS, callbacks_list=None):
    """Entrena el modelo y devuelve el historial."""
    historial = modelo.fit(
        train_ds,
        validation_data=val_ds,
        epochs=epochs,
        callbacks=callbacks_list,
        verbose=1,
    )
    return historial


def evaluar_modelo(modelo, test_ds, items_test: list):
    """
    Evalúa el modelo en el conjunto de test.
    Devuelve un dict con métricas globales y por clase.
    """
    # Predicciones
    y_true = []
    y_pred = []
    y_pred_proba = []

    for imagenes, etiquetas in test_ds:
        predicciones = modelo.predict(imagenes, verbose=0)
        y_pred_proba.extend(predicciones)
        y_pred.extend(np.argmax(predicciones, axis=1))
        y_true.extend(etiquetas.numpy())

    y_true = np.array(y_true)
    y_pred = np.array(y_pred)
    y_pred_proba = np.array(y_pred_proba)

    # Métricas globales
    accuracy = np.mean(y_true == y_pred)

    # Reporte por clase
    reporte = classification_report(
        y_true, y_pred,
        target_names=[ETIQUETAS_ESPANOL[c] for c in CLASES],
        output_dict=True,
        zero_division=0,
    )

    # Matriz de confusión
    matriz_confusion = confusion_matrix(y_true, y_pred)

    return {
        "accuracy": float(accuracy),
        "reporte_clase": reporte,
        "matriz_confusion": matriz_confusion,
        "y_true": y_true,
        "y_pred": y_pred,
        "y_pred_proba": y_pred_proba,
    }


def guardar_modelo(modelo, ruta: Path):
    """Guarda el modelo en formato Keras."""
    ruta.mkdir(parents=True, exist_ok=True)
    modelo.save(ruta / "modelo_base_agroia.keras")
    print(f"Modelo guardado en: {ruta / 'modelo_base_agroia.keras'}")


def guardar_metricas(resultados: dict, historial, ruta_metricas: Path, ruta_graficos: Path):
    """Guarda métricas en archivo de texto y matriz de confusión como imagen."""
    ruta_metricas.mkdir(parents=True, exist_ok=True)
    ruta_graficos.mkdir(parents=True, exist_ok=True)

    # Archivo de texto con métricas
    lineas = []
    lineas.append("=" * 60)
    lineas.append("MÉTRICAS DE ENTRENAMIENTO — AgroIA")
    lineas.append("=" * 60)
    lineas.append(f"Fecha: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    lineas.append(f"Semilla: {SEED}")
    lineas.append(f"Imagen tamaño: {IMG_SIZE}")
    lineas.append(f"Clases: {NUM_CLASSES}")
    lineas.append("")
    lineas.append(f"Accuracy en test: {resultados['accuracy']:.4f}")
    lineas.append("")
    lineas.append("Métricas por clase:")
    lineas.append("-" * 60)
    for clase in CLASES:
        nombre_esp = ETIQUETAS_ESPANOL[clase]
        met = resultados["reporte_clase"][nombre_esp]
        lineas.append(
            f"  {nombre_esp:<40} "
            f"prec={met['precision']:.3f} "
            f"rec={met['recall']:.3f} "
            f"f1={met['f1-score']:.3f} "
            f"soporte={met['support']}"
        )
    lineas.append("")
    lineas.append(f"Macro avg: prec={resultados['reporte_clase']['macro avg']['precision']:.3f} "
                  f"rec={resultados['reporte_clase']['macro avg']['recall']:.3f} "
                  f"f1={resultados['reporte_clase']['macro avg']['f1-score']:.3f}")
    lineas.append(f"Weighted avg: prec={resultados['reporte_clase']['weighted avg']['precision']:.3f} "
                  f"rec={resultados['reporte_clase']['weighted avg']['recall']:.3f} "
                  f"f1={resultados['reporte_clase']['weighted avg']['f1-score']:.3f}")

    with open(ruta_metricas / "metricas_entrenamiento.md", "w", encoding="utf-8") as f:
        f.write("\n".join(lineas))
    print(f"Métricas guardadas en: {ruta_metricas / 'metricas_entrenamiento.md'}")

    # Matriz de confusión como imagen
    plt.figure(figsize=(12, 10))
    matriz = resultados["matriz_confusion"]
    # Normalizar por fila (recall por clase)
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
    plt.savefig(ruta_graficos / "matriz_confusion.png", dpi=150, bbox_inches="tight")
    plt.close()
    print(f"Matriz de confusión guardada en: {ruta_graficos / 'matriz_confusion.png'}")


def main():
    print("=" * 60)
    print("ENTRENAMIENTO DEL MODELO BASE — AgroIA")
    print("=" * 60)

    # Fijar semilla
    set_seed(SEED)

    # 1. Cargar particiones
    print("\n[1/6] Cargando particiones de datos...")
    items_train, items_val, items_test = cargar_particiones(PARTICIONES_CSV)
    print(f"  Train: {len(items_train)} imágenes")
    print(f"  Val:   {len(items_val)} imágenes")
    print(f"  Test:  {len(items_test)} imágenes")

    # 2. Crear datasets de TensorFlow
    print("\n[2/6] Creando datasets de TensorFlow...")
    train_ds = crear_dataset_generador(items_train, DATASET_BASE, BATCH_SIZE, shuffle=True)
    val_ds = crear_dataset_generador(items_val, DATASET_BASE, BATCH_SIZE, shuffle=False)
    test_ds = crear_dataset_generador(items_test, DATASET_BASE, BATCH_SIZE, shuffle=False)

    # 3. Construir modelo
    print("\n[3/6] Construyendo modelo MobileNetV2...")
    modelo, base_model = construir_modelo()
    modelo.summary()

    # 4. Callbacks
    callbacks = [
        EarlyStopping(
            monitor="val_loss",
            patience=10,
            restore_best_weights=True,
            verbose=1,
        ),
        ReduceLROnPlateau(
            monitor="val_loss",
            factor=0.5,
            patience=5,
            min_lr=1e-7,
            verbose=1,
        ),
        ModelCheckpoint(
            filepath=str(MODELO_ENTRENAMIENTO_DIR / "mejor_modelo_entrenamiento.keras"),
            monitor="val_loss",
            save_best_only=True,
            verbose=1,
        ),
    ]

    # 5. Entrenar
    print("\n[4/6] Entrenando modelo...")
    historial = entrenar(modelo, train_ds, val_ds, epochs=EPOCHS, callbacks_list=callbacks)

    # 6. Evaluar en test
    print("\n[5/6] Evaluando en conjunto de test...")
    resultados = evaluar_modelo(modelo, test_ds, items_test)
    print(f"  Accuracy en test: {resultados['accuracy']:.4f}")

    # 7. Guardar modelo y métricas
    print("\n[6/6] Guardando modelo y métricas...")
    guardar_modelo(modelo, MODELO_ENTRENAMIENTO_DIR)
    guardar_metricas(resultados, historial, METRICAS_DIR, GRAFICOS_DIR)

    print("\n" + "=" * 60)
    print("ENTRENAMIENTO COMPLETADO")
    print("=" * 60)


if __name__ == "__main__":
    main()