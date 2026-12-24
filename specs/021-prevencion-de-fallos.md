# 021. Prevención de fallos recurrentes en la herramienta

Estado: **implementada**. Dos señales favorables, sin valoración docente.

## Motivo

El objetivo es mejorar la herramienta, no apuntes concretos. La medición de los jueces y la
primera valoración humana mostraron tres tipos de fallo sin prevención:

| Fallo | Dónde actúa el cambio |
|---|---|
| Regla general sin sus excepciones | Redactor y control previo |
| Resumen o «Lo esencial» que contradice la explicación | Redactor y control previo |
| Juez que da por ausente una figura que sí se entrega | Contexto de los jueces |

Dos de los tres documentos medidos son del catálogo, no salidos de la herramienta. Sirven para
conocer a los jueces, pero no demuestran que el redactor cometa los dos primeros fallos.

Declarar un criterio sin una tarea que lo demuestre también es frecuente, pero ya se pide
evitarlo en ambos encargos: no se añade más texto.

## Cambios

1. `prompts/redactor.md`: buscar un caso que incumpla cada regla general, delimitarla con una
   frase y contrastar el resumen con el cuerpo.
2. `prompts/control.md`: buscar contraejemplos y contradicciones del resumen, sin penalizar
   simplificaciones adecuadas al curso.
3. `jueces.contexto_materiales`: enumera las figuras citadas cuyo archivo existe dentro de la
   carpeta del tema y aclara que no verlas no es un defecto. La usan la app y
   `scripts/estabilidad.py`, que antes duplicaban el texto. Una figura ausente o remota no se
   da por entregada. Sin figuras, el contexto no cambia.

Umbrales, descuentos y contrato de los jueces no cambian.

## Límites

- Los jueces de texto siguen sin ver las figuras: un error dentro de una figura no se detecta.
- El redactor no genera figuras, así que el punto 3 solo actúa al revisar temas que ya las tienen.
- El caso A de la spec 018 contiene una figura. Su contexto ya no es el de las 45 lecturas:
  una comparación con ellas debe tenerlo en cuenta.
- El control previo solo se ejecuta en generaciones automáticas.

## Primer resultado (23-12-2026)

> Leerlo revela diferencias entre versiones: responde antes a la hoja si vas a valorarla.

15 llamadas, 654.472 tokens, unos 0,27 $. Datos en `salida/comparacion/021-a`. Cuatro agentes
nuevos de Claude, dos por tema y con el orden invertido, sin saber el origen de cada versión.

| Problemas señalados (suma de cuatro lecturas) | Anterior | Nueva |
|---|---:|---:|
| Regla sin límite | 4 | 0 |
| Resumen que contradice | 4 | 1 |
| Otros errores | 8 | 9 |
| Con impacto «impide» | 5 | 0 |

- Preferida: la nueva en 3 de 4. En gases, las dos lecturas la eligen; en seres vivos se dividen
  y ninguna usaría esas versiones sin cambios.
- Palabras: 3.734 → 4.831 en seres vivos y 3.883 → 3.960 en gases. La extensión puede influir.
- Una misma falta puede contarse dos veces, una por lector. Los tipos buscados estaban en el
  encargo de los evaluadores. Vieron mensajes recientes del usuario, sin el origen de cada versión.
- Un borrador por versión: no separa el efecto del azar. No sustituye a la valoración docente.
- Fallos nuevos: seres vivos descritos con fichas abstractas, sin organismos reales, y soluciones
  que tratan «no consta» como «no tiene». Ver «Segundo cambio».

## Segundo cambio (23-12-2026)

**Causa de los casos abstractos.** El encargo del planificador decía «usa solo los datos adjuntos como
evidencia» y, sin materiales, prohibía «detalles que no consten». El plan de seres vivos lo aplicó al
pie de la letra: como el currículo «no aporta descripciones de organismos», renunció a nombrar
especies. Las dos versiones heredaron ese plan. El encargo del redactor repetía la segunda frase.

**Causa de «no consta» = «no tiene».** No había ninguna instrucción al respecto. En la versión nueva,
el ejemplo resuelto C2 pasa por la rama del «no» con un dato que «no consta».

| Agente | Cambio |
|---|---|
| Planificador (`brain.disenar`) | Casos reales y conocidos, aunque no figuren en el currículo, nombrados en cada actividad. Los hipotéticos, solo si el objetivo los necesita |
| Redactor | La misma regla, y resolver cada caso con la clave que recibe el alumnado |
| Control previo | Recorrer cada caso con la clave. No señalar un caso real bien establecido por no figurar en las fuentes |

Se mantiene la prohibición de inventar medidas, fechas, citas y resultados, y la de usar un caso si
hay dudas sobre sus rasgos. Los jueces no cambian.

**Límites**
- Las pruebas solo comprueban que los encargos llevan las reglas. El efecto se midió en `021-b`.
- Usar conocimiento no adjunto abre la puerta a errores de hecho: conviene vigilarlos en Rigor.
- Los jueces siguen recibiendo «usa solo el currículo y los fragmentos facilitados como fuentes».
  Podrían penalizar un caso real sin cita; no se ha medido.

### Segundo resultado (23-12-2026)

> Leerlo revela diferencias entre versiones: responde antes a `021-b/hoja.html` si vas a valorarla.

20 llamadas, 904.040 tokens, unos 0,37 $. Datos en `salida/comparacion/021-b`. Cuatro lecturas ciegas
de Claude, dos por tema y con el orden invertido. Todas las citas están localizadas.

| Problemas señalados (suma de cuatro lecturas) | Antes | Después |
|---|---:|---:|
| Casos inadecuados | 5 | 3 |
| Decide con un dato ausente | 6 | 1 |
| Hechos falsos | 1 | 1 |
| Otros errores | 9 | 3 |
| Regla sin límite | 3 | 3 |
| Resumen que contradice | 1 | 1 |
| Pedagogía | 8 | 12 |
| **Total** | 33 | 24 |
| Con impacto «impide» | 8 | 0 |

- Preferida la nueva en las cuatro lecturas: confianza alta en seres vivos y media en mezclas. Las cuatro
  la usarían.
- La versión previa volvió a producir fichas abstractas (C1 a C10) en seres vivos: el fallo se repite.
- Palabras: 4.577 → 4.528 en seres vivos y 5.410 → 6.068 en mezclas, por encima del máximo de 6.000.
- En la versión nueva de mezclas se descartó la corrección del control previo (6.068 → 6.471 palabras):
  sus siete hallazgos quedaron sin aplicar.
- Un borrador por versión, evaluadores del mismo modelo y tipos de fallo incluidos en su encargo. Una
  falta puede contarse dos veces. No sustituye a la valoración docente.

## Tercer cambio: correcciones descartadas por extensión (23-12-2026)

**Causa.** En `aula._corregir_con_reintentos`, una corrección válida pero larga se tiraba y el reintento
volvía al borrador sin corregir. Si ocurría en el segundo intento, como en mezclas, ya no quedaba otro.
El encargo tampoco decía cuántas palabras tenía el borrador.

**Cambio.**
- Cada corrección con límite de carga recibe las palabras actuales y el máximo que puede alcanzar.
- Una corrección válida pero larga se recorta a partir de ella misma, con la lista de arreglos ya aplicados
  que debe conservar. Se recorta una sola vez, aunque haya salido del segundo intento.
- Si aun así no cabe, se conserva el borrador anterior, como antes. Los límites no cambian.
- El comparador guarda ahora las correcciones rechazadas del control previo.

**Límites.**
- Puede costar una llamada más, solo cuando falla el primer intento y el segundo sale largo.
- Las pruebas usan respuestas simuladas: no se ha medido si el modelo real recorta lo suficiente ni si
  conserva todos los arreglos al hacerlo.
- En la app, un borrador que supera el máximo se recorta antes del control previo. El comparador se salta
  ese paso: el caso de mezclas (6.068 palabras) no se daría igual. La pérdida sí podía darse en la app con
  cualquier borrador cuya corrección creciera más de un 3 % o pasara del máximo.

## Cuarto cambio: soluciones de la práctica (23-12-2026)

**Causa.** El formato de entrega solo tenía sitio para las soluciones de la autoevaluación, y el programa
rechazaba cualquier otro apartado «Soluciones». Nada pedía ni comprobaba las de huecos y ejercicios.

**Cambio.**
- Nuevo campo YAML `soluciones_actividades`: por actividad, los huecos y una solución por ejercicio (●). Si la
  respuesta es abierta, una pauta con un ejemplo válido. Lo piden el redactor y `Crear apuntes.html`.
- El programa comprueba que no falte ninguna actividad ni ejercicio y monta «Soluciones de la práctica» entre
  «Soluciones» y «Para ampliar». Si falta algo, pide la corrección indicando qué apartado.
- El control previo revisa que cada solución resuelva su ejercicio. Las comprobaciones avisan si un apunte
  no lleva este apartado.

**Límites.**
- Se comprueba que hay una solución por ejercicio, no que sea correcta: eso queda para el control previo, los
  jueces y el docente.
- Cuentan dentro del máximo de palabras, que no cambia. El encargo pide reducir ejemplos o ejercicios
  repetidos si no caben. Con unas 21 soluciones por apunte, puede haber más recortes; no se ha medido.
- Un borrador entregado sin el campo se puede corregir sin añadirlo, porque crecería más de lo permitido.
  Por eso un apunte puede acabar sin estas soluciones si el modelo no las añade al pedírselas: queda el aviso.
- No cubre la tarea central de cada actividad ni la recuperación espaciada.
- Sin llamadas reales: falta ver si el modelo rellena bien el campo.

### Prueba real de los cambios tercero y cuarto (23-12-2026)

Un apunte de «Sustancias puras y mezclas» con la herramienta actual, sin jueces: 6 llamadas, 271.328 tokens,
unos 0,11 $. Datos en `salida/comparacion/021-c`. Lectura de Claude, no a ciegas; no sustituye a un docente.

- **Soluciones:** 21 de 21 ejercicios y 14 de 14 huecos, en orden y sin errores claros. Al cambiar un ejercicio
  en la corrección, su solución cambió con él. Dos sobre la leche son casi circulares: la llaman coloide «y no
  disolución verdadera», porque el apunte no da un criterio positivo para distinguirlos.
- **Extensión:** 5.282 palabras, dentro del máximo. Unas 830 son soluciones de la práctica.
- **Recorte:** la corrección salió larga (5.153 → 5.387, máximo 5.307) y se recortó a 5.282. Conserva lo que
  cambió para los siete hallazgos; antes del tercer cambio, el reintento habría vuelto al borrador sin corregir.
  Al abreviar, una frase empeoró: ahora llama «homogéneo» a la leche, cuando antes decía «que parezca».
- **Fallo nuevo:** la primera redacción puso los identificadores delante del título (`## {#act-01} Título`).
  No se reconocen ahí y costó una redacción completa más. El mensaje de error no explicaba la causa.
  **Corregido:** `redaccion.recolocar_identificadores` los mueve al final del encabezado antes de comprobar
  nada. Solo actúa si hay un único `{#act-…}` y texto detrás. La misma respuesta ya se monta sin otra consulta.
- El comparador no ejecuta la validación completa de la app. Al pasarla después, la primera redacción y la final tienen
  una coincidencia literal con dos fuentes («formada por dos átomos de hidrógeno y uno de oxígeno el»). La
  app habría pedido corregirla: en este caso concreto no se habría ahorrado la llamada.
- Es un solo apunte: no mide con qué frecuencia ocurre cada cosa.

### Preparación de la comparación

`comparar_instrucciones.py` compara ahora la herramienta antes y después del segundo cambio. Cada
versión hace su propio plan y redacta a partir de él. Las instrucciones de partida están en
`auditorias/comparacion-021-b/`; las del redactor y el control coinciden por SHA-256 con las de la
versión «nueva» de `021-a`, y las tres del planificador y los materiales se copiaron del encargo previo.
La carpeta `021-a` se conserva y ya no se puede reanudar: está completa.

- Temas: «Clasificación de los seres vivos» (1.º ESO), donde apareció el fallo, y «Sustancias puras y
  mezclas» (2.º ESO), ajeno y también de clasificar.
- Al variar también el plan, las diferencias se deben al conjunto del cambio y al azar. No se puede
  atribuir la mejora a un agente concreto.

Presupuesto previo:

| Supuesto | Llamadas | Tokens | Hora valle | Hora punta |
|---|---:|---:|---:|---:|
| Previsto (medianas) | 16 | 629.516 | 0,25 $ | 0,50 $ |
| Alto (máximos) | 16 | 995.628 | 0,41 $ | 0,81 $ |
| Tope de 24 llamadas, con reintentos | 24 | 1.885.656 | 0,78 $ | 1,55 $ |

## Validación

Primera comparación, `021-a`. Generada el 23-12-2026 con la versión anterior del comparador; falta el docente.

1. Dos temas ajenos a los que motivaron el cambio: «Clasificación de los seres vivos» (1.º ESO)
   y «Los gases y el modelo cinético» (3.º ESO), de 3 sesiones. Por tema, **un único plan** y dos
   versiones que solo difieren en `redactor.md` y `control.md`: redacción, control previo y
   corrección. No intervienen los jueces ni el aviso de figuras.
   Las instrucciones anteriores están en `auditorias/comparacion-021/`.
2. Comparar cada pareja a ciegas y en orden aleatorio. Un docente elige cuál usaría y por qué.
3. Contar aparte reglas sin delimitar, contradicciones del resumen, extensión y coste.
4. Si no hay mejora apreciable o aumenta la carga, retirar las instrucciones.

Presupuesto con los consumos guardados y la tarifa oficial de DeepSeek del 23-12-2026, sin caché:

| Supuesto | Llamadas | Tokens | Hora valle | Hora punta |
|---|---:|---:|---:|---:|
| Previsto (medianas) | 14 | 593.144 | 0,23 $ | 0,47 $ |
| Alto (máximos) | 14 | 926.294 | 0,38 $ | 0,76 $ |
| Tope de 24 llamadas, con reintentos | 24 | 1.885.656 | 0,78 $ | 1,55 $ |

Hora punta: de 1:00 a 4:00 y de 6:00 a 10:00 UTC, de lunes a viernes. El tope de llamadas se
aplica en el programa; el importe es una estimación, porque una llamada puede superar los
consumos anteriores.

- `--llamadas N` genera y se puede reanudar con `--carpeta`. `--hoja --carpeta DIR` crea la
  hoja ciega y guarda la correspondencia en `clave.json`.
- Dos parejas dan una primera señal. Con un solo borrador por versión, parte de la diferencia
  puede deberse al azar.
