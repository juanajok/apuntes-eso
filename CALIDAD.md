# Cómo interpretar la calidad en Aula Clara

## Para el docente

Al preparar un tema, elige la cuenta que revisará el apunte. Si tienes más de una, abre **Repartir la revisión entre varias cuentas**. Puedes encargar el rigor a una, la pedagogía a otra y dejar las demás opciones como están. La presentación se configura aparte y requiere un motor que admita imágenes.

La segunda opinión es opcional. Envía el mismo material de las seis dimensiones de texto al segundo motor sin revelar el primer dictamen. Si discrepan en la aprobación o hay al menos diez puntos de diferencia, se conserva la valoración más exigente o se consulta al árbitro elegido. Un hallazgo grave o crítico impide aprobar aunque otro motor discrepe. Dos servicios pueden utilizar el mismo modelo. No se presupone independencia estadística.

En **Comprobaciones y consumo** verás los cálculos que se han podido revisar, las rondas, las consultas y el coste cuando hay datos. Puedes abrir cada criterio para leer las evidencias. La revisión de presentación se hace por lotes de seis imágenes. Cada ronda puede implicar hasta seis consultas de texto, seis segundas lecturas y seis arbitrajes, además del diseño didáctico, la redacción y los lotes visuales. Se permiten hasta tres correcciones automáticas después de la redacción inicial. El bloqueo de pago se aplica a todos los participantes.

En **Rendimiento de la revisión** puedes limitar cuántos jueces trabajan a la
vez y probar un contexto reducido para Originalidad. La prueba conserva el
dictamen completo como referencia para la aprobación. **Comprobaciones y
consumo** desglosa tiempos por etapa, tokens por rol y rondas bloqueadas.
Consulta el [procedimiento para comparar lotes](specs/009-pipeline-editorial.md#opciones-de-rendimiento-y-comparación).

## Cómo registrar una revisión

1. Abre Word y PDF y resuelve las actividades antes de consultar los dictámenes. Contrasta el temario, los hechos y las soluciones. La revisión de originalidad solo cubre los textos disponibles.
2. En la versión que ha superado los siete controles, pulsa **Registrar revisión docente**. Puedes hacerlo antes de aprobar o después. Anota el apartado y la corrección sin incluir datos personales. Si la Presentación la has revisado tú, regístrala primero desde la ficha con **Registrar mi revisión de páginas**: cuenta como séptimo control, se guarda con su fecha y no es una valoración de IA. La revisión docente de calidad es independiente de esa comprobación de páginas.
3. Elige «Lo usaría tal cual», «Solo haría cambios menores» o «Hay que corregir un error importante». Considera importante un error que enseñaría algo falso, cambiaría una solución, incumpliría el temario o impediría realizar la actividad. Una errata sin efecto en el significado puede ser menor.
4. Marca la casilla de evaluación independiente solo si no participaste en la creación y evaluaste la versión completa sin conocer los dictámenes. Es una declaración del revisor. La aplicación local no verifica su identidad. Si no la marcas, la revisión se guarda en la ficha como no independiente, pero no cuenta en la tasa; el diálogo lo advierte antes de guardar.
5. Cada versión admite un registro. Un error importante retira la aprobación de esa versión en Aula Clara; si la versión ya estaba aprobada, el diálogo lo advierte antes de guardar. **Revisar y editar texto** crea otra versión enlazada a la anterior. Las copias ya descargadas quedan fuera de la aplicación.

## Qué mide Mis apuntes

El panel cuenta la primera versión de cada trabajo que se aprueba o recibe una revisión docente. Si la primera aprobación o revisión llega en una versión posterior (por ejemplo, tras repetir los controles o editar), se cuenta esa versión; las revisiones posteriores del mismo trabajo no se suman. Conserva los errores encontrados en la versión contada aunque después se corrijan. Quedan fuera los borradores. Los trabajos nuevos con el mismo título se consideran distintos. El diálogo de revisión indica si la versión abierta es la que cuenta en la tasa; si no lo es, la revisión se guarda en la ficha pero no se suma. Se muestra la cobertura y se desglosa por materia, curso, versión del código e instrucciones y motores observados.

La aprobación solo está disponible para la última versión de cada trabajo. Las versiones anteriores se conservan y se marcan como tales en **Mis apuntes**. La revisión docente de páginas cuenta como control de Presentación para aprobar, pero no sustituye la declaración de independencia ni entra en la tasa de calidad; esta sigue midiendo solo las revisiones docentes registradas sobre versiones con los siete controles.

Antes de los jueces, la app hace una **pre-revisión** separada con las rúbricas de contenido; sus hallazgos no son notas y quedan registrados aparte. El presupuesto de alcance (`config/limites.json`) fija orientaciones de palabras y un máximo de actividades por etapa, asignatura o grupo; el mínimo de palabras es un aviso y una hipótesis, no una barrera. Las correcciones no aumentan palabras, actividades ni pasos, y si pierden una sección obligatoria o no conservan los criterios del plan se reintentan una vez con un objetivo explícito antes de conservar la versión anterior. La unidad puede trabajar una selección de criterios; el resto queda registrado en la programación ([014](specs/014-criterios-unidad.md)), con distinción entre evaluados, trabajados parcialmente y pendientes. Los presupuestos de formato, extensión y calidad son independientes, se conserva la mejor versión evaluada y un agente de viabilidad valida la matriz antes de redactar ([016](specs/016-arquitectura-pipeline.md)). Cada ejecución guarda la versión inicial, las aceptadas y las propuestas rechazadas con su motivo ([015](specs/015-versiones-y-materiales.md)); si no hay materiales disponibles, ninguna actividad pide observar imágenes o sonidos, y los términos técnicos se definen antes de usarlos. Las **comprobaciones deterministas** de la ficha indican lo verificado y lo que queda para los jueces. El comando individual `redactar` mantiene su revisor propio (`prompts/revisor.md`) y no ejecuta esta pre-revisión. Consulta [la especificación](specs/013-control-previo-y-alcance.md).

Si no hay fuentes adecuadas para comparar, Originalidad queda como **«No comprobada · No había fuentes adecuadas para comparar»**: no recibe nota, no se marca como superada y no cuenta como control superado en la ficha. El resto de controles continúa, el aviso se conserva en el informe y en la versión, y la aprobación puede realizarse si los demás controles están superados; el diálogo de aprobación exige marcar que se ha leído el aviso y advierte de que la aprobación no certifica la originalidad. La tasa de calidad no cambia: se sigue midiendo con revisiones docentes independientes registradas sobre versiones con los siete controles. No se usan muestras locales poco afines para simular la comprobación cuando la búsqueda está limitada a sitios recomendados.

La tasa de aceptación es la proporción de las revisiones independientes registradas que no requirieron correcciones importantes. La tasa de falsos aprobados en esa muestra es su complemento. Sin revisiones la tasa queda sin estimar. La aprobación ordinaria del docente no aporta una etiqueta.

El límite inferior unilateral del 95 % se calcula con Wilson si hay errores y con el límite binomial exacto 0,05 elevado a 1/n cuando no hay ninguno. El objetivo del 99 % se contrasta con el límite inferior sin redondear. Por ejemplo, 300 revisiones independientes sin errores importantes darían un límite del 99,006 %. Su interpretación requiere una muestra representativa y observaciones independientes. Para una auditoría, sortea los trabajos antes de ver los dictámenes, incluye las distintas etapas y asignaturas y evita sobrerrepresentar versiones casi idénticas. Las cifras de una selección voluntaria son descriptivas.

## Alcance de las comprobaciones locales

- Se validan la estructura, los criterios del curso y las coincidencias literales con el corpus. Las muestras seleccionadas también se comprueban por tramos de diez palabras y por similitud de vocabulario TF-IDF en ventanas. Un valor alto de similitud es un aviso. No se infiere plagio semántico de una cifra.
- En una línea propia se admite, por ejemplo, `Comprobación: (x+2)^2=x^2+4*x+4`, `Comprobación: 1 km=1000 m` o `Comprobación: 2 H2 + O2 -> 2 H2O`. Una igualdad exacta declarada y falsa bloquea el paso a los jueces. Una expresión integrada en un ejercicio puede ser falsa a propósito. Se trata con cautela.
- El comprobador usa fracciones exactas, polinomios en x de grado máximo 12, una tabla limitada de unidades y recuento de átomos en fórmulas simples. No ejecuta el texto. Quedan fuera las reacciones iónicas complejas, las aproximaciones y las demostraciones generales. No garantiza que la fórmula elegida represente bien el fenómeno.
- Fernández-Huerta y Szigriszt son aproximaciones que estiman sílabas por grupos vocálicos. Los márgenes se comprueban con las coordenadas del texto extraíble del PDF. Las ilustraciones y el aspecto final requieren inspección visual.

## Banco de calibración y regresiones

Desde la raíz del proyecto con el entorno de Aula Clara activo y Poppler instalado, ejecuta las pruebas locales sin conexión a IA.

```bash
python scripts/calibrar.py --repeticiones 2
python scripts/calibrar.py --repeticiones 2 --comparar salida/calibracion.json --salida salida/cambio.json
python -m unittest discover -s tests -v
```

El primer comando prepara el informe que lee **Mis apuntes → Pruebas técnicas del sistema**. La aplicación oculta el ensayo si cambia la versión. El segundo compara caso por caso con el anterior y devuelve error si se pierde un acierto. Conserva resultados de configuraciones distintas en archivos diferentes. La integración continua ejecuta las pruebas locales y guarda el informe como artefacto.

El banco v1 contiene 100 controles y 300 mutaciones. Hay 50 casos conceptuales, 35 cálculos y 15 soluciones, 35 casos de pedagogía y 15 de accesibilidad, 50 curriculares, 25 copias literales y 25 paráfrasis y 50 páginas recortadas. Son variaciones programáticas de plantillas. El modo local cubre 213 casos y marca el resto sin evaluar. La geometría de página es una alerta en producción. Los ensayos técnicos no permiten estimar la aceptación de unidades completas.

Para calibrar un juez configurado, el siguiente ejemplo envía cinco casos de rigor dos veces a Ollama. Cambiar el proveedor puede enviar textos e imágenes a terceros y consumir cuota. Las API de pago necesitan además `--permitir-pago`. El límite es de casos, no de consultas ni de euros.

```bash
python scripts/calibrar.py --proveedor ollama --dimension Rigor --limite 5 --repeticiones 2 --autorizar-envio --salida salida/rigor.json
```

Con `--pares 1` en lugar de `--limite` se selecciona una actividad válida y una alterada de cada familia. Las nueve familias dan 18 casos en los siete jueces. Con `--pares 2` se añaden otras nueve parejas. El informe sintético guarda las evidencias del dictamen. Para comparar formalmente con `--comparar` usa bancos del mismo tamaño y con los mismos casos.

Al cambiar un prompt, un juez o un modelo, repite el mismo banco con los mismos filtros y número de repeticiones. Compara con el resultado archivado mediante `--comparar`. La primera lectura determina la matriz de confusión y todas las repeticiones determinan la estabilidad. La etiqueta de referencia no se incluye en el mensaje al juez. La detección se calcula sobre casos defectuosos, el rechazo incorrecto sobre controles válidos y los falsos aprobados sobre los casos aceptados. Un denominador vacío se indica con `null`. La detección por gravedad puede tener cobertura parcial. Consulta siempre los tamaños de las muestras.

### Crear un banco de referencia con especialistas

```bash
python scripts/calibrar.py --exportar salida/referencia.json
```

Se exportan rutas y huellas SHA-256 de los temas del catálogo. Ninguno se da por validado. El fichero de destino debe ser nuevo para proteger las etiquetas existentes. Tras una revisión experta, cambia `revisado` a `true` y rellena solo las dimensiones comprobadas, por ejemplo `"etiquetas": {"Rigor":"bien","Pedagogía":"alta"}`. Los valores admitidos son `bien`, `alta` y `critica`. Resuelve primero las discrepancias entre especialistas y conserva las etiquetas de referencia separadas de los ejemplos que uses para ajustar los prompts. Cada combinación de documento y dimensión es un caso. La prueba rechaza archivos modificados.

```bash
python scripts/calibrar.py --expertos salida/referencia.json --proveedor ollama --dimension Rigor --autorizar-envio --salida salida/experto.json
```

La dimensión visual de documentos completos requiere Quarto, LibreOffice y un modelo de visión. El juez de originalidad necesita muestras adecuadas; si no las hay, la dimensión queda como no comprobada y se avisa en la ficha y en la aprobación. Los temas reales y las pruebas sintéticas se evalúan por separado.

## Tarifas y privacidad

Los informes locales del apunte guardan proveedor, nombre del modelo cuando se conoce, ronda, rol, tamaño de la petición, número de imágenes y tokens comunicados por el servicio. La telemetría de consumo no guarda claves ni el texto del mensaje. Los informes del trabajo sí incluyen los datos del encargo, los dictámenes y los comentarios docentes. Revísalos antes de compartirlos.

Para estimar importes, crea `~/.config/aula-clara/tarifas.json` con las claves `proveedor/modelo` según el informe de consumo y los precios de entrada y salida en euros por millón de tokens. Este ejemplo usa importes ficticios.

```json
{"gemini/modelo-de-ejemplo": [1.0, 2.0]}
```

Se suma el coste de todas las consultas. Se divide entre las observaciones de los dictámenes finales de cada ronda, incluidas las repetidas. Si faltan tokens o tarifas para alguna consulta se muestra coste desconocido. Las cuotas de suscripción, descuentos, caché y precios especiales de imágenes pueden cambiar el coste real.

## Piloto con suscripciones del 17 de diciembre de 2026

Se probaron los siete jueces sobre pares de fragmentos sintéticos del banco v1. Se mantuvieron los siete umbrales y los vetos graves. En el primer intento ChatGPT interrumpió la respuesta y Claude Code terminó con error. No se asignó una nota a esas ejecuciones.

| Fase | Casos | Errores detectados | Controles válidos aceptados |
|---|---:|---:|---:|
| Codex inicial | 18 | 9/9 | 7/9 |
| Codex tras precisar el alcance de las tareas parciales | 36 | 18/18 | 17/18 |
| ChatGPT tras precisar el alcance | 18 | 9/9 | 8/9 |
| Codex tras ajustar accesibilidad | 4 | 2/2 | 2/2 |
| ChatGPT tras ajustar presentación | 4 | 2/2 | 2/2 |

El piloto inicial rechazó una consigna de fracciones y otra de clasificación de tarjetas. Se aclaró la diferencia entre una actividad introductoria y una unidad completa. En la segunda fase Codex aún exigía ver las tarjetas físicas y ChatGPT interpretó el espacio libre de una página legible como una omisión. Se acotaron los criterios de accesibilidad y presentación y se repitieron esas dimensiones con dos pares cada una.

Las dos ejecuciones generales de la segunda fase quedaron por debajo del objetivo del 95 % de especificidad. El último ajuste solo se comprobó en las dimensiones afectadas de cada motor. Las muestras se solapan y comparten plantillas. No deben sumarse como observaciones independientes ni usarse para estimar la calidad de apuntes completos. El historial de revisión docente sigue siendo la medida de producción.
