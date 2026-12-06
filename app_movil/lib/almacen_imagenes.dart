import 'dart:io';

import 'package:path/path.dart' as p;
import 'package:sqflite/sqflite.dart';

/// Gestiona las copias permanentes de las imágenes analizadas.
///
/// La cámara y la galería entregan archivos dentro de la caché temporal de
/// Android, que el sistema puede borrar. Para que las miniaturas del historial
/// no desaparezcan, cada análisis se copia a una carpeta propia junto a la
/// base de datos de la app, que es persistente y privada.
class AlmacenImagenes {
  static const String nombreCarpeta = 'historial_imagenes';

  static Future<Directory> _directorio({
    Directory? base,
    bool crear = true,
  }) async {
    final raiz = base ?? Directory(await getDatabasesPath());
    final directorio = Directory(p.join(raiz.path, nombreCarpeta));
    if (crear && !await directorio.exists()) {
      await directorio.create(recursive: true);
    }
    return directorio;
  }

  /// Copia [original] a un archivo permanente y devuelve su ruta.
  static Future<String> guardar(File original, {Directory? base}) async {
    final directorio = await _directorio(base: base);
    final extension = p.extension(original.path).toLowerCase();
    final sufijo = extension.isEmpty ? '.jpg' : extension;
    final nombre = 'analisis_${DateTime.now().microsecondsSinceEpoch}$sufijo';
    final destino = File(p.join(directorio.path, nombre));
    await original.copy(destino.path);
    return destino.path;
  }

  /// Elimina una copia gestionada por la app.
  ///
  /// Solo borra archivos que estén dentro de la carpeta del historial; así
  /// nunca se elimina la foto original del usuario.
  static Future<void> eliminar(String ruta, {Directory? base}) async {
    if (ruta.isEmpty) return;

    final directorio = await _directorio(base: base, crear: false);
    final carpeta = p.normalize(p.absolute(directorio.path));
    final archivoNormalizado = p.normalize(p.absolute(ruta));
    if (!p.isWithin(carpeta, archivoNormalizado)) return;

    final archivo = File(archivoNormalizado);
    if (await archivo.exists()) {
      await archivo.delete();
    }
  }
}
