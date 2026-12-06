import 'dart:io';
import 'package:flutter/material.dart';
import '../configuracion.dart';
import '../modelo_clasificador.dart';
import '../nombres_clases.dart';
import '../tema.dart';
import 'pantalla_ajustes.dart';
import 'pantalla_detalles.dart';
import 'pantalla_no_recomendada.dart';

class PantallaResultado extends StatefulWidget {
  final File archivoImagen;
  final ResultadoPrediccion resultado;
  final ModeloClasificador clasificador;

  /// `true` si el análisis quedó guardado, `false` si falló y `null` si no
  /// aplica (por ejemplo, al abrir la pantalla desde una prueba).
  final bool? guardadoEnHistorial;

  const PantallaResultado({
    super.key,
    required this.archivoImagen,
    required this.resultado,
    required this.clasificador,
    this.guardadoEnHistorial,
  });

  @override
  State<PantallaResultado> createState() => _PantallaResultadoState();
}

class _PantallaResultadoState extends State<PantallaResultado> {
  String _modo = 'equilibrado';

  @override
  void initState() {
    super.initState();
    _cargarModo();
  }

  Future<void> _cargarModo() async {
    final modo = await leerModoUmbral();
    if (!mounted) return;
    setState(() => _modo = modo);
  }

  Future<void> _abrirModoConfianza() async {
    await Navigator.push(
      context,
      MaterialPageRoute(builder: (_) => const PantallaAjustes()),
    );
    final modo = modoPorId(await leerModoUmbral());
    if (!mounted) return;

    // Si el nuevo modo rechaza este resultado, se muestra la pantalla
    // de confianza insuficiente.
    if (widget.resultado.confianza < modo.umbral) {
      Navigator.pushReplacement(
        context,
        MaterialPageRoute(
          builder: (_) => PantallaNoRecomendada(
            imagen: widget.archivoImagen,
            motivo: MotivoRechazo.confianzaBaja,
            umbral: modo.porcentaje,
          ),
        ),
      );
      return;
    }

    setState(() => _modo = modo.id);
  }

  void _abrirDetalles() {
    Navigator.push(
      context,
      MaterialPageRoute(
        builder: (_) => PantallaDetalles(
          archivoImagen: widget.archivoImagen,
          resultado: widget.resultado,
          clasificador: widget.clasificador,
        ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final info = modoPorId(_modo);

    return Scaffold(
      appBar: AppBar(title: const Text('Resultados')),
      body: SafeArea(
        child: SingleChildScrollView(
          padding: const EdgeInsets.fromLTRB(16, 14, 16, 20),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              _insigniaDiagnostico(),
              if (widget.guardadoEnHistorial != null) ...[
                const SizedBox(height: 8),
                _estadoHistorial(),
              ],
              const SizedBox(height: 12),
              _tarjetaPrincipal(),
              const SizedBox(height: 14),
              _encabezadoAlternativas(),
              const SizedBox(height: 8),
              _alternativas(),
              const SizedBox(height: 10),
              _pastillaModo(info),
              const SizedBox(height: 12),
              Row(
                children: [
                  Expanded(
                    child: _botonSecundario(
                      icono: Icons.bar_chart_rounded,
                      texto: 'Ver detalles',
                      alTocar: _abrirDetalles,
                    ),
                  ),
                  const SizedBox(width: 10),
                  Expanded(
                    child: _botonPrincipal(
                      icono: Icons.lightbulb_outline_rounded,
                      texto: 'Sugerencias',
                      alTocar: _abrirDetalles,
                    ),
                  ),
                ],
              ),
            ],
          ),
        ),
      ),
    );
  }

  Widget _insigniaDiagnostico() {
    return Container(
      height: 48,
      padding: const EdgeInsets.symmetric(horizontal: 14),
      decoration: BoxDecoration(
        color: const Color(0xFFEDFDF1),
        borderRadius: BorderRadius.circular(12),
        border: Border.all(color: const Color(0xFFCDEBD4)),
      ),
      child: Row(
        children: [
          Container(
            width: 28,
            height: 28,
            decoration: const BoxDecoration(
              color: verdeAccion,
              shape: BoxShape.circle,
            ),
            child: const Icon(
              Icons.check_rounded,
              color: Colors.white,
              size: 18,
            ),
          ),
          const SizedBox(width: 12),
          const Expanded(
            child: FittedBox(
              fit: BoxFit.scaleDown,
              alignment: Alignment.centerLeft,
              child: Text(
                'Diagnóstico principal',
                style: TextStyle(
                  fontSize: 16,
                  fontWeight: FontWeight.w700,
                  color: textoPrincipal,
                ),
              ),
            ),
          ),
        ],
      ),
    );
  }

  Widget _estadoHistorial() {
    final guardado = widget.guardadoEnHistorial == true;
    final color = guardado ? verdeAccion : rojoAlerta;
    final fondo = guardado ? const Color(0xFFEDFDF1) : const Color(0xFFFFF1F0);

    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 9),
      decoration: BoxDecoration(
        color: fondo,
        borderRadius: BorderRadius.circular(12),
        border: Border.all(color: color.withValues(alpha: 0.35)),
      ),
      child: Row(
        children: [
          Icon(
            guardado
                ? Icons.bookmark_added_rounded
                : Icons.error_outline_rounded,
            color: color,
            size: 18,
          ),
          const SizedBox(width: 8),
          Expanded(
            child: Text(
              guardado
                  ? 'Guardado en el historial'
                  : 'No se pudo guardar en el historial',
              style: TextStyle(
                fontSize: 13,
                fontWeight: FontWeight.w600,
                color: color,
              ),
            ),
          ),
        ],
      ),
    );
  }

  Widget _tarjetaPrincipal() {
    return ClipRRect(
      borderRadius: BorderRadius.circular(14),
      child: ColoredBox(
        color: verdeClaro,
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            SizedBox(
              height: 200,
              width: double.infinity,
              child: Image.file(
                widget.archivoImagen,
                fit: BoxFit.cover,
                errorBuilder: (_, __, ___) => Container(
                  color: const Color(0xFFEDEFED),
                  child: const Icon(
                    Icons.image_not_supported_outlined,
                    color: textoSuave,
                    size: 44,
                  ),
                ),
              ),
            ),
            Padding(
              padding: const EdgeInsets.fromLTRB(16, 12, 16, 16),
              child: Column(
                mainAxisSize: MainAxisSize.min,
                children: [
                  Text(
                    widget.resultado.nombreEspanol,
                    textAlign: TextAlign.center,
                    style: const TextStyle(
                      fontSize: 22,
                      fontWeight: FontWeight.w800,
                      color: textoPrincipal,
                    ),
                  ),
                  const SizedBox(height: 9),
                  Container(
                    padding: const EdgeInsets.symmetric(
                      horizontal: 18,
                      vertical: 7,
                    ),
                    decoration: BoxDecoration(
                      color: verdeOscuro,
                      borderRadius: BorderRadius.circular(20),
                    ),
                    child: Row(
                      mainAxisSize: MainAxisSize.min,
                      children: [
                        const Icon(
                          Icons.percent_rounded,
                          color: Colors.white70,
                          size: 15,
                        ),
                        const SizedBox(width: 2),
                        Text(
                          formatearPorcentaje(widget.resultado.confianza),
                          style: const TextStyle(
                            color: Colors.white,
                            fontSize: 18,
                            fontWeight: FontWeight.w700,
                          ),
                        ),
                      ],
                    ),
                  ),
                ],
              ),
            ),
          ],
        ),
      ),
    );
  }

  Widget _encabezadoAlternativas() {
    return const Row(
      children: [
        Icon(Icons.star_rounded, color: Color(0xFFF2B400), size: 23),
        SizedBox(width: 7),
        Expanded(
          child: FittedBox(
            fit: BoxFit.scaleDown,
            alignment: Alignment.centerLeft,
            child: Text(
              'Otras posibles alternativas',
              style: TextStyle(
                fontSize: 15.5,
                fontWeight: FontWeight.w700,
                color: textoPrincipal,
              ),
            ),
          ),
        ),
      ],
    );
  }

  Widget _alternativas() {
    final clases = widget.resultado.top3Clases;
    final confianzas = widget.resultado.top3Confianzas;
    final hijos = <Widget>[];

    for (int i = 1; i < clases.length && i < 3; i++) {
      hijos.add(
        _itemAlternativa(
          clase: clases[i],
          confianza: confianzas[i],
          alineacion: i == 1 ? Alignment.centerLeft : Alignment.centerRight,
        ),
      );
    }

    if (hijos.isEmpty) {
      return const SizedBox.shrink();
    }
    return Column(mainAxisSize: MainAxisSize.min, children: hijos);
  }

  Widget _itemAlternativa({
    required String clase,
    required double confianza,
    required Alignment alineacion,
  }) {
    return Container(
      margin: const EdgeInsets.only(bottom: 8),
      padding: const EdgeInsets.all(7),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(12),
        border: Border.all(color: bordeSuave),
      ),
      child: Row(
        children: [
          ClipRRect(
            borderRadius: BorderRadius.circular(8),
            child: SizedBox(
              width: 54,
              height: 47,
              child: Image.file(
                widget.archivoImagen,
                fit: BoxFit.cover,
                alignment: alineacion,
                errorBuilder: (_, __, ___) => Container(
                  color: const Color(0xFFEDEFED),
                  child: const Icon(
                    Icons.image_outlined,
                    color: textoSuave,
                    size: 22,
                  ),
                ),
              ),
            ),
          ),
          const SizedBox(width: 12),
          Expanded(
            child: Column(
              mainAxisSize: MainAxisSize.min,
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  nombreEspanolDe(clase),
                  maxLines: 2,
                  overflow: TextOverflow.ellipsis,
                  style: const TextStyle(
                    fontSize: 14,
                    fontWeight: FontWeight.w700,
                    color: textoPrincipal,
                  ),
                ),
                const SizedBox(height: 2),
                Text(
                  formatearPorcentaje(confianza),
                  style: const TextStyle(
                    fontSize: 12.5,
                    color: textoSuave,
                  ),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }

  Widget _pastillaModo(ModoConfianzaInfo info) {
    return InkWell(
      onTap: _abrirModoConfianza,
      borderRadius: BorderRadius.circular(18),
      child: Container(
        height: 36,
        padding: const EdgeInsets.symmetric(horizontal: 14),
        decoration: BoxDecoration(
          color: azulNota,
          borderRadius: BorderRadius.circular(18),
        ),
        child: Row(
          mainAxisAlignment: MainAxisAlignment.center,
          children: [
            Flexible(
              child: FittedBox(
                fit: BoxFit.scaleDown,
                child: Text(
                  'Modo: ${info.nombre} (${info.porcentaje}%)',
                  style: const TextStyle(
                    fontSize: 13,
                    fontWeight: FontWeight.w700,
                    color: azulTexto,
                  ),
                ),
              ),
            ),
            const SizedBox(width: 7),
            const Icon(
              Icons.info_outline_rounded,
              size: 18,
              color: azulIcono,
            ),
          ],
        ),
      ),
    );
  }

  Widget _botonSecundario({
    required IconData icono,
    required String texto,
    required VoidCallback alTocar,
  }) {
    return SizedBox(
      height: 44,
      child: OutlinedButton.icon(
        onPressed: alTocar,
        icon: Icon(icono, size: 18),
        label: Text(
          texto,
          style: const TextStyle(fontSize: 13, fontWeight: FontWeight.w700),
        ),
        style: OutlinedButton.styleFrom(
          foregroundColor: verdeAccion,
          side: const BorderSide(color: verdeAccion, width: 1.4),
          padding: const EdgeInsets.symmetric(horizontal: 6),
          shape: RoundedRectangleBorder(
            borderRadius: BorderRadius.circular(22),
          ),
        ),
      ),
    );
  }

  Widget _botonPrincipal({
    required IconData icono,
    required String texto,
    required VoidCallback alTocar,
  }) {
    return SizedBox(
      height: 44,
      child: ElevatedButton.icon(
        onPressed: alTocar,
        icon: Icon(icono, size: 18),
        label: Text(
          texto,
          style: const TextStyle(fontSize: 13, fontWeight: FontWeight.w700),
        ),
        style: ElevatedButton.styleFrom(
          backgroundColor: verdeAccion,
          foregroundColor: Colors.white,
          elevation: 0,
          padding: const EdgeInsets.symmetric(horizontal: 6),
          shape: RoundedRectangleBorder(
            borderRadius: BorderRadius.circular(22),
          ),
        ),
      ),
    );
  }
}
