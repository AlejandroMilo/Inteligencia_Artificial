# Paso 1 — Verificación de datos (COMPLETADO)

**Proyecto:** AgroIA — Sistema móvil offline para identificación de enfermedades del tabaco  
**Fecha:** Noviembre de 2026  
**Estado:** ✅ Finalizado  
**Entregable:** Dataset documentado y clases seleccionadas

---

## 1. Fuente de datos verificada

| Elemento | Detalle |
|----------|---------|
| **Dataset principal** | TLA (Tobacco Leaf Abnormality) — refinamiento de 16 clases de TPDD |
| **Ubicación** | `datasets/originales/TPDD_TLA/TLA/` |
| **Autores originales** | Hong Lin, Rita Tse, Su-Kit Tang, Zhenping Qiang, Giovanni Pau (Macao Polytechnic University) |
| **Repositorio original** | https://github.com/honglin1226/Tobacco-Plant-Disease-Dataset |
| **Papeles de referencia** | TPDD — SPIE ICDIP 2022 (DOI: 10.1117/12.2644288)<br>TLA/FREN — Frontiers in Plant Science 2024 (DOI: 10.3389/fpls.2024.1333236) |
| **Licencia** | Sin licencia explícita en el repositorio original. Uso permitido para investigación académica no comercial y benchmarking reproducible, con atribución completa. |

---

## 2. Estructura del dataset verificada

```
datasets/originales/TPDD_TLA/TLA/
├── README.md               # Documentación completa del dataset
├── class_map.yaml          # Mapa de clases fuente de verdad
├── train/                  # 1295 imágenes (entrenamiento + augmentación)
│   ├── <16 clases>/ *.jpg  # reales + *_paste* + *_aug*
├── val/                    # 138 imágenes (100% reales)
│   └── <16 clases>/ *.jpg
└── test/                   # 138 imágenes (100% reales)
    └── <16 clases>/ *.jpg
```

### Conteo por partición

| Split | Reales | Lesión-paste (`_paste`) | Oversample (`_aug`) | Total |
|-------|--------|------------------------|---------------------|-------|
| train | 1122 | 74 | 99 | 1295 |
| val | 138 | 0 | 0 | 138 |
| test | 138 | 0 | 0 | 138 |
| **Total** | **1398** | **74** | **99** | **1571** |

### Notas de procesamiento ya aplicadas
- Colores normalizados con **Shades-of-Gray** (white balance idéntico en todos los splits)
- Imágenes convertidas a **RGB**, re-saveadas como JPEG
- Split **grupo-aware 80/10/10** (una hoja fuente no aparece en más de un split; evita fuga de datos entre TV3 y TV6)
- `val/` y `test/` son 100% reales (sin datos sintéticos)
- Augmentación solo en `train/` (copy-paste de lesiones Tier-3 y oversampling Tier-1 hasta piso de 60 imágenes)

---

## 3. Clases verificadas (16 clases seleccionadas)

Todas las clases están definidas en `class_map.yaml` y traducidas en `resultados/clases_agroia.json`.

| ID | Clase (slug) | Nombre en español | Super-categoría | TV3 folder | TV6 folders |
|----|-------------|-------------------|-----------------|------------|-------------|
| 1 | wildfire | Tizón bacteriano del tabaco | Bacteria | 1 | [1,2,3,4,5] |
| 2 | brown_spot | Mancha parda | Hongo aéreo | 2 | [6] |
| 3 | frog_eye | Mancha ojo de rana | Hongo aéreo | 3 | [7] |
| 4 | anthracnose | Antracnosis | Hongo aéreo | 4 | [8] |
| 5 | target_spot | Mancha objetivo | Hongo suelo | 5 | [9] |
| 6 | black_shank | Pie negro | Hongo suelo | 6 | [10] |
| 7 | tmv | Virus del mosaico del tabaco | Virus | 7 | [11] |
| 8 | cmv | Virus del mosaico del pepino | Virus | 8 | [12] |
| 9 | pvy | Virus Y de la papa | Virus | 9 | [13] |
| 10 | tswv | Virus de la marchitez manchada | Virus | 10 | [14] |
| 11 | weather_fleck | Moteado por ozono | Non-parasitario | 11 | [15] |
| 12 | sunscald | Quemadura solar | Non-parasitario | 12 | [16] |
| 13 | genetic_abnormality | Alteración genética | Non-parasitario | 13 | [17] |
| 14 | potato_tuber_moth | Daño asociado a polilla del tubérculo | Plaga | 14 | [18] |
| 15 | nematodes | Daño asociado a nematodos | Plaga | 15 | [19] |
| 16 | healthy | Hoja sana | Otros | 16 | [20] |

> **Clases seleccionadas para el proyecto:** Las 16 clases anteriores. Todas están respaldadas por el dataset TLA verificado.

---

## 4. Clases con bajo conteo (atención especial)

Según el README del dataset, las siguientes clases tienen muy pocas imágenes en `val/` y `test/` (solo 1 imagen cada una), por lo que su evaluación individual es poco fiable:

- `anthracnose`
- `black_shank` (solo 9 imágenes reales totales en train)
- `tswv`
- `genetic_abnormality`

**Recomendación:** Usar validación cruzada grupal k-fold para estas clases en lugar de confiar en un solo split val/test.

---

## 5. Archivos de metadatos ya creados

| Archivo | Contenido |
|---------|-----------|
| `datasets/originales/TPDD_TLA/TLA/README.md` | Documentación del dataset (origen, licencia, procesamiento, conteos) |
| `datasets/originales/TPDD_TLA/TLA/class_map.yaml` | Mapa de clases con IDs, categorías y carpetas origen |
| `resultados/clases_agroia.json` | Diccionario inglés → español de las 16 clases |
| `resultados/inventario_dataset.csv` | Inventario de imágenes (ruta, split, etiqueta, dimensiones, aumentada) |
| `resultados/revision_dataset_tla.jpg` | Imagen de revisión visual del dataset |
| `PASO1_VERIFICACION_DATOS.md` | Este documento (resumen del Paso 1) |

---

## 6. Conclusión del Paso 1

✅ **Dataset verificado:** TPDD/TLA está disponible localmente con estructura completa (train/val/test), 16 clases documentadas, 1571 imágenes totales y metadatos verificados.  
✅ **Clases seleccionadas:** Las 16 clases del dataset TLA son aptas para el entrenamiento.  
✅ **Licencia revisada:** Uso académico no comercial, con atribución requerida.  
✅ **Listo para el Paso 2:** Preparar particiones limpias y reproducibles.

El siguiente paso (Fase 2 del plan) será limpiar duplicados, verificar particiones sin fuga de datos y organizar `datasets/particiones/`.