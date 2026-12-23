# 018. Medición de estabilidad de jueces en otras asignaturas y etapas

Objetivo: medir la **estabilidad de las evaluaciones** de los jueces, no la
calidad de una unidad ni una aprobación. No se genera ningún documento nuevo:
se usan QMD fijos existentes y se repiten lecturas con los mismos parámetros.
Los umbrales no cambian.

## Documentos fijos propuestos

| Caso | Etapa | Asignatura | Documento fijo |
|---|---|---|---|
| A | 1.º ESO | Biología y Geología | `apuntes/biologia-geologia/1eso/06-celula.qmd` |
| B | 3.º ESO | Física y Química | `apuntes/fisica-quimica/3eso/01-trabajo-cientifico-magnitudes.qmd` |
| C | 1.º Bachillerato | Cultura Audiovisual | `salida/aula/19c68485e6266f4492a4e995bd46f0bb/tema.qmd` (UX-66) |

- Primaria queda fuera de esta primera tanda porque no hay un QMD fijo en el
  catálogo; no se improvisa uno para la medición. Se añadirá cuando exista un
  documento fijo, sin generarlo dentro de este experimento.
- Los documentos no se editan; se registra su SHA-256 y su procedencia.

## Diseño

1. Para cada documento se construyen los cinco encargos de contenido
   (`Currículo`, `Rigor`, `Pedagogía`, `Accesibilidad`, `Evaluación`) con el
   mismo criterio que en una revisión guardada: currículo, tema, grupo,
   sesiones y materiales disponibles; sin plan, como en la revisión exclusiva.
   Los tres casos llevan la misma regla de fuentes (`SIN_BUSQUEDA`) y Rigor recibe
   siempre el currículo, para no confundir asignatura con encargo.
2. Se realizan **tres lecturas independientes** por dimensión, sin reutilizar
   dictámenes, con el mismo modelo y parámetros. Las llamadas se registran con
   entrada, salida, tiempo y coste si existe.
3. No se aplica arbitraje durante la medición primaria para no censurar la
   variabilidad. Después se simula sin llamadas la regla P2 (segunda lectura si
   la nota está a ±3 del umbral, arbitraje si cambia el aprobado o hay ≥10
   puntos de diferencia) para estimar disparos, cambios de decisión y coste.
4. Se comparan las tres lecturas por documento y dimensión: rango, media,
   aprobados, problemas por gravedad y coincidencia **literal** de
   `apartado`+`gravedad`; la coincidencia semántica se revisa a mano y se
   informa aparte.

## Métricas

- Estabilidad de la nota: rango, desviación y acuerdo de aprobado.
- Estabilidad del diagnóstico: coincidencia literal de apartado y gravedad;
  número de problemas; diferencias de actividad señalada.
- Regla P2: frecuencia de segunda lectura, de arbitraje y de cambio de
  decisión; coste adicional.
- Coste: llamadas, tokens, tiempo y euros si están disponibles; coste por
  lectura y por decisión estable.
- Comparación por dimensión y por etapa/asignatura.

## Límites y riesgos

- Es una medición con el mismo modelo (DeepSeek) y sin verdad humana de
  referencia; la coincidencia de etiquetas no equivale a equivalencia
  semántica.
- Los contextos curriculares y de materiales difieren entre asignaturas; se
  comparan patrones de estabilidad, no notas entre documentos.
- Tres lecturas por dimensión son una muestra pequeña; no se extrapola a todos
  los temas.
- La regla P2 se simula sobre las lecturas recogidas; no sustituye a una
  validación con llamadas reales ni fija el margen de 3 puntos.
- Si el coste se dispara, se reduce a dos lecturas por documento y se reserva
  la tercera para dimensiones cerca del umbral.

## Presupuesto inicial

Con la referencia de UX-66 (15 llamadas y 510.690 tokens para tres lecturas de
un documento), la tanda de tres documentos serían unas 45 llamadas y 1,5 M de
tokens. Se fija un máximo de **60 llamadas** para la medición primaria; si se
alcanza, se detiene y se informa con lo recogido. Al reutilizar C, la tanda de A y
B se limita a **30 llamadas**. Las simulaciones P2 no hacen
llamadas.

## Salida

- JSON por ejecución con lecturas, contextos resumidos, métricas y consumo.
- Informe breve con tablas por documento/dimensión, coincidencia, coste y
  límites; sin aprobar ninguna unidad ni cambiar umbrales.

## Ejecución

- `python3 scripts/estabilidad.py` verifica los documentos e imprime sus huellas sin llamar a la IA.
- `python3 scripts/estabilidad.py --historico` analiza las 15 lecturas guardadas de C sin consumir cuota. Los contextos se reconstruyen con el código actual. Sus huellas no prueban identidad con los mensajes históricos.
- `python3 scripts/estabilidad.py --casos A,B --llamadas 30` realiza la medición de pago con DeepSeek. C no se repite: se usan sus 15 lecturas de UX-66, cuyos encargos reconstruidos tienen la misma longitud que los originales (indicio, no prueba, de identidad). Sin `--casos` se recorren A, B y C.
- `--reanudar ARCHIVO.json` completa una tanda interrumpida sin repetir lecturas válidas. Exige los mismos casos, huellas, contextos y modelo. Las llamadas fallidas cuentan para el tope de 60; el archivo anterior se conserva.
- No hay reintentos automáticos: un fallo detiene la tanda. El informe y los datos se actualizan en `salida/estabilidad/` tras cada lectura. Con tres casos, 30 llamadas dan dos vueltas; con dos casos, tres. Solo los tríos completos entran en la simulación agregada.

La simulación usa la primera lectura como punto de partida. La tercera es
ciega y solo aproxima lo que decidiría un árbitro con acceso a ambas lecturas.
La métrica de coste por decisión estable divide el gasto total de la tanda
entre los tríos completos con acuerdo de aprobado. No mide eficacia docente.
- Cualquier mejora del pipeline derivada de la medición se especifica y prueba
  aparte; no se mezcla con esta recogida.
