import 'package:flutter/material.dart';

/// Paleta extraída del mockup oficial de AgroIA.
const Color verdeOscuro = Color(0xFF035920);
const Color verdeTitulo = Color(0xFF0B3F1A);
const Color verdeAccion = Color(0xFF0B6B24);
const Color verdeClaro = Color(0xFFE9F8EC);
const Color verdeBorde = Color(0xFFCFEBD6);
const Color verdeIcono = Color(0xFF1F8A3B);
const Color azulNota = Color(0xFFE9F3FE);
const Color azulTexto = Color(0xFF16324F);
const Color azulIcono = Color(0xFF1E6FB8);
const Color ambar = Color(0xFFF5B400);
const Color rojoAlerta = Color(0xFFE53935);
const Color textoPrincipal = Color(0xFF17251B);
const Color textoSuave = Color(0xFF6B756E);
const Color bordeSuave = Color(0xFFE3E6E3);

/// Formatea una confianza 0-1 como porcentaje. Ej: 0.9267 -> "92.67%"
String formatearPorcentaje(double valor, {int decimales = 2}) =>
    '${(valor * 100).toStringAsFixed(decimales)}%';

ThemeData construirTema() {
  final base = ThemeData(
    useMaterial3: true,
    colorScheme: ColorScheme.fromSeed(seedColor: verdeOscuro),
  );

  return base.copyWith(
    scaffoldBackgroundColor: Colors.white,
    appBarTheme: const AppBarTheme(
      backgroundColor: verdeOscuro,
      foregroundColor: Colors.white,
      elevation: 0,
      scrolledUnderElevation: 0,
      centerTitle: false,
      titleTextStyle: TextStyle(
        fontSize: 19,
        fontWeight: FontWeight.w700,
        color: Colors.white,
      ),
      iconTheme: IconThemeData(color: Colors.white, size: 24),
    ),
    progressIndicatorTheme: const ProgressIndicatorThemeData(color: verdeOscuro),
    snackBarTheme: const SnackBarThemeData(
      behavior: SnackBarBehavior.floating,
    ),
  );
}
