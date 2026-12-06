# Métricas oficiales de AgroIA

Este documento es la **fuente única de verdad** para las cifras que se citan en
la memoria, en el manual y en la defensa. Si otro archivo del proyecto dice algo
distinto, vale este.

Última actualización: 2026-12-02

---

## 1. Resumen para citar

| Componente | Modelo | Métrica principal | Valor |
|---|---|---|---|
| Compuerta tabaco / otra_hoja | MobileNetV3Small (binario) | FAR / FRR en test | **0,15 % / 1,45 %** |
| Clasificador de 16 clases | EfficientNetB0 | Top-1 en test | **81,29 %** |
| Clasificador de 16 clases | EfficientNetB0 | Top-3 en test | **96,77 %** |
| Clasificador de 16 clases | EfficientNetB0 | F1 macro | **0,7913** |

Tamaño de los modelos entregados:

| Archivo | Tamaño | Entrada | Salida |
|---|---:|---|---|
| `agroia_gate_float16.tflite` | 1,86 MB | `[1,224,224,3]` float32 0–255 | `[1,1]` sigmoide |
| `agroia_efficientnetb0_float16.tflite` | 7,79 MB | `[1,224,224,3]` float32 0–255 | `[1,16]` puntuaciones |

Ninguno de los dos modelos normaliza la imagen fuera del grafo: se les pasa el
píxel tal cual (0–255). Meter `/255` o `[-1,1]` rompe la inferencia.

---

## 2. Compuerta binaria (MobileNetV3Small)

Archivo de referencia: `modelos/compuerta/gate_meta.json` y
`modelos/compuerta/reporte_gate.md`.

### Composición del dataset

| Partición | Tabaco | Otra hoja | Total |
|---|---:|---:|---:|
| train | 1.122 | 3.192 | 4.314 |
| val | 138 | 684 | 822 |
| test | 138 | 684 | 822 |

- **Positivos (tabaco):** TPDD / TLA.
- **Negativos (otra hoja):** PlantVillage, 14 cultivos.
- El umbral **0,59 se eligió en validación**, no en test.

### Resultados en test (822 imágenes, no vistas)

| Métrica | Valor |
|---|---:|
| Accuracy | 99,64 % |
| Precision (tabaco) | 99,27 % |
| Recall (tabaco) | 98,55 % |
| **FAR** (otra hoja aceptada como tabaco) | **0,15 %** |
| **FRR** (tabaco rechazado) | **1,45 %** |
| Balanced accuracy | 99,20 % |
| AUC | 0,9999 |
| Matriz de confusión | TN 683 · FP 1 · FN 2 · TP 136 |

### Advertencia sobre el AUC

El AUC 0,9999 está medido sobre los **mismos datasets del entrenamiento**, donde
las dos clases se diferencian mucho en condiciones de captura (tabaco en campo,
otras hojas en laboratorio). **No es una medida de precisión en campo** y no debe
presentarse como tal. Lo que sí sostiene la compuerta son las pruebas externas de
`modelos/compuerta/validacion_independiente.md`:

| Prueba externa | n | Aceptados |
|---|---:|---:|
| Tabaco macro de otra finca y otra cámara | 200 | **100 %** |
| Hojas de otras especies (`raw/color`) | 40 | 2,5 % |
| Tomate, papa, pimiento | 300 | 1,0 % |
| Robustez (desenfoque, luz, contraste) | 240 | 97,5–100 % |

---

## 3. Clasificador de 16 clases (EfficientNetB0)

Archivo de referencia: `resultados/metricas/metricas_finales.json`, con el
desglose por clase en `resultados/metricas/informe_clasificacion.csv` y la matriz
en `resultados/metricas/matriz_confusion.png`.

| Métrica | Valor |
|---|---:|
| Imágenes de test | **155** |
| Entrada | 224 × 224 RGB |
| Top-1 accuracy | **81,29 %** |
| Top-3 accuracy | **96,77 %** |
| F1 macro | **0,7913** |
| F1 ponderado | **0,8095** |

### Modos de confianza

| Modo | Umbral | Aceptadas | Cobertura | Precisión de las aceptadas |
|---|---:|---:|---:|---:|
| Equilibrado | 0,60 | 132 | 85,16 % | 87,88 % |
| Estricto | 0,70 | 122 | 78,71 % | 91,80 % |
| Muy estricto | 0,80 | 104 | 67,10 % | 94,23 % |

Estos son los tres modos que ofrece la pantalla **Modo de confianza** de la app.

### F1 por clase (resumen)

Mejor: `black_shank` 1,00 · `potato_tuber_moth` 0,94 · `tmv` 0,92 ·
`weather_fleck` 0,91.

Peor: `tswv` 0,55 · `genetic_abnormality` 0,67 · `healthy` 0,67 ·
`anthracnose` 0,73 · `sunscald` 0,73 · `wildfire` 0,73.

Las clases con peor F1 son también las de **menos imágenes** (`tswv` 7,
`genetic_abnormality` 6, `anthracnose` 6). Es un problema de soporte, no de
arquitectura, y explica por qué el Top-3 sube tanto respecto al Top-1.

---

## 4. Composición del test y medición de control

Las 155 imágenes de `metricas_finales.json` no son todas fotografías reales. El
split definitivo (`resultados/metricas/particion_definitiva.csv`) reparte así:

| Split | Reales | `*_paste*` | `*_aug*` | Total |
|---|---:|---:|---:|---:|
| train | 1.121 | 56 | 78 | 1.255 |
| val | 138 | 9 | 10 | 157 |
| test | 135 | 9 | 11 | 155 |

Las **20 sintéticas del test** proceden de hojas reales que en 18 casos están en
`train` (1 en `val` y 1 en el propio `test`), así que la métrica de 155 es algo
optimista. Las fotografías reales del test son **135**.

**El 86,96 % es otro conjunto.** Se midió sobre las 138 imágenes reales del test
original de TLA, con `ai-edge-litert` y el `.tflite` del APK:

| Métrica | Valor |
|---|---:|
| Top-1 | 86,96 % (120/138) |
| Top-3 | 97,83 % (135/138) |

De esas 138 imágenes, 102 están en el `train` del split definitivo y 16 en su
`val`. Si el modelo se entrenó con ese `train`, el 86,96 % está medido en buena
parte sobre imágenes vistas: confirma que el `.tflite` y el preprocesado
funcionan, pero **no es una estimación de generalización**.

En la memoria se cita **81,29 % / 96,77 % / F1 0,7913** como cifra oficial, con la
salvedad de que 20 de las 155 imágenes son sintéticas.

---

## 5. Archivos que NO son la métrica oficial

### 5.1 `metricas_entrenamiento.md` — experimento anterior

`resultados/metricas/metricas_entrenamiento.md` corresponde a un **experimento
anterior**:

| Dato | Experimento anterior | Modelo entregado |
|---|---|---|
| Fecha | 2026-11-12 | 2026-11-12 (tarde) |
| Entrada | 256 × 256 | 224 × 224 |
| Top-1 | 78,99 % | **81,29 %** |
| F1 macro | 0,666 | **0,7913** |
| ¿Está en el APK? | No | **Sí** |

No se debe citar el 78,99 %. Se conserva solo como registro histórico del
proceso.

### 5.2 `README_MODELOS.txt` — instantánea intermedia

`resultados/README_MODELOS.txt` (21:04) anota **80,65 %** para la conversión
float16. Es **anterior** a los artefactos finales (21:41), que son
`metricas_finales.json`, `informe_clasificacion.csv` y los dos `.tflite`. Esos
tres se generaron juntos y el JSON final reporta 81,29 % para el modelo float16
recomendado.

| Archivo | Hora | Valor float16 | Estado |
|---|---|---|---|
| `README_MODELOS.txt` | 21:04 | 80,65 % | **superado** |
| `metricas_finales.json` | 21:41 | 81,29 % | **oficial** |
| `README_MODELO_FINAL.txt` | 21:41 | 81,29 % | coherente |

La diferencia (0,64 pp) está dentro del ruido de cuantización. Se cita **81,29 %**
porque es el resultado de la evaluación final registrada junto a los modelos
entregados. Si en la defensa se pide el dato más conservador, puede mencionarse
que una conversión intermedia dio 80,65 %.

---

## 6. Reproducir las cifras

```powershell
# Compuerta: evaluación sobre una carpeta de imágenes
venv\Scripts\python.exe scripts\evaluar_gate.py `
  --modelo "app_movil\assets\modelo\agroia_gate_float16.tflite" `
  --meta "modelos\compuerta\gate_meta.json" `
  --carpeta "fotos_reales" `
  --salida "resultados\gate"

# Compuerta: tabaco externo desde un .zip
venv\Scripts\python.exe scripts\validar_gate_externo.py `
  --zip "C:\ruta\al\dataset.zip" `
  --modelo "app_movil\assets\modelo\agroia_gate_float16.tflite" `
  --meta "modelos\compuerta\gate_meta.json" `
  --n 200
```

Las métricas del clasificador de 16 clases se generaron en el entrenamiento y
quedaron guardadas en `metricas_finales.json`; no se recalculan en local porque
eso exigiría TensorFlow, que no está instalado en el `venv` de trabajo.
