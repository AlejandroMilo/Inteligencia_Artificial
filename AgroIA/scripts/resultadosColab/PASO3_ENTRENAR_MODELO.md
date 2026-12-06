# Paso 3 — Entrenar modelo base (SCRIPT CREADO — PENDIENTE DE EJECUCIÓN)

> ⚠️ **Documento histórico.** Describe un experimento previo con **MobileNetV2 a
> 256×256**, que **no** es el modelo entregado. El modelo final es
> **EfficientNetB0 a 224×224** y sus métricas oficiales están en
> `resultados/metricas/METRICAS_OFICIALES.md`. Para la compuerta binaria ver
> `INSTRUCCIONES_GATE_COLAB.md`.

**Proyecto:** AgroIA — Sistema móvil offline para identificación de enfermedades del tabaco  
**Fecha:** Noviembre de 2026  
**Estado:** 📝 Script creado, pendiente de ejecutar en entorno con Python + TensorFlow

---

## 1. Qué se creó

### Archivo principal: `entrenar_modelo.py`
Script completo de Python que implementa el entrenamiento del modelo base usando **MobileNetV2 con transferencia de aprendizaje**.

### Carpetas utilizadas (creadas en el Paso 2)
| Carpeta | Uso en este paso |
|---------|-----------------|
| `datasets/particiones/particion_dataset.csv` | Lectura de qué imagen va en qué split |
| `datasets/originales/TPDD_TLA/TLA/train/` | Imágenes de entrenamiento |
| `datasets/originales/TPDD_TLA/TLA/val/` | Imágenes de validación |
| `datasets/originales/TPDD_TLA/TLA/test/` | Imágenes de prueba final |
| `modelos/entrenamiento/` | Guarda el mejor modelo (`.keras`) |
| `resultados/metricas/` | Guarda métricas de evaluación |
| `resultados/graficos/` | Guarda matriz de confusión como PNG |

---

## 2. Configuración del modelo

| Parámetro | Valor |
|-----------|-------|
| Arquitectura | MobileNetV2 (pesos pre-trenados en ImageNet) |
| Transferencia de aprendizaje | Base congelada, cabeza personalizada entrenable |
| Dimensión de entrada | 256 × 256 × 3 (RGB) |
| Número de clases | 16 |
| Optimizador | Adam (lr = 1e-4) |
| Función de pérdida | Sparse categorical crossentropy |
| Métrica principal | Accuracy |
| Early stopping | paciencia=10, restaura mejores pesos |
| Reducción de LR | factor=0.5, paciencia=5 |
| Épocas máximas | 50 (con early stopping) |
| Batch size | 32 |
| Semilla aleatoria | 42 |

---

## 3. Qué hace el script (paso a paso)

1. **Lee** `datasets/particiones/particion_dataset.csv` para obtener las particiones train/val/test
2. **Carga** imágenes desde disco usando PIL, las redimensiona a 256×256 y las normaliza para MobileNetV2
3. **Construye** MobileNetV2 con `include_top=False`, pesos de ImageNet, base congelada
4. **Agrega** capa GlobalAveragePooling2D + Dropout(0.3) + Dense(16, softmax)
5. **Entrena** con early stopping y reduceLR en meseta
6. **Guarda** el mejor modelo en `modelos/entrenamiento/modelo_base_agroia.keras`
7. **Evalúa** en el conjunto de test: accuracy, precision, recall, F1-score por clase
8. **Guarda** métricas en `resultados/metricas/metricas_entrenamiento.md` (informe del experimento; la métrica oficial del modelo entregado está en `resultados/metricas/METRICAS_OFICIALES.md`)
9. **Genera** matriz de confusión en `resultados/graficos/matriz_confusion.png`

---

## 4. Requisitos para ejecutar

El entorno actual **no tiene Python instalado**. Para ejecutar este paso necesitas:

### Instalar Python
Descargar e instalar Python 3.9+ desde https://python.org

### Instalar dependencias
```bash
pip install tensorflow numpy pandas scikit-learn matplotlib pillow
```

### Ejecutar el entrenamiento
```bash
cd E:\Cosas Universidad\ProyectosIA\AgroIA
python entrenar_modelo.py
```

> ⚠️ **Nota:** El entrenamiento puede tardar varios minutos u horas dependiendo de si tienes GPU. MobileNetV2 es ligero y debería entrenar razonablemente rápido incluso en CPU.

---

## 5. Archivos que se generarán al ejecutar

| Archivo | Ruta | Descripción |
|---------|------|-------------|
| Modelo entrenado | `modelos/entrenamiento/modelo_base_agroia.keras` | Pesos del mejor modelo (según val_loss) |
| Checkpoint intermedio | `modelos/entrenamiento/mejor_modelo_entrenamiento.keras` | Mejor modelo durante el entrenamiento |
| Métricas | `resultados/metricas/metricas_entrenamiento.md` | Informe del experimento (Accuracy, F1, precision, recall por clase). La métrica oficial del modelo entregado está en `resultados/metricas/METRICAS_OFICIALES.md` |
| Matriz de confusión | `resultados/graficos/matriz_confusion.png` | Visualización de errores por clase |

---

## 6. Siguiente paso (Paso 4)

Una vez entrenado el modelo, el **Paso 4 — Exportar a TFLite** consistirá en:
1. Convertir el modelo `.keras` a formato TensorFlow Lite (`.tflite`)
2. Opcionalmente aplicar cuantización para reducir el tamaño del modelo (importante para app móvil offline)
3. Probar que el modelo TFLite hace predicciones correctamente

---

## 7. Resumen del estado

✅ Script de entrenamiento creado (`entrenar_modelo.py`)  
✅ Documentación creada (`PASO3_ENTRENAR_MODELO.md`)  
⏳ Pendiente: Ejecutar el script en un entorno con Python + TensorFlow  
⏳ Pendiente: Revisar métricas de resultados y ajustar si es necesario