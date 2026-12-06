import 'dart:io';
import 'package:flutter/material.dart';
import '../tema.dart';
import '../widgets/pinturas.dart';

enum MotivoRechazo { noEsTabaco, confianzaBaja }

/// Pantalla completa que se muestra cuando la imagen no es una hoja de
/// tabaco o cuando no alcanza el umbral de confianza configurado.
class PantallaNoRecomendada extends StatelessWidget {
  final File imagen;
  final MotivoRechazo motivo;
  final int umbral;

  const PantallaNoRecomendada({
    super.key,
    required this.imagen,
    required this.motivo,
    this.umbral = 60,
  });

  String get _titulo => motivo == MotivoRechazo.noEsTabaco
      ? 'Imagen no recomendada'
      : 'Confianza insuficiente';

  String get _linea1 => motivo == MotivoRechazo.noEsTabaco
      ? 'La fotografía no parece ser\nuna hoja de tabaco.'
      : 'La imagen no alcanzó el nivel de exigencia\ndel modo actual ($umbral%).';

  String get _linea2 => motivo == MotivoRechazo.noEsTabaco
      ? 'Por favor, toma una imagen más clara\ny enfocada.'
      : 'Intenta con mejor iluminación o cambia\nel modo de confianza.';

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: verdeOscuro,
      appBar: AppBar(
        toolbarHeight: 34,
        automaticallyImplyLeading: false,
        title: const SizedBox.shrink(),
        backgroundColor: verdeOscuro,
        elevation: 0,
      ),
      body: Container(
        width: double.infinity,
        decoration: const BoxDecoration(
          color: Colors.white,
          borderRadius: BorderRadius.vertical(top: Radius.circular(22)),
        ),
        child: SafeArea(
          top: false,
          child: LayoutBuilder(
            builder: (context, constraints) {
              return SingleChildScrollView(
                child: ConstrainedBox(
                  constraints: BoxConstraints(minHeight: constraints.maxHeight),
                  child: Padding(
                    padding: const EdgeInsets.fromLTRB(24, 28, 24, 22),
                    child: Column(
                      mainAxisAlignment: MainAxisAlignment.center,
                      mainAxisSize: MainAxisSize.min,
                      children: [
                        const TrianguloAlerta(ancho: 118),
                        const SizedBox(height: 18),
                        Text(
                          _titulo,
                          textAlign: TextAlign.center,
                          style: const TextStyle(
                            fontSize: 23,
                            fontWeight: FontWeight.w800,
                            color: textoPrincipal,
                          ),
                        ),
                        const SizedBox(height: 13),
                        Text(
                          _linea1,
                          textAlign: TextAlign.center,
                          style: const TextStyle(
                            fontSize: 14.5,
                            height: 1.4,
                            color: textoPrincipal,
                          ),
                        ),
                        const SizedBox(height: 11),
                        Text(
                          _linea2,
                          textAlign: TextAlign.center,
                          style: const TextStyle(
                            fontSize: 14.5,
                            height: 1.4,
                            color: textoPrincipal,
                          ),
                        ),
                        const SizedBox(height: 24),
                        _fotoConEquis(),
                        const SizedBox(height: 28),
                        SizedBox(
                          width: double.infinity,
                          height: 48,
                          child: OutlinedButton.icon(
                            onPressed: () => Navigator.pop(context),
                            icon: const Icon(
                              Icons.photo_camera_rounded,
                              size: 20,
                            ),
                            label: const Text(
                              'Volver a intentar',
                              style: TextStyle(
                                fontSize: 15,
                                fontWeight: FontWeight.w700,
                              ),
                            ),
                            style: OutlinedButton.styleFrom(
                              foregroundColor: verdeAccion,
                              side: const BorderSide(
                                color: verdeAccion,
                                width: 1.5,
                              ),
                              shape: RoundedRectangleBorder(
                                borderRadius: BorderRadius.circular(24),
                              ),
                            ),
                          ),
                        ),
                      ],
                    ),
                  ),
                ),
              );
            },
          ),
        ),
      ),
    );
  }

  Widget _fotoConEquis() {
    return SizedBox(
      width: 220,
      height: 142,
      child: Stack(
        clipBehavior: Clip.none,
        children: [
          ClipRRect(
            borderRadius: BorderRadius.circular(12),
            child: Image.file(
              imagen,
              width: 220,
              height: 142,
              fit: BoxFit.cover,
              errorBuilder: (_, __, ___) => Container(
                width: 220,
                height: 142,
                color: const Color(0xFFEDEFED),
                child: const Icon(
                  Icons.image_not_supported_outlined,
                  color: textoSuave,
                  size: 40,
                ),
              ),
            ),
          ),
          Positioned(
            right: -4,
            bottom: -4,
            child: Container(
              width: 42,
              height: 42,
              decoration: BoxDecoration(
                color: rojoAlerta,
                shape: BoxShape.circle,
                border: Border.all(color: Colors.white, width: 3),
              ),
              child: const Icon(
                Icons.close_rounded,
                color: Colors.white,
                size: 24,
              ),
            ),
          ),
        ],
      ),
    );
  }
}
