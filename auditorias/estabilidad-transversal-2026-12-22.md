# Estabilidad transversal de los jueces (2026-12-22)

Medición de la [spec 018](../specs/018-estabilidad-transversal.md) con `deepseek-flash`.
No aprueba ninguna unidad ni cambia umbrales. Datos: `salida/estabilidad/20261222-133019-658468.json` (A y B) y las
15 lecturas de UX-66 (C, sin repetir).

## Qué se hizo

- Tres lecturas por dimensión de A (1.º ESO, La célula) y B (3.º ESO, El trabajo
  científico), con la misma regla de fuentes que C y el currículo en Rigor.
- 33 llamadas: 30 válidas y 3 rechazadas sin consumo registrado (error 402 visto en
  la última; en las otras dos se deduce). 852.798 tokens (324.477 de entrada y
  528.321 de salida) y 56 min 47 s de consulta. Coste en euros desconocido.
- La tanda se interrumpió y se reanudó. Las lecturas no son simultáneas.

## Notas

| Dimensión (mínimo) | A | B | C |
|---|---|---|---|
| Currículo (95) | 65 / 65 / 79 | 72 / 70 / 74 | 100 / 100 / 100 |
| Rigor (98) | 62 / 70 / 53 | 68 / 69 / 74 | 100 / 100 / 100 |
| Pedagogía (90) | 80 / 84 / 83 | 75 / 79 / 70 | 94 / 94 / 90 |
| Accesibilidad (85) | 88 / 88 / 94 | 90 / 95 / 88 | 94 / 94 / 94 |
| Evaluación (95) | 59 / 73 / 70 | 70 / 70 / 70 | 100 / 99 / 100 |

- **Decisión:** los 15 tríos coinciden en aprobar o suspender.
- **Nota:** el rango va de 0 a 17 puntos. C, un borrador ya corregido con estos
  jueces, varía como máximo 4; A llega a 17 en Rigor y B a 9 en Pedagogía.
- El acuerdo es en parte consecuencia de la distancia al umbral. No demuestra que
  la decisión sea estable cerca de él.

## Diagnóstico

La coincidencia literal de `apartado` + `gravedad` es **0 en los diez tríos** de A y B.
Es una medida inservible aquí: los jueces nombran el mismo apartado de formas
distintas. Lectura manual, hecha por el asistente y sin segundo revisor:

| Caso | Hallazgo | Lecturas | Gravedad |
|---|---|---|---|
| A | Falta una tarea práctica con microscopio | Currículo 3/3, Evaluación 3/3 | alta siempre |
| A | Partes de cada tipo de célula, incompletas | Currículo 3/3 | alta, alta, media |
| A | Cloroplastos atribuidos a toda célula vegetal, y solo a ellas | Rigor 3/3 | media, alta, alta |
| A | «Descripción exacta» de la cebolla con datos insuficientes | Rigor 3/3 | baja, media, baja |
| A | Ejemplo a medias mal situado | Pedagogía 3/3 | media siempre |
| A | «Hay que cumplir las tres» funciones vitales (mula estéril) | Rigor 2/3 | alta, media |
| A | ADN en todas las células | Rigor 1/3 | media |
| B | El informe no usa datos propios, como promete el objetivo 6 | Evaluación 3/3, Pedagogía 3/3 | alta siempre |
| B | No hay ejercicio sobre residuos | Evaluación 3/3 | media siempre |
| B | El resumen exige grupo de control; 1.4 dice que no siempre | Rigor 3/3 | alta, media, media |
| B | Criterio 2.2 asignado a conversión y notación científica | Rigor, Currículo y Evaluación 3/3 | media o baja |
| B | «El decreto de 3.º quita “de forma guiada”»: lo quita del criterio 2.2, pero los contenidos lo conservan | Rigor 3/3 | media, media, alta |
| B | «Acelera 9,8 m/s² cada segundo» | Rigor 2/3 | media, alta |

- Los defectos principales se repiten; cambian la **gravedad** y los hallazgos
  secundarios. Un cambio de media a alta son 10 puntos y además un veto.
- Una sola lectura puede omitir un error comprobable: la tercera de Rigor en B no
  señaló la frase de los 9,8 m/s².
- **Falso positivo del montaje:** Rigor (alta) y Pedagogía (media) dicen que falta la
  figura de A. El archivo existe; el juez solo recibe texto. Ese hallazgo resta
  15 puntos en la lectura de 53: sin él, el rango de Rigor sería 8 (62-70), no 17.

## Regla P2 (margen de 3 puntos)

Simulada sobre las 15 primeras lecturas: 2 repeticiones (Accesibilidad de A y Rigor de
C), 0 arbitrajes y 0 cambios de decisión; 65.845 tokens adicionales. **No sirve para
calibrar el margen**, porque ningún trío cruza el umbral. Dentro del margen caen 7 de
45 lecturas con 3 puntos, 16 con 5 y 24 con 10.

## Límites

- Mismo modelo, tres lecturas y sin verdad humana de referencia.
- Etapa, asignatura, documento y materiales cambian a la vez: no se puede atribuir
  la diferencia a la asignatura ni a la etapa.
- C usa lecturas anteriores; la identidad de sus encargos es un indicio, no una prueba.
- Primaria sigue sin medir.

## Qué se desprende

1. Avisar a los jueces de que las figuras existen aunque no las vean.
2. Sustituir la coincidencia literal por una comparación por defecto.
3. Para calibrar P2, medir documentos con notas próximas al mínimo.
4. Revisar A y B: los hallazgos repetidos son candidatos, no veredictos.
