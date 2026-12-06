import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'package:agroia/tema.dart';

void main() {
  test('La paleta usa el verde oscuro del mockup', () {
    expect(verdeOscuro, const Color(0xFF035920));
  });

  test('El porcentaje se formatea con dos decimales', () {
    expect(formatearPorcentaje(0.9267), '92.67%');
    expect(formatearPorcentaje(0.0421), '4.21%');
  });
}
