import 'package:shared_preferences/shared_preferences.dart';

const String claveModoUmbral = 'modo_umbral';

/// Niveles de exigencia mostrados en la pantalla "Modo de confianza".
class ModoConfianzaInfo {
  final String id;
  final String nombre;
  final int porcentaje;
  final String descripcion;

  const ModoConfianzaInfo({
    required this.id,
    required this.nombre,
    required this.porcentaje,
    required this.descripcion,
  });

  double get umbral => porcentaje / 100.0;
}

const List<ModoConfianzaInfo> modosConfianza = [
  ModoConfianzaInfo(
    id: 'equilibrado',
    nombre: 'Equilibrado',
    porcentaje: 60,
    descripcion: 'Buen balance entre precisión y cobertura.',
  ),
  ModoConfianzaInfo(
    id: 'estricto',
    nombre: 'Estricto',
    porcentaje: 70,
    descripcion: 'Mayor precisión, menos resultados.',
  ),
  ModoConfianzaInfo(
    id: 'muy_estricto',
    nombre: 'Muy estricto',
    porcentaje: 80,
    descripcion: 'Solo resultados muy confiables.',
  ),
];

ModoConfianzaInfo modoPorId(String id) {
  for (final modo in modosConfianza) {
    if (modo.id == id) return modo;
  }
  return modosConfianza.first;
}

Future<String> leerModoUmbral() async {
  final prefs = await SharedPreferences.getInstance();
  return prefs.getString(claveModoUmbral) ?? 'equilibrado';
}

Future<void> guardarModoUmbral(String id) async {
  final prefs = await SharedPreferences.getInstance();
  await prefs.setString(claveModoUmbral, id);
}
