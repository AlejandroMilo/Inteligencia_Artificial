import 'dart:io';
import 'package:flutter/material.dart';
import 'package:image_picker/image_picker.dart';
import '../modelo_clasificador.dart';
import '../tema.dart';
import '../widgets/pinturas.dart';
import 'pantalla_ajustes.dart';
import 'pantalla_analisis.dart';
import 'pantalla_camara.dart';
import 'pantalla_historial.dart';
import 'pantalla_informacion.dart';

class PantallaInicio extends StatefulWidget {
  final ModeloClasificador clasificador;

  const PantallaInicio({super.key, required this.clasificador});

  @override
  State<PantallaInicio> createState() => _PantallaInicioState();
}

class _PantallaInicioState extends State<PantallaInicio> {
  final ImagePicker _picker = ImagePicker();

  Future<void> _abrirCamara() async {
    await Navigator.push(
      context,
      MaterialPageRoute(
        builder: (_) => PantallaCamara(clasificador: widget.clasificador),
      ),
    );
  }

  Future<void> _abrirGaleria() async {
    try {
      final archivo = await _picker.pickImage(
        source: ImageSource.gallery,
        imageQuality: 92,
        maxWidth: 1600,
        maxHeight: 1600,
      );
      if (archivo == null || !mounted) return;

      await Navigator.push(
        context,
        MaterialPageRoute(
          builder: (_) => PantallaAnalisis(
            clasificador: widget.clasificador,
            imagen: File(archivo.path),
            origen: 'galeria',
          ),
        ),
      );
    } catch (e) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text('No se pudo abrir la galería: $e'),
          backgroundColor: rojoAlerta,
        ),
      );
    }
  }

  void _irA(Widget pantalla) {
    final nav = Navigator.of(context);
    nav.pop();
    nav.push(MaterialPageRoute(builder: (_) => pantalla));
  }

  void _mostrarAcercaDe() {
    showModalBottomSheet<void>(
      context: context,
      backgroundColor: Colors.white,
      isScrollControlled: true,
      shape: const RoundedRectangleBorder(
        borderRadius: BorderRadius.vertical(top: Radius.circular(26)),
      ),
      builder: (context) {
        return SafeArea(
          top: false,
          child: Padding(
            padding: const EdgeInsets.fromLTRB(18, 12, 18, 16),
            child: Column(
              mainAxisSize: MainAxisSize.min,
              children: [
                Container(
                  width: 42,
                  height: 4,
                  decoration: BoxDecoration(
                    color: bordeSuave,
                    borderRadius: BorderRadius.circular(2),
                  ),
                ),
                const SizedBox(height: 16),
                const Row(
                  children: [
                    LogoAgroIA(ancho: 48),
                    SizedBox(width: 14),
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(
                            'AgroIA',
                            style: TextStyle(
                              fontSize: 20,
                              fontWeight: FontWeight.w800,
                              color: verdeTitulo,
                            ),
                          ),
                          SizedBox(height: 2),
                          Text(
                            'Diagnóstico inteligente del tabaco',
                            style: TextStyle(
                              fontSize: 12.5,
                              color: textoSuave,
                            ),
                          ),
                        ],
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 14),
                const Divider(height: 1),
                _opcion(
                  Icons.history_rounded,
                  'Historial de análisis',
                  'Consulta tus diagnósticos guardados',
                  () => _irA(const PantallaHistorial()),
                ),
                _opcion(
                  Icons.tune_rounded,
                  'Modo de confianza',
                  'Ajusta el nivel de exigencia del modelo',
                  () => _irA(const PantallaAjustes()),
                ),
                _opcion(
                  Icons.menu_book_rounded,
                  'Información de enfermedades',
                  'Descripciones, síntomas y cuidados',
                  () => _irA(const PantallaInformacion()),
                ),
                _opcion(
                  Icons.info_outline_rounded,
                  'Acerca de AgroIA',
                  'Versión 1.0.0 · Funciona sin conexión',
                  _mostrarDialogoAcercaDe,
                ),
              ],
            ),
          ),
        );
      },
    );
  }

  Widget _opcion(
    IconData icono,
    String titulo,
    String subtitulo,
    VoidCallback alTocar,
  ) {
    return ListTile(
      contentPadding: const EdgeInsets.symmetric(horizontal: 4, vertical: 2),
      leading: Container(
        width: 42,
        height: 42,
        decoration: const BoxDecoration(
          color: verdeClaro,
          shape: BoxShape.circle,
        ),
        child: Icon(icono, color: verdeAccion, size: 22),
      ),
      title: Text(
        titulo,
        style: const TextStyle(
          fontSize: 15,
          fontWeight: FontWeight.w700,
          color: textoPrincipal,
        ),
      ),
      subtitle: Text(
        subtitulo,
        style: const TextStyle(fontSize: 12.5, color: textoSuave),
      ),
      trailing: const Icon(Icons.chevron_right_rounded, color: textoSuave),
      onTap: alTocar,
    );
  }

  void _mostrarDialogoAcercaDe() {
    showAboutDialog(
      context: context,
      applicationName: 'AgroIA',
      applicationVersion: '1.0.0',
      applicationLegalese: 'Proyecto académico · Funciona sin conexión',
      children: const [
        SizedBox(height: 8),
        Text(
          'Sistema móvil offline para la identificación de enfermedades del '
          'tabaco mediante visión artificial (EfficientNetB0 + TFLite). '
          'La información es de referencia educativa y no reemplaza la '
          'valoración de un agrónomo.',
          style: TextStyle(fontSize: 13, height: 1.4),
        ),
      ],
    );
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: Stack(
        fit: StackFit.expand,
        children: [
          const _FondoInicio(),
          SafeArea(
            child: CustomScrollView(
              slivers: [
                SliverFillRemaining(
                  hasScrollBody: false,
                  child: Column(
                    mainAxisAlignment: MainAxisAlignment.spaceBetween,
                    children: [
                      _encabezado(),
                      _acciones(),
                    ],
                  ),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }

  Widget _encabezado() {
    return const Padding(
      padding: EdgeInsets.only(top: 6),
      child: Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          LogoAgroIA(ancho: 126),
          SizedBox(height: 2),
          Text.rich(
            TextSpan(
              children: [
                TextSpan(
                  text: 'Agro',
                  style: TextStyle(
                    fontSize: 46,
                    fontWeight: FontWeight.w900,
                    letterSpacing: -1.6,
                    color: Color(0xFF0F5A22),
                  ),
                ),
                TextSpan(
                  text: 'IA',
                  style: TextStyle(
                    fontSize: 46,
                    fontWeight: FontWeight.w900,
                    letterSpacing: -1.6,
                    color: Color(0xFF0B2E4F),
                  ),
                ),
              ],
            ),
          ),
          SizedBox(height: 6),
          Padding(
            padding: EdgeInsets.symmetric(horizontal: 28),
            child: Text(
              'Diagnóstico inteligente\nde enfermedades del tabaco',
              textAlign: TextAlign.center,
              style: TextStyle(
                fontSize: 16,
                height: 1.28,
                fontWeight: FontWeight.w600,
                color: Color(0xFF0C3B1E),
              ),
            ),
          ),
        ],
      ),
    );
  }

  Widget _acciones() {
    return Padding(
      padding: const EdgeInsets.fromLTRB(24, 24, 24, 6),
      child: Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          SizedBox(
            width: double.infinity,
            height: 54,
            child: ElevatedButton(
              onPressed: _abrirCamara,
              style: ElevatedButton.styleFrom(
                backgroundColor: verdeAccion,
                foregroundColor: Colors.white,
                elevation: 7,
                shadowColor: Colors.black.withValues(alpha: 0.35),
                shape: RoundedRectangleBorder(
                  borderRadius: BorderRadius.circular(14),
                ),
              ),
              child: const Row(
                mainAxisAlignment: MainAxisAlignment.center,
                children: [
                  Icon(Icons.photo_camera_rounded, size: 24),
                  SizedBox(width: 10),
                  Text(
                    'Analizar hoja',
                    style: TextStyle(
                      fontSize: 18,
                      fontWeight: FontWeight.w700,
                    ),
                  ),
                ],
              ),
            ),
          ),
          const SizedBox(height: 12),
          SizedBox(
            width: double.infinity,
            height: 54,
            child: ElevatedButton(
              onPressed: _abrirGaleria,
              style: ElevatedButton.styleFrom(
                backgroundColor: const Color(0xFFF7F7F4),
                foregroundColor: const Color(0xFF0B3F1A),
                elevation: 3,
                shadowColor: Colors.black.withValues(alpha: 0.25),
                shape: RoundedRectangleBorder(
                  borderRadius: BorderRadius.circular(14),
                ),
              ),
              child: const Row(
                mainAxisAlignment: MainAxisAlignment.center,
                children: [
                  Icon(Icons.photo_library_rounded, size: 24),
                  SizedBox(width: 10),
                  Text(
                    'Galería',
                    style: TextStyle(
                      fontSize: 18,
                      fontWeight: FontWeight.w700,
                    ),
                  ),
                ],
              ),
            ),
          ),
          const SizedBox(height: 2),
          TextButton.icon(
            onPressed: _mostrarAcercaDe,
            style: TextButton.styleFrom(
              foregroundColor: Colors.white,
              padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 10),
            ),
            icon: const Icon(Icons.info_outline_rounded, size: 20),
            label: const Text(
              'Acerca de',
              style: TextStyle(fontSize: 15, fontWeight: FontWeight.w600),
            ),
          ),
        ],
      ),
    );
  }
}

class _FondoInicio extends StatelessWidget {
  const _FondoInicio();

  @override
  Widget build(BuildContext context) {
    return Stack(
      fit: StackFit.expand,
      children: [
        // Cielo.
        const DecoratedBox(
          decoration: BoxDecoration(
            gradient: LinearGradient(
              begin: Alignment.topCenter,
              end: Alignment.bottomCenter,
              colors: [
                Color(0xFF8FC8F5),
                Color(0xFFBFE3FA),
                Color(0xFFDDF0FC),
              ],
            ),
          ),
        ),

        // Nubes suaves.
        Positioned(
          top: 96,
          left: -36,
          child: _nube(180, 54, 0.38),
        ),
        Positioned(
          top: 168,
          right: -28,
          child: _nube(160, 46, 0.30),
        ),

        // Fotografía de tabaco en la mitad inferior.
        Positioned.fill(
          child: Align(
            alignment: Alignment.bottomCenter,
            child: FractionallySizedBox(
              heightFactor: 0.68,
              widthFactor: 1,
              child: Image.asset(
                'assets/imagenes/fondo_tabaco.jpg',
                fit: BoxFit.cover,
                filterQuality: FilterQuality.medium,
              ),
            ),
          ),
        ),

        // Fundido del borde superior de la foto hacia el cielo.
        Positioned.fill(
          child: Align(
            alignment: Alignment.bottomCenter,
            child: FractionallySizedBox(
              heightFactor: 0.68,
              widthFactor: 1,
              child: DecoratedBox(
                decoration: BoxDecoration(
                  gradient: LinearGradient(
                    begin: Alignment.topCenter,
                    end: Alignment.bottomCenter,
                    stops: const [0.0, 0.16, 0.42],
                    colors: [
                      const Color(0xFFDDF0FC),
                      const Color(0xFFDDF0FC).withValues(alpha: 0),
                      Colors.transparent,
                    ],
                  ),
                ),
              ),
            ),
          ),
        ),

        // Oscurecido inferior para dar contraste a los botones.
        const Positioned.fill(
          child: DecoratedBox(
            decoration: BoxDecoration(
              gradient: LinearGradient(
                begin: Alignment.topCenter,
                end: Alignment.bottomCenter,
                stops: [0.48, 0.72, 1.0],
                colors: [
                  Colors.transparent,
                  Color(0x55012B0F),
                  Color(0xE6012B0F),
                ],
              ),
            ),
          ),
        ),
      ],
    );
  }

  Widget _nube(double ancho, double alto, double opacidad) {
    return Container(
      width: ancho,
      height: alto,
      decoration: BoxDecoration(
        color: Colors.white.withValues(alpha: opacidad),
        borderRadius: BorderRadius.all(Radius.elliptical(ancho / 2, alto / 2)),
      ),
    );
  }
}
