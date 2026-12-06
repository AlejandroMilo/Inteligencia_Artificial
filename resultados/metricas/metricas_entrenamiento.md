⚠️  ARCHIVO HISTÓRICO — NO ES LA MÉTRICA OFICIAL DEL MODELO ENTREGADO
====================================================================
Este informe es de un EXPERIMENTO ANTERIOR:
  - Entrada 256 x 256 (el modelo del APK usa 224 x 224)
  - Top-1 78,99 % / F1 macro 0,666
  - NO corresponde a agroia_efficientnetb0_float16.tflite

La métrica oficial del modelo que se entrega está en:
  resultados/metricas/METRICAS_OFICIALES.md
  resultados/metricas/metricas_finales.json
    -> Top-1 81,29 % | Top-3 96,77 % | F1 macro 0,7913 | 155 imágenes

Se conserva solo como registro del proceso de entrenamiento.
====================================================================

============================================================
MÉTRICAS DE ENTRENAMIENTO — AgroIA
============================================================
Fecha: 2026-11-12 19:52:37
Semilla: 42
Imagen tamaño: (256, 256)
Clases: 16
Accuracy en test: 0.7899

Métricas por clase:
------------------------------------------------------------
  Antracnosis                              prec=0.000 rec=0.000 f1=0.000 soporte=1.0
  Pie negro                                prec=0.500 rec=1.000 f1=0.667 soporte=1.0
  Mancha parda                             prec=0.833 rec=1.000 f1=0.909 soporte=10.0
  Virus del mosaico del pepino             prec=0.571 rec=0.800 f1=0.667 soporte=10.0
  Mancha ojo de rana                       prec=0.909 rec=1.000 f1=0.952 soporte=10.0
  Alteración genética                      prec=0.500 rec=1.000 f1=0.667 soporte=1.0
  Hoja sana                                prec=0.750 rec=0.900 f1=0.818 soporte=10.0
  Daño asociado a nematodos                prec=0.800 rec=0.500 f1=0.615 soporte=8.0
  Daño asociado a polilla del tubérculo    prec=0.833 rec=1.000 f1=0.909 soporte=10.0
  Virus Y de la papa                       prec=1.000 rec=0.250 f1=0.400 soporte=8.0
  Quemadura solar                          prec=0.727 rec=0.571 f1=0.640 soporte=14.0
  Mancha objetivo                          prec=0.800 rec=0.800 f1=0.800 soporte=10.0
  Virus del mosaico del tabaco             prec=0.800 rec=0.857 f1=0.828 soporte=14.0
  Virus de la marchitez manchada           prec=0.000 rec=0.000 f1=0.000 soporte=1.0
  Moteado por ozono                        prec=0.923 rec=1.000 f1=0.960 soporte=12.0
  Tizón bacteriano del tabaco              prec=0.875 rec=0.778 f1=0.824 soporte=18.0

Macro avg: f1=0.666 | Weighted avg: f1=0.775