import 'dart:io';

import 'package:agroia/almacen_imagenes.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  late Directory base;
  late File original;

  setUp(() {
    base = Directory.systemTemp.createTempSync('agroia_almacen');
    original = File('${base.path}${Platform.pathSeparator}original.jpg')
      ..writeAsBytesSync([1, 2, 3, 4]);
  });

  tearDown(() {
    if (base.existsSync()) {
      base.deleteSync(recursive: true);
    }
  });

  test('copia la imagen a una ruta permanente', () async {
    final ruta = await AlmacenImagenes.guardar(original, base: base);
    final copia = File(ruta);

    expect(copia.existsSync(), isTrue);
    expect(copia.readAsBytesSync(), [1, 2, 3, 4]);
    expect(ruta, isNot(original.path));
    expect(ruta, contains(AlmacenImagenes.nombreCarpeta));
  });

  test('elimina solo las copias gestionadas', () async {
    final ruta = await AlmacenImagenes.guardar(original, base: base);

    await AlmacenImagenes.eliminar(ruta, base: base);

    expect(File(ruta).existsSync(), isFalse);
    expect(original.existsSync(), isTrue);
  });

  test('no elimina archivos fuera de la carpeta del historial', () async {
    await AlmacenImagenes.eliminar(original.path, base: base);

    expect(original.existsSync(), isTrue);
  });
}
