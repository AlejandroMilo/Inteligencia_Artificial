AGROIA - ENTREGA FINAL
Modelo principal: EfficientNetB0
Clasificación: 16 clases
Entrada: imagen RGB 224x224
Formato de entrada: float32, valores de píxeles 0 a 255.
Inferencia: local, sin conexión a Internet.

MODELO PARA FLUTTER:
modelos/agroia_efficientnetb0_float16.tflite

RESPALDO:
modelos/agroia_efficientnetb0_float32.tflite

MODELO KERAS:
modelos/agroia_efficientnetb0.keras

CLASES:
metadatos/clases.json

RESULTADOS:
resultados/metricas/metricas_finales.json
resultados/metricas/informe_clasificacion.csv
resultados/metricas/matriz_confusion.csv
resultados/metricas/matriz_confusion.png

EVALUACIÓN FINAL:
Imágenes de prueba: 155
Precisión Top-1: 81.29%
Precisión Top-3: 96.77%
F1 macro: 79.13%
F1 ponderado: 80.95%

Umbrales:
Equilibrado: 60%
Estricto: 70%
Muy estricto: 80%

IMPORTANTE:
No dividir los píxeles entre 255 ni normalizarlos a [-1, 1].
La aplicación debe respetar el orden de clases de clases.json.
La confianza no garantiza que el diagnóstico sea correcto.