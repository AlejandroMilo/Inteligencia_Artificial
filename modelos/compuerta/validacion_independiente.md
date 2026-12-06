# Validación independiente de la compuerta

`reporte_gate.md` mide sobre **TPDD** (positivos) y **PlantVillage** (negativos),
que son los datasets de entrenamiento. Este documento mide sobre **fuentes que
el modelo nunca vio**, que es lo que realmente dice si la compuerta generaliza.

Todas las pruebas se ejecutaron con `ai-edge-litert` en local, sobre el modelo
`agroia_gate_float16.tflite` con umbral 0,59.

---

## 1. Resultados principales

| Prueba | Fuente | n | Prob. media | Aceptados | Lectura |
|---|---|---:|---:|---:|---|
| **Tabaco externo (macro)** | `archive.zip` → `data1` (800×800) | 200 | 0,965 | **100 %** | generaliza a otro dispositivo y otra finca |
| Tabaco real (referencia) | TPDD `test` | 40 | 0,975 | 100 % | coherente con el reporte |
| **Otras hojas sin componer** | PlantVillage `raw/color` | 40 | 0,064 | **2,5 %** | FAR en dominio distinto |
| Otras hojas segmentadas | PlantVillage `raw/segmented` | 40 | 0,012 | 0 % | |
| **Solanáceas** (tomate, papa, pimiento) | PlantVillage `raw/color` | 300 | 0,042 | **1,0 %** | el caso más difícil |
| Negativas compuestas | montaje del entrenamiento | 40 | 0,110 | 0 % | |
| Tabaco compuesto (prueba de fuego) | TPDD + montaje | 40 | 0,721 | 75 % | queda sensibilidad al montaje |

### Lectura

- **El dato más fuerte es el tabaco externo**: 200 imágenes de un dataset
  distinto, tomadas con otro celular, en otra finca, en formato macro. La
  compuerta las acepta al **100 %** con probabilidad media 0,965 y mínimo 0,727.
  Eso indica que reconoce tabaco por su contenido, no por el dataset de origen.
- **El segundo dato fuerte es `raw/color`**: hojas de otras especies con fondo
  de laboratorio, que nunca vio y que no se parecen a las negativas de
  entrenamiento (pegadas sobre campo desenfocado). Las rechaza al **97,5 %**.
- **Las Solanáceas**, que eran el mayor riesgo por parecido botánico, salen con
  FAR del **1,0 %**.
- **La prueba de fuego** revela una debilidad real: cuando se le presenta una
  hoja de tabaco con el mismo montaje artificial que las negativas, la
  probabilidad baja de 0,975 a 0,721 y un 25 % se rechaza. El modelo conserva
  cierta sensibilidad al "look" del montaje. No domina la decisión, pero existe.

---

## 2. Robustez con tabaco real degradado

40 fotos reales de TPDD, alteradas para simular condiciones de campo:

| Condición | Prob. media | Aceptados |
|---|---:|---:|
| Sin tocar | 0,969 | 97,5 % |
| Desenfoque (radio 3) | 0,954 | 100 % |
| Oscuridad (−45 %) | 0,992 | 100 % |
| Sobreexposición (+45 %) | 0,959 | 97,5 % |
| Poco contraste | 0,990 | 100 % |
| Colores apagados | 0,967 | 97,5 % |

La compuerta no depende de una exposición o un enfoque concretos.

---

## 3. Limitaciones que hay que declarar

1. **No hay fotos propias de hojas no-tabaco tomadas en campo.** El FAR real en
   condiciones de uso sigue sin medirse.
2. **El tabaco externo es macro** (800×800 de superficie de hoja), no hoja
   entera fotografiada a 20–30 cm como en la app. Prueba que reconoce tabaco,
   pero no cubre el encuadre exacto de uso.
3. **El AUC 0,9999 del reporte oficial no es una medida de campo.** Está medido
   sobre los mismos datasets del entrenamiento, donde las dos clases difieren
   mucho en condiciones de captura. No debe citarse como precisión real.
4. **Persiste sensibilidad al montaje** de las negativas sintéticas (sección 1,
   última fila).

---

## 4. Cómo reproducir

### Tabaco externo (`archive.zip`)

```powershell
cd "E:\Cosas Universidad\ProyectosIA\AgroIA"
venv\Scripts\python.exe scripts\validar_gate_externo.py `
  --zip "C:\Users\Ale\Downloads\archive.zip" `
  --modelo "app_movil\assets\modelo\agroia_gate_float16.tflite" `
  --meta "modelos\compuerta\gate_meta.json" `
  --prefijo "data1/data1/imgs/" `
  --solo-originales `
  --n 200 `
  --salida "resultados\gate_externo"
```

`--solo-originales` excluye las versiones aumentadas, que son derivadas de las
mismas 320 fotos y no aportan información nueva.

### Hojas de otras especies (negativas)

```powershell
venv\Scripts\python.exe scripts\evaluar_gate.py `
  --modelo "app_movil\assets\modelo\agroia_gate_float16.tflite" `
  --meta "modelos\compuerta\gate_meta.json" `
  --carpeta "fotos_reales" `
  --salida "resultados\gate"
```

Las pruebas de Solanáceas y de robustez se hicieron con el mismo intérprete,
aplicando el recorte y las degradaciones descritas en cada sección.

---

## 5. Dataset externo usado

`archive.zip` (2,6 GB) contiene 3.502 imágenes de hoja de tabaco en macro
(800×800) con máscaras de manchas:

| Carpeta | Contenido |
|---|---|
| `data1/data1/imgs` | 2.000 imágenes (320 originales + 1.680 aumentadas) |
| `data1/data1/masks` | máscaras binarias de lesiones |
| `data2/data/imgs` | 1.500 imágenes aumentadas |
| `data2/data/masks` | sus máscaras |

Las máscaras marcan **manchas/lesiones** (0,15–4,5 % de la imagen), no la
silueta de la hoja. Por eso no sirven para recortar hojas, pero sí como fuente
independiente de positivos.

Se usó **solo como validación**, no para reentrenar: la compuerta ya las acepta
al 100 %, así que añadirlas al entrenamiento no corrige ningún error.
