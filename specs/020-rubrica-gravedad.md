# 020. Rúbrica de gravedad para los jueces

Estado: **implementada solo para mediciones y desactivada por defecto**. No interviene en
ninguna revisión ni aprobación. Calibración pendiente de referencia docente.

> Si eres quien va a valorar las hojas ciegas, termínalas antes de leer esto: la
> rúbrica puede cambiar tu criterio sobre el impacto.

## Problema

El análisis de las 45 lecturas (22 de diciembre de 2026, no publicado mientras haya hojas
ciegas por valorar) muestra que 17 de 37 defectos repetidos cambian de gravedad y que solo 4 de 14
calificados alguna vez como altos lo son siempre. Una sola gravedad alta suspende.

El encargo (`CONTRATO` en `scripts/jueces.py`) fija el descuento de cada gravedad, pero no
la define. Su única regla concreta es: «Si falta evidencia necesaria para tu dimensión,
indícalo como problema alto». Mezcla dos cosas distintas: que el documento tenga un
defecto y que el juez no pueda comprobarlo.

## Lo que no cambia

Umbrales, descuentos (30, 15, 5 y 1), veto por gravedad alta o crítica y margen de
repetición. Tampoco los dictámenes guardados.

## Principios

1. **Primero existencia, después gravedad.** Sin una cita comprobable no hay defecto que
   descontar.
2. **La gravedad mide la consecuencia de no corregir**, no la seguridad del juez, ni lo
   fácil que sea corregir, ni el número de apariciones.
3. **Se juzga para el curso indicado.** Una simplificación adecuada al nivel no es un error;
   lo es si obliga a desaprender o lleva a una respuesta incorrecta.
4. **Ante la duda entre dos niveles, el inferior**, y se explica la duda.
5. **No ver no es faltar.** Lo que el juez no puede comprobar se declara como comprobación
   pendiente, no como defecto.
6. **Cada defecto descuenta en una sola dimensión.** Las demás pueden mencionarlo.

## Decisión

Se responde en orden y se para en el primer «sí»:

1. ¿Puede causar un daño físico, o invalida la unidad entera? → **crítica**
2. ¿Usado tal cual, el alumnado aprende algo falso, no puede completar una tarea central o
   queda sin trabajar algo que la unidad declara trabajado, y el docente no lo resolvería
   con una aclaración breve? → **alta**
3. ¿Dificulta de forma apreciable aprender, evaluar o participar, pero la tarea se puede
   completar? → **media**
4. ¿Es una imprecisión, errata o mejora sin efecto apreciable en el aprendizaje? → **baja**
5. En otro caso no es un defecto.

Correspondencia con las hojas de valoración: alta, «Impide utilizar el apunte sin
corregirlo»; media, «Conviene corregirlo»; baja, «Es menor».

## Referencias por dimensión

Ejemplos inventados, ajenos a los documentos medidos.

| Dimensión | Alta | Media | Baja |
|---|---|---|---|
| Currículo | La unidad se centra en contenidos de otro curso | Un contenido declarado se menciona sin practicarlo | Código de un criterio mal copiado, con texto correcto |
| Rigor | Enseña que el calor y la temperatura son lo mismo y lo evalúa así | Una fórmula correcta sin indicar cuándo es válida | Redondeo distinto entre dos apartados |
| Pedagogía | La tarea central exige un procedimiento que no se enseña | Un salto de dificultad sin apoyo intermedio | Un recordatorio que convendría adelantar |
| Accesibilidad | Una tarea obligatoria depende solo de distinguir colores | Instrucciones muy largas sin dividir en pasos | Un término técnico definido después de su primer uso |
| Evaluación | La clave marca como correcta una opción falsa | Una pregunta admite dos respuestas y la clave solo acepta una | Puntuación no indicada en una pregunta voluntaria |

Los ejemplos orientan; decide la consecuencia en el documento evaluado.

## Efecto con los umbrales actuales

La frontera entre baja y media también decide, sobre todo en Rigor:

| Dimensión | Mínimo | Aprueba como máximo con |
|---|---:|---|
| Rigor | 98 | 2 bajas; una media suspende |
| Currículo y Evaluación | 95 | 1 media, o 5 bajas |
| Pedagogía | 90 | 2 medias |
| Accesibilidad | 85 | 3 medias |

## Salida del juez

Cada problema añadiría:

- `cita`: frase literal del documento, para comprobarla y comparar entre lecturas; si el
  defecto es una ausencia, la frase que promete lo que falta;
- `consecuencia`: qué ocurre si no se corrige;
- `comprobaciones_pendientes` en el dictamen, sin descuento, para lo que no pudo verificar;
- `evaluable`, falso si no pudo valorar la dimensión. Entonces no hay nota ni aprobado.

Las comprobaciones pendientes no se descartan: se muestran al docente. Si impiden evaluar
la dimensión entera, esta queda **no comprobada** y no aprobada.

## Criterios de aceptación

1. La rúbrica está desactivada por defecto. Sin activarla, el encargo es idéntico al actual.
2. Al activarla, desaparece la regla de «problema alto» por falta de evidencia.
3. Una alta o crítica sin cita localizable o sin consecuencia hace inválido el dictamen; no
   se rebaja en silencio.
4. Una dimensión no comprobada nunca cuenta como aprobada.
5. El informe registra la versión de la rúbrica usada.
6. Las pruebas usan respuestas simuladas, sin llamadas.

## Implementación

- `scripts/jueces.py`: contrato alternativo (`gravedad-1`) con las preguntas de decisión,
  ejemplos por dimensión y comprobación de citas. La comparación ignora saltos de línea,
  énfasis, comillas y mayúsculas; exige al menos 10 caracteres.
- Solo se aplica a las cinco dimensiones de la tabla. Presentación juzga imágenes, donde no
  cabe una cita literal, y Originalidad compara con muestras.
- Una media o baja sin cita localizable se conserva con `cita_localizada: false`.
- `cruzar`, la vía de las revisiones reales, **rechaza** la rúbrica antes de consultar.
- `scripts/estabilidad.py --llamadas N --rubrica` es la única forma de usarla. El informe
  guarda la versión y no permite reanudar una tanda con otra rúbrica. Las lecturas no
  evaluables se cuentan aparte y no completan un trío.
- No se usa `no_comprobada`: en la app esa marca cuenta como revisada, por la excepción de
  Originalidad.

Comprobado sin llamadas: el encargo sin rúbrica es idéntico, carácter a carácter, al de las
45 lecturas (después, la spec 021 añadió al contexto un aviso de figuras, que afecta al caso A). De los 117 hallazgos guardados que ya entrecomillaban una frase, 114 tienen al
menos una localizable; los fallos vistos son sobre todo citas recortadas, celdas de tablas o texto
del currículo. El encargo crece unos 1.760 caracteres por lectura.

Falta, y solo tras validarla: mostrar en la app las comprobaciones pendientes y las
dimensiones no evaluables, y tratarlas en segundas lecturas, arbitraje y correcciones.

## Validación antes de activarla

Primer contraste (22 de diciembre de 2026, no publicado), parcial y de una sola persona: no
basta para activarla. Quien vaya a rellenar una hoja no debe leerlo antes.

1. **Referencia docente** de las observaciones ciegas, incluidas las discrepancias de impacto
   entre evaluadores de IA junto con algunos acuerdos: revisar solo discrepancias no
   permitiría detectar errores compartidos.
2. **Medición nueva**, con presupuesto autorizado, que compare la rúbrica con el encargo
   actual sobre los mismos documentos y al menos uno **no usado** para diseñarla.
3. Se informa por separado de **concordancia** (los jueces repiten la gravedad) y **acierto**
   (la gravedad coincide con la docente). Mejorar solo la primera no basta.
4. Se comprueba que no se pierdan defectos altos confirmados por el docente.

## Por decidir

- `scripts/calibrar.py` etiqueta como críticos los errores sembrados de concepto, cálculo y
  solución; aquí la mayoría serían altos. Ambos niveles vetan, pero descuentan 30 y 15.
  Hay que unificar el criterio antes de comparar resultados con la calibración existente.
- Qué dimensión descuenta cuando un defecto afecta a varias. Los jueces trabajan sin verse,
  así que el principio 6 necesita una regla de reparto o una consolidación posterior.

## Riesgos

- Puede bajar la gravedad de defectos reales y aprobar documentos que hoy se bloquean.
- Está diseñada tras ver las 45 lecturas; medir solo con ellas daría un resultado optimista.
- Una rúbrica más larga aumenta los tokens de entrada de cada juez.
- Un dictamen con una alta mal citada se rechaza, y la llamada ya se ha pagado. En una
  medición detiene la tanda, que puede reanudarse.
