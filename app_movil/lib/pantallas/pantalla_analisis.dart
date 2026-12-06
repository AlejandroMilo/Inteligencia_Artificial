import 'dart:io';
import 'package:flutter/material.dart';
import '../almacen_imagenes.dart';
import '../configuracion.dart';
import '../database_helper.dart';
import '../modelo_clasificador.dart';
import '../modelos/registro_historial.dart';
import '../tema.dart';
import '../widgets/pinturas.dart';
import 'pantalla_no_recomendada.dart';
import 'pantalla_resultado.dart';

class PantallaAnalisis extends StatefulWidget {
  final ModeloClasificador clasificador;
  final File imagen;
  final String origen;

  const PantallaAnalisis({
    super.key,
    required this.clasificador,
    required this.imagen,
    this.origen = 'camara',
  });

  @override
  State<PantallaAnalisis> createState() => _PantallaAnalisisState();
}

class _PantallaAnalisisState extends State<PantallaAnalisis>
    with SingleTickerProviderStateMixin {
  late final AnimationController _progreso;
  bool _error = false;
  bool _navegando = false;
  String _mensajeError = '';

  @override
  void initState() {
    super.initState();
    _progreso = AnimationController(
      vsync: this,
      duration: const Duration(milliseconds: 2300),
    )..forward();
    _procesar();
  }

  @override
  void dispose() {
    _progreso.dispose();
    super.dispose();
  }

  Future<void> _procesar() async {
    try {
      final bytes = await widget.imagen.readAsBytes();

      // 1) Compuerta binaria: ¿la foto contiene una hoja de tabaco?
      //    Si no, se evita ejecutar el clasificador de 16 clases.
      final probTabaco = await widget.clasificador.probabilidadTabaco(bytes);
      final esTabaco = widget.clasificador.aceptaComoTabaco(probTabaco);

      // 2) Clasificador de 16 clases (solo si la compuerta lo permite).
      final resultado = esTabaco
          ? await widget.clasificador.predecir(bytes)
          : null;

      // Mantener el anillo de progreso al menos 2.3 s en pantalla.
      await _progreso.forward();
      if (!mounted) return;

      final modo = modoPorId(await leerModoUmbral());
      if (!mounted) return;

      MotivoRechazo? motivo;
      if (!esTabaco) {
        motivo = MotivoRechazo.noEsTabaco;
      } else if (resultado == null || !resultado.imagenRecomendada) {
        motivo = MotivoRechazo.noEsTabaco;
      } else if (!resultado.cumpleUmbral(modo.umbral)) {
        motivo = MotivoRechazo.confianzaBaja;
      }

      if (motivo != null) {
        _irA(
          PantallaNoRecomendada(
            imagen: widget.imagen,
            motivo: motivo,
            umbral: modo.porcentaje,
          ),
        );
        return;
      }

      final guardado = await _guardarHistorial(resultado!);
      if (!mounted) return;

      _irA(
        PantallaResultado(
          archivoImagen: widget.imagen,
          resultado: resultado,
          clasificador: widget.clasificador,
          guardadoEnHistorial: guardado,
        ),
      );
    } catch (e) {
      if (!mounted) return;
      _progreso.stop();
      setState(() {
        _error = true;
        _mensajeError = e.toString();
      });
    }
  }

  void _irA(Widget pantalla) {
    if (_navegando) return;
    _navegando = true;
    Navigator.of(context).pushReplacement(
      MaterialPageRoute(builder: (_) => pantalla),
    );
  }

  /// Guarda el análisis en el historial y devuelve `true` si se guardó.
  ///
  /// La imagen se copia a un directorio permanente para que la miniatura no
  /// dependa de la caché temporal de la cámara o de la galería.
  Future<bool> _guardarHistorial(ResultadoPrediccion resultado) async {
    String? copia;
    try {
      copia = await AlmacenImagenes.guardar(widget.imagen);
    } catch (_) {
      // Si no se puede copiar, se conserva la ruta original.
    }

    final rutaImagen = copia ?? widget.imagen.path;
    try {
      final registro = RegistroHistorial(
        fecha: DateTime.now(),
        rutaImagen: rutaImagen,
        clasePredicha: resultado.clasePredicha,
        nombreEspanol: resultado.nombreEspanol,
        confianza: resultado.confianza,
        top3Confianzas: resultado.top3Confianzas,
        top3Clases: resultado.top3Clases,
      );
      await DatabaseHelper().insertarRegistro(registro);
      return true;
    } catch (_) {
      // El historial no debe bloquear el diagnóstico. Si la copia se creó
      // pero la inserción falló, se elimina para no dejar archivos huérfanos.
      if (copia != null) {
        try {
          await AlmacenImagenes.eliminar(copia);
        } catch (_) {
          // Un archivo huérfano no debe afectar al diagnóstico.
        }
      }
      return false;
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Analizando...')),
      body: _error ? _vistaError() : _vistaProgreso(),
    );
  }

  Widget _vistaProgreso() {
    final ancho = MediaQuery.of(context).size.width;
    final tamanoAnillo = (ancho * 0.58).clamp(180.0, 240.0).toDouble();

    return SafeArea(
      child: AnimatedBuilder(
        animation: _progreso,
        builder: (context, _) {
          final avance = _progreso.value;
          return SingleChildScrollView(
            padding: const EdgeInsets.fromLTRB(24, 34, 24, 28),
            child: Column(
              mainAxisSize: MainAxisSize.min,
              children: [
                AnilloProgreso(progreso: avance, tamano: tamanoAnillo),
                const SizedBox(height: 26),
                const Text(
                  'Procesando tu imagen...',
                  textAlign: TextAlign.center,
                  style: TextStyle(
                    fontSize: 20,
                    fontWeight: FontWeight.w700,
                    color: textoPrincipal,
                  ),
                ),
                const SizedBox(height: 8),
                const Text(
                  'Esto solo toma unos segundos',
                  textAlign: TextAlign.center,
                  style: TextStyle(fontSize: 14.5, color: textoSuave),
                ),
                const SizedBox(height: 26),
                ClipRRect(
                  borderRadius: BorderRadius.circular(6),
                  child: LinearProgressIndicator(
                    value: avance,
                    minHeight: 9,
                    backgroundColor: const Color(0xFFE3E6E4),
                    color: verdeOscuro,
                  ),
                ),
                const SizedBox(height: 38),
                Container(
                  width: double.infinity,
                  padding: const EdgeInsets.symmetric(
                    horizontal: 16,
                    vertical: 15,
                  ),
                  decoration: BoxDecoration(
                    color: verdeClaro,
                    borderRadius: BorderRadius.circular(14),
                  ),
                  child: Row(
                    children: [
                      Container(
                        width: 34,
                        height: 34,
                        decoration: const BoxDecoration(
                          color: verdeAccion,
                          shape: BoxShape.circle,
                        ),
                        child: const Icon(
                          Icons.check_rounded,
                          color: Colors.white,
                          size: 21,
                        ),
                      ),
                      const SizedBox(width: 13),
                      const Expanded(
                        child: Text(
                          'Mantén la aplicación\nsin cerrar',
                          style: TextStyle(
                            fontSize: 15,
                            height: 1.3,
                            fontWeight: FontWeight.w700,
                            color: textoPrincipal,
                          ),
                        ),
                      ),
                    ],
                  ),
                ),
              ],
            ),
          );
        },
      ),
    );
  }

  Widget _vistaError() {
    return SafeArea(
      child: Center(
        child: SingleChildScrollView(
          padding: const EdgeInsets.all(28),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              const Icon(
                Icons.error_outline_rounded,
                color: rojoAlerta,
                size: 64,
              ),
              const SizedBox(height: 18),
              const Text(
                'No se pudo analizar la imagen',
                textAlign: TextAlign.center,
                style: TextStyle(
                  fontSize: 19,
                  fontWeight: FontWeight.w700,
                  color: textoPrincipal,
                ),
              ),
              const SizedBox(height: 10),
              Text(
                _mensajeError,
                textAlign: TextAlign.center,
                style: const TextStyle(fontSize: 13, color: textoSuave),
              ),
              const SizedBox(height: 24),
              SizedBox(
                width: double.infinity,
                height: 50,
                child: ElevatedButton(
                  onPressed: () => Navigator.pop(context),
                  style: ElevatedButton.styleFrom(
                    backgroundColor: verdeAccion,
                    foregroundColor: Colors.white,
                    shape: RoundedRectangleBorder(
                      borderRadius: BorderRadius.circular(25),
                    ),
                  ),
                  child: const Text(
                    'Volver a intentar',
                    style: TextStyle(fontWeight: FontWeight.w700),
                  ),
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}
