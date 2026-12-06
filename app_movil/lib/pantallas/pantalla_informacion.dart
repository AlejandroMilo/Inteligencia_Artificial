import 'dart:convert';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

class PantallaInformacion extends StatefulWidget {
  const PantallaInformacion({super.key});

  @override
  State<PantallaInformacion> createState() => _PantallaInformacionState();
}

class _PantallaInformacionState extends State<PantallaInformacion> {
  Map<String, dynamic> _enfermedades = {};
  bool _cargando = true;

  @override
  void initState() {
    super.initState();
    _cargarInformacion();
  }

  Future<void> _cargarInformacion() async {
    try {
      final jsonString = await rootBundle.loadString(
        'assets/informacion/enfermedades.json',
      );
      final data = jsonDecode(jsonString);
      if (!mounted) return;
      setState(() {
        _enfermedades = data;
        _cargando = false;
      });
    } catch (e) {
      if (!mounted) return;
      setState(() => _cargando = false);
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text('Error cargando información: $e'),
          backgroundColor: Colors.red,
        ),
      );
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('Información'),
      ),
      body: _cargando
          ? const Center(child: CircularProgressIndicator())
          : _enfermedades.isEmpty
              ? const Center(child: Text('No hay información disponible'))
              : ListView.builder(
                  itemCount: _enfermedades.length,
                  itemBuilder: (context, index) {
                    final clave = _enfermedades.keys.elementAt(index);
                    final info = _enfermedades[clave];
                    return _itemEnfermedad(clave, info);
                  },
                ),
    );
  }

  Widget _itemEnfermedad(String clave, Map<String, dynamic> info) {
    return Card(
      margin: const EdgeInsets.symmetric(horizontal: 12, vertical: 6),
      child: ExpansionTile(
        leading: const Icon(
          Icons.agriculture,
          color: Colors.green,
        ),
        title: Text(
          info['nombre'] ?? clave,
          style: const TextStyle(fontWeight: FontWeight.bold),
        ),
        subtitle: Text(info['categoria'] ?? ''),
        children: [
          Padding(
            padding: const EdgeInsets.all(16),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                const Text(
                  'Descripción:',
                  style: TextStyle(
                    fontWeight: FontWeight.bold,
                    fontSize: 14,
                  ),
                ),
                const SizedBox(height: 4),
                Text(info['descripcion'] ?? ''),
                const SizedBox(height: 12),
                const Text(
                  'Síntomas:',
                  style: TextStyle(
                    fontWeight: FontWeight.bold,
                    fontSize: 14,
                  ),
                ),
                const SizedBox(height: 4),
                Text(info['sintomas'] ?? ''),
                const SizedBox(height: 12),
                Container(
                  padding: const EdgeInsets.all(12),
                  decoration: BoxDecoration(
                    color: Colors.amber.shade50,
                    borderRadius: BorderRadius.circular(8),
                    border: Border.all(color: Colors.amber.shade200),
                  ),
                  child: const Text(
                    'Importante: Esta información es solo de referencia educativa. No ofrece tratamientos fitosanitarios ni diagnósticos médicos. Consulta a un agrónomo para decisiones de tratamiento.',
                    style: TextStyle(
                      fontSize: 12,
                      fontStyle: FontStyle.italic,
                      color: Colors.amber,
                    ),
                  ),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }
}
