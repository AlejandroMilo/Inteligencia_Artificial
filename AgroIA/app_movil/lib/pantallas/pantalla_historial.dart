import 'dart:io';
import 'package:flutter/material.dart';
import '../almacen_imagenes.dart';
import '../database_helper.dart';
import '../modelos/registro_historial.dart';
import 'pantalla_detalles.dart';

class PantallaHistorial extends StatefulWidget {
  const PantallaHistorial({super.key});

  @override
  State<PantallaHistorial> createState() => _PantallaHistorialState();
}

class _PantallaHistorialState extends State<PantallaHistorial> {
  List<RegistroHistorial> _registros = [];
  bool _cargando = true;

  @override
  void initState() {
    super.initState();
    _cargarRegistros();
  }

  Future<void> _cargarRegistros() async {
    try {
      final registros = await DatabaseHelper().obtenerTodos();
      if (!mounted) return;
      setState(() {
        _registros = registros;
        _cargando = false;
      });
    } catch (e) {
      if (!mounted) return;
      setState(() => _cargando = false);
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text('Error cargando historial: $e'),
          backgroundColor: Colors.red,
        ),
      );
    }
  }

  Future<void> _eliminarRegistro(RegistroHistorial registro) async {
    final indice = _registros.indexOf(registro);
    if (indice < 0) return;

    // Se quita de la lista de inmediato: Dismissible exige que el elemento
    // desaparezca en el mismo frame en que se completa el gesto.
    setState(() => _registros.removeAt(indice));

    try {
      if (registro.id != null) {
        await DatabaseHelper().eliminarRegistro(registro.id!);
      }
    } catch (e) {
      if (!mounted) return;
      // Si falla el borrado en la base, se restaura el elemento.
      setState(() {
        final posicion = indice < _registros.length
            ? indice
            : _registros.length;
        _registros.insert(posicion, registro);
      });
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text('Error eliminando: $e'),
          backgroundColor: Colors.red,
        ),
      );
      return;
    }

    // La imagen se borra después. Si falla, el registro ya no existe en la
    // base y no se restaura por dejar un archivo huérfano.
    try {
      await AlmacenImagenes.eliminar(registro.rutaImagen);
    } catch (_) {}

    if (!mounted) return;
    ScaffoldMessenger.of(context).showSnackBar(
      const SnackBar(
        content: Text('Registro eliminado'),
        backgroundColor: Colors.green,
      ),
    );
  }

  String _formatearFecha(DateTime fecha) {
    return '${fecha.day}/${fecha.month}/${fecha.year} ${fecha.hour.toString().padLeft(2, '0')}:${fecha.minute.toString().padLeft(2, '0')}';
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('Historial'),
      ),
      body: _cargando
          ? const Center(child: CircularProgressIndicator())
          : _registros.isEmpty
              ? _vacio()
              : RefreshIndicator(
                  onRefresh: _cargarRegistros,
                  child: ListView.builder(
                    itemCount: _registros.length,
                    itemBuilder: (context, index) {
                      final registro = _registros[index];
                      return _itemRegistro(registro);
                    },
                  ),
                ),
    );
  }

  Widget _vacio() {
    return const Center(
      child: Column(
        mainAxisAlignment: MainAxisAlignment.center,
        children: [
          Icon(
            Icons.history,
            size: 80,
            color: Colors.grey,
          ),
          SizedBox(height: 16),
          Text(
            'No hay registros en el historial',
            style: TextStyle(fontSize: 18, color: Colors.grey),
          ),
          SizedBox(height: 8),
          Text(
            'Realiza una clasificación para guardarla aquí',
            style: TextStyle(fontSize: 14, color: Colors.grey),
          ),
        ],
      ),
    );
  }

  Widget _itemRegistro(RegistroHistorial registro) {
    final tieneImagen = File(registro.rutaImagen).existsSync();

    return Dismissible(
      key: Key('registro_${registro.id}'),
      background: Container(
        color: Colors.red,
        alignment: Alignment.centerRight,
        padding: const EdgeInsets.only(right: 20),
        child: const Icon(Icons.delete, color: Colors.white),
      ),
      onDismissed: (_) => _eliminarRegistro(registro),
      child: Card(
        margin: const EdgeInsets.symmetric(horizontal: 12, vertical: 6),
        child: ListTile(
          onTap: () {
            Navigator.push(
              context,
              MaterialPageRoute(
                builder: (_) => PantallaDetalles.desdeRegistro(registro),
              ),
            );
          },
          leading: tieneImagen
              ? ClipRRect(
                  borderRadius: BorderRadius.circular(8),
                  child: Image.file(
                    File(registro.rutaImagen),
                    width: 50,
                    height: 50,
                    fit: BoxFit.cover,
                    errorBuilder: (_, __, ___) => const SizedBox(
                      width: 50,
                      height: 50,
                      child: Icon(
                        Icons.image_not_supported,
                        color: Colors.grey,
                      ),
                    ),
                  ),
                )
              : const Icon(Icons.image_not_supported, color: Colors.grey),
          title: Text(
            registro.nombreEspanol,
            style: const TextStyle(fontWeight: FontWeight.bold),
          ),
          subtitle: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                _formatearFecha(registro.fecha),
                style: const TextStyle(fontSize: 12, color: Colors.grey),
              ),
              Text(
                'Confianza: ${(registro.confianza * 100).toStringAsFixed(1)}%',
                style: TextStyle(
                  fontSize: 12,
                  color: _colorConfianza(registro.confianza),
                  fontWeight: FontWeight.w600,
                ),
              ),
            ],
          ),
          trailing: IconButton(
            icon: const Icon(Icons.delete_outline, color: Colors.red),
            onPressed: () => _eliminarRegistro(registro),
          ),
        ),
      ),
    );
  }

  Color _colorConfianza(double confianza) {
    if (confianza >= 0.8) return Colors.green;
    if (confianza >= 0.6) return Colors.orange;
    return Colors.red;
  }
}
