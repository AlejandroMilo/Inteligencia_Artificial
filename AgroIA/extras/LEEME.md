# Fotos reales para reentrenar la compuerta

Aquí van las fotos que tomes **con tu celular**. Son las que de verdad bajan el
FAR en campo, porque PlantVillage es de laboratorio.

```
extras/
  tabaco/    -> hojas de tabaco (sanas y enfermas)
  otra/      -> cualquier otra cosa: otras hojas, mano, pared, suelo...
```

## Reglas importantes

1. **Tómalas con el mismo celular** con el que vas a usar la app.
2. **No metas fotos de TPDD ni de PlantVillage.** Eso es fuga de datos y el
   reporte saldría falsamente bueno.
3. **No recortes** la foto a la hoja. Que salga como la tomarías en el campo.
4. **No repitas la misma hoja** diez veces desde el mismo ángulo. Mejor 40
   hojas distintas que 10 hojas repetidas.
5. Se admiten algunas fotos borrosas u oscuras (en la vida real pasan), pero
   que no sean más del 10 %.

## Cuántas

| Carpeta | Mínimo | Ideal |
|---|---:|---:|
| `tabaco/` | 20 | 40–60 |
| `otra/` | 20 | 40–60 |

## Qué fotografiar en `tabaco/`

- Hojas **sanas** (varias plantas distintas).
- Hojas con **manchas, moteados, amarilleo, necrosis**.
- En tres encuadres: hoja sola de cerca, hoja en la planta, planta completa.
- Con **sol directo**, **sombra** y **día nublado**.
- Alguna **en la mano** y alguna **en el suelo**.

## Qué fotografiar en `otra/`

Prioridad alta (son las que más se confunden con el tabaco):

- **Tomate, papa y pimiento** (Solanáceas, misma familia).
- Otras hojas de cultivo: maíz, frijol, café, mango, plátano, cítricos.
- **Maleza / hierba** del lote.

Prioridad media (para que la compuerta no acepte cualquier cosa verde):

- Mano, pared, mesa, suelo, cielo, herramienta, ropa, papel.

> Si tienes una hoja de tomate enferma, esa es la foto más valiosa de todas.

## Antes de subirlas

```powershell
venv\Scripts\python.exe scripts\revisar_extras.py --extras extras --tla "datasets\originales\TPDD_TLA\TLA"
```

Te dice si hay pocas fotos, si alguna no se abre, si hay duplicados o si
repetiste una foto en las dos clases.

Luego:

```powershell
Compress-Archive -Path "extras\*" -DestinationPath "extras.zip" -Force
```

Y en Colab:

```python
!unzip -q extras.zip -d /content/extras
```

```python
!python entrenar_gate_colab.py \
  --tla /content/tla \
  --plantvillage /content/plantvillage_segmented \
  --extras /content/extras \
  --repetir-extras 3 \
  --salida /content/gate_salida
```
