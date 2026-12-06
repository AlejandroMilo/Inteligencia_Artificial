import 'package:flutter/material.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'pantallas/pantalla_inicio.dart';
import 'pantallas/pantalla_historial.dart';
import 'pantallas/pantalla_informacion.dart';
import 'pantallas/pantalla_ajustes.dart';
import 'modelo_clasificador.dart';
import 'tema.dart';
import 'widgets/pinturas.dart';

void main() async {
  WidgetsFlutterBinding.ensureInitialized();
  await SharedPreferences.getInstance();
  runApp(const AgroIAApp());
}

class AgroIAApp extends StatefulWidget {
  const AgroIAApp({super.key});

  @override
  State<AgroIAApp> createState() => _AgroIAAppState();
}

class _AgroIAAppState extends State<AgroIAApp> {
  final ModeloClasificador _clasificador = ModeloClasificador();
  bool _modeloCargado = false;
  String? _errorCarga;

  @override
  void initState() {
    super.initState();
    _cargarModelo();
  }

  Future<void> _cargarModelo() async {
    try {
      await _clasificador.cargarModelo();
      if (mounted) {
        setState(() => _modeloCargado = true);
      }
    } catch (e) {
      if (mounted) {
        setState(() => _errorCarga = e.toString());
      }
    }
  }

  @override
  void dispose() {
    _clasificador.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    if (!_modeloCargado && _errorCarga == null) {
      return MaterialApp(
        title: 'AgroIA',
        debugShowCheckedModeBanner: false,
        theme: construirTema(),
        home: const Scaffold(
          body: Center(
            child: Column(
              mainAxisSize: MainAxisSize.min,
              children: [
                LogoAgroIA(ancho: 118),
                SizedBox(height: 26),
                SizedBox(
                  width: 34,
                  height: 34,
                  child: CircularProgressIndicator(strokeWidth: 3),
                ),
                SizedBox(height: 18),
                Text(
                  'Cargando modelo de IA...',
                  style: TextStyle(
                    fontSize: 15,
                    fontWeight: FontWeight.w600,
                    color: textoSuave,
                  ),
                ),
              ],
            ),
          ),
        ),
      );
    }

    if (_errorCarga != null) {
      return MaterialApp(
        title: 'AgroIA',
        debugShowCheckedModeBanner: false,
        theme: construirTema(),
        home: Scaffold(
          body: Center(
            child: Padding(
              padding: const EdgeInsets.all(28),
              child: Column(
                mainAxisSize: MainAxisSize.min,
                children: [
                  const Icon(
                    Icons.error_outline_rounded,
                    size: 64,
                    color: rojoAlerta,
                  ),
                  const SizedBox(height: 16),
                  const Text(
                    'No se pudo cargar el modelo',
                    textAlign: TextAlign.center,
                    style: TextStyle(
                      fontSize: 19,
                      fontWeight: FontWeight.w700,
                      color: textoPrincipal,
                    ),
                  ),
                  const SizedBox(height: 10),
                  Text(
                    _errorCarga!,
                    textAlign: TextAlign.center,
                    style: const TextStyle(fontSize: 12.5, color: textoSuave),
                  ),
                  const SizedBox(height: 22),
                  SizedBox(
                    width: double.infinity,
                    height: 48,
                    child: ElevatedButton(
                      onPressed: () {
                        setState(() => _errorCarga = null);
                        _cargarModelo();
                      },
                      style: ElevatedButton.styleFrom(
                        backgroundColor: verdeAccion,
                        foregroundColor: Colors.white,
                        shape: RoundedRectangleBorder(
                          borderRadius: BorderRadius.circular(24),
                        ),
                      ),
                      child: const Text('Reintentar'),
                    ),
                  ),
                ],
              ),
            ),
          ),
        ),
      );
    }

    return MaterialApp(
      title: 'AgroIA - Tabaco',
      debugShowCheckedModeBanner: false,
      theme: construirTema(),
      home: PantallaInicio(clasificador: _clasificador),
      routes: {
        '/historial': (context) => const PantallaHistorial(),
        '/informacion': (context) => const PantallaInformacion(),
        '/ajustes': (context) => const PantallaAjustes(),
      },
    );
  }
}
