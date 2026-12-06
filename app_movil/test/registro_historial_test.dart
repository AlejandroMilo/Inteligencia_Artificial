import 'package:agroia/modelos/registro_historial.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  group('RegistroHistorial', () {
    test('toMap y fromMap conservan todos los campos', () {
      final original = RegistroHistorial(
        fecha: DateTime(2026, 12, 4, 17, 30, 5),
        rutaImagen: r'C:\datos\hoja.jpg',
        clasePredicha: 'brown_spot',
        nombreEspanol: 'Mancha parda',
        confianza: 0.9267,
        top3Confianzas: const [0.9267, 0.0421, 0.0112],
        top3Clases: const ['brown_spot', 'target_spot', 'weather_fleck'],
      );

      // sqflite devuelve el id asignado por AUTOINCREMENT.
      final fila = original.toMap()..['id'] = 7;
      final leido = RegistroHistorial.fromMap(fila);

      expect(leido.id, 7);
      expect(leido.fecha, original.fecha);
      expect(leido.rutaImagen, original.rutaImagen);
      expect(leido.clasePredicha, original.clasePredicha);
      expect(leido.nombreEspanol, original.nombreEspanol);
      expect(leido.confianza, original.confianza);
      expect(leido.top3Confianzas, original.top3Confianzas);
      expect(leido.top3Clases, original.top3Clases);
    });

    test('acepta confianza 1.0 y listas vacías', () {
      final original = RegistroHistorial(
        fecha: DateTime(2026, 1, 1),
        rutaImagen: '/tmp/hoja.jpg',
        clasePredicha: 'healthy',
        nombreEspanol: 'Hoja sana',
        confianza: 1.0,
        top3Confianzas: const [],
        top3Clases: const [],
      );

      final leido = RegistroHistorial.fromMap(original.toMap());

      expect(leido.confianza, 1.0);
      expect(leido.top3Confianzas, isEmpty);
      expect(leido.top3Clases, isEmpty);
    });
  });
}
