import 'dart:io';
import 'package:camera/camera.dart';
import 'package:flutter/material.dart';
import 'package:image_picker/image_picker.dart';
import '../modelo_clasificador.dart';
import '../tema.dart';
import '../widgets/pinturas.dart';
import 'pantalla_analisis.dart';

class PantallaCamara extends StatefulWidget {
  final ModeloClasificador clasificador;

  const PantallaCamara({super.key, required this.clasificador});

  @override
  State<PantallaCamara> createState() => _PantallaCamaraState();
}

class _PantallaCamaraState extends State<PantallaCamara>
    with WidgetsBindingObserver {
  final ImagePicker _picker = ImagePicker();

  CameraController? _controlador;
  bool _inicializando = true;
  bool _iniciando = false;
  bool _ocupado = false;
  String? _error;
  FlashMode _flash = FlashMode.off;

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addObserver(this);
    _iniciarCamara();
  }

  @override
  void dispose() {
    WidgetsBinding.instance.removeObserver(this);
    _controlador?.dispose();
    super.dispose();
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    final controlador = _controlador;
    if (state == AppLifecycleState.inactive) {
      if (controlador != null) {
        controlador.dispose();
        _controlador = null;
      }
    } else if (state == AppLifecycleState.resumed) {
      if (_controlador == null) {
        _iniciarCamara();
      }
    }
  }

  Future<void> _iniciarCamara() async {
    if (_iniciando) return;
    _iniciando = true;
    if (mounted) {
      setState(() {
        _inicializando = true;
        _error = null;
      });
    }

    try {
      final camaras = await availableCameras();
      if (camaras.isEmpty) {
        throw Exception('No se encontró ninguna cámara disponible');
      }

      final trasera = camaras.firstWhere(
        (c) => c.lensDirection == CameraLensDirection.back,
        orElse: () => camaras.first,
      );

      final controlador = CameraController(
        trasera,
        ResolutionPreset.high,
        enableAudio: false,
        imageFormatGroup: ImageFormatGroup.jpeg,
      );

      await controlador.initialize();
      try {
        await controlador.setFlashMode(FlashMode.off);
      } catch (_) {}

      if (!mounted) {
        await controlador.dispose();
        return;
      }

      setState(() {
        _controlador = controlador;
        _inicializando = false;
        _flash = FlashMode.off;
      });
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _error = e.toString();
        _inicializando = false;
      });
    } finally {
      _iniciando = false;
    }
  }

  Future<void> _alternarFlash() async {
    final controlador = _controlador;
    if (controlador == null) return;

    final nuevo = _flash == FlashMode.off ? FlashMode.torch : FlashMode.off;
    try {
      await controlador.setFlashMode(nuevo);
      if (mounted) setState(() => _flash = nuevo);
    } catch (_) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('El flash no está disponible')),
      );
    }
  }

  Future<void> _capturar() async {
    if (_ocupado) return;
    setState(() => _ocupado = true);

    try {
      final controlador = _controlador;
      XFile? archivo;

      if (controlador != null && controlador.value.isInitialized) {
        archivo = await controlador.takePicture();
      } else {
        archivo = await _picker.pickImage(
          source: ImageSource.camera,
          imageQuality: 92,
          maxWidth: 1600,
          maxHeight: 1600,
        );
      }

      if (archivo != null && mounted) {
        await _irAAnalisis(archivo, 'camara');
      }
    } catch (e) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text('No se pudo tomar la foto: $e'),
          backgroundColor: rojoAlerta,
        ),
      );
    } finally {
      if (mounted) setState(() => _ocupado = false);
    }
  }

  Future<void> _abrirGaleria() async {
    if (_ocupado) return;
    setState(() => _ocupado = true);

    try {
      final archivo = await _picker.pickImage(
        source: ImageSource.gallery,
        imageQuality: 92,
        maxWidth: 1600,
        maxHeight: 1600,
      );
      if (archivo != null && mounted) {
        await _irAAnalisis(archivo, 'galeria');
      }
    } catch (e) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text('No se pudo abrir la galería: $e'),
          backgroundColor: rojoAlerta,
        ),
      );
    } finally {
      if (mounted) setState(() => _ocupado = false);
    }
  }

  Future<void> _irAAnalisis(XFile archivo, String origen) async {
    await Navigator.push(
      context,
      MaterialPageRoute(
        builder: (_) => PantallaAnalisis(
          clasificador: widget.clasificador,
          imagen: File(archivo.path),
          origen: origen,
        ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: Colors.black,
      appBar: AppBar(title: const Text('Tomar fotografía')),
      body: LayoutBuilder(
        builder: (context, constraints) {
          final paddingInferior = MediaQuery.of(context).padding.bottom;
          final altoBarra = 102 + paddingInferior;
          final altoMarco = constraints.maxHeight * 0.54;
          final topMarco = constraints.maxHeight * 0.06;

          return Stack(
            fit: StackFit.expand,
            children: [
              _vistaPrevia(),
              Positioned.fill(
                child: IgnorePointer(
                  child: ColoredBox(
                    color: Colors.black.withValues(alpha: 0.05),
                  ),
                ),
              ),

              // Marco de esquinas.
              Positioned(
                top: topMarco,
                left: 26,
                right: 26,
                height: altoMarco,
                child: const IgnorePointer(child: MarcoEsquinas()),
              ),

              // Guía de captura.
              Positioned(
                left: 24,
                right: 24,
                bottom: altoBarra + 14,
                child: Center(child: _guiaCaptura()),
              ),

              // Controles inferiores.
              Positioned(
                left: 0,
                right: 0,
                bottom: 0,
                child: _barraInferior(),
              ),

              if (_inicializando)
                const Positioned(
                  top: 16,
                  left: 0,
                  right: 0,
                  child: Center(
                    child: SizedBox(
                      width: 22,
                      height: 22,
                      child: CircularProgressIndicator(
                        strokeWidth: 2.4,
                        color: Colors.white,
                      ),
                    ),
                  ),
                ),

              if (_ocupado)
                Positioned.fill(
                  child: ColoredBox(
                    color: Colors.black.withValues(alpha: 0.55),
                    child: const Center(
                      child: CircularProgressIndicator(color: Colors.white),
                    ),
                  ),
                ),
            ],
          );
        },
      ),
    );
  }

  Widget _vistaPrevia() {
    final controlador = _controlador;
    if (controlador == null || !controlador.value.isInitialized) {
      return _respaldo();
    }

    final tamano = controlador.value.previewSize;
    if (tamano == null) return _respaldo();

    return ClipRect(
      child: SizedBox.expand(
        child: FittedBox(
          fit: BoxFit.cover,
          child: SizedBox(
            width: tamano.height,
            height: tamano.width,
            child: CameraPreview(controlador),
          ),
        ),
      ),
    );
  }

  Widget _respaldo() {
    return Stack(
      fit: StackFit.expand,
      children: [
        Image.asset(
          'assets/imagenes/fondo_tabaco.jpg',
          fit: BoxFit.cover,
          filterQuality: FilterQuality.medium,
        ),
        const ColoredBox(color: Color(0x66000000)),
        if (_error != null)
          Center(
            child: Container(
              margin: const EdgeInsets.symmetric(horizontal: 30),
              padding: const EdgeInsets.symmetric(horizontal: 18, vertical: 14),
              decoration: BoxDecoration(
                color: Colors.black.withValues(alpha: 0.55),
                borderRadius: BorderRadius.circular(14),
              ),
              child: const Column(
                mainAxisSize: MainAxisSize.min,
                children: [
                  Icon(
                    Icons.no_photography_outlined,
                    color: Colors.white,
                    size: 30,
                  ),
                  SizedBox(height: 8),
                  Text(
                    'Vista previa no disponible.\nUsa el botón para abrir la cámara.',
                    textAlign: TextAlign.center,
                    style: TextStyle(color: Colors.white, fontSize: 13),
                  ),
                ],
              ),
            ),
          ),
      ],
    );
  }

  Widget _guiaCaptura() {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 11),
      decoration: BoxDecoration(
        color: Colors.black.withValues(alpha: 0.62),
        borderRadius: BorderRadius.circular(12),
      ),
      child: Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          const Icon(Icons.lightbulb_rounded, color: ambar, size: 24),
          const SizedBox(width: 10),
          Flexible(
            child: Text(
              'Captura una hoja de tabaco\nbien iluminada',
              style: TextStyle(
                color: Colors.white.withValues(alpha: 0.92),
                fontSize: 13.5,
                height: 1.3,
                fontWeight: FontWeight.w500,
              ),
            ),
          ),
        ],
      ),
    );
  }

  Widget _barraInferior() {
    return Container(
      color: const Color(0xFF141414),
      padding: const EdgeInsets.only(top: 12),
      child: SafeArea(
        top: false,
        child: SizedBox(
          height: 78,
          child: Row(
            children: [
              Expanded(
                child: Center(
                  child: IconButton(
                    onPressed: _abrirGaleria,
                    iconSize: 30,
                    color: Colors.white,
                    tooltip: 'Galería',
                    icon: const Icon(Icons.photo_library_rounded),
                  ),
                ),
              ),
              _botonDisparo(),
              Expanded(
                child: Center(
                  child: IconButton(
                    onPressed: _alternarFlash,
                    iconSize: 30,
                    color: _flash == FlashMode.off ? Colors.white : ambar,
                    tooltip: 'Flash',
                    icon: Icon(
                      _flash == FlashMode.off
                          ? Icons.flash_off_rounded
                          : Icons.flash_on_rounded,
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

  Widget _botonDisparo() {
    return GestureDetector(
      onTap: _capturar,
      child: Container(
        width: 76,
        height: 76,
        decoration: BoxDecoration(
          shape: BoxShape.circle,
          border: Border.all(color: Colors.white, width: 4),
        ),
        child: const Padding(
          padding: EdgeInsets.all(5),
          child: DecoratedBox(
            decoration: BoxDecoration(
              color: Colors.white,
              shape: BoxShape.circle,
            ),
          ),
        ),
      ),
    );
  }
}
