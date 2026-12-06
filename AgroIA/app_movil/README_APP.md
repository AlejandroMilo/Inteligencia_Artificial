# AgroIA — App móvil (Flutter)

Aplicación Android **totalmente offline** para identificar enfermedades del
tabaco a partir de una fotografía de la hoja. Usa dos modelos TFLite que corren
en el propio teléfono: no hay servidor, API ni permiso de Internet.

Versión: 1.0.0 · Flutter 3.47.2 / Dart 3.13.2

---

## Cómo funciona

```
Foto (cámara o galería)
        │
        ▼
┌──────────────────────────┐
│ Compuerta binaria        │   MobileNetV3Small · 224×224 · 1,86 MB
│ ¿es una hoja de tabaco?  │   salida sigmoide → umbral 0,59
└──────────┬───────────────┘
           │
     ┌─────┴─────┐
     │           │
   NO (0,59)    SÍ
     │           │
     ▼           ▼
┌──────────┐  ┌──────────────────────────┐
│ "Imagen  │  │ Clasificador 16 clases   │  EfficientNetB0 · 224×224 · 7,79 MB
│ no reco- │  │ ¿qué anomalía tiene?     │  salida softmax → 16 puntuaciones
│ mendada" │  └──────────┬───────────────┘
└──────────┘             │
                    ┌────┴────┐
                    │         │
              confianza <  modo  → "Confianza insuficiente"
              umbral del modo
                    │
                    ▼
              Resultado + Top-3
              + recomendaciones
              + historial SQLite
```

Puntos clave:

- **La compuerta se ejecuta primero.** Si rechaza, el modelo de 16 clases **no se
  ejecuta**: se ahorra tiempo y se evita diagnosticar una hoja que no es tabaco.
- **El umbral de la compuerta no está en el código**: se lee de
  `assets/modelo/gate_meta.json` (`"umbral": 0.59`). Si algún día se reentrena la
  compuerta, basta con reemplazar el `.tflite` y el JSON.
- **La compuerta es opcional.** Si su archivo falta o no carga, la app sigue
  funcionando con el clasificador de 16 clases (fallback).
- **Preprocesado:** se aplica la **orientación EXIF** antes de redimensionar,
  para que una foto vertical no llegue girada al modelo. Píxeles 0–255, **sin**
  dividir entre 255 ni normalizar a `[-1, 1]`. La normalización de cada red va
  dentro del propio modelo.
- **Sin Internet:** el `AndroidManifest.xml` no declara `INTERNET`. No hay
  código de red en `lib/`.

---

## Estructura

```
app_movil/
├── pubspec.yaml
├── android/app/src/main/AndroidManifest.xml
├── lib/
│   ├── main.dart                     arranque, carga de modelos, rutas
│   ├── modelo_clasificador.dart      compuerta + clasificador 16 clases
│   ├── configuracion.dart            modos de confianza (60/70/80 %)
│   ├── database_helper.dart          SQLite del historial
│   ├── datos_enfermedades.dart       lector de enfermedades.json
│   ├── nombres_clases.dart           nombres en español
│   ├── tema.dart                     paleta y estilos
│   ├── modelos/
│   │   └── registro_historial.dart
│   ├── pantallas/                    (9 pantallas, ver abajo)
│   └── widgets/
│       └── pinturas.dart             logo, anillo de progreso, triángulo
├── assets/
│   ├── modelo/
│   │   ├── agroia_gate_float16.tflite          1,86 MB
│   │   ├── gate_meta.json                      umbral y métricas
│   │   └── agroia_efficientnetb0_float16.tflite 7,79 MB
│   ├── clases/clases.json                      16 clases + nombres
│   ├── informacion/enfermedades.json           fichas y recomendaciones
│   └── imagenes/fondo_tabaco.jpg
└── test/
    ├── almacen_imagenes_test.dart
    ├── compuerta_test.dart
    ├── pantallas_test.dart
    ├── registro_historial_test.dart
    └── widget_test.dart
```

---

## Las 9 pantallas

| # | Archivo | Título visible | Qué hace |
|---|---|---|---|
| 1 | `pantalla_inicio.dart` | Inicio | Portada con **Analizar hoja** (cámara) y **Galería**, más el menú *Acerca de* |
| 2 | `pantalla_camara.dart` | Tomar fotografía | Vista previa, disparo, flash y acceso a galería |
| 3 | `pantalla_analisis.dart` | Analizando… | Ejecuta compuerta → 16 clases, con anillo de progreso |
| 4 | `pantalla_no_recomendada.dart` | Imagen no recomendada / Confianza insuficiente | Rechazo por no ser tabaco o por no llegar al umbral |
| 5 | `pantalla_resultado.dart` | Resultados | Diagnóstico principal, confianza y Top-3 |
| 6 | `pantalla_detalles.dart` | Detalles y recomendaciones | Descripción, síntomas, cuidados y las 16 puntuaciones; se abre desde el resultado o desde el historial |
| 7 | `pantalla_historial.dart` | Historial | Lista de análisis guardados; al tocar uno se abre su detalle y permite eliminarlos |
| 8 | `pantalla_informacion.dart` | Información | Fichas de las 16 clases por categoría |
| 9 | `pantalla_ajustes.dart` | Modo de confianza | Equilibrado 60 % · Estricto 70 % · Muy estricto 80 % |

Además, `pantalla_inicio.dart` abre una hoja inferior **Acerca de** con accesos
a Historial, Modo de confianza e Información, y el diálogo de versión.

### Flujo de rechazo

Hay **dos motivos** distintos y la app los distingue:

| Motivo | Cuándo | Mensaje |
|---|---|---|
| `noEsTabaco` | La compuerta da menos de 0,59, o el resultado no parece hoja verde | «La fotografía no parece ser una hoja de tabaco» |
| `confianzaBaja` | Es tabaco, pero la clase no alcanza el umbral del modo elegido | «La imagen no alcanzó el nivel de exigencia del modo actual (X %)» |

Si el usuario cambia a un modo más estricto desde un resultado ya mostrado, y ese
resultado ya no cumple el nuevo umbral, la app pasa a la pantalla de confianza
insuficiente.

---

## Modelos

| Archivo | Arquitectura | Tamaño | Entrada | Salida | Umbral |
|---|---|---:|---|---|---|
| `agroia_gate_float16.tflite` | MobileNetV3Small | 1,86 MB | `[1,224,224,3]` float32 0–255 | `[1,1]` sigmoide | 0,59 |
| `agroia_efficientnetb0_float16.tflite` | EfficientNetB0 | 7,79 MB | `[1,224,224,3]` float32 0–255 | `[1,16]` puntuaciones | 0,60 / 0,70 / 0,80 |

Métricas (detalle en `resultados/metricas/METRICAS_OFICIALES.md`):

| Modelo | Métrica | Valor |
|---|---|---:|
| Compuerta | FAR test | 0,15 % |
| Compuerta | FRR test | 1,45 % |
| Compuerta | Tabaco externo (otra finca) | 100 % aceptado (n=200) |
| 16 clases | Top-1 | 81,29 % |
| 16 clases | Top-3 | 96,77 % |
| 16 clases | F1 macro | 0,7913 |

> Las cifras de la compuerta medidas sobre sus propios datasets (AUC 0,9999) **no
> son precisión de campo**. La evidencia real es la validación externa, en
> `modelos/compuerta/validacion_independiente.md`.
>
> `resultados/README_MODELOS.txt` anota 80,65 % para float16: es una instantánea
> intermedia anterior a la evaluación final. La cifra vigente es 81,29 %.

---

## Ejecutar y compilar

```powershell
cd app_movil
flutter pub get
flutter run                 # dispositivo o emulador conectado
flutter build apk --release # APK final
```

El APK debug pesa ~199 MB porque incluye símbolos y todas las ABI. El release
baja mucho; si se necesita aún menos, usar `--split-per-abi`.

### Verificación

```powershell
flutter analyze   # sin observaciones
flutter test      # 20 pruebas
```

Las pruebas cubren: umbral de la compuerta, aceptación/rechazo, fallback sin
compuerta, navegación básica de pantallas y el detalle de un registro del
historial.

---

## Permisos

`AndroidManifest.xml` declara **solo**:

- `CAMERA`
- `READ_EXTERNAL_STORAGE` / `WRITE_EXTERNAL_STORAGE` (legacy, para galería en
  Android antiguo)

**No** declara `INTERNET`. Esa ausencia es la prueba verificable de que la app no
puede enviar datos a ningún sitio.

---

## Datos que guarda

Solo en el teléfono, en SQLite (`agroia_historial.db`, tabla `historial`):

| Campo | Ejemplo |
|---|---|
| `fecha` | 2026-12-02 15:40:12 |
| `ruta_imagen` | ruta local del archivo |
| `clase_predicha` | `brown_spot` |
| `nombre_espanol` | Mancha parda |
| `confianza` | 0,82 |
| `top3_clases` / `top3_confianzas` | JSON serializado |

Nada se sincroniza ni se sube. Borrar un registro del historial no borra la foto
del almacenamiento.

---

## Limitaciones conocidas

1. **No hay fotos de campo de otras especies** tomadas por el usuario. El FAR
   real en uso sigue sin medirse; lo estimado viene de PlantVillage.
2. **La compuerta tiene sensibilidad residual al montaje** de las negativas
   sintéticas: tabaco compuesto baja de 0,975 a 0,721 de probabilidad media.
3. **El dataset de tabaco externo es macro**, no hoja entera a 20–30 cm.
4. **Clases con poco soporte** (`tswv`, `genetic_abnormality`, `anthracnose`)
   tienen F1 bajo; el Top-3 las recupera casi siempre.
5. **La confianza no es un diagnóstico.** La app es apoyo educativo y no
   reemplaza a un agrónomo.

---

## Solución de problemas

| Problema | Solución |
|---|---|
| `flutter` no se reconoce | Añadir Flutter al PATH |
| Error de dependencias | `flutter pub get` |
| «No se pudo cargar el modelo» | Verificar que los dos `.tflite` y `gate_meta.json` estén en `assets/modelo/` y declarados en `pubspec.yaml` |
| Todo se rechaza como «no es tabaco» | Revisar que el umbral de `gate_meta.json` sea 0.59 y que la foto tenga la hoja enfocada y con luz |
| La cámara no abre | Conceder permiso de cámara en Ajustes de Android |
| El historial no guarda | Es tolerante a fallos: si SQLite falla, el diagnóstico igual se muestra |
