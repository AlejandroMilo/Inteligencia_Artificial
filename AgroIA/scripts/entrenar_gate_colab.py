#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Compuerta binaria tabaco / otra_hoja — AgroIA
=============================================

Entrena un clasificador binario que decide si una foto contiene una hoja de
tabaco o no. Se ejecuta ANTES del modelo de 16 clases, para que la app pueda
rechazar hojas de otros cultivos (PlantVillage) sin inventar un diagnóstico.

Diseño:
  - Positivos : TPDD/TLA (fotos de campo reales, 16 clases de tabaco).
  - Negativos : PlantVillage (otras hojas). Si existe la carpeta `segmented`,
                se recorta la hoja y se pega sobre fondos de campo reales
                (tomados de TPDD) para evitar el atajo "fondo de laboratorio".
  - Modelo    : MobileNetV3Small + cabeza sigmoide (1 salida = P(tabaco)).
  - Salida    : agroia_gate_float16.tflite + gate_meta.json + reporte.

Salidas (en --salida):
  agroia_gate_float16.tflite   modelo para la app Flutter
  gate_meta.json               umbral, tamaño de entrada, normalización
  reporte_gate.md              métricas, FAR/FRR y composición del dataset
  matriz_confusion.png
  curvas_umbral.png
  gate.keras                   modelo Keras (reproducibilidad)
  negativas/                   negativas generadas (train/val/test)

Uso en Colab:
  !python entrenar_gate_colab.py \
      --tla /content/tla \
      --plantvillage /content/plantvillage \
      --salida /content/gate_salida

Opcional (muy recomendado): fotos reales de tu celular con esta estructura:
  extras/tabaco/*.jpg     fotos de hojas de tabaco
  extras/otra/*.jpg       fotos de otras hojas, manos, paredes, suelo, etc.
  ...y añade --extras /content/extras
"""

from __future__ import annotations

import argparse
import json
import random
import shutil
from collections import Counter
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter, ImageOps
from scipy import ndimage

# TensorFlow, scikit-learn y matplotlib se importan de forma tolerante para
# poder probar la lógica de datos en un equipo sin TensorFlow (p. ej. Windows).
# En Colab están instalados y todo funciona con normalidad.
try:
    import tensorflow as tf
    from tensorflow import keras
    from tensorflow.keras import layers
except ImportError:  # pragma: no cover
    tf = None
    keras = None
    layers = None

try:
    from sklearn.metrics import confusion_matrix, roc_auc_score
except ImportError:  # pragma: no cover
    confusion_matrix = None
    roc_auc_score = None

try:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
except ImportError:  # pragma: no cover
    matplotlib = None
    plt = None


# ============================================================================
# CONFIGURACIÓN
# ============================================================================
IMG_SIZE = 224
NEG_POR_CLASE = 120          # negativas por clase de PlantVillage
FRAC_TRAIN, FRAC_VAL = 0.70, 0.15
FRAC_TEST = 0.15
SEMILLA = 42

EPOCHS_CONGELADO = 14
EPOCHS_FINO = 10
BATCH_SIZE = 32
LR_CONGELADO = 1e-3
LR_FINO = 1e-5

FAR_OBJETIVO = 0.05          # máximo de hojas ajenas aceptadas como tabaco
EXTENSIONES = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}

SINTETICAS = ("_paste", "_aug")   # imágenes sintéticas del split de TPDD


# ============================================================================
# UTILIDADES
# ============================================================================
def fijar_semilla(semilla: int = SEMILLA) -> None:
    random.seed(semilla)
    np.random.seed(semilla)
    tf.random.set_seed(semilla)


def es_imagen(ruta: Path) -> bool:
    return ruta.is_file() and ruta.suffix.lower() in EXTENSIONES


def es_sintetica(ruta: Path) -> bool:
    nombre = ruta.name.lower()
    return any(marca in nombre for marca in SINTETICAS)


def listar_imagenes(carpeta: Path) -> list[Path]:
    if not carpeta.is_dir():
        return []
    return sorted(p for p in carpeta.rglob("*") if es_imagen(p))


# ============================================================================
# 1. POSITIVOS: TPDD / TLA
# ============================================================================
def listar_positivos(tla_root: Path) -> dict[str, list[Path]]:
    """Divide las fotos reales de tabaco según el split original de TPDD."""
    splits: dict[str, list[Path]] = {"train": [], "val": [], "test": []}

    for split in splits:
        carpeta_split = tla_root / split
        if not carpeta_split.is_dir():
            raise FileNotFoundError(
                f"No se encontró {carpeta_split}. "
                f"¿Descomprimiste el zip de TLA en {tla_root}?"
            )
        for clase_dir in sorted(p for p in carpeta_split.iterdir() if p.is_dir()):
            for img in sorted(clase_dir.iterdir()):
                if es_imagen(img) and not es_sintetica(img):
                    splits[split].append(img)

    total = sum(len(v) for v in splits.values())
    if total < 200:
        raise RuntimeError(
            f"Solo se encontraron {total} fotos reales de tabaco. "
            "Revisa que --tla apunte a la carpeta con train/val/test."
        )
    return splits


# ============================================================================
# 2. NEGATIVOS: PlantVillage
# ============================================================================
def _parece_carpeta_de_clases(carpeta: Path) -> bool:
    """True si `carpeta` contiene subcarpetas con imágenes (estilo PlantVillage)."""
    try:
        subdirs = [p for p in carpeta.iterdir() if p.is_dir()]
    except (PermissionError, OSError):
        return False
    if len(subdirs) < 5:
        return False

    con_imagenes = 0
    for sub in subdirs:
        try:
            if any(es_imagen(p) for p in sub.iterdir()):
                con_imagenes += 1
        except (PermissionError, OSError):
            continue
    return con_imagenes >= 5


def descubrir_plantvillage(raiz: Path, excluir: Path | None = None) -> Path:
    """
    Localiza la carpeta que contiene las clases de PlantVillage.

    Prioriza `segmented` (hoja limpia, ideal para recomponer fondos), luego
    `color`, y si no, cualquier carpeta con subcarpetas de imágenes.
    """
    excluir_resuelto = excluir.resolve() if excluir else None

    candidatos = []
    for carpeta in [raiz, *raiz.rglob("*")]:
        if not carpeta.is_dir():
            continue
        if excluir_resuelto and excluir_resuelto in carpeta.resolve().parents:
            continue
        if _parece_carpeta_de_clases(carpeta):
            candidatos.append(carpeta)

    if not candidatos:
        raise FileNotFoundError(
            f"No se encontró la estructura de PlantVillage dentro de {raiz}. "
            "Debe haber una carpeta con subcarpetas tipo 'Tomato___Late_blight'."
        )

    for nombre in ("segmented", "color"):
        for carpeta in candidatos:
            if carpeta.name.lower() == nombre:
                return carpeta

    return candidatos[0]


def muestrear_negativas(
    carpeta_clases: Path,
    n_por_clase: int,
    rng: np.random.Generator,
) -> dict[str, list[Path]]:
    """Toma hasta `n_por_clase` imágenes por clase y las reparte en splits."""
    splits: dict[str, list[Path]] = {"train": [], "val": [], "test": []}

    for clase_dir in sorted(p for p in carpeta_clases.iterdir() if p.is_dir()):
        imagenes = [p for p in clase_dir.iterdir() if es_imagen(p)]
        if not imagenes:
            continue

        rng.shuffle(imagenes)
        seleccion = imagenes[:n_por_clase]
        n = len(seleccion)
        n_train = int(n * FRAC_TRAIN)
        n_val = int(n * FRAC_VAL)

        splits["train"].extend(seleccion[:n_train])
        splits["val"].extend(seleccion[n_train:n_train + n_val])
        splits["test"].extend(seleccion[n_train + n_val:])

    return splits


# ============================================================================
# 3. SEGMENTACIÓN Y COMPOSICIÓN SOBRE FONDOS DE CAMPO
# ============================================================================
def mascara_hoja(imagen: Image.Image) -> np.ndarray:
    """Máscara booleana de la hoja, robusta a fondos negros, grises o blancos."""
    if imagen.mode in ("RGBA", "LA"):
        alfa = np.asarray(imagen.getchannel("A"))
        if alfa.min() < 250 and (alfa > 8).mean() > 0.02:
            return alfa > 8

    arr = np.asarray(imagen.convert("RGB")).astype(np.float32)
    alto, ancho = arr.shape[:2]
    b = max(3, min(alto, ancho) // 40)

    borde = np.concatenate(
        [
            arr[:b].reshape(-1, 3),
            arr[-b:].reshape(-1, 3),
            arr[:, :b].reshape(-1, 3),
            arr[:, -b:].reshape(-1, 3),
        ]
    )
    fondo = np.median(borde, axis=0)
    distancia = np.linalg.norm(arr - fondo, axis=2)
    mascara = distancia > 26

    mascara = ndimage.binary_closing(mascara, iterations=2)
    mascara = ndimage.binary_opening(mascara, iterations=1)
    mascara = ndimage.binary_fill_holes(mascara)

    etiquetas, n = ndimage.label(mascara)
    if n > 1:
        tamanos = ndimage.sum(mascara, etiquetas, range(1, n + 1))
        mascara = etiquetas == (int(np.argmax(tamanos)) + 1)

    cobertura = mascara.mean()
    if cobertura < 0.05 or cobertura > 0.97:
        # Segmentación poco fiable: usar la imagen completa.
        return np.ones((alto, ancho), dtype=bool)
    return mascara


def construir_banco_fondos(
    tla_root: Path,
    rng: np.random.Generator,
    cantidad: int = 300,
    tam: int = 320,
) -> list[np.ndarray]:
    """
    Fondos de campo reales tomados de TPDD, muy desenfocados para que la hoja
    pegada destaque pero conserve textura y color naturales.
    """
    fotos = listar_imagenes(tla_root / "train")
    rng.shuffle(fotos)
    fotos = fotos[:cantidad]

    fondos: list[np.ndarray] = []
    for ruta in fotos:
        try:
            img = ImageOps.exif_transpose(Image.open(ruta)).convert("RGB")
        except OSError:
            continue
        img = ImageOps.fit(img, (tam, tam), method=Image.LANCZOS)
        img = img.filter(ImageFilter.GaussianBlur(radius=7))

        arreglo = np.asarray(img).astype(np.float32)
        factor = rng.uniform(0.75, 1.15)
        arreglo = np.clip(arreglo * factor + rng.uniform(-18, 18), 0, 255)
        fondos.append(arreglo.astype(np.uint8))

    if not fondos:
        raise RuntimeError("No se pudo construir el banco de fondos desde TPDD.")
    return fondos


def componer_negativa(
    ruta_hoja: Path,
    fondos: list[np.ndarray],
    rng: np.random.Generator,
) -> Image.Image | None:
    """Pega una hoja segmentada de PlantVillage sobre un fondo de campo."""
    try:
        original = ImageOps.exif_transpose(Image.open(ruta_hoja)).convert("RGB")
    except OSError:
        return None

    mascara = mascara_hoja(original)
    ys, xs = np.where(mascara)
    if len(ys) == 0:
        return None

    y0, y1 = ys.min(), ys.max() + 1
    x0, x1 = xs.min(), xs.max() + 1
    hoja = original.crop((x0, y0, x1, y1))
    alfa = (mascara[y0:y1, x0:x1] * 255).astype(np.uint8)

    # Suavizar el borde para que no se note el recorte.
    alfa_img = Image.fromarray(alfa, mode="L").filter(ImageFilter.GaussianBlur(1.2))
    hoja.putalpha(alfa_img)

    # Escala y rotación aleatorias.
    escala = rng.uniform(0.55, 0.98)
    lado = int(IMG_SIZE * escala)
    proporcion = min(lado / hoja.width, lado / hoja.height)
    nuevo = (max(1, int(hoja.width * proporcion)), max(1, int(hoja.height * proporcion)))
    hoja = hoja.resize(nuevo, Image.LANCZOS)

    angulo = rng.uniform(-28, 28)
    hoja = hoja.rotate(angulo, resample=Image.BICUBIC, expand=True)

    # Fondo: recorte aleatorio del banco.
    fondo = fondos[int(rng.integers(len(fondos)))]
    desplazamiento = rng.integers(0, fondo.shape[0] - IMG_SIZE + 1, size=2)
    lienzo = Image.fromarray(
        fondo[
            desplazamiento[0]:desplazamiento[0] + IMG_SIZE,
            desplazamiento[1]:desplazamiento[1] + IMG_SIZE,
        ]
    )

    # Posición aleatoria (puede sobresalir un poco).
    pos_x = int(rng.integers(-hoja.width // 6, IMG_SIZE - hoja.width + hoja.width // 6 + 1))
    pos_y = int(rng.integers(-hoja.height // 6, IMG_SIZE - hoja.height + hoja.height // 6 + 1))
    lienzo.paste(hoja, (pos_x, pos_y), hoja)
    return lienzo


def generar_negativas(
    rutas: list[Path],
    destino: Path,
    fondos: list[np.ndarray],
    rng: np.random.Generator,
) -> int:
    destino.mkdir(parents=True, exist_ok=True)
    generadas = 0

    for indice, ruta in enumerate(rutas):
        imagen = componer_negativa(ruta, fondos, rng)
        if imagen is None:
            continue
        salida = destino / f"neg_{indice:05d}.jpg"
        imagen.convert("RGB").save(salida, quality=92)
        generadas += 1

    return generadas


def repartir_extras(
    carpeta: Path,
    splits: dict[str, list[Path]],
    rng: np.random.Generator,
) -> int:
    """Reparte una carpeta de fotos reales (70/15/15) entre los splits."""
    fotos = listar_imagenes(carpeta)
    if not fotos:
        return 0

    rng.shuffle(fotos)
    n = len(fotos)
    n_train = max(1, int(n * FRAC_TRAIN))
    n_val = int(n * FRAC_VAL)

    splits["train"].extend(fotos[:n_train])
    splits["val"].extend(fotos[n_train:n_train + n_val])
    splits["test"].extend(fotos[n_train + n_val:])
    return n


def copiar_fotos(destino: Path, rutas: list[Path], prefijo: str) -> None:
    """Copia fotos reales ya listas (sin recomponer) al split de negativas."""
    for indice, ruta in enumerate(rutas):
        try:
            imagen = ImageOps.exif_transpose(Image.open(ruta)).convert("RGB")
        except OSError:
            continue
        imagen = ImageOps.fit(imagen, (IMG_SIZE, IMG_SIZE), method=Image.LANCZOS)
        imagen.save(destino / f"{prefijo}_{indice:05d}.jpg", quality=92)


# ============================================================================
# 4. PIPELINE tf.data
# ============================================================================
def decodificar(ruta: tf.Tensor, etiqueta: tf.Tensor):
    datos = tf.io.read_file(ruta)
    imagen = tf.io.decode_image(datos, channels=3, expand_animations=False)
    imagen = tf.image.resize(imagen, [IMG_SIZE, IMG_SIZE], method="bilinear")
    imagen = tf.cast(imagen, tf.float32)
    return imagen, etiqueta


def aumentar(imagen: tf.Tensor, etiqueta: tf.Tensor):
    """Aumentación fuerte, en [0,1], para simular fotos reales de celular."""
    imagen = imagen / 255.0

    imagen = tf.image.random_flip_left_right(imagen)
    imagen = tf.image.random_flip_up_down(imagen)
    imagen = tf.image.random_brightness(imagen, 0.18)
    imagen = tf.image.random_contrast(imagen, 0.80, 1.20)
    imagen = tf.image.random_saturation(imagen, 0.80, 1.20)
    imagen = tf.image.random_hue(imagen, 0.03)

    # Zoom / encuadre aleatorio.
    imagen = tf.image.resize(imagen, [250, 250], method="bilinear")
    imagen = tf.image.random_crop(imagen, [IMG_SIZE, IMG_SIZE, 3])

    imagen = tf.clip_by_value(imagen, 0.0, 1.0) * 255.0
    ruido = tf.random.normal(tf.shape(imagen), stddev=4.0)
    imagen = tf.clip_by_value(imagen + ruido, 0.0, 255.0)
    return imagen, etiqueta


def crear_dataset(
    rutas: list[Path],
    etiquetas: list[int],
    entrenamiento: bool,
    pesos_por_clase: dict[int, float] | None = None,
) -> tf.data.Dataset:
    rutas_txt = [str(p) for p in rutas]
    ds = tf.data.Dataset.from_tensor_slices(
        (rutas_txt, np.asarray(etiquetas, dtype=np.int32))
    )
    ds = ds.map(decodificar, num_parallel_calls=tf.data.AUTOTUNE)

    if entrenamiento:
        ds = ds.shuffle(min(len(rutas_txt), 5000), seed=SEMILLA, reshuffle_each_iteration=True)
        ds = ds.map(aumentar, num_parallel_calls=tf.data.AUTOTUNE)

        if pesos_por_clase is not None:
            tabla = tf.constant(
                [pesos_por_clase[0], pesos_por_clase[1]], dtype=tf.float32
            )
            ds = ds.map(
                lambda imagen, etiqueta: (imagen, etiqueta, tf.gather(tabla, etiqueta)),
                num_parallel_calls=tf.data.AUTOTUNE,
            )

    ds = ds.batch(BATCH_SIZE)
    ds = ds.prefetch(tf.data.AUTOTUNE)
    return ds


# ============================================================================
# 5. MODELO
# ============================================================================
def construir_modelo() -> tuple[keras.Model, keras.Model]:
    base = keras.applications.MobileNetV3Small(
        input_shape=(IMG_SIZE, IMG_SIZE, 3),
        include_top=False,
        weights="imagenet",
        pooling="avg",
        include_preprocessing=True,   # espera 0-255, igual que la app
    )
    base.trainable = False

    entradas = keras.Input(shape=(IMG_SIZE, IMG_SIZE, 3), name="imagen")
    x = base(entradas, training=False)
    x = layers.Dropout(0.25)(x)
    salidas = layers.Dense(1, activation="sigmoid", name="tabaco")(x)

    modelo = keras.Model(entradas, salidas, name="compuerta_tabaco")
    modelo.compile(
        optimizer=keras.optimizers.Adam(LR_CONGELADO),
        loss="binary_crossentropy",
        metrics=["accuracy", keras.metrics.AUC(name="auc")],
    )
    return modelo, base


# ============================================================================
# 6. UMBRAL Y MÉTRICAS
# ============================================================================
def tabla_umbrales(y_true: np.ndarray, y_prob: np.ndarray) -> list[dict]:
    filas = []
    for umbral in np.arange(0.05, 0.955, 0.005):
        pred = y_prob >= umbral
        negativos = y_true == 0
        positivos = y_true == 1

        far = float(np.mean(pred[negativos])) if negativos.any() else 0.0
        frr = float(np.mean(~pred[positivos])) if positivos.any() else 0.0
        tpr, tnr = 1.0 - frr, 1.0 - far

        filas.append(
            {
                "umbral": round(float(umbral), 3),
                "far": far,
                "frr": frr,
                "tpr": tpr,
                "tnr": tnr,
                "balanced": 0.5 * (tpr + tnr),
            }
        )
    return filas


def elegir_umbral(tabla: list[dict]) -> dict:
    """Prefiere FAR <= objetivo maximizando TPR; si no, mejor balanced accuracy."""
    candidatos = [f for f in tabla if f["far"] <= FAR_OBJETIVO]
    if candidatos:
        return max(candidatos, key=lambda f: (f["tpr"], f["balanced"]))
    return max(tabla, key=lambda f: f["balanced"])


def evaluar(modelo: keras.Model, ds: tf.data.Dataset):
    y_true: list[int] = []
    y_prob: list[float] = []

    for imagenes, etiquetas in ds:
        probabilidades = modelo.predict(imagenes, verbose=0).reshape(-1)
        y_prob.extend(probabilidades.tolist())
        y_true.extend(etiquetas.numpy().tolist())

    return np.asarray(y_true), np.asarray(y_prob)


def metricas_binarias(y_true: np.ndarray, y_prob: np.ndarray, umbral: float) -> dict:
    """Métricas completas para un umbral concreto (clase positiva = tabaco)."""
    pred = y_prob >= umbral
    real_pos = y_true == 1
    real_neg = ~real_pos

    tp = int(np.sum(pred & real_pos))
    tn = int(np.sum(~pred & real_neg))
    fp = int(np.sum(pred & real_neg))
    fn = int(np.sum(~pred & real_pos))

    far = fp / max(1, fp + tn)
    frr = fn / max(1, fn + tp)
    precision = tp / max(1, tp + fp)
    recall = tp / max(1, tp + fn)
    accuracy = (tp + tn) / max(1, int(len(y_true)))
    balanced = 0.5 * ((1.0 - far) + (1.0 - frr))

    return {
        "tn": tn,
        "fp": fp,
        "fn": fn,
        "tp": tp,
        "far": far,
        "frr": frr,
        "precision": precision,
        "recall": recall,
        "accuracy": accuracy,
        "balanced": balanced,
    }


# ============================================================================
# 7. EXPORTACIÓN
# ============================================================================
def exportar_tflite(modelo: keras.Model, ruta: Path) -> bytes:
    convertidor = tf.lite.TFLiteConverter.from_keras_model(modelo)
    convertidor.optimizations = [tf.lite.Optimize.DEFAULT]
    convertidor.target_spec.supported_types = [tf.float16]
    tflite = convertidor.convert()
    ruta.write_bytes(tflite)
    return tflite


def verificar_tflite(ruta: Path, rutas: list[Path], modelo_keras: keras.Model) -> float:
    """Compara TFLite vs Keras en unas cuantas imágenes. Devuelve la diferencia máxima."""
    interprete = tf.lite.Interpreter(model_path=str(ruta))
    interprete.allocate_tensors()
    entrada_det = interprete.get_input_details()[0]
    salida_det = interprete.get_output_details()[0]

    diferencias = []
    for ruta_img in rutas[:8]:
        img = ImageOps.exif_transpose(Image.open(ruta_img)).convert("RGB")
        img = img.resize((IMG_SIZE, IMG_SIZE), Image.LANCZOS)
        arreglo = np.asarray(img, dtype=np.float32)[None, ...]

        interprete.set_tensor(entrada_det["index"], arreglo)
        interprete.invoke()
        prob_tflite = float(interprete.get_tensor(salida_det["index"]).reshape(-1)[0])
        prob_keras = float(modelo_keras.predict(arreglo, verbose=0).reshape(-1)[0])
        diferencias.append(abs(prob_tflite - prob_keras))

    return max(diferencias) if diferencias else 0.0


# ============================================================================
# 8. REPORTE
# ============================================================================
def escribir_reporte(
    ruta: Path,
    positivos: dict[str, list[Path]],
    negativos: dict[str, list[Path]],
    auc_val: float,
    auc_test: float,
    umbral: dict,
    filas: list[dict],
    met_val: dict,
    met_test: dict,
    composicion: Counter,
    diferencia_tflite: float,
    extras: dict,
    factor_extras: int,
) -> None:
    lineas = []
    lineas.append("=" * 66)
    lineas.append("COMPUERTA TABACO / OTRA_HOJA — AgroIA")
    lineas.append("=" * 66)
    lineas.append("")
    lineas.append("Composición del dataset")
    lineas.append("-" * 66)
    for split in ("train", "val", "test"):
        lineas.append(
            f"  {split:<5} tabaco={len(positivos[split]):>5}   "
            f"otra_hoja={len(negativos[split]):>5}"
        )
    lineas.append("")

    total_extras = sum(len(extras.get(k, [])) for k in ("tabaco", "otra"))
    if total_extras:
        lineas.append("Fotos reales de celular (--extras)")
        lineas.append("-" * 66)
        lineas.append(f"  tabaco={len(extras.get('tabaco', [])):>4}   "
                      f"otra={len(extras.get('otra', [])):>4}")
        lineas.append(f"  Sobremuestreo en train: x{factor_extras}")
        lineas.append("")
    else:
        lineas.append("Fotos reales de celular (--extras)")
        lineas.append("-" * 66)
        lineas.append("  No se usaron fotos reales del celular.")
        lineas.append("")

    lineas.append("Negativas por cultivo (PlantVillage)")
    lineas.append("-" * 66)
    for cultivo, cantidad in composicion.most_common():
        lineas.append(f"  {cultivo:<28} {cantidad:>5}")
    lineas.append("")
    lineas.append(f"AUC en validación: {auc_val:.4f}")
    lineas.append(f"AUC en test:       {auc_test:.4f}")
    lineas.append("")
    lineas.append("Umbral seleccionado en VALIDACION")
    lineas.append("-" * 66)
    lineas.append(f"  umbral = {umbral['umbral']:.3f}")
    lineas.append(f"  FAR validación = {met_val['far'] * 100:.2f}%")
    lineas.append(f"  FRR validación = {met_val['frr'] * 100:.2f}%")
    lineas.append("")
    lineas.append("Resultados independientes en TEST")
    lineas.append("-" * 66)
    lineas.append(f"  Accuracy          = {met_test['accuracy'] * 100:.2f}%")
    lineas.append(f"  Precision tabaco  = {met_test['precision'] * 100:.2f}%")
    lineas.append(f"  Recall tabaco     = {met_test['recall'] * 100:.2f}%")
    lineas.append(f"  FAR               = {met_test['far'] * 100:.2f}%")
    lineas.append(f"  FRR               = {met_test['frr'] * 100:.2f}%")
    lineas.append(f"  Balanced accuracy = {met_test['balanced'] * 100:.2f}%")
    lineas.append("")
    lineas.append("Matriz de confusión (test)")
    lineas.append("-" * 66)
    lineas.append(f"  tn={met_test['tn']}  fp={met_test['fp']}  "
                  f"fn={met_test['fn']}  tp={met_test['tp']}")
    lineas.append("")
    lineas.append("Curva de umbrales (validación, muestra)")
    lineas.append("-" * 66)
    lineas.append("  umbral     FAR      FRR    balanced")
    for fila in filas:
        if abs((fila["umbral"] * 100) % 10) < 0.01:
            lineas.append(
                f"  {fila['umbral']:.2f}    "
                f"{fila['far'] * 100:5.2f}%  "
                f"{fila['frr'] * 100:5.2f}%  "
                f"{fila['balanced'] * 100:5.2f}%"
            )
    lineas.append("")
    lineas.append(f"Diferencia máxima TFLite vs Keras: {diferencia_tflite:.6f}")
    lineas.append("")
    lineas.append("ADVERTENCIAS")
    lineas.append("-" * 66)
    lineas.append("  * Tomate, papa y pimiento son Solanáceas: sus hojas se parecen")
    lineas.append("    mucho al tabaco. Revisa el FAR solo en esas clases.")
    lineas.append("  * PlantVillage es de laboratorio; las negativas se recomponen")
    lineas.append("    sobre fondos de campo, pero NO sustituyen fotos reales.")
    lineas.append("  * El test incluye fotos del celular solo si se pasó --extras.")
    lineas.append("    Con pocas fotos reales, el resultado es orientativo.")
    lineas.append("")

    ruta.write_text("\n".join(lineas), encoding="utf-8")


def graficar(
    y_true: np.ndarray,
    y_prob: np.ndarray,
    umbral: dict,
    filas: list[dict],
    salida: Path,
) -> None:
    matriz = confusion_matrix(y_true, y_prob >= umbral["umbral"], labels=[0, 1])
    fig, eje = plt.subplots(figsize=(4.6, 4.0))
    eje.imshow(matriz, cmap="Blues")
    for (i, j), valor in np.ndenumerate(matriz):
        eje.text(j, i, str(valor), ha="center", va="center", fontsize=13)
    eje.set_xticks([0, 1], ["otra_hoja", "tabaco"])
    eje.set_yticks([0, 1], ["otra_hoja", "tabaco"])
    eje.set_xlabel("Predicho")
    eje.set_ylabel("Real")
    eje.set_title("Matriz de confusión (test)")
    fig.tight_layout()
    fig.savefig(salida / "matriz_confusion.png", dpi=150)
    plt.close(fig)

    umbrales = [f["umbral"] for f in filas]
    fig, eje = plt.subplots(figsize=(6.4, 4.2))
    eje.plot(umbrales, [f["far"] * 100 for f in filas], label="FAR (otra→tabaco)")
    eje.plot(umbrales, [f["frr"] * 100 for f in filas], label="FRR (tabaco→rechazo)")
    eje.axvline(umbral["umbral"], color="black", linestyle="--", linewidth=1)
    eje.set_xlabel("Umbral")
    eje.set_ylabel("Porcentaje")
    eje.set_title("Compromiso del umbral (validación)")
    eje.legend()
    eje.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(salida / "curvas_umbral.png", dpi=150)
    plt.close(fig)


# ============================================================================
# 9. MAIN
# ============================================================================
def main() -> None:
    parser = argparse.ArgumentParser(description="Entrena la compuerta tabaco/otra_hoja")
    parser.add_argument("--tla", type=Path, required=True, help="Carpeta TLA con train/val/test")
    parser.add_argument("--plantvillage", type=Path, required=True, help="Raíz de PlantVillage")
    parser.add_argument("--salida", type=Path, default=Path("gate_salida"))
    parser.add_argument("--extras", type=Path, default=None, help="Fotos reales: extras/tabaco y extras/otra")
    parser.add_argument(
        "--repetir-extras",
        type=int,
        default=1,
        help="Sobremuestrea las fotos reales de train N veces (1 = sin repetir)",
    )
    parser.add_argument("--neg-por-clase", type=int, default=NEG_POR_CLASE)
    args = parser.parse_args()

    fijar_semilla()
    rng = np.random.default_rng(SEMILLA)

    salida: Path = args.salida
    salida.mkdir(parents=True, exist_ok=True)

    print("=" * 66)
    print("COMPUERTA TABACO / OTRA_HOJA — AgroIA")
    print("=" * 66)

    # 1. Positivos
    print("\n[1/8] Leyendo fotos reales de tabaco (TPDD/TLA)...")
    positivos = listar_positivos(args.tla)
    print(f"  train={len(positivos['train'])} val={len(positivos['val'])} test={len(positivos['test'])}")

    # 2. Negativos
    print("\n[2/8] Localizando PlantVillage...")
    carpeta_pv = descubrir_plantvillage(args.plantvillage, excluir=args.tla)
    print(f"  Usando: {carpeta_pv}")
    negativos_fuente = muestrear_negativas(carpeta_pv, args.neg_por_clase, rng)
    print(
        f"  Seleccionadas: train={len(negativos_fuente['train'])} "
        f"val={len(negativos_fuente['val'])} test={len(negativos_fuente['test'])}"
    )

    composicion: Counter = Counter()
    for ruta in negativos_fuente["train"]:
        composicion[ruta.parent.name.split("___")[0].replace("_", " ")] += 1

    # 3. Extras reales (opcional)
    extras_pos: dict[str, list[Path]] = {"train": [], "val": [], "test": []}
    extras_neg: dict[str, list[Path]] = {"train": [], "val": [], "test": []}
    if args.extras:
        print("\n[3/8] Añadiendo fotos reales de --extras...")
        n_pos = repartir_extras(args.extras / "tabaco", extras_pos, rng)
        n_neg = repartir_extras(args.extras / "otra", extras_neg, rng)
        print(f"  Extras tabaco: {n_pos} fotos | extras otra: {n_neg} fotos")
        if n_pos == 0 and n_neg == 0:
            print("  (Aviso: no hay fotos en extras/tabaco ni extras/otra)")
    else:
        print("\n[3/8] Sin --extras (se recomienda añadir fotos reales del celular).")

    # 4. Recomponer negativas sobre fondos de campo
    print("\n[4/8] Construyendo fondos de campo y recomponiendo negativas...")
    fondos = construir_banco_fondos(args.tla, rng)
    negativos: dict[str, list[Path]] = {"train": [], "val": [], "test": []}
    positivos_totales: dict[str, list[Path]] = {}
    for split in ("train", "val", "test"):
        destino = salida / "negativas" / split
        if destino.exists():
            shutil.rmtree(destino)
        cantidad = generar_negativas(negativos_fuente[split], destino, fondos, rng)
        copiar_fotos(destino, extras_neg[split], "extra")
        negativos[split] = listar_imagenes(destino)
        positivos_totales[split] = positivos[split] + extras_pos[split]
        print(
            f"  {split}: {cantidad} negativas sintéticas + "
            f"{len(extras_neg[split])} reales | "
            f"{len(positivos_totales[split])} positivos"
        )

    # 5. Datasets
    print("\n[5/8] Creando datasets...")

    # Sobremuestreo opcional de las fotos reales del celular. Son pocas frente
    # a TPDD/PlantVillage, así que repetirlas les da peso en la pérdida.
    factor_extras = max(1, args.repetir_extras)
    pos_train = list(positivos_totales["train"])
    neg_train = list(negativos["train"])

    if factor_extras > 1:
        extras_neg_train = [p for p in neg_train if p.name.startswith("extra_")]
        repeticiones_pos = len(extras_pos["train"]) * (factor_extras - 1)
        repeticiones_neg = len(extras_neg_train) * (factor_extras - 1)
        if repeticiones_pos or repeticiones_neg:
            pos_train += extras_pos["train"] * (factor_extras - 1)
            neg_train += extras_neg_train * (factor_extras - 1)
            print(
                f"  Sobremuestreo x{factor_extras}: "
                f"+{repeticiones_pos} tabaco, +{repeticiones_neg} otra hoja"
            )
        else:
            print("  Sobremuestreo pedido pero no hay fotos reales que repetir.")

    conteos = np.array([len(neg_train), len(pos_train)], dtype=np.float64)
    pesos = {i: float(conteos.sum() / (2.0 * max(1.0, conteos[i]))) for i in range(2)}
    print(f"  Pesos por clase: {pesos}")

    ds_train = crear_dataset(
        pos_train + neg_train,
        [1] * len(pos_train) + [0] * len(neg_train),
        entrenamiento=True,
        pesos_por_clase=pesos,
    )
    ds_val = crear_dataset(
        positivos_totales["val"] + negativos["val"],
        [1] * len(positivos_totales["val"]) + [0] * len(negativos["val"]),
        entrenamiento=False,
    )
    ds_test = crear_dataset(
        positivos_totales["test"] + negativos["test"],
        [1] * len(positivos_totales["test"]) + [0] * len(negativos["test"]),
        entrenamiento=False,
    )

    # 6. Entrenamiento
    print("\n[6/8] Entrenando MobileNetV3Small...")
    modelo, base = construir_modelo()

    callbacks = [
        keras.callbacks.EarlyStopping(
            monitor="val_auc", mode="max", patience=4, restore_best_weights=True, verbose=1
        ),
        keras.callbacks.ReduceLROnPlateau(
            monitor="val_loss", factor=0.5, patience=2, min_lr=1e-7, verbose=1
        ),
        keras.callbacks.ModelCheckpoint(
            str(salida / "mejor_gate.keras"), monitor="val_auc", mode="max",
            save_best_only=True, verbose=1,
        ),
    ]

    modelo.fit(
        ds_train,
        validation_data=ds_val,
        epochs=EPOCHS_CONGELADO,
        callbacks=callbacks,
        verbose=1,
    )

    print("\n  Afinando las últimas capas de la base...")
    base.trainable = True
    for capa in base.layers[:-40]:
        capa.trainable = False

    modelo.compile(
        optimizer=keras.optimizers.Adam(LR_FINO),
        loss="binary_crossentropy",
        metrics=["accuracy", keras.metrics.AUC(name="auc")],
    )
    modelo.fit(
        ds_train,
        validation_data=ds_val,
        epochs=EPOCHS_FINO,
        callbacks=callbacks,
        verbose=1,
    )

    # Recuperar el mejor checkpoint de ambas fases (por si la fase 1 fue mejor).
    mejor_checkpoint = salida / "mejor_gate.keras"
    if mejor_checkpoint.exists():
        try:
            modelo = keras.models.load_model(mejor_checkpoint)
            print("  Usando el mejor checkpoint guardado.")
        except Exception as error:  # noqa: BLE001
            print(f"  Aviso: no se pudo recargar el checkpoint ({error}).")

    # 7. Evaluación
    print("\n[7/8] Evaluando...")
    y_val, prob_val = evaluar(modelo, ds_val)
    auc_val = float(roc_auc_score(y_val, prob_val))
    filas = tabla_umbrales(y_val, prob_val)
    umbral = elegir_umbral(filas)
    met_val = metricas_binarias(y_val, prob_val, umbral["umbral"])

    y_true, y_prob = evaluar(modelo, ds_test)
    auc_test = float(roc_auc_score(y_true, y_prob))
    met_test = metricas_binarias(y_true, y_prob, umbral["umbral"])

    print(f"  AUC validación={auc_val:.4f}  AUC test={auc_test:.4f}")
    print(
        f"  Umbral={umbral['umbral']:.3f}  "
        f"FAR val={met_val['far'] * 100:.2f}%  FRR val={met_val['frr'] * 100:.2f}%"
    )
    print(
        f"  TEST: accuracy={met_test['accuracy'] * 100:.2f}%  "
        f"FAR={met_test['far'] * 100:.2f}%  FRR={met_test['frr'] * 100:.2f}%  "
        f"balanced={met_test['balanced'] * 100:.2f}%"
    )

    # 8. Exportación
    print("\n[8/8] Exportando TFLite...")
    modelo.save(salida / "gate.keras")
    ruta_tflite = salida / "agroia_gate_float16.tflite"
    exportar_tflite(modelo, ruta_tflite)
    diferencia = verificar_tflite(ruta_tflite, positivos_totales["test"][:8], modelo)

    meta = {
        "modelo": ruta_tflite.name,
        "entrada": [1, IMG_SIZE, IMG_SIZE, 3],
        "normalizacion": "float32 0-255 (la normalización va incluida en el modelo)",
        "salida": "probabilidad de tabaco (sigmoide)",
        "umbral": umbral["umbral"],
        "far_validacion": round(met_val["far"], 4),
        "frr_validacion": round(met_val["frr"], 4),
        "accuracy_test": round(met_test["accuracy"], 4),
        "precision_test": round(met_test["precision"], 4),
        "recall_test": round(met_test["recall"], 4),
        "far_test": round(met_test["far"], 4),
        "frr_test": round(met_test["frr"], 4),
        "balanced_accuracy_test": round(met_test["balanced"], 4),
        "auc_test": round(auc_test, 4),
        "matriz_confusion": {
            "tn": met_test["tn"],
            "fp": met_test["fp"],
            "fn": met_test["fn"],
            "tp": met_test["tp"],
        },
        "extras": {
            "tabaco": len(extras_pos["train"]) + len(extras_pos["val"]) + len(extras_pos["test"]),
            "otra": len(extras_neg["train"]) + len(extras_neg["val"]) + len(extras_neg["test"]),
            "repetir_train": factor_extras,
        },
        "clases": {"0": "otra_hoja", "1": "tabaco"},
    }
    (salida / "gate_meta.json").write_text(
        json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    extras_resumen = {
        "tabaco": extras_pos["train"] + extras_pos["val"] + extras_pos["test"],
        "otra": extras_neg["train"] + extras_neg["val"] + extras_neg["test"],
    }
    escribir_reporte(
        salida / "reporte_gate.md",
        positivos_totales, negativos, auc_val, auc_test, umbral, filas,
        met_val, met_test, composicion, diferencia, extras_resumen, factor_extras,
    )
    graficar(y_true, y_prob, umbral, filas, salida)

    print("\n" + "=" * 66)
    print("LISTO")
    print("=" * 66)
    print(f"  {ruta_tflite}  ({ruta_tflite.stat().st_size / 1024 / 1024:.2f} MB)")
    print(f"  {salida / 'gate_meta.json'}")
    print(f"  {salida / 'reporte_gate.md'}")
    print(f"  Diferencia TFLite vs Keras: {diferencia:.6f}")
    print("")
    print("Descarga el .tflite, gate_meta.json y reporte_gate.md para integrarlos.")


if __name__ == "__main__":
    main()
