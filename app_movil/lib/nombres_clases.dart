/// Nombres en español de las 16 clases del modelo.
/// El orden y las claves provienen de assets/clases/clases.json.
const Map<String, String> nombresClases = {
  'anthracnose': 'Antracnosis',
  'black_shank': 'Pie negro',
  'brown_spot': 'Mancha parda',
  'cmv': 'Virus del mosaico del pepino',
  'frog_eye': 'Mancha ojo de rana',
  'genetic_abnormality': 'Alteración genética',
  'healthy': 'Hoja sana',
  'nematodes': 'Daño asociado a nematodos',
  'potato_tuber_moth': 'Daño asociado a polilla del tubérculo',
  'pvy': 'Virus Y de la papa',
  'sunscald': 'Quemadura solar',
  'target_spot': 'Mancha objetivo',
  'tmv': 'Virus del mosaico del tabaco',
  'tswv': 'Virus de la marchitez manchada',
  'weather_fleck': 'Moteado por ozono',
  'wildfire': 'Tizón bacteriano del tabaco',
};

String nombreEspanolDe(String clase) => nombresClases[clase] ?? clase;
