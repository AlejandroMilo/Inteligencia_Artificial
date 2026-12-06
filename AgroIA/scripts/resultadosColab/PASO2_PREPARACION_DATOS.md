# Paso 2 — Preparación de datos (COMPLETADO)

**Proyecto:** AgroIA — Sistema móvil offline para identificación de enfermedades del tabaco  
**Fecha:** Noviembre de 2026  
**Estado:** ✅ Finalizado  
**Entregable:** Particiones reproducibles sin fuga de datos

---

## 1. Carpetas creadas (estructura del PDF)

Según la estructura propuesta en el documento de planificación (Página 8 del PDF), se crearon las siguientes carpetas:

| Carpeta | Ruta | Estado |
|---------|------|--------|
| `datasets/particiones/` | `datasets/particiones/` | ✅ Creada |
| `datasets/procesados/` | `datasets/procesados/` | ✅ Ya existía (vacía) |
| `modelos/entrenamiento/` | `modelos/entrenamiento/` | ✅ Creada |
| `modelos/exportados/` | `modelos/exportados/` | ✅ Creada |
| `resultados/metricas/` | `resultados/metricas/` | ✅ Creada |
| `resultados/graficos/` | `resultados/graficos/` | ✅ Creada |

---

## 2. Archivo de particiones generado

**Archivo:** `datasets/particiones/particion_dataset.csv`

Se generó automáticamente leyendo los archivos reales de `train/`, `val/` y `test/` en el dataset TLA.

**Columnas:**
| Columna | Descripción |
|---------|-------------|
| `archivo` | Ruta relativa a la imagen |
| `split` | Partición: train, val o test |
| `clase` | Etiqueta en inglés (slug) |
| `etiqueta_espanol` | Nombre en español (de `clases_agroia.json`) |
| `origen` | TV3 (hoja completa) o TV6 (fragmento de enfermedad) |
| `es_aumentada` | True si es imagen de data augmentation (`_aug`) |
| `es_paste` | True si es copy-paste de lesión (`_paste`) |
| `seed` | Semilla aleatoria usada (42, según `class_map.yaml`) |

**Conteo por partición:**

| Split | Imágenes | % |
|-------|----------|---|
| train | 1295 | 82.4% |
| val | 138 | 8.8% |
| test | 138 | 8.8% |
| **Total** | **1571** | **100%** |

---

## 3. Verificaciones realizadas

### 3.1 Integridad de imágenes
- ✅ **Imágenes corruptas:** 0
- Todas las 1571 imágenes JPG se abrieron correctamente con `System.Drawing.Image`

### 3.2 Fuga de datos (data leakage)
- ✅ **Fugas detectadas:** 0
- Ninguna hoja fuente (mismo ID de imagen) aparece en más de un split
- El split grupo-aware 80/10/10 se respeta correctamente

### 3.3 Duplicados entre splits
- ✅ **Duplicados exactos entre splits:** 0
- No hay el mismo nombre de archivo en train, val y test simultáneamente

---

## 4. Clases y distribución

El dataset mantiene las **16 clases** verificadas en el Paso 1. Las clases con menor representación en val/test (solo 1 imagen cada una) requieren atención especial en la evaluación:

| Clase | Train | Val | Test |
|-------|-------|-----|------|
| anthracnose | 60 | 1 | 1 |
| black_shank | 60 | 1 | 1 |
| brown_spot | 80 | 10 | 10 |
| cmv | 82 | 10 | 10 |
| frog_eye | 80 | 10 | 10 |
| genetic_abnormality | 60 | 1 | 1 |
| healthy | 80 | 10 | 10 |
| nematodes | 66 | 8 | 8 |
| potato_tuber_moth | 80 | 10 | 10 |
| pvy | 60 | 8 | 8 |
| sunscald | 108 | 14 | 14 |
| target_spot | 80 | 10 | 10 |
| tmv | 103 | 14 | 14 |
| tswv | 60 | 1 | 1 |
| weather_fleck | 94 | 12 | 12 |
| wildfire | 142 | 18 | 18 |

---

## 5. Archivos de referencia utilizados

| Archivo | Uso en este paso |
|---------|-----------------|
| `datasets/originales/TPDD_TLA/TLA/class_map.yaml` | Semilla aleatoria (seed=42), taxonomía de 16 clases, origen TV3/TV6 |
| `resultados/clases_agroia.json` | Traducción de etiquetas de inglés a español |
| `resultados/inventario_dataset.csv` | Estructura de columnas de referencia |
| `datasets/originales/TPDD_TLA/TLA/README.md` | Conteos esperados por split (validación cruzada) |

---

## 6. Conclusión del Paso 2

✅ **Particiones reproducibles:** El archivo `particion_dataset.csv` documenta exactamente qué imagen pertenece a qué split, con semilla fija (42).  
✅ **Sin fuga de datos:** Verificado que ninguna hoja aparece en múltiples splits.  
✅ **Sin duplicados entre splits:** Verificado.  
✅ **Estructura de carpetas completa:** Todas las carpetas del PDF están creadas.  

El proyecto está listo para pasar al **Paso 3 — Entrenar modelo base**.