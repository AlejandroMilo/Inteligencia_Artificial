import 'dart:math' as math;
import 'package:flutter/material.dart';
import '../tema.dart';

/// Logotipo vectorial de AgroIA (dos hojas y tallo).
class LogoAgroIA extends StatelessWidget {
  final double ancho;

  const LogoAgroIA({super.key, this.ancho = 132});

  @override
  Widget build(BuildContext context) {
    return CustomPaint(
      size: Size(ancho, ancho * 0.72),
      painter: _LogoAgroIAPainter(),
    );
  }
}

class _LogoAgroIAPainter extends CustomPainter {
  @override
  void paint(Canvas canvas, Size size) {
    final w = size.width;
    final h = size.height;
    final base = Offset(w * 0.5, h * 0.88);
    final rect = Offset.zero & size;

    // Hoja derecha (detrás, verde oscuro).
    final hojaDerecha = Path()
      ..moveTo(base.dx, base.dy)
      ..cubicTo(w * 0.56, h * 0.62, w * 0.66, h * 0.30, w * 0.90, h * 0.06)
      ..cubicTo(w * 0.88, h * 0.52, w * 0.74, h * 0.78, base.dx, base.dy)
      ..close();
    canvas.drawPath(
      hojaDerecha,
      Paint()
        ..shader = const LinearGradient(
          begin: Alignment.topRight,
          end: Alignment.bottomLeft,
          colors: [Color(0xFF2E9E44), Color(0xFF145C22)],
        ).createShader(rect),
    );

    // Hoja izquierda (delante, verde claro).
    final hojaIzquierda = Path()
      ..moveTo(base.dx, base.dy)
      ..cubicTo(w * 0.44, h * 0.62, w * 0.34, h * 0.30, w * 0.10, h * 0.06)
      ..cubicTo(w * 0.12, h * 0.52, w * 0.26, h * 0.78, base.dx, base.dy)
      ..close();
    canvas.drawPath(
      hojaIzquierda,
      Paint()
        ..shader = const LinearGradient(
          begin: Alignment.topLeft,
          end: Alignment.bottomRight,
          colors: [Color(0xFF7ED957), Color(0xFF2E7D32)],
        ).createShader(rect),
    );

    // Nervaduras.
    final vena = Paint()
      ..color = const Color(0x55206B2C)
      ..style = PaintingStyle.stroke
      ..strokeWidth = w * 0.012
      ..strokeCap = StrokeCap.round;
    canvas.drawPath(
      Path()
        ..moveTo(base.dx, base.dy)
        ..quadraticBezierTo(w * 0.30, h * 0.55, w * 0.12, h * 0.10),
      vena,
    );
    canvas.drawPath(
      Path()
        ..moveTo(base.dx, base.dy)
        ..quadraticBezierTo(w * 0.70, h * 0.55, w * 0.88, h * 0.10),
      vena,
    );

    // Tallo.
    final tallo = Paint()
      ..color = const Color(0xFF1B5E20)
      ..style = PaintingStyle.stroke
      ..strokeWidth = w * 0.032
      ..strokeCap = StrokeCap.round;
    canvas.drawLine(
      Offset(w * 0.5, h * 0.86),
      Offset(w * 0.5, h * 0.99),
      tallo,
    );
  }

  @override
  bool shouldRepaint(covariant CustomPainter oldDelegate) => false;
}

/// Marco de esquinas del visor de la cámara.
class MarcoEsquinas extends StatelessWidget {
  final Color color;
  final double grosor;
  final double largo;

  const MarcoEsquinas({
    super.key,
    this.color = Colors.white,
    this.grosor = 4,
    this.largo = 30,
  });

  @override
  Widget build(BuildContext context) {
    return CustomPaint(
      painter: _MarcoEsquinasPainter(
        color: color,
        grosor: grosor,
        largo: largo,
      ),
    );
  }
}

class _MarcoEsquinasPainter extends CustomPainter {
  final Color color;
  final double grosor;
  final double largo;

  _MarcoEsquinasPainter({
    required this.color,
    required this.grosor,
    required this.largo,
  });

  @override
  void paint(Canvas canvas, Size size) {
    final w = size.width;
    final h = size.height;
    final radio = largo * 0.42;
    final p = Paint()
      ..color = color
      ..style = PaintingStyle.stroke
      ..strokeWidth = grosor
      ..strokeCap = StrokeCap.round;

    final supIzq = Path()
      ..moveTo(largo, 0)
      ..lineTo(radio, 0)
      ..quadraticBezierTo(0, 0, 0, radio)
      ..lineTo(0, largo);
    final supDer = Path()
      ..moveTo(w - largo, 0)
      ..lineTo(w - radio, 0)
      ..quadraticBezierTo(w, 0, w, radio)
      ..lineTo(w, largo);
    final infIzq = Path()
      ..moveTo(0, h - largo)
      ..lineTo(0, h - radio)
      ..quadraticBezierTo(0, h, radio, h)
      ..lineTo(largo, h);
    final infDer = Path()
      ..moveTo(w - largo, h)
      ..lineTo(w - radio, h)
      ..quadraticBezierTo(w, h, w, h - radio)
      ..lineTo(w, h - largo);

    canvas.drawPath(supIzq, p);
    canvas.drawPath(supDer, p);
    canvas.drawPath(infIzq, p);
    canvas.drawPath(infDer, p);
  }

  @override
  bool shouldRepaint(covariant _MarcoEsquinasPainter oldDelegate) =>
      oldDelegate.color != color ||
      oldDelegate.grosor != grosor ||
      oldDelegate.largo != largo;
}

/// Anillo de progreso con una hoja en el centro (pantalla "Analizando...").
class AnilloProgreso extends StatelessWidget {
  final double progreso;
  final double tamano;

  const AnilloProgreso({
    super.key,
    required this.progreso,
    this.tamano = 220,
  });

  @override
  Widget build(BuildContext context) {
    final valor = progreso.clamp(0.0, 1.0).toDouble();
    return SizedBox(
      width: tamano,
      height: tamano,
      child: Stack(
        alignment: Alignment.center,
        children: [
          CustomPaint(
            size: Size.square(tamano),
            painter: _AnilloPainter(progreso: valor),
          ),
          Transform.rotate(
            angle: -0.16,
            child: Icon(
              Icons.eco_rounded,
              size: tamano * 0.38,
              color: const Color(0xFF2E7D32),
            ),
          ),
        ],
      ),
    );
  }
}

class _AnilloPainter extends CustomPainter {
  final double progreso;

  _AnilloPainter({required this.progreso});

  @override
  void paint(Canvas canvas, Size size) {
    final centro = Offset(size.width / 2, size.height / 2);
    final grosor = size.width * 0.048;
    final radio = (size.width - grosor) / 2;
    final rect = Rect.fromCircle(center: centro, radius: radio);

    canvas.drawCircle(
      centro,
      radio,
      Paint()
        ..color = const Color(0xFFE1F2E4)
        ..style = PaintingStyle.stroke
        ..strokeWidth = grosor,
    );

    if (progreso <= 0) return;

    final shader = const SweepGradient(
      startAngle: -math.pi / 2,
      endAngle: 3 * math.pi / 2,
      colors: [
        Color(0xFF9ADE9D),
        Color(0xFF2E9E44),
        Color(0xFF0E6B24),
      ],
    ).createShader(rect);

    canvas.drawArc(
      rect,
      -math.pi / 2,
      2 * math.pi * progreso,
      false,
      Paint()
        ..shader = shader
        ..style = PaintingStyle.stroke
        ..strokeWidth = grosor
        ..strokeCap = StrokeCap.round,
    );
  }

  @override
  bool shouldRepaint(covariant _AnilloPainter oldDelegate) =>
      oldDelegate.progreso != progreso;
}

/// Triángulo de advertencia amarillo con signo de exclamación negro.
class TrianguloAlerta extends StatelessWidget {
  final double ancho;

  const TrianguloAlerta({super.key, this.ancho = 128});

  @override
  Widget build(BuildContext context) {
    return CustomPaint(
      size: Size(ancho, ancho * 0.88),
      painter: _TrianguloAlertaPainter(),
    );
  }
}

class _TrianguloAlertaPainter extends CustomPainter {
  @override
  void paint(Canvas canvas, Size size) {
    final w = size.width;
    final h = size.height;

    final triangulo = Path()
      ..moveTo(w * 0.5, h * 0.05)
      ..lineTo(w * 0.97, h * 0.91)
      ..lineTo(w * 0.03, h * 0.91)
      ..close();

    // Borde grueso con unión redondeada para suavizar las esquinas.
    canvas.drawPath(
      triangulo,
      Paint()
        ..color = ambar
        ..style = PaintingStyle.stroke
        ..strokeWidth = w * 0.15
        ..strokeJoin = StrokeJoin.round,
    );
    canvas.drawPath(
      triangulo,
      Paint()
        ..color = ambar
        ..style = PaintingStyle.fill,
    );

    final negro = Paint()..color = const Color(0xFF1B1B1B);
    final barra = RRect.fromRectAndRadius(
      Rect.fromCenter(
        center: Offset(w * 0.5, h * 0.51),
        width: w * 0.075,
        height: h * 0.31,
      ),
      Radius.circular(w * 0.04),
    );
    canvas.drawRRect(barra, negro);
    canvas.drawCircle(Offset(w * 0.5, h * 0.75), w * 0.043, negro);
  }

  @override
  bool shouldRepaint(covariant CustomPainter oldDelegate) => false;
}
