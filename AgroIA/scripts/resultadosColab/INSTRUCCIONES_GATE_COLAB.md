# Compuerta tabaco / otra_hoja — guía para Colab

Esta guía entrena un **segundo modelo pequeño** que decide si una foto es de
tabaco o no. Se coloca **antes** del modelo de 16 clases y es lo que permite
rechazar hojas de otros cultivos (PlantVillage) sin inventar un diagnóstico.

> No reemplaza ni reentrena el modelo de 16 clases. Sus métricas actuales
> (accuracy 0.79) se mantienen intactas.

---

## Qué necesitas

| Cosa | Dónde |
|---|---|
| `tla.zip` (TPDD/TLA, ~48 MB) | Lo generas abajo desde tu PC |
| PlantVillage (`raw/segmented`, ~490 MB) | Ya lo tienes en `datasets/originales/PlantVillage-Dataset-master` |
| `entrenar_gate_colab.py` | `scripts/entrenar_gate_colab.py` |
| `evaluar_gate.py` (opcional) | `scripts/evaluar_gate.py` |
| Fotos reales del celular (muy recomendado) | Carpeta `extras/tabaco` y `extras/otra` |

---

## Paso 0 — Crear `tla.zip` en tu PC

En PowerShell, desde la raíz del proyecto:

```powershell
cd "E:\Cosas Universidad\ProyectosIA\AgroIA"
Compress-Archive -Path "datasets\originales\TPDD_TLA\TLA\*" -DestinationPath "tla.zip" -Force
```

Debe contener `train/`, `val/` y `test/` en la raíz del zip.

---

## Paso 1 — Abrir Colab con GPU

1. https://colab.research.google.com → **Nuevo notebook**.
2. `Entorno de ejecución` → `Cambiar tipo de entorno` → **T4 GPU** → Guardar.

---

## Paso 2 — Subir y descomprimir TLA

```python
from google.colab import files
files.upload()          # selecciona tla.zip
```

```python
!unzip -q tla.zip -d /content/tla
!ls /content/tla        # debe mostrar train  val  test
```

---

## Paso 3 — Preparar PlantVillage

### Opción A (recomendada): ya lo tienes descargado

Solo necesitas la carpeta `raw/segmented` (38 clases, 54.306 imágenes, ~490 MB).
En PowerShell:

```powershell
cd "E:\Cosas Universidad\ProyectosIA\AgroIA"
Compress-Archive -Path "datasets\originales\PlantVillage-Dataset-master\raw\segmented\*" `
  -DestinationPath "plantvillage_segmented.zip" -Force
```

En Colab:

```python
from google.colab import files
files.upload()          # selecciona plantvillage_segmented.zip
```

```python
!unzip -q plantvillage_segmented.zip -d /content/plantvillage_segmented
!ls /content/plantvillage_segmented | head
```

El script acepta tanto la carpeta padre como la carpeta de clases:

```python
--plantvillage /content/plantvillage_segmented
```

### Opción B: descargarlo desde Kaggle

```python
!pip install -q kaggle
from google.colab import files
files.upload()          # selecciona kaggle.json
!mkdir -p ~/.kaggle && cp kaggle.json ~/.kaggle/ && chmod 600 ~/.kaggle/kaggle.json
!kaggle datasets download -d abdallahalidev/plantvillage-dataset -p /content --unzip
!ls /content
```

El script detecta solo la carpeta correcta y prioriza `segmented/`.

> También funciona si apuntas directamente a `.../raw/color` o a cualquier
> carpeta con subcarpetas tipo `Tomato___Late_blight`.

---

## Paso 4 — Subir el script

```python
from google.colab import files
files.upload()          # selecciona scripts/entrenar_gate_colab.py
```

> Si prefieres, crea una celda con `%%writefile entrenar_gate_colab.py` y pega
> el contenido.

---

## Paso 5 — Entrenar

```python
!python entrenar_gate_colab.py \
  --tla /content/tla \
  --plantvillage /content/plantvillage_segmented \
  --salida /content/gate_salida
```

Tiempo estimado en T4: **20–30 minutos** (generación de negativas + 24 épocas).

Al terminar verás algo así:

```
AUC validación=0.9990  AUC test=0.9999
Umbral=0.590  FAR val=0.15%  FRR val=0.00%
TEST: accuracy=99.64%  FAR=0.15%  FRR=1.45%  balanced=99.20%
LISTO
  /content/gate_salida/agroia_gate_float16.tflite  (1.86 MB)
```

- **FAR**: % de hojas ajenas que la compuerta aceptó como tabaco (queremos bajo).
- **FRR**: % de hojas de tabaco que rechazó por error (queremos bajo).

> El umbral se elige **en validación** y luego se reporta **en test** por
> separado. Así el resultado de test es honesto (el modelo nunca vio ese umbral).

---

## Paso 6 — Descargar resultados

```python
import shutil
shutil.make_archive('/content/gate_resultados', 'zip', '/content/gate_salida')
from google.colab import files
files.download('/content/gate_resultados.zip')
```

Dentro del zip vienen:

| Archivo | Para qué |
|---|---|
| `agroia_gate_float16.tflite` | **El modelo que integro en la app** |
| `gate_meta.json` | Umbral y configuración de entrada |
| `reporte_gate.md` | Métricas y composición del dataset |
| `matriz_confusion.png` | Para la memoria del proyecto |
| `curvas_umbral.png` | Compromiso FAR/FRR |

---

## Paso 7 (muy recomendado) — Reentrenar con fotos reales del celular

PlantVillage es de laboratorio. Lo que de verdad baja el FAR en campo son
**fotos tuyas, tomadas con el mismo celular que usa la app**.

### 7.1 — Toma las fotos

La estructura ya está creada en el proyecto:

```
extras/
  LEEME.md
  tabaco/     -> hojas de tabaco, sanas y enfermas
  otra/       -> otras hojas (tomate, papa, pimiento, maíz...), mano, pared, suelo
```

Detalle completo en `extras/LEEME.md`. Resumen:

| Carpeta | Mínimo | Ideal | Prioridad |
|---|---:|---:|---|
| `extras/tabaco/` | 20 | 40–60 | varias plantas, distintos encuadres y luces |
| `extras/otra/` | 20 | 40–60 | **tomate, papa y pimiento** primero |

Reglas que no se pueden romper:

- **No metas fotos de TPDD ni de PlantVillage.** Sería fuga de datos.
- **No recortes** la foto a la hoja.
- **No repitas** la misma hoja diez veces.

### 7.2 — Revisa la carpeta antes de subirla

```powershell
cd "E:\Cosas Universidad\ProyectosIA\AgroIA"
venv\Scripts\python.exe scripts\revisar_extras.py --extras extras `
  --tla "datasets\originales\TPDD_TLA\TLA"
```

Detecta: pocas fotos, archivos ilegibles, imágenes pequeñas, duplicados,
la misma foto en las dos clases y fotos que ya están en TPDD.

### 7.3 — Comprime y sube

```powershell
Compress-Archive -Path "extras\*" -DestinationPath "extras.zip" -Force
```

```python
from google.colab import files
files.upload()          # extras.zip
!unzip -q extras.zip -d /content/extras
!ls /content/extras     # debe mostrar tabaco  otra
```

### 7.4 — Entrena con `--extras`

```python
!python entrenar_gate_colab.py \
  --tla /content/tla \
  --plantvillage /content/plantvillage_segmented \
  --extras /content/extras \
  --repetir-extras 3 \
  --salida /content/gate_salida
```

`--repetir-extras 3` sobremuestrea tus fotos en el entrenamiento. Son pocas
frente a las ~4.300 de TPDD + PlantVillage, así que sin repetirlas casi no
mueven la frontera de decisión. Usa `1` si prefieres no repetirlas.

> Solo se repiten en **train**. Validación y test quedan intactos.

### 7.5 — Cómo saber si mejoró

Compara con el reporte anterior:

| Señal | Significa |
|---|---|
| Baja el FAR y el FRR se mantiene | mejoró ✅ |
| Sube el FRR (rechaza tabaco real) | umbral demasiado alto o fotos de tabaco poco variadas |
| AUC sigue en 0,9999 | el test es demasiado fácil; el número real está en el Paso 8 |

El AUC de 0,9999 es sospechoso: con dos datasets de condiciones tan distintas,
un modelo puede separarlos por el "look" y no por la hoja. El Paso 8 es el que
mide de verdad.

---

## Paso 8 (opcional) — Evaluar con fotos nuevas

Guarda fotos que **no** usaste en el entrenamiento:

```
fotos_reales/
  tabaco/    *.jpg
  otra/      *.jpg
```

### Opción A — En Colab

```python
!python evaluar_gate.py \
  --modelo /content/gate_salida/agroia_gate_float16.tflite \
  --meta /content/gate_salida/gate_meta.json \
  --carpeta /content/fotos_reales \
  --salida /content/eval_gate
```

### Opción B — En tu PC (ya funciona, sin TensorFlow)

```powershell
cd "E:\Cosas Universidad\ProyectosIA\AgroIA"
venv\Scripts\python.exe scripts\evaluar_gate.py `
  --modelo "app_movil\assets\modelo\agroia_gate_float16.tflite" `
  --meta "modelos\compuerta\gate_meta.json" `
  --carpeta "fotos_reales" `
  --salida "resultados\gate"
```

Te imprime FAR/FRR por umbral y guarda `predicciones.csv` con la probabilidad
de cada foto.

> **Este es el número que vale.** El del reporte de Colab está medido sobre
> PlantVillage y TPDD, que son los datasets de entrenamiento. El de aquí está
> medido sobre fotos reales que el modelo nunca vio.

---

## Qué me tienes que enviar

1. `agroia_gate_float16.tflite`
2. `gate_meta.json`
3. `reporte_gate.md`

Con eso integro la compuerta en `modelo_clasificador.dart` y
`pantalla_analisis.dart`, y dejo la app lista para compilar.

---

## Después de reentrenar — reemplazo en el proyecto

Si quieres hacerlo tú, son tres archivos y tres comandos:

| Archivo del zip | Destino |
|---|---|
| `agroia_gate_float16.tflite` | `app_movil/assets/modelo/` |
| `gate_meta.json` | `app_movil/assets/modelo/` **y** `modelos/compuerta/` |
| `reporte_gate.md` | `modelos/compuerta/` |

```powershell
cd "E:\Cosas Universidad\ProyectosIA\AgroIA\app_movil"
flutter analyze
flutter test
flutter build apk --debug
```

El umbral **no** está en el código: la app lo lee de `gate_meta.json`. Así un
reentrenamiento solo requiere cambiar archivos, no programar.

---

## Problemas comunes

| Síntoma | Solución |
|---|---|
| `No se encontró la estructura de PlantVillage` | Señala `/content/plantvillage_segmented` o su carpeta padre; debe contener subcarpetas `Cultivo___Enfermedad` |
| `No se encontró .../train` | El zip de TLA debe tener `train/val/test` en la raíz |
| Se queda sin memoria | `--neg-por-clase 80` o reinicia el entorno con GPU |
| Va muy lento | Verifica que el entorno sea T4 GPU (`!nvidia-smi`) |
| El AUC sale muy alto (>0.99) | Sospecha de atajo por fondo: revisa el FAR en fotos reales del Paso 8 |
| `Aviso: no hay fotos en extras/tabaco ni extras/otra` | El zip quedó con una carpeta extra; dentro de `/content/extras` deben estar `tabaco/` y `otra/` directamente |
| Sube el FRR al añadir `--extras` | Pocas fotos de tabaco o todas parecidas; añade variedad (luz, encuadre, planta) |
| El reporte no menciona las fotos reales | Falta `--extras` o la ruta no apunta a la carpeta que contiene `tabaco/` y `otra/` |

---

## Nota legal

PlantVillage se usa solo como **clase negativa** para la compuerta. Cita el
dataset en la memoria del proyecto y revisa su licencia en la ficha de Kaggle.
TPDD/TLA ya está citado en `datasets/originales/TPDD_TLA/TLA/README.md`.
