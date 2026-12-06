import 'package:sqflite/sqflite.dart';
import 'package:path/path.dart';
import '../modelos/registro_historial.dart';

class DatabaseHelper {
  static final DatabaseHelper _instance = DatabaseHelper._internal();
  factory DatabaseHelper() => _instance;
  DatabaseHelper._internal();

  static Database? _db;
  static const int _version = 1;

  Future<Database> get db async {
    if (_db != null) return _db!;
    _db = await _inicializarDB();
    return _db!;
  }

  Future<Database> _inicializarDB() async {
    final ruta = join(await getDatabasesPath(), 'agroia_historial.db');

    return await openDatabase(
      ruta,
      version: _version,
      onCreate: (db, version) async => _crearTabla(db),
    );
  }

  Future<void> _crearTabla(Database db) async {
    await db.execute('''
      CREATE TABLE historial (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        fecha TEXT NOT NULL,
        ruta_imagen TEXT NOT NULL,
        clase_predicha TEXT NOT NULL,
        nombre_espanol TEXT NOT NULL,
        confianza REAL NOT NULL,
        top3_confianzas TEXT NOT NULL,
        top3_clases TEXT NOT NULL
      )
    ''');
  }

  /// Guarda un nuevo registro de clasificación.
  Future<int> insertarRegistro(RegistroHistorial registro) async {
    final database = await db;
    return await database.insert('historial', registro.toMap());
  }

  /// Obtiene todos los registros ordenados por fecha (más reciente primero).
  Future<List<RegistroHistorial>> obtenerTodos() async {
    final database = await db;
    final lista = await database.query(
      'historial',
      orderBy: 'fecha DESC, id DESC',
    );
    return lista.map((map) => RegistroHistorial.fromMap(map)).toList();
  }

  /// Elimina un registro por ID.
  Future<int> eliminarRegistro(int id) async {
    final database = await db;
    return await database.delete('historial', where: 'id = ?', whereArgs: [id]);
  }

  /// Cierra la base de datos.
  Future<void> cerrar() async {
    final database = await db;
    await database.close();
    _db = null;
  }
}
