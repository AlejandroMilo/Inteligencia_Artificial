import 'dart:typed_data';
import 'package:flutter/services.dart';
import 'package:tflite_flutter/tflite_flutter.dart';
import 'package:image/image.dart' as img;
import 'dart:convert';

class ModeloClasificador {
  Interpreter? _interpreter;
  Interpreter? _interpreterCompuerta;
  List<String> _clases = [];
  Map<String, String> _nombresEspanol = {};
  bool _cargado = false;

  // Configuración del modelo (según README del entrega final)
  static const int _tamanoEntrada = 224;
  static const double _umbralEquilibrado = 0.60;
  static const double _umbralEstricto = 0.70;
  static const double _umbralMuyEstricto = 0.80;

  // --- Compuerta binaria tabaco / otra_hoja -------------------------------
  // Modelo pequeño que se ejecuta ANTES del clasificador de 16 clases para
  // decidir si la foto es de tabaco. Entrenado con TPDD (positivos) y
  // PlantVillage (negativos). Ver modelos/compuerta/reporte_gate.md.
  static const String _assetCompuerta =
      'assets/modelo/agroia_gate_float16.tflite';

  /// Metadatos de la compuerta (umbral, métricas). Se reemplaza junto al
  /// modelo cuando se reentrena, así no hay que tocar el código.
  static const String _assetMetaCompuerta = 'assets/modelo/gate_meta.json';

  /// Umbral de reserva si `gate_meta.json` no se puede leer.
  static const double umbralCompuertaPorDefecto = 0.59;

  double _umbralCompuerta = umbralCompuertaPorDefecto;

  /// Umbral activo de la compuerta. Por debajo de este valor la imagen se
  /// rechaza como "no es tabaco".
  double get umbralCompuerta => _umbralCompuerta;

  /// Umbral absoluto: por debajo de este valor la imagen se considera
  /// que no es una hoja de tabaco.
  static const double umbralMinimo = 0.30;

  /// Porcentaje mínimo de píxeles verdes para considerar la imagen
  /// compatible con una hoja (ayuda a rechazar fotos que no son hojas).
  static const double verdeMinimo = 0.10;

  /// Carga el modelo TFLite y los archivos de metadatos
  Future<void> cargarModelo() async {
    if (_cargado) return;

    try {
      // Cargar modelo TFLite desde assets
      final modeloBytes = await rootBundle.load(
        'assets/modelo/agroia_efficientnetb0_float16.tflite',
      );
      _interpreter = Interpreter.fromBuffer(modeloBytes.buffer.asUint8List());

      // Cargar clases
      final clasesJson = await rootBundle.loadString(
        'assets/clases/clases.json',
      );
      final clasesData = jsonDecode(clasesJson);
      _clases = List<String>.from(clasesData['clases']);

      // Cargar nombres en español
      _nombresEspanol = Map<String, String>.from(
        clasesData['nombres_espanol'],
      );

      // Compuerta tabaco / otra_hoja. Es opcional: si no se puede cargar,
      // la app sigue funcionando con el clasificador de 16 clases.
      try {
        final compuertaBytes = await rootBundle.load(_assetCompuerta);
        _interpreterCompuerta = Interpreter.fromBuffer(
          compuertaBytes.buffer.asUint8List(),
        );

        // El umbral viene del JSON para que reentrenar no exija tocar código.
        try {
          final metaJson = await rootBundle.loadString(_assetMetaCompuerta);
          final meta = jsonDecode(metaJson);
          final umbral = (meta['umbral'] as num?)?.toDouble();
          if (umbral != null && umbral > 0 && umbral < 1) {
            _umbralCompuerta = umbral;
          }
        } catch (_) {
          _umbralCompuerta = umbralCompuertaPorDefecto;
        }
      } catch (_) {
        _interpreterCompuerta = null;
        _umbralCompuerta = umbralCompuertaPorDefecto;
      }

      _cargado = true;
    } catch (e) {
      rethrow;
    }
  }

  /// Indica si la compuerta binaria está disponible.
  bool get compuertaDisponible => _interpreterCompuerta != null;

  /// Decide si una probabilidad de tabaco supera el umbral de la compuerta.
  /// Si la compuerta no está disponible (null), se acepta la imagen y se
  /// mantiene el comportamiento anterior.
  bool aceptaComoTabaco(double? probabilidad) =>
      probabilidad == null || probabilidad >= _umbralCompuerta;

  /// Devuelve la probabilidad de que la imagen sea una hoja de tabaco
  /// (0 = otra hoja / no tabaco, 1 = tabaco). Retorna null si la compuerta
  /// no está cargada.
  Future<double?> probabilidadTabaco(Uint8List imagenBytes) async {
    if (!_cargado) {
      await cargarModelo();
    }

    final interprete = _interpreterCompuerta;
    if (interprete == null) return null;

    final imagen = img.decodeImage(imagenBytes);
    if (imagen == null) {
      throw Exception('No se pudo decodificar la imagen');
    }

    // Aplica la orientación EXIF antes de redimensionar. Así una foto tomada
    // en vertical no llega girada al modelo.
    final orientacion = imagen.exif.imageIfd.orientation;
    final imagenOrientada = (orientacion != null && orientacion != 1)
        ? img.bakeOrientation(imagen)
        : imagen;

    final redimensionada = img.copyResize(
      imagenOrientada,
      width: _tamanoEntrada,
      height: _tamanoEntrada,
    );

    // Entrada del modelo: [1, 224, 224, 3] float32, píxeles 0-255.
    final entrada = Float32List(1 * _tamanoEntrada * _tamanoEntrada * 3);
    int idx = 0;
    for (int y = 0; y < _tamanoEntrada; y++) {
      for (int x = 0; x < _tamanoEntrada; x++) {
        final pixel = redimensionada.getPixel(x, y);
        entrada[idx++] = pixel.r.toDouble();
        entrada[idx++] = pixel.g.toDouble();
        entrada[idx++] = pixel.b.toDouble();
      }
    }

    final salida = Float32List(1);
    interprete.run(entrada.buffer, salida.buffer);
    return salida[0];
  }

  /// Predice la clase de una imagen
  /// Retorna: clase predicha, nombre en español, confianza, top-3
  Future<ResultadoPrediccion> predecir(Uint8List imagenBytes) async {
    if (!_cargado || _interpreter == null) {
      await cargarModelo();
    }

    // Preprocesar imagen: 224x224, RGB, píxeles 0-255 (SIN normalizar a [-1,1])
    final imagen = img.decodeImage(imagenBytes);
    if (imagen == null) {
      throw Exception('No se pudo decodificar la imagen');
    }

    // Aplica la orientación EXIF antes de redimensionar. Así una foto tomada
    // en vertical no llega girada al modelo.
    final orientacion = imagen.exif.imageIfd.orientation;
    final imagenOrientada = (orientacion != null && orientacion != 1)
        ? img.bakeOrientation(imagen)
        : imagen;

    final imagenRedimensionada = img.copyResize(
      imagenOrientada,
      width: _tamanoEntrada,
      height: _tamanoEntrada,
    );

    // Convertir a entrada del modelo: [1, 224, 224, 3] float32, píxeles 0-255
    final entrada = Float32List(1 * _tamanoEntrada * _tamanoEntrada * 3);
    int idx = 0;
    int pixelesVerdes = 0;

    for (int y = 0; y < _tamanoEntrada; y++) {
      for (int x = 0; x < _tamanoEntrada; x++) {
        final pixel = imagenRedimensionada.getPixel(x, y);
        final r = pixel.r.toDouble();
        final g = pixel.g.toDouble();
        final b = pixel.b.toDouble();

        entrada[idx++] = r; // R: 0-255
        entrada[idx++] = g; // G: 0-255
        entrada[idx++] = b; // B: 0-255

        // Heurística de color: el verde debe dominar sobre rojo y azul.
        if (g > 45 && g > r * 1.06 && g > b * 1.06) {
          pixelesVerdes++;
        }
      }
    }

    final verdeRatio =
        pixelesVerdes / (_tamanoEntrada * _tamanoEntrada).toDouble();

    // Ejecutar inferencia
    final salida = Float32List(1 * _clases.length);
    _interpreter!.run(entrada.buffer, salida.buffer);

    // Obtener resultados
    final scores = salida.sublist(0, _clases.length);

    // Encontrar la clase con mayor puntuación
    int mejorIdx = 0;
    for (int i = 1; i < scores.length; i++) {
      if (scores[i] > scores[mejorIdx]) {
        mejorIdx = i;
      }
    }

    final clasePredicha = _clases[mejorIdx];
    final nombreEspanol = _nombresEspanol[clasePredicha] ?? clasePredicha;
    final confianza = scores[mejorIdx];

    // Top-3
    final indicesOrdenados = List.generate(scores.length, (i) => i)
      ..sort((a, b) => scores[b].compareTo(scores[a]));

    final top3Clases = <String>[];
    final top3Confianzas = <double>[];
    for (int i = 0; i < 3 && i < indicesOrdenados.length; i++) {
      final idxClase = indicesOrdenados[i];
      top3Clases.add(_clases[idxClase]);
      top3Confianzas.add(scores[idxClase]);
    }

    return ResultadoPrediccion(
      clasePredicha: clasePredicha,
      nombreEspanol: nombreEspanol,
      confianza: confianza,
      verdeRatio: verdeRatio,
      top3Clases: top3Clases,
      top3Confianzas: top3Confianzas,
      todasLasPuntuaciones: {
        for (int i = 0; i < _clases.length; i++) _clases[i]: scores[i],
      },
    );
  }

  /// Verifica si la confianza supera el umbral dado
  bool cumpleUmbral(double confianza, String modo) {
    double umbral;
    switch (modo) {
      case 'estricto':
        umbral = _umbralEstricto;
        break;
      case 'muy_estricto':
        umbral = _umbralMuyEstricto;
        break;
      case 'equilibrado':
      default:
        umbral = _umbralEquilibrado;
        break;
    }
    return confianza >= umbral;
  }

  /// Retorna el umbral actual según el modo
  double getUmbral(String modo) {
    switch (modo) {
      case 'estricto':
        return _umbralEstricto;
      case 'muy_estricto':
        return _umbralMuyEstricto;
      case 'equilibrado':
      default:
        return _umbralEquilibrado;
    }
  }

  void dispose() {
    _interpreter?.close();
    _interpreter = null;
    _interpreterCompuerta?.close();
    _interpreterCompuerta = null;
    _cargado = false;
  }
}

class ResultadoPrediccion {
  final String clasePredicha;
  final String nombreEspanol;
  final double confianza;
  final double verdeRatio;
  final List<String> top3Clases;
  final List<double> top3Confianzas;
  final Map<String, double> todasLasPuntuaciones;

  ResultadoPrediccion({
    required this.clasePredicha,
    required this.nombreEspanol,
    required this.confianza,
    required this.verdeRatio,
    required this.top3Clases,
    required this.top3Confianzas,
    required this.todasLasPuntuaciones,
  });

  /// Indica si la imagen parece una hoja de tabaco (confianza absoluta
  /// suficiente y presencia razonable de tonos verdes).
  bool get imagenRecomendada =>
      confianza >= ModeloClasificador.umbralMinimo &&
      verdeRatio >= ModeloClasificador.verdeMinimo;

  /// Indica si la predicción supera un umbral de confianza concreto.
  bool cumpleUmbral(double umbral) => confianza >= umbral;

  /// Retorna si la predicción es confiable según el umbral
  bool esConfiable(String modoUmbral) {
    // Si la confianza es menor al umbral mínimo, nunca es confiable
    if (confianza < ModeloClasificador.umbralMinimo) {
      return false;
    }
    double umbral;
    switch (modoUmbral) {
      case 'estricto':
        umbral = 0.70;
        break;
      case 'muy_estricto':
        umbral = 0.80;
        break;
      case 'equilibrado':
      default:
        umbral = 0.60;
        break;
    }
    return confianza >= umbral;
  }
}
