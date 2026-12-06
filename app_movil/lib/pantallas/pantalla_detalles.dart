import 'dart:io';
import 'package:flutter/material.dart';
import '../datos_enfermedades.dart';
import '../modelo_clasificador.dart';
import '../modelos/registro_historial.dart';
import '../nombres_clases.dart';
import '../tema.dart';

class PantallaDetalles extends StatefulWidget {
  final File archivoImagen;
  final ResultadoPrediccion resultado;
  final ModeloClasificador? clasificador;

  /// Fecha del diagnóstico. Solo se usa cuando la pantalla se abre desde el
  /// historial; en un análisis recién hecho se deja en `null`.
  final DateTime? fecha;

  const PantallaDetalles({
    super.key,
    required this.archivoImagen,
    required this.resultado,
    this.clasificador,
    this.fecha,
  });

  /// Construye la pantalla de detalle a partir de un registro del historial.
  factory PantallaDetalles.desdeRegistro(RegistroHistorial registro) {
    return PantallaDetalles(
      archivoImagen: File(registro.rutaImagen),
      resultado: ResultadoPrediccion(
        clasePredicha: registro.clasePredicha,
        nombreEspanol: registro.nombreEspanol,
        confianza: registro.confianza,
        verdeRatio: 0,
        top3Clases: registro.top3Clases,
        top3Confianzas: registro.top3Confianzas,
        todasLasPuntuaciones: const {},
      ),
      fecha: registro.fecha,
    );
  }

  @override
  State<PantallaDetalles> createState() => _PantallaDetallesState();
}

class _PantallaDetallesState extends State<PantallaDetalles> {
  InformacionEnfermedad? _info;

  static const List<String> _recomendacionesRespaldo = [
    'Retira las hojas más afectadas.',
    'Mejora la ventilación del cultivo.',
    'Evita el exceso de humedad.',
  ];

  @override
  void initState() {
    super.initState();
    _cargarInformacion();
  }

  Future<void> _cargarInformacion() async {
    try {
      final info = await DatosEnfermedades.obtener(
        widget.resultado.clasePredicha,
      );
      if (!mounted) return;
      setState(() => _info = info);
    } catch (_) {
      if (!mounted) return;
      setState(() {});
    }
  }

  List<String> get _recomendaciones {
    final lista = _info?.recomendaciones ?? const <String>[];
    return lista.isEmpty ? _recomendacionesRespaldo : lista;
  }

  String get _descripcion =>
      _info?.descripcion ??
      'Información descriptiva no disponible para esta clase.';

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: Text(
          widget.fecha != null
              ? 'Detalle del diagnóstico'
              : 'Detalles y recomendaciones',
        ),
      ),
      body: SafeArea(
        child: SingleChildScrollView(
          padding: const EdgeInsets.fromLTRB(16, 16, 16, 22),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              _encabezado(),
              const SizedBox(height: 18),
              _tarjetaQueEs(),
              if (widget.fecha != null) ...[
                const SizedBox(height: 20),
                _encabezadoAlternativas(),
                const SizedBox(height: 8),
                ..._alternativas(),
              ],
              const SizedBox(height: 20),
              _encabezadoRecomendaciones(),
              const SizedBox(height: 6),
              ..._recomendaciones.map(_itemRecomendacion),
              const SizedBox(height: 22),
              SizedBox(
                width: double.infinity,
                height: 50,
                child: ElevatedButton.icon(
                  onPressed: _mostrarMasInformacion,
                  icon: const Icon(Icons.eco_rounded, size: 21),
                  label: const Text(
                    'Más información',
                    style: TextStyle(
                      fontSize: 15,
                      fontWeight: FontWeight.w700,
                    ),
                  ),
                  style: ElevatedButton.styleFrom(
                    backgroundColor: verdeAccion,
                    foregroundColor: Colors.white,
                    elevation: 0,
                    shape: RoundedRectangleBorder(
                      borderRadius: BorderRadius.circular(25),
                    ),
                  ),
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }

  Widget _encabezado() {
    return Row(
      crossAxisAlignment: CrossAxisAlignment.center,
      children: [
        ClipRRect(
          borderRadius: BorderRadius.circular(10),
          child: SizedBox(
            width: 88,
            height: 88,
            child: Image.file(
              widget.archivoImagen,
              fit: BoxFit.cover,
              errorBuilder: (_, __, ___) => Container(
                color: const Color(0xFFEDEFED),
                child: const Icon(
                  Icons.image_not_supported_outlined,
                  color: textoSuave,
                  size: 32,
                ),
              ),
            ),
          ),
        ),
        const SizedBox(width: 14),
        Expanded(
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                widget.resultado.nombreEspanol,
                style: const TextStyle(
                  fontSize: 21,
                  fontWeight: FontWeight.w800,
                  color: textoPrincipal,
                ),
              ),
              const SizedBox(height: 9),
              Container(
                padding: const EdgeInsets.symmetric(
                  horizontal: 11,
                  vertical: 5,
                ),
                decoration: BoxDecoration(
                  color: const Color(0xFFEDEFED),
                  borderRadius: BorderRadius.circular(20),
                ),
                child: Text(
                  '${formatearPorcentaje(widget.resultado.confianza)} de confianza',
                  style: const TextStyle(
                    fontSize: 12,
                    fontWeight: FontWeight.w700,
                    color: textoPrincipal,
                  ),
                ),
              ),
              if (widget.fecha != null) ...[
                const SizedBox(height: 8),
                Row(
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    const Icon(
                      Icons.calendar_today_rounded,
                      size: 13,
                      color: textoSuave,
                    ),
                    const SizedBox(width: 5),
                    Flexible(
                      child: Text(
                        _formatearFecha(widget.fecha!),
                        overflow: TextOverflow.ellipsis,
                        style: const TextStyle(
                          fontSize: 12,
                          color: textoSuave,
                        ),
                      ),
                    ),
                  ],
                ),
              ],
            ],
          ),
        ),
      ],
    );
  }

  String _formatearFecha(DateTime fecha) {
    final hora = fecha.hour.toString().padLeft(2, '0');
    final minuto = fecha.minute.toString().padLeft(2, '0');
    return '${fecha.day}/${fecha.month}/${fecha.year} $hora:$minuto';
  }

  Widget _tarjetaQueEs() {
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: verdeClaro,
        borderRadius: BorderRadius.circular(16),
      ),
      child: Column(
        mainAxisSize: MainAxisSize.min,
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Container(
                width: 30,
                height: 30,
                decoration: const BoxDecoration(
                  color: verdeAccion,
                  shape: BoxShape.circle,
                ),
                child: const Icon(
                  Icons.eco_rounded,
                  color: Colors.white,
                  size: 18,
                ),
              ),
              const SizedBox(width: 10),
              const Text(
                '¿Qué es?',
                style: TextStyle(
                  fontSize: 16,
                  fontWeight: FontWeight.w800,
                  color: textoPrincipal,
                ),
              ),
            ],
          ),
          const SizedBox(height: 11),
          Text(
            _descripcion,
            style: const TextStyle(
              fontSize: 14.5,
              height: 1.4,
              color: textoPrincipal,
            ),
          ),
        ],
      ),
    );
  }

  Widget _encabezadoAlternativas() {
    return const Row(
      children: [
        Icon(Icons.star_rounded, color: Color(0xFFF2B400), size: 22),
        SizedBox(width: 7),
        Expanded(
          child: Text(
            'Otras posibles alternativas',
            style: TextStyle(
              fontSize: 15,
              fontWeight: FontWeight.w700,
              color: textoPrincipal,
            ),
          ),
        ),
      ],
    );
  }

  List<Widget> _alternativas() {
    final clases = widget.resultado.top3Clases;
    final confianzas = widget.resultado.top3Confianzas;
    final items = <Widget>[];

    for (int i = 1; i < clases.length && i < confianzas.length && i < 3; i++) {
      items.add(
        _itemAlternativa(
          nombre: nombreEspanolDe(clases[i]),
          confianza: confianzas[i],
        ),
      );
    }
    return items;
  }

  Widget _itemAlternativa({
    required String nombre,
    required double confianza,
  }) {
    return Container(
      margin: const EdgeInsets.only(bottom: 8),
      padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 10),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(12),
        border: Border.all(color: bordeSuave),
      ),
      child: Row(
        children: [
          const Icon(Icons.grain_rounded, size: 18, color: textoSuave),
          const SizedBox(width: 10),
          Expanded(
            child: Text(
              nombre,
              style: const TextStyle(
                fontSize: 14,
                fontWeight: FontWeight.w600,
                color: textoPrincipal,
              ),
            ),
          ),
          const SizedBox(width: 8),
          Text(
            formatearPorcentaje(confianza),
            style: const TextStyle(
              fontSize: 13,
              color: textoSuave,
            ),
          ),
        ],
      ),
    );
  }

  Widget _encabezadoRecomendaciones() {
    return const Row(
      children: [
        Icon(Icons.eco_rounded, color: verdeAccion, size: 23),
        SizedBox(width: 8),
        Text(
          'Recomendaciones:',
          style: TextStyle(
            fontSize: 15.5,
            fontWeight: FontWeight.w700,
            color: textoPrincipal,
          ),
        ),
      ],
    );
  }

  Widget _itemRecomendacion(String texto) {
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 5),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          const Padding(
            padding: EdgeInsets.only(top: 1),
            child: Icon(
              Icons.check_circle_rounded,
              color: verdeAccion,
              size: 21,
            ),
          ),
          const SizedBox(width: 10),
          Expanded(
            child: Text(
              texto,
              style: const TextStyle(
                fontSize: 14.5,
                height: 1.35,
                color: textoPrincipal,
              ),
            ),
          ),
        ],
      ),
    );
  }

  void _mostrarMasInformacion() {
    final info = _info;

    showModalBottomSheet<void>(
      context: context,
      isScrollControlled: true,
      backgroundColor: Colors.transparent,
      builder: (context) {
        return DraggableScrollableSheet(
          expand: false,
          initialChildSize: 0.68,
          minChildSize: 0.42,
          maxChildSize: 0.92,
          builder: (context, controlador) {
            return Container(
              decoration: const BoxDecoration(
                color: Colors.white,
                borderRadius: BorderRadius.vertical(top: Radius.circular(24)),
              ),
              child: ListView(
                controller: controlador,
                padding: const EdgeInsets.fromLTRB(22, 12, 22, 26),
                children: [
                  Center(
                    child: Container(
                      width: 42,
                      height: 4,
                      decoration: BoxDecoration(
                        color: bordeSuave,
                        borderRadius: BorderRadius.circular(2),
                      ),
                    ),
                  ),
                  const SizedBox(height: 16),
                  Row(
                    children: [
                      Container(
                        width: 36,
                        height: 36,
                        decoration: const BoxDecoration(
                          color: verdeClaro,
                          shape: BoxShape.circle,
                        ),
                        child: const Icon(
                          Icons.menu_book_rounded,
                          color: verdeAccion,
                          size: 20,
                        ),
                      ),
                      const SizedBox(width: 12),
                      const Expanded(
                        child: Text(
                          'Más información',
                          style: TextStyle(
                            fontSize: 18,
                            fontWeight: FontWeight.w800,
                            color: textoPrincipal,
                          ),
                        ),
                      ),
                      IconButton(
                        onPressed: () => Navigator.pop(context),
                        icon: const Icon(
                          Icons.close_rounded,
                          color: textoSuave,
                        ),
                      ),
                    ],
                  ),
                  const SizedBox(height: 8),
                  Text(
                    widget.resultado.nombreEspanol,
                    style: const TextStyle(
                      fontSize: 20,
                      fontWeight: FontWeight.w800,
                      color: verdeTitulo,
                    ),
                  ),
                  if (info != null && info.categoria.isNotEmpty) ...[
                    const SizedBox(height: 8),
                    Align(
                      alignment: Alignment.centerLeft,
                      child: Container(
                        padding: const EdgeInsets.symmetric(
                          horizontal: 10,
                          vertical: 4,
                        ),
                        decoration: BoxDecoration(
                          color: verdeClaro,
                          borderRadius: BorderRadius.circular(20),
                        ),
                        child: Text(
                          info.categoria,
                          style: const TextStyle(
                            fontSize: 12,
                            fontWeight: FontWeight.w700,
                            color: verdeTitulo,
                          ),
                        ),
                      ),
                    ),
                  ],
                  const SizedBox(height: 18),
                  _seccion('Descripción', _descripcion),
                  if (info != null && info.sintomas.isNotEmpty) ...[
                    const SizedBox(height: 16),
                    _seccion('Síntomas', info.sintomas),
                  ],
                  const SizedBox(height: 16),
                  const Text(
                    'Recomendaciones',
                    style: TextStyle(
                      fontSize: 15,
                      fontWeight: FontWeight.w800,
                      color: textoPrincipal,
                    ),
                  ),
                  const SizedBox(height: 6),
                  ..._recomendaciones.map(_itemRecomendacion),
                  const SizedBox(height: 14),
                  Container(
                    padding: const EdgeInsets.all(14),
                    decoration: BoxDecoration(
                      color: const Color(0xFFFFF6E3),
                      borderRadius: BorderRadius.circular(12),
                      border: Border.all(color: const Color(0xFFFFE3A3)),
                    ),
                    child: const Text(
                      'Aviso: esta información es de referencia educativa. '
                      'No reemplaza el diagnóstico de un agrónomo ni prescribe '
                      'tratamientos fitosanitarios.',
                      style: TextStyle(
                        fontSize: 12.5,
                        height: 1.4,
                        color: Color(0xFF6B4E00),
                      ),
                    ),
                  ),
                ],
              ),
            );
          },
        );
      },
    );
  }

  Widget _seccion(String titulo, String texto) {
    return Column(
      mainAxisSize: MainAxisSize.min,
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(
          titulo,
          style: const TextStyle(
            fontSize: 15,
            fontWeight: FontWeight.w800,
            color: textoPrincipal,
          ),
        ),
        const SizedBox(height: 5),
        Text(
          texto,
          style: const TextStyle(
            fontSize: 14,
            height: 1.4,
            color: textoPrincipal,
          ),
        ),
      ],
    );
  }
}
