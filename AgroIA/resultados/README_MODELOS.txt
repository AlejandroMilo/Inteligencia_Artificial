
AGROIA - MODELO DE CLASIFICACION DE ENFERMEDADES DEL TABACO
===========================================================

NOTA (2026-12-02): este archivo es una INSTANTANEA INTERMEDIA anterior a los
artefactos finales. La metrica oficial del modelo entregado esta en:
  resultados/metricas/METRICAS_OFICIALES.md
  resultados/metricas/metricas_finales.json
La cifra float16 anotada aqui (80,65 %) fue superada por la evaluacion final
(81,29 %). Ver la seccion 5.2 de METRICAS_OFICIALES.md.

Modelo: EfficientNetB0
Clases: 16
Resolucion de entrada: 224 x 224
Formato de entrada: RGB
Tipo de entrada: float32
Rango de pixeles: 0 a 255

IMPORTANTE:
El modelo incorpora internamente el reescalado de EfficientNet.
No dividir los pixeles entre 255 ni aplicar normalizacion [-1, 1]
antes de introducir la imagen.

La salida contiene puntuaciones para las 16 clases.
La clase predicha corresponde al indice con mayor puntuacion.
Consultar metadatos/clases.json para obtener el orden de las clases.

RESULTADOS SOBRE EL CONJUNTO DE TEST:
Float32 TFLite: 81.29% - 15.39 MB
Float16 TFLite: 80.65% - 7.79 MB

MODELO RECOMENDADO PARA MOVIL:
agroia_efficientnetb0_float16.tflite

El modelo Float32 se conserva como respaldo.
Los modelos permiten realizar inferencias localmente,
sin necesidad de conexion a Internet.
