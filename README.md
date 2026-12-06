# AgroIA

## 1. Preparar, compilar e instalar la aplicación

Esta sección contiene los pasos principales para generar el APK de AgroIA en Windows.

### Requisitos

- Windows 10 o superior.
- Flutter 3.47.2 o compatible.
- Dart 3.13.2 o compatible (incluido con Flutter).
- Android SDK y herramientas de compilación configuradas.
- Un dispositivo Android o un emulador para realizar las pruebas.
- Espacio libre suficiente para dependencias y compilación.

Comprueba que Flutter esté correctamente configurado:

```powershell
flutter doctor
flutter --version
```

### Abrir el proyecto

En PowerShell, entra en la carpeta de la aplicación:

```powershell
cd "E:\Cosas Universidad\ProyectosIA\AgroIA\app_movil"
```

> Si el proyecto está en otra ubicación, sustituye la ruta por la correspondiente.

### Instalar dependencias

```powershell
flutter pub get
```

### Comprobar el proyecto

```powershell
flutter analyze
```

La compilación debe continuar solo si no hay errores que impidan generar la aplicación. Revisa y corrige cualquier problema que aparezca.

### Generar el APK de producción

Para crear la versión Release:

```powershell
flutter build apk --release
```

El APK se genera normalmente en:

```text
build\app\outputs\flutter-apk\app-release.apk
```

### Instalar en un teléfono Android

Conecta el teléfono por USB, activa la depuración USB y comprueba que Flutter lo detecte:

```powershell
flutter devices
```

Instala la versión Release:

```powershell
flutter install --release
```

También puedes copiar `app-release.apk` al teléfono e instalarlo manualmente. Android puede solicitar autorización para instalar aplicaciones desde esa fuente.

### Pruebas básicas después de instalar

Comprueba que la aplicación:

1. Se inicia correctamente y funciona sin conexión a Internet.
2. Permite seleccionar una fotografía desde la galería.
3. Permite tomar una fotografía con la cámara, si el dispositivo y los permisos lo permiten.
4. Rechaza imágenes que no correspondan a hojas de tabaco.
5. Procesa una hoja de tabaco y muestra una de las 16 clases.
6. Muestra correctamente el resultado y el nivel de confianza.
7. No se cierra inesperadamente durante el análisis.

**Importante:** `flutter analyze` comprueba el código, pero no demuestra por sí solo que la aplicación funcione correctamente en un teléfono. La validación final requiere compilar, instalar y probar el APK en un dispositivo real.

Para distribución oficial, configura una clave de firma propia en Android. No distribuyas una compilación firmada únicamente con la clave de depuración.

---

## 2. Descripción del proyecto

AgroIA es una aplicación móvil Android que utiliza inteligencia artificial para identificar anomalías y enfermedades visibles en hojas de tabaco. Está diseñada para funcionar sin conexión a Internet.

Es un prototipo académico de apoyo a la identificación visual; sus resultados no sustituyen el diagnóstico de un especialista.

## 3. Funcionamiento y arquitectura

La aplicación utiliza dos modelos de inteligencia artificial en secuencia:

1. **Compuerta binaria:** determina si la imagen corresponde a tabaco (`tabaco`) o a otra hoja (`otra_hoja`). Si no es tabaco, la aplicación rechaza la imagen.
2. **Clasificador de 16 clases:** si la compuerta acepta la imagen, el segundo modelo identifica la clase de anomalía o enfermedad.

Ambos modelos se ejecutan localmente mediante TensorFlow Lite.

## 4. Tecnologías

- Flutter y Dart para la aplicación móvil.
- TensorFlow y TensorFlow Lite para los modelos.
- EfficientNetB0 para la clasificación de 16 clases.
- MobileNetV3Small para la compuerta binaria.
- SQLite para el almacenamiento local, según las funciones implementadas en la aplicación.

## 5. Modelos incluidos

Los modelos se encuentran en `app_movil/assets/modelo/`.

| Archivo | Función | Tamaño aproximado |
|---|---|---:|
| `agroia_gate_float16.tflite` | Distinguir tabaco de otras hojas | 1.86 MiB |
| `agroia_efficientnetb0_float16.tflite` | Clasificar las 16 clases de tabaco | 7.79 MiB |
| `gate_meta.json` | Metadatos y configuración de la compuerta | — |

Las etiquetas del clasificador se encuentran en `app_movil/assets/clases/clases.json`. Es importante conservar el orden de las clases utilizado durante el entrenamiento.

## 6. Clases reconocidas

El clasificador contempla las siguientes 16 clases:

1. Antracnosis.
2. Pie negro.
3. Mancha parda.
4. Virus del mosaico del pepino.
5. Mancha ojo de rana.
6. Alteración genética.
7. Hoja sana.
8. Daño asociado a nematodos.
9. Daño asociado a polilla del tubérculo.
10. Virus Y de la papa.
11. Quemadura solar.
12. Mancha objetivo.
13. Virus del mosaico del tabaco.
14. Virus de la marchitez manchada.
15. Moteado por ozono.
16. Tizón bacteriano del tabaco.

## 7. Resultados de evaluación

### Clasificador de 16 clases

Evaluación oficial sobre 155 imágenes de prueba:

| Métrica | Resultado |
|---|---:|
| Exactitud Top-1 | 81.29 % |
| Exactitud Top-3 | 96.77 % |
| F1 macro | 79.13 % |
| F1 ponderado | 80.95 % |

Umbrales de confianza disponibles:

- Equilibrado: 60 %.
- Estricto: 70 %.
- Muy estricto: 80 %.

### Compuerta binaria

Evaluación interna reportada:

| Métrica | Resultado |
|---|---:|
| Exactitud | 99.64 % |
| AUC | 0.9999 |
| Precisión para tabaco | 99.27 % |
| Sensibilidad para tabaco | 98.55 % |
| FAR | 0.15 % |
| FRR | 1.45 % |
| Exactitud balanceada | 99.20 % |

## 8. Limitaciones

- Las métricas proceden de conjuntos de evaluación concretos y no garantizan el mismo rendimiento en todas las fincas, dispositivos, condiciones de iluminación o variedades de tabaco.
- La compuerta puede beneficiarse de diferencias visuales entre los conjuntos positivos y negativos; por ello, sus métricas internas no deben interpretarse como una garantía de rechazo perfecto en campo.
- El conjunto de prueba del clasificador incluye imágenes sintéticas, por lo que sus resultados no equivalen exclusivamente a una evaluación con fotografías nuevas tomadas en condiciones reales.
- La aplicación es un prototipo académico y debe seguir validándose con fotografías independientes y condiciones reales de uso.

## 9. Estructura principal

```text
AgroIA/
├── app_movil/
│   ├── assets/
│   │   ├── clases/
│   │   │   └── clases.json
│   │   ├── informacion/
│   │   │   └── enfermedades.json
│   │   └── modelo/
│   │       ├── agroia_gate_float16.tflite
│   │       ├── agroia_efficientnetb0_float16.tflite
│   │       └── gate_meta.json
│   ├── lib/
│   └── pubspec.yaml
├── docs/
├── modelos/
├── resultados/
└── scripts/
```

La estructura puede variar según los archivos adicionales incluidos en cada versión de la entrega.

## 10. Reproducibilidad y documentación

El proyecto conserva documentación y materiales relacionados con el entrenamiento y la evaluación, incluidos el cuaderno de entrenamiento, scripts, metadatos y resultados. Consulta la carpeta `docs/`, `scripts/` y `resultados/` para obtener el detalle técnico.

No vuelvas a entrenar ni sustituyas los modelos incluidos en la aplicación sin conservar una copia de los modelos actuales y comprobar que las etiquetas, el preprocesamiento y la configuración sean compatibles.

## 11. Referencias

- Tan, M. y Le, Q. V. (2019). *EfficientNet: Rethinking Model Scaling for Convolutional Neural Networks*. Proceedings of the 36th International Conference on Machine Learning.
- Howard, A. et al. (2019). *Searching for MobileNetV3*. Proceedings of the IEEE/CVF International Conference on Computer Vision.
- Abadi, M. et al. (2016). *TensorFlow: A System for Large-Scale Machine Learning*. 12th USENIX Symposium on Operating Systems Design and Implementation.
- Flutter. Documentación oficial: https://docs.flutter.dev/
- TensorFlow. Documentación oficial: https://www.tensorflow.org/
