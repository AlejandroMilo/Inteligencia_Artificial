# Instrucciones para entrenar AgroIA en Google Colab

## 1. Abrir Google Colab
Ve a: https://colab.research.google.com

## 2. Crear un nuevo cuaderno
- Haz clic en "Nuevo cuaderno"
- En el menú superior: **Runtime > Cambiar tipo de runtime**
- Selecciona **GPU** (Tesla T4) y haz clic en Guardar

## 3. Subir los archivos
En el panel izquierdo de archivos (ícono de carpeta 📁):
- Haz clic derecho en el área de archivos
- Selecciona **Upload**
- Sube el archivo `entrenar_colab.py`
- Sube la carpeta completa `datasets/` (incluye `originales/TPDD_TLA/TLA/` y `particiones/`)

O alternativamente, sube un archivo `.zip` con todo y descomprímelo en Colab con:
```python
!unzip AgroIA_Colab.zip
```

## 4. Instalar dependencias
En una celda de código, ejecuta:
```python
!pip install tensorflow numpy pandas scikit-learn matplotlib pillow
```

## 5. Ejecutar el entrenamiento
En otra celda de código, ejecuta:
```python
%run entrenar_colab.py
```

## 6. Descargar los resultados
Cuando termine, en el panel izquierdo de archivos:
- Busca `modelos/entrenamiento/modelo_base_agroia.keras`
- Busca `resultados/metricas/metricas_entrenamiento.md` (informe del experimento). Las métricas oficiales del modelo entregado están en `resultados/metricas/metricas_finales.json` y `resultados/metricas/METRICAS_OFICIALES.md`.
- Busca `resultados/graficos/matriz_confusion.png`
- Haz clic derecho en cada uno → **Download**

## ⚠️ Importante
- Las sesiones de Colab expiran después de unas horas. Descarga los resultados inmediatamente.
- El entrenamiento con GPU gratuita toma aproximadamente 20-40 minutos.
- No cierres la pestaña mientras se está entrenando.

## Estructura esperada en Colab
```
contenido/
├── entrenar_colab.py
├── datasets/
│   ├── originales/
│   │   └── TPDD_TLA/
│   │       └── TLA/
│   │           ├── train/
│   │           ├── val/
│   │           └── test/
│   └── particiones/
│       └── particion_dataset.csv
├── modelos/
│   └── entrenamiento/
├── resultados/
│   ├── metricas/
│   └── graficos/
└── INSTRUCCIONES_COLAB.md
```
