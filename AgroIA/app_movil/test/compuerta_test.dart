import 'dart:convert';
import 'dart:io';

import 'package:agroia/modelo_clasificador.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  group('Compuerta tabaco / otra_hoja', () {
    late ModeloClasificador clasificador;

    setUp(() {
      // No carga el modelo: la compuerta se inicializa de forma diferida.
      clasificador = ModeloClasificador();
    });

    test('sin compuerta disponible se acepta la imagen', () {
      expect(clasificador.aceptaComoTabaco(null), isTrue);
    });

    test('por defecto usa el umbral de reserva', () {
      expect(
        clasificador.umbralCompuerta,
        ModeloClasificador.umbralCompuertaPorDefecto,
      );
    });

    test('acepta justo en el umbral y por encima', () {
      final umbral = clasificador.umbralCompuerta;
      expect(clasificador.aceptaComoTabaco(umbral), isTrue);
      expect(clasificador.aceptaComoTabaco(0.99), isTrue);
      expect(clasificador.aceptaComoTabaco(1.0), isTrue);
    });

    test('rechaza por debajo del umbral', () {
      final umbral = clasificador.umbralCompuerta;
      expect(clasificador.aceptaComoTabaco(umbral - 0.01), isFalse);
      expect(clasificador.aceptaComoTabaco(0.0), isFalse);
    });

    test('gate_meta.json del asset es válido', () {
      final archivo = File('assets/modelo/gate_meta.json');
      expect(archivo.existsSync(), isTrue,
          reason: 'falta assets/modelo/gate_meta.json');

      final meta =
          jsonDecode(archivo.readAsStringSync()) as Map<String, dynamic>;
      final umbral = (meta['umbral'] as num).toDouble();

      expect(umbral, greaterThan(0));
      expect(umbral, lessThan(1));
      expect(meta['entrada'], [1, 224, 224, 3]);
      expect(meta['clases'], {'0': 'otra_hoja', '1': 'tabaco'});
    });
  });
}
