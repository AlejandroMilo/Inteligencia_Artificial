import 'dart:convert';
import 'dart:io';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'package:agroia/modelo_clasificador.dart';
import 'package:agroia/modelos/registro_historial.dart';
import 'package:agroia/pantallas/pantalla_ajustes.dart';
import 'package:agroia/pantallas/pantalla_detalles.dart';
import 'package:agroia/pantallas/pantalla_inicio.dart';
import 'package:agroia/pantallas/pantalla_no_recomendada.dart';
import 'package:agroia/pantallas/pantalla_resultado.dart';
import 'package:agroia/tema.dart';

const _pngPixel =
    'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8'
    '/x8AAwMCAO+/p9sAAAAASUVORK5CYII=';

ResultadoPrediccion _resultadoDemo() {
  return ResultadoPrediccion(
    clasePredicha: 'brown_spot',
    nombreEspanol: 'Mancha parda',
    confianza: 0.9267,
    verdeRatio: 0.62,
    top3Clases: const ['brown_spot', 'target_spot', 'weather_fleck'],
    top3Confianzas: const [0.9267, 0.0421, 0.0112],
    todasLasPuntuaciones: const {},
  );
}

void main() {
  late Directory directorio;
  late File imagen;
  late ModeloClasificador clasificador;

  setUpAll(() {
    directorio = Directory.systemTemp.createTempSync('agroia_pruebas');
    imagen = File('${directorio.path}${Platform.pathSeparator}hoja.png')
      ..writeAsBytesSync(base64Decode(_pngPixel));
  });

  tearDownAll(() {
    if (directorio.existsSync()) {
      directorio.deleteSync(recursive: true);
    }
  });

  setUp(() {
    SharedPreferences.setMockInitialValues({});
    clasificador = ModeloClasificador();
  });

  Future<void> montar(WidgetTester tester, Widget pantalla) async {
    tester.view.physicalSize = const Size(1170, 2532);
    tester.view.devicePixelRatio = 3.0;
    addTearDown(tester.view.resetPhysicalSize);
    addTearDown(tester.view.resetDevicePixelRatio);

    await tester.pumpWidget(
      MaterialApp(theme: construirTema(), home: pantalla),
    );
    await tester.pump(const Duration(milliseconds: 300));
  }

  testWidgets('La pantalla de inicio muestra el diseño del mockup',
      (tester) async {
    await montar(tester, PantallaInicio(clasificador: clasificador));

    expect(find.text('Analizar hoja'), findsOneWidget);
    expect(find.text('Galería'), findsOneWidget);
    expect(find.text('Acerca de'), findsOneWidget);
    expect(tester.takeException(), isNull);
  });

  testWidgets('La pantalla de resultados muestra diagnóstico y alternativas',
      (tester) async {
    await montar(
      tester,
      PantallaResultado(
        archivoImagen: imagen,
        resultado: _resultadoDemo(),
        clasificador: clasificador,
      ),
    );
    await tester.pumpAndSettle();

    expect(find.text('Resultados'), findsOneWidget);
    expect(find.text('Diagnóstico principal'), findsOneWidget);
    expect(find.text('Mancha parda'), findsOneWidget);
    expect(find.text('Otras posibles alternativas'), findsOneWidget);
    expect(find.text('Mancha objetivo'), findsOneWidget);
    expect(find.text('Moteado por ozono'), findsOneWidget);
    expect(find.text('Modo: Equilibrado (60%)'), findsOneWidget);
    expect(find.text('Ver detalles'), findsOneWidget);
    expect(find.text('Sugerencias'), findsOneWidget);
    expect(tester.takeException(), isNull);
  });

  testWidgets('El resultado indica que se guardó en el historial',
      (tester) async {
    await montar(
      tester,
      PantallaResultado(
        archivoImagen: imagen,
        resultado: _resultadoDemo(),
        clasificador: clasificador,
        guardadoEnHistorial: true,
      ),
    );
    await tester.pumpAndSettle();

    expect(find.text('Guardado en el historial'), findsOneWidget);
    expect(tester.takeException(), isNull);
  });

  testWidgets('El resultado avisa si no se pudo guardar en el historial',
      (tester) async {
    await montar(
      tester,
      PantallaResultado(
        archivoImagen: imagen,
        resultado: _resultadoDemo(),
        clasificador: clasificador,
        guardadoEnHistorial: false,
      ),
    );
    await tester.pumpAndSettle();

    expect(find.text('No se pudo guardar en el historial'), findsOneWidget);
    expect(tester.takeException(), isNull);
  });

  testWidgets('El modo de confianza lista las tres opciones', (tester) async {
    await montar(tester, const PantallaAjustes());
    await tester.pumpAndSettle();

    expect(find.text('Modo de confianza'), findsOneWidget);
    expect(find.text('Equilibrado'), findsOneWidget);
    expect(find.text('Estricto'), findsOneWidget);
    expect(find.text('Muy estricto'), findsOneWidget);
    expect(find.text('Guardar'), findsOneWidget);
    expect(tester.takeException(), isNull);
  });

  testWidgets('La pantalla de imagen no recomendada se muestra completa',
      (tester) async {
    await montar(
      tester,
      PantallaNoRecomendada(imagen: imagen, motivo: MotivoRechazo.noEsTabaco),
    );

    expect(find.text('Imagen no recomendada'), findsOneWidget);
    expect(find.text('Volver a intentar'), findsOneWidget);
    expect(tester.takeException(), isNull);
  });

  testWidgets('Los detalles cargan descripción y recomendaciones',
      (tester) async {
    await montar(
      tester,
      PantallaDetalles(
        archivoImagen: imagen,
        resultado: _resultadoDemo(),
        clasificador: clasificador,
      ),
    );
    await tester.pumpAndSettle();

    expect(find.text('Detalles y recomendaciones'), findsOneWidget);
    expect(find.text('¿Qué es?'), findsOneWidget);
    expect(find.text('Recomendaciones:'), findsOneWidget);
    expect(find.text('Más información'), findsOneWidget);
    expect(tester.takeException(), isNull);
  });

  testWidgets('El detalle del historial muestra fecha, confianza y top-3',
      (tester) async {
    final registro = RegistroHistorial(
      id: 1,
      fecha: DateTime(2026, 12, 5, 14, 30),
      rutaImagen: imagen.path,
      clasePredicha: 'brown_spot',
      nombreEspanol: 'Mancha parda',
      confianza: 0.9267,
      top3Confianzas: const [0.9267, 0.0421, 0.0112],
      top3Clases: const ['brown_spot', 'target_spot', 'weather_fleck'],
    );

    await montar(tester, PantallaDetalles.desdeRegistro(registro));
    await tester.pumpAndSettle();

    expect(find.text('Detalle del diagnóstico'), findsOneWidget);
    expect(find.text('Mancha parda'), findsOneWidget);
    expect(find.text('5/12/2026 14:30'), findsOneWidget);
    expect(find.text('92.67% de confianza'), findsOneWidget);
    expect(find.text('Otras posibles alternativas'), findsOneWidget);
    expect(find.text('Mancha objetivo'), findsOneWidget);
    expect(find.text('Moteado por ozono'), findsOneWidget);
    expect(find.text('¿Qué es?'), findsOneWidget);
    expect(find.text('Recomendaciones:'), findsOneWidget);
    expect(find.text('Más información'), findsOneWidget);
    expect(tester.takeException(), isNull);
  });
}
