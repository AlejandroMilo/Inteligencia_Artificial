class RegistroHistorial {
  final int? id;
  final DateTime fecha;
  final String rutaImagen;
  final String clasePredicha;
  final String nombreEspanol;
  final double confianza;
  final List<double> top3Confianzas;
  final List<String> top3Clases;

  RegistroHistorial({
    this.id,
    required this.fecha,
    required this.rutaImagen,
    required this.clasePredicha,
    required this.nombreEspanol,
    required this.confianza,
    required this.top3Confianzas,
    required this.top3Clases,
  });

  Map<String, dynamic> toMap() {
    return {
      'id': id,
      'fecha': fecha.toIso8601String(),
      'ruta_imagen': rutaImagen,
      'clase_predicha': clasePredicha,
      'nombre_espanol': nombreEspanol,
      'confianza': confianza,
      'top3_confianzas': top3Confianzas.join(','),
      'top3_clases': top3Clases.join(','),
    };
  }

  factory RegistroHistorial.fromMap(Map<String, dynamic> map) {
    return RegistroHistorial(
      id: map['id'],
      fecha: DateTime.parse(map['fecha']),
      rutaImagen: map['ruta_imagen'],
      clasePredicha: map['clase_predicha'],
      nombreEspanol: map['nombre_espanol'],
      confianza: map['confianza'],
      top3Confianzas: (map['top3_confianzas'] as String)
          .split(',')
          .where((e) => e.isNotEmpty)
          .map(double.parse)
          .toList(),
      top3Clases: (map['top3_clases'] as String)
          .split(',')
          .where((e) => e.isNotEmpty)
          .toList(),
    );
  }
}
