import 'package:flutter/material.dart';
import '../configuracion.dart';
import '../tema.dart';

class PantallaAjustes extends StatefulWidget {
  const PantallaAjustes({super.key});

  @override
  State<PantallaAjustes> createState() => _PantallaAjustesState();
}

class _PantallaAjustesState extends State<PantallaAjustes> {
  String _seleccionado = 'equilibrado';
  bool _cargando = true;
  bool _guardando = false;

  @override
  void initState() {
    super.initState();
    _cargarModo();
  }

  Future<void> _cargarModo() async {
    final modo = await leerModoUmbral();
    if (!mounted) return;
    setState(() {
      _seleccionado = modo;
      _cargando = false;
    });
  }

  Future<void> _guardar() async {
    if (_guardando) return;
    setState(() => _guardando = true);
    await guardarModoUmbral(_seleccionado);
    if (!mounted) return;
    Navigator.pop(context, true);
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Modo de confianza')),
      body: _cargando
          ? const Center(child: CircularProgressIndicator())
          : Column(
              children: [
                Expanded(
                  child: ListView(
                    padding: const EdgeInsets.fromLTRB(16, 18, 16, 8),
                    children: [
                      const Text(
                        'Selecciona el nivel de exigencia:',
                        style: TextStyle(
                          fontSize: 16,
                          fontWeight: FontWeight.w700,
                          color: textoPrincipal,
                        ),
                      ),
                      const SizedBox(height: 14),
                      ...List.generate(
                        modosConfianza.length,
                        (index) => Padding(
                          padding: const EdgeInsets.only(bottom: 12),
                          child: _tarjetaModo(
                            modosConfianza[index],
                            _iconoModo(index),
                          ),
                        ),
                      ),
                      const SizedBox(height: 2),
                      _notaInformativa(),
                    ],
                  ),
                ),
                Padding(
                  padding: const EdgeInsets.fromLTRB(16, 8, 16, 12),
                  child: SafeArea(
                    top: false,
                    child: SizedBox(
                      width: double.infinity,
                      height: 50,
                      child: ElevatedButton.icon(
                        onPressed: _guardando ? null : _guardar,
                        icon: const Icon(Icons.check_rounded, size: 22),
                        label: const Text(
                          'Guardar',
                          style: TextStyle(
                            fontSize: 16,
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
                  ),
                ),
              ],
            ),
    );
  }

  IconData _iconoModo(int index) {
    switch (index) {
      case 1:
        return Icons.shield_rounded;
      case 2:
        return Icons.lock_rounded;
      case 0:
      default:
        return Icons.balance_rounded;
    }
  }

  Widget _tarjetaModo(ModoConfianzaInfo modo, IconData icono) {
    final activo = _seleccionado == modo.id;

    return GestureDetector(
      onTap: () => setState(() => _seleccionado = modo.id),
      child: AnimatedContainer(
        duration: const Duration(milliseconds: 180),
        padding: const EdgeInsets.fromLTRB(14, 14, 14, 14),
        decoration: BoxDecoration(
          color: activo ? const Color(0xFFF3FBF5) : Colors.white,
          borderRadius: BorderRadius.circular(16),
          border: Border.all(
            color: activo ? const Color(0xFF1F8A3B) : bordeSuave,
            width: activo ? 2 : 1,
          ),
        ),
        child: Row(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Container(
              width: 54,
              height: 54,
              decoration: BoxDecoration(
                color: activo ? const Color(0xFFE2F6E7) : const Color(0xFFE7F2FD),
                shape: BoxShape.circle,
              ),
              child: Icon(
                icono,
                size: 29,
                color: activo ? verdeAccion : azulIcono,
              ),
            ),
            const SizedBox(width: 14),
            Expanded(
              child: Column(
                mainAxisSize: MainAxisSize.min,
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    modo.nombre,
                    style: const TextStyle(
                      fontSize: 16.5,
                      fontWeight: FontWeight.w800,
                      color: textoPrincipal,
                      height: 1.15,
                    ),
                  ),
                  Text(
                    '(${modo.porcentaje}%)',
                    style: const TextStyle(
                      fontSize: 15,
                      fontWeight: FontWeight.w700,
                      color: textoPrincipal,
                      height: 1.25,
                    ),
                  ),
                  const SizedBox(height: 5),
                  Text(
                    modo.descripcion,
                    style: const TextStyle(
                      fontSize: 13.5,
                      height: 1.3,
                      color: textoSuave,
                    ),
                  ),
                ],
              ),
            ),
            const SizedBox(width: 8),
            SizedBox(
              width: 26,
              child: activo
                  ? const Icon(
                      Icons.check_circle_rounded,
                      color: verdeAccion,
                      size: 26,
                    )
                  : const SizedBox.shrink(),
            ),
          ],
        ),
      ),
    );
  }

  Widget _notaInformativa() {
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 12),
      decoration: BoxDecoration(
        color: azulNota,
        borderRadius: BorderRadius.circular(14),
      ),
      child: const Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Icon(Icons.touch_app_rounded, color: azulIcono, size: 22),
          SizedBox(width: 10),
          Expanded(
            child: Text(
              'Si la confianza es menor al umbral,\nno se mostrará un diagnóstico seguro.',
              style: TextStyle(
                fontSize: 13,
                height: 1.35,
                fontWeight: FontWeight.w600,
                color: azulTexto,
              ),
            ),
          ),
        ],
      ),
    );
  }
}
