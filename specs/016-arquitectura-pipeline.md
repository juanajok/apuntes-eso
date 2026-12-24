# 016 · Arquitectura de rondas, mejor versión y viabilidad

Cambios de arquitectura derivados de la revisión de `983185a5`. No se han
lanzado nuevas generaciones con modelos; las pruebas usan los dictámenes,
versiones y rechazos reales ya guardados.

## 1. Presupuestos de corrección separados

- `brain.MAX_FORMATO = 2`, `MAX_EXTENSION = 2`, `MAX_CORRECCIONES = 3`
  (calidad), `MAX_PRE_REVISION = 2` (intentos del helper de pre-revisión),
  `MAX_RONDAS = 8` y `MAX_LLAMADAS = 40` como límite global.
- Cada fallo se clasifica: `formato` (composición, criterios, referencias,
  numeración), `extension` (máximo de palabras) o `calidad` (dictámenes de
  jueces). Las rondas de presupuesto no consumen las oportunidades de jueces.
- Se registran en `t["presupuestos"]` y en cada entrada de `historial`
  (`categoria`, `presupuestos`). Al agotarse un presupuesto o el límite global
  se bloquea con un motivo explícito y la mejor versión disponible.

## 2. Selección de la mejor versión

- `_rango_evaluacion(jueces, carga, previos)` ordena por: incidencias
  críticas/altas pendientes, dimensiones aprobadas, distancia a umbrales,
  regresiones frente a la evaluación anterior y carga/extensión.
- Cada versión evaluada por jueces se guarda como
  `versiones/evaluada-v<vuelta>.qmd`.
- Si una corrección empeora el ranking, se detiene el ciclo, se conserva la
  mejor versión como principal (`version_principal`), se restauran `tema.qmd`,
  `respuesta.txt`, jueces y errores, y se conserva la peor para auditoría. La
  media descriptiva se registra, pero no decide la aprobación.
- Prueba de regresión: `test_rango_evaluacion_prefiere_la_mejor_version` usa
  los valores reales de las rondas 2 y 3 de `983185a5`; la ronda 2 (89/94/95/94/85)
  queda por delante de la 3 (80/89/85/93/94).

## 3. Agente de viabilidad antes del redactor

- `brain.analizar_viabilidad` (etapa «Viabilidad») produce una matriz
  `criterio → contenido → fuente → actividad → producto → instrumento → tiempo`
  y estados de cobertura `evaluado` / `trabajado_parcial`, con decisión y
  pendiente.
- `brain.validar_viabilidad` exige una fila por criterio seleccionado, todas
  las columnas, tiempo entero positivo y decisión en criterios parciales o
  condicionados. `faltan` queda para ausencias que impiden evaluar
  (`no_viable`); las limitaciones declaradas de un criterio parcial o
  condicionado se conservan en `limitaciones` con cobertura
  `trabajado_parcial` y no bloquean.
- Si la matriz es incompleta, se rediseña el plan con el Architect y se vuelve
  a validar antes de redactar. Si el agente no devuelve JSON válido, se usa una
  matriz determinista de respaldo y se avisa; así las pruebas no dependen de la
  red.
- Se guarda `viabilidad-<vuelta>.json` y se incorpora a `informe.json`.

## 4. Cobertura parcial y acumulativa

- `programacion` incluye `cobertura`, `evaluados`, `parciales` y `pendientes`.
- La ficha muestra evaluados, trabajados parcialmente y pendientes en otras
  unidades. Un criterio no se declara cubierto si la viabilidad solo lo admite
  como parcial.

## 5. UX-55 revisada

- Máximo de 6.000 palabras obligatorio; 5.000 orientativo.
- Durante una corrección se admite hasta un 3 % de aumento sin superar el
  máximo (`limites.MARGEN_CORRECCION = 0.03`). Las actividades y pasos del plan
  no crecen; la pérdida de criterios se rechaza.
- Las propuestas de 6.276 y 7.127 palabras de `983185a5` seguirían rechazándose.

## 6. Correcciones localizadas (UX-62)

Cuando Rigor solicita contraste y la búsqueda no aporta fuentes nuevas para
redactar, se conserva el plan salvo que haya una petición de rediseño. El
redactor debe acotar o retirar la afirmación sin respaldo. Originalidad sin
muestras sigue visible y no genera una tarea de corrección.

La reutilización exige coincidencia con el contexto y la versión de partida
evaluada. Si cambia también una actividad, incluso sin la palabra «actividad»
en el título, se revisa todo. La protección de un único par se aplica tanto
al YAML como a las listas numeradas del cuerpo. El registro conserva también
los fragmentos descartados antes de solicitar el texto completo.

- Los jueces pueden emitir en cada problema `operacion`, `objetivo` y
  `preservar`; `brain.correcciones` completa los valores por defecto según la
  dimensión y el apartado.
- El redactor devuelve solo fragmentos (`anterior`/`nuevo`); Python aplica con
  `brain.aplicar_fragmentos(..., devolver_ediciones=True)` y comprueba la
  integridad del QMD.
- `_proteger_evidencias` rechaza la corrección local si altera los criterios,
  las anclas de actividades o más autoevaluación de la permitida según
  `preservar`. Si la rechaza, se reintenta con corrección completa.
- `_dimensiones_reevaluar` decide qué jueces vuelven a evaluar: una corrección
  limitada a autoevaluación/soluciones reevalúa Evaluación y Rigor. También
  se consulta Originalidad cuando hay muestras y cambia el texto. Un cambio en
  actividades u otras secciones reevalúa todas las dimensiones. Las dimensiones
  no afectadas reutilizan su dictamen anterior (`reutilizado_de`).
- En la simulación con muestras y una solución corregida, la ronda inicial
  requiere seis llamadas de jueces y la segunda tres. Con la misma solución
  entregada como texto completo se realizaron seis y seis. El ahorro observado
  corresponde a llamadas de jueces y no mide tokens ni coste real.
- Se registra el aviso «Corrección localizada: se reevalúan…» y se guarda la
  versión evaluada. El redactor puede seguir devolviendo texto completo cuando
  la corrección no es local.
- Pruebas: `test_correccion_local_reevalua_solo_dimensiones_afectadas` y
  `test_proteccion_y_dimensiones_de_correccion_local`.

## Pendiente

- **Protección semántica de evidencias aprobadas** más allá de criterios,
  anclas y autoevaluación; **segunda calibración de jueces** y **coste por
  mejora** (P2). Las correcciones localizadas se han probado con modelo
  simulado, no con una generación real.

## Verificación

En integración simulada, dos recortes de extensión deben permitir todavía
tres correcciones de calidad. Si la última evaluación empeora, la versión
recuperada debe coincidir con el texto que leyeron los jueces tras la
pre-revisión. Al continuar se recuperan su plan y sus dictámenes. El
historial conserva también la propuesta descartada y sus resultados.

- **150 pruebas unitarias OK**, incluidas las de integración con modelos
  simulados en `test_control_previo`.
- `navegador_ux.py` (9 escenarios), `navegador_aula`, `navegador_cuentas`,
  `navegador.py`, `asistente.mjs` y `validar.py` (420/420).
- Sin llamadas nuevas a DeepSeek.


## 7. Validación real controlada (2026-12-22)

- Primer intento `d00c042c`: el agente de viabilidad detectó limitaciones reales
  (orígenes y otros hitos de 1.1, ausencia de observación directa, datos de
  propiedad intelectual de A-C/F y tiempo de act-1). El validador las trató como
  bloqueo; se detuvo antes del redactor: 4 llamadas, 117.864 tokens, 7 min 37 s.
  Se corrigió la distinción `faltan` / `limitaciones` (UX-64).
- Segundo intento `aae244d9`: con el dossier reformulado de seis fuentes (A-F) y
  cuatro criterios (1.1, 1.2, 1.3, 2.2; 4.3 pendiente), llegó a jueces:
  - viabilidad válida con los cuatro criterios `trabajado_parcial`, 6
    limitaciones y `evaluados=[]`;
  - ronda 0: 94/88/78/92/72; ronda 1: 100/95/94/93/100; ronda 2:
    94/99/88/94/84;
  - la selección detectó la regresión de la ronda 2 y conservó la ronda 1 como
    `version_principal` (`versiones/evaluada-v1.qmd`), con la ronda 2
    disponible;
  - estado bloqueado: solo Rigor queda en 95/98; 29 llamadas, 1.012.027 tokens,
    37 min 34 s; sin Word/PDF;
  - no hubo dictámenes reutilizados: en las tres rondas cambió el plan o la
    corrección fue completa. La reutilización selectiva sigue validada solo con
    modelo simulado.
- La pre-revisión encontró 8 hallazgos; su corrección (+190 palabras) se rechazó
  por superar el margen del 3 % (4.590). Los jueces vieron la versión sin
  corregir.
- La unidad queda a 3 puntos de Rigor; no se lanza otra generación sin decidir
  si se corrige desde la mejor versión o se cierra como borrador con informe.


## 8. Revisión exclusiva del borrador corregido (2026-12-22)

- La revisión guardada del QMD corregido (`185afff0`) ejecutó solo los cinco
  jueces de contenido aplicables, sin planificación, redacción, pre-revisión ni
  correcciones: 5 llamadas, 162.691 tokens, 5 min 50 s.
- Resultado: Currículo 100, Rigor 95, Pedagogía 73, Accesibilidad 78,
  Evaluación 99; Originalidad no comprobada; bloqueado; sin Word/PDF.
- Rigor no llegó a 98: queda una atribución sobre «profesionales y no
  profesionales» en *Roma, ciudad abierta* que el pasaje B no sostiene.
  Pedagogía y Accesibilidad cayeron frente a la ronda 1 (94→73 y 93→78) por
  defectos preexistentes o variabilidad del juez; con una sola llamada no se
  puede aislar la causa. Hay que repetir la revisión del mismo QMD antes de
  atribuir la caída.


## 9. Experimentos de fiabilidad y UX-66 (2026-12-22)

- Repetición de Pedagogía y Accesibilidad sobre el mismo QMD de `185afff0`, con
  idéntico encargo y sin reutilización: 73→89 y 78→84. Mismo número de tokens de
  entrada; el cambio es variabilidad del juez. Ambos siguen por debajo del
  umbral.
- Revisión exclusiva de UX-66 (`1e5290a2`): Currículo 100, Rigor 100,
  Pedagogía 94, Accesibilidad 94, Evaluación 100; Originalidad no comprobada.
  Word/PDF generados; estado «Borrador disponible» porque faltan la revisión
  docente de páginas y la comprobación de tiempos (no hay plan en la revisión).
  Consumo: 5 llamadas, 165.944 tokens, 4 min 49 s.
- La variabilidad observada (16 y 6 puntos con el mismo texto) justifica que la
  calibración de jueces pase a ser prioridad antes de seguir optimizando notas.


## 10. Repetibilidad de jueces sobre UX-66 (2026-12-22)

- Tres muestras del mismo QMD de UX-66 con los cinco jueces: Currículo
  100/100/100, Rigor 100/100/100, Pedagogía 94/94/90, Accesibilidad 94/94/94,
  Evaluación 100/99/100. Las tres aprueban las cinco dimensiones; rango máximo
  4 puntos. Coste de las dos repeticiones: 10 llamadas, 344.746 tokens.
- En el borrador anterior `185afff0`, Pedagogía osciló 73-89 y Accesibilidad
  78-84 con el mismo encargo; la variabilidad es real. UX-66 es más estable.
- La presentación corregida está en `salida/ux66-presentacion/` y aún no se ha
  incorporado al flujo ni tiene revisión docente. Falta aprobar; no se ha
  registrado ninguna revisión docente.
- P2 pendiente (UX-67): segunda evaluación cerca del umbral, arbitraje,
  coincidencia/gravedad, registro de estabilidad y coste por mejora.
