==================================================================
COMPUERTA TABACO / OTRA_HOJA — AgroIA
==================================================================

Composición del dataset
------------------------------------------------------------------
  train tabaco= 1122   otra_hoja= 3192
  val   tabaco=  138   otra_hoja=  684
  test  tabaco=  138   otra_hoja=  684

Negativas por cultivo (PlantVillage)
------------------------------------------------------------------
  Tomato                         840
  Apple                          336
  Corn (maize)                   336
  Grape                          336
  Potato                         252
  Cherry (including sour)        168
  Peach                          168
  Pepper, bell                   168
  Strawberry                     168
  Blueberry                       84
  Orange                          84
  Raspberry                       84
  Soybean                         84
  Squash                          84

AUC en test: 0.9999

Umbral seleccionado en VALIDACION
------------------------------------------------------------------
  umbral = 0.590
  FAR validacion = 0.15%
  FRR validacion = 0.00%

Resultados independientes en TEST
------------------------------------------------------------------
  Accuracy          = 99.64%
  Precision tabaco  = 99.27%
  Recall tabaco     = 98.55%
  FAR               = 0.15%
  FRR               = 1.45%
  Balanced accuracy = 99.20%

Curva de umbrales (muestra)
------------------------------------------------------------------
  umbral     FAR      FRR    balanced
  0.10     1.02%   0.00%  99.49%
  0.20     0.58%   0.00%  99.71%
  0.30     0.58%   0.00%  99.71%
  0.40     0.44%   0.00%  99.78%
  0.50     0.29%   0.00%  99.85%
  0.60     0.15%   1.45%  99.20%
  0.70     0.00%   2.90%  98.55%
  0.80     0.00%   3.62%  98.19%
  0.90     0.00%   5.80%  97.10%

Diferencia máxima TFLite vs Keras: 0.001350

ADVERTENCIAS
------------------------------------------------------------------
  * Tomate, papa y pimiento son Solanáceas: sus hojas se parecen
    mucho al tabaco. Revisa el FAR solo en esas clases.
  * PlantVillage es de laboratorio; las negativas se recomponen
    sobre fondos de campo, pero NO sustituyen fotos reales.
  * Añade fotos de tu celular con --extras para bajar el FAR real.
