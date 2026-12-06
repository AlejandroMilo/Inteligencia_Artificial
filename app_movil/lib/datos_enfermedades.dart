import 'dart:convert';
import 'package:flutter/services.dart';

class InformacionEnfermedad {
  final String clase;
  final String nombre;
  final String categoria;
  final String descripcion;
  final String sintomas;
  final List<String> recomendaciones;

  const InformacionEnfermedad({
    required this.clase,
    required this.nombre,
    required this.categoria,
    required this.descripcion,
    required this.sintomas,
    required this.recomendaciones,
  });

  factory InformacionEnfermedad.fromJson(
    String clase,
    Map<String, dynamic> json,
  ) {
    final recomendaciones = (json['recomendaciones'] as List<dynamic>?)
            ?.map((e) => e.toString())
            .toList() ??
        const <String>[];

    return InformacionEnfermedad(
      clase: clase,
      nombre: json['nombre']?.toString() ?? clase,
      categoria: json['categoria']?.toString() ?? '',
      descripcion: json['descripcion']?.toString() ?? '',
      sintomas: json['sintomas']?.toString() ?? '',
      recomendaciones: recomendaciones,
    );
  }
}

/// Carga (una sola vez) el archivo assets/informacion/enfermedades.json.
class DatosEnfermedades {
  static Map<String, InformacionEnfermedad>? _cache;

  static Future<Map<String, InformacionEnfermedad>> _cargar() async {
    if (_cache != null) return _cache!;

    final texto =
        await rootBundle.loadString('assets/informacion/enfermedades.json');
    final data = jsonDecode(texto) as Map<String, dynamic>;

    _cache = data.map(
      (clave, valor) => MapEntry(
        clave,
        InformacionEnfermedad.fromJson(
          clave,
          valor as Map<String, dynamic>,
        ),
      ),
    );
    return _cache!;
  }

  static Future<InformacionEnfermedad?> obtener(String clase) async {
    final datos = await _cargar();
    return datos[clase];
  }

  static Future<List<InformacionEnfermedad>> todas() async {
    final datos = await _cargar();
    return datos.values.toList();
  }
}
