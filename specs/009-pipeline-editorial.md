# Pipeline editorial de Aula Clara

Un tema nuevo generado desde Aula Clara pasa por recopilación de fuentes, diseño
didáctico, redacción y revisión. La aprobación corresponde al docente.

~~~mermaid
flowchart TD
    E[Encargo docente] --> B[Brain]
    B --> C[Collector]
    C --> A[Architect]
    A --> W[Writer]
    W --> V[Controles del QMD]
    V --> J[Seis jueces de contenido]
    J --> M[Quarto genera Word y PDF]
    M --> P[Juez de Presentación]
    P --> D[Revisión docente]
    V -->|Defectos| R[Brain consolida los hallazgos]
    J -->|Defectos| R
    P -->|Defectos| R
    R -->|Evidencia insuficiente| C
    R -->|Problema de diseño| A
    R -->|Texto o estructura del QMD| W
    R -->|Presupuesto agotado o defecto persistente| H[Corrección docente]
~~~

| Componente | Entrada y resultado |
|---|---|
| Brain | Coordina etapas, registra consumo, asigna correcciones y decide el estado del trabajo. Las transiciones se ejecutan en Python. |
| Collector | Conserva el extracto curricular, su referencia, los códigos admitidos y los fragmentos de sitios seleccionados. Registra las carencias de la búsqueda y separa las muestras reservadas para originalidad. |
| Architect | Usa el encargo y el dossier para proponer objetivos y una secuencia por sesiones. Cada actividad declara el apoyo, la evidencia y sus vínculos curriculares. El programa comprueba la estructura, el orden, la cobertura de sesiones y los códigos. |
| Writer | Redacta el QMD con el plan, la guía editorial y el currículo. En las rondas de corrección recibe el borrador anterior y un solo conjunto de hallazgos. |
| Validadores y maquetación | Comprueban el QMD antes de la revisión. Quarto genera Word y PDF después de superar la revisión de contenido. Se comprueba la integridad de ambos archivos. |
| Jueces | Cada rúbrica evalúa la misma versión del QMD con su contexto específico. Presentación inspecciona el Word y el PDF generados. |

Antes del panel se ejecuta una pre-revisión separada con `prompts/control.md`, se aplica el presupuesto de alcance configurable y se registran las comprobaciones deterministas; las correcciones no pueden aumentar la carga ([013-control-previo-y-alcance.md](013-control-previo-y-alcance.md)). Currículo, Rigor, Pedagogía, Originalidad, Accesibilidad y Evaluación se ejecutan
con un máximo de tres jueces simultáneos. Cada juez conserva su configuración
de proveedor, segunda opinión y arbitraje. Los resultados se registran en el
orden de las rúbricas. La revisión de originalidad se limita a las muestras
disponibles. Si no hay fuentes adecuadas para comparar, se registra como
«No comprobada · No había fuentes adecuadas para comparar», sin nota ni
«Superado», y se avisa; el resto de controles continúa
([012-originalidad-no-comprobada.md](012-originalidad-no-comprobada.md)). Si
falta la revisión visual o algún otro control, el trabajo queda en borrador
siempre que los controles ejecutados hayan pasado.

## Correcciones

| Hallazgo | Ruta |
|---|---|
| Currículo o Pedagogía identifica un defecto concreto | Architect revisa la secuencia y Writer aplica el plan actualizado. |
| Rigor señala una carencia de fuentes | Collector repite la búsqueda con el hallazgo en los sitios autorizados. Architect y Writer reciben el dossier actualizado. Si la búsqueda carece de resultados nuevos, queda registrado. |
| Error de redacción, comprobación local o defecto en otra dimensión de contenido | Writer corrige el QMD. |
| Presentación detecta un defecto | Writer puede ajustar la estructura del QMD. Brain vuelve a generar los documentos y se inspeccionan de nuevo. Los defectos persistentes de la plantilla se derivan a revisión humana. |

Para las correcciones localizadas, Writer devuelve solo pares de fragmento
original y reemplazo. Brain exige que cada original aparezca exactamente una
vez y que los cambios sean disjuntos. Aplica todos los cambios al mismo borrador
y conserva el resto. Si cambian las fuentes o el plan, si todavía falta un
borrador utilizable o si los fragmentos se rechazan, Writer entrega el documento
completo. Un intento por fragmentos fallido y su corrección completa cuentan
como una sola ronda, con ambas consultas registradas.

Brain admite hasta tres correcciones automáticas tras la primera redacción.
Un hallazgo concreto repetido puede detener el ciclo a partir de la segunda
corrección. Cada nueva versión repite los controles completos para detectar
regresiones. El estado «Pendiente de tu aprobación» exige que la versión final
supere los controles aplicables: las seis dimensiones de contenido —con
Originalidad revisada o marcada como no comprobada— y la Presentación. Si
Originalidad está no comprobada, la aprobación muestra el aviso y exige
reconocerlo; no se exige muestras en ese caso. Solo la última versión de cada
trabajo puede aprobarse. La edición manual rechaza
guardar sin cambios y conserva las marcas de imágenes, enlaces y código.
Los criterios de interfaz y versionado están en
[010-experiencia-docente.md](010-experiencia-docente.md). Cuando el docente
revisa las páginas, su revisión se registra como control de Presentación y
completa los siete controles para poder aprobar
([011-revision-paginas.md](011-revision-paginas.md)).

### Recuperación y detección de repeticiones

La ficha obtiene los objetivos de la trazabilidad si falta la lista separada.
El programa acepta los tres apoyos de aprendizaje en un mapa o en una lista
de mapas sin campos repetidos. Si faltan apoyos, pide una vez por trabajo
una descripción de los que ya aparecen en el cuerpo. Registra esa consulta
como «Completar apoyos» dentro de la ronda actual y vuelve a validar la ficha.
No inventa valores para completar campos vacíos.

El ciclo termina si se repiten el candidato, el plan, las referencias y las
correcciones, o tras tres diagnósticos locales consecutivos idénticos.
Un intento posterior que no llega a producir un QMD deja disponible el último
borrador compuesto, con su plan y sus observaciones. El historial conserva
también los fallos posteriores.

Cada redacción automática guarda la última respuesta en respuesta.txt antes
de componerla. El archivo se ofrece como texto sin validar y nunca se publica
directamente. Al continuar un bloqueo se crea una versión nueva a partir
del QMD o, si falta, del texto sin validar. En trabajos antiguos que solo tienen
plan se reutiliza el diseño y se solicita otra redacción. Sigue siendo necesario
superar los controles habituales para la aprobación.

## Artefactos y coste

Cada trabajo automático conserva el encargo, el dossier y el plan en archivos
JSON dentro de su carpeta bajo salida/aula/. Si cambia el dossier o el plan se
guarda un nuevo JSON con el número de ronda. El informe conserva el dictamen
vigente y el historial de correcciones asignadas. Word y PDF se derivan del QMD.

Architect usa la misma cuenta que Writer y se registra como «Diseño didáctico».
Añade una consulta al inicio y otra cuando se revisa el plan. El bloqueo de
pago se aplica a ambas fases. La concurrencia reduce la espera cuando el
proveedor admite solicitudes simultáneas.

La importación manual, el catálogo y la revisión de un texto guardado empiezan
por la validación del QMD. El diseño automático se aplica a los temas nuevos
redactados desde la aplicación.

## Comprobación antes de entregar

Writer revisa el borrador en la misma consulta y devuelve el QMD corregido.
Comprueba que se puede seguir la trazabilidad hasta las actividades, resuelve
la autoevaluación antes de cotejar las soluciones y verifica los apoyos y la
estructura. En cada corrección vuelve a comprobar las secciones relacionadas.
Writer entrega la autoevaluación en una lista YAML de 8 a 12 pares. Cada
par tiene un identificador, un enunciado y una solución razonada. Si se
corrige un par en el borrador, se conserva su identificador.

Aula Clara comprueba que los identificadores sean únicos y que cada par
esté completo. Monta las secciones «Autoevaluación» y «Soluciones» en el QMD
a partir de la misma lista, por lo que comparten orden y numeración. Se
conservan las fórmulas, los apartados de una pregunta y las líneas de
comprobación. El QMD publicado sigue disponible para editar y exportar.
Si un borrador omite ambas secciones y el resto de la estructura pasa los
controles, Brain pide únicamente los pares pendientes. El programa monta
las secciones y conserva el cuerpo redactado antes de la revisión completa.
Las respuestas anteriores con las secciones ya numeradas se pueden seguir
importando. Los jueces revisan el documento montado y comprueban que cada
solución responde a su pregunta.

Para medir el efecto de un cambio de prompt, compara la tasa de aprobación
en la primera ronda con los mismos encargos, proveedores y rúbricas. Registra
también los hallazgos por dimensión y el coste por trabajo. Las revisiones
docentes independientes ayudan a comprobar si la mejora se refleja en el aula.

## Trabajo determinista antes de consultar al modelo

- Writer escribe cada objetivo una vez en la trazabilidad. El programa
  genera la lista de objetivos en el mismo orden. Si recibe una ficha antigua
  con ambas listas, sigue exigiendo que coincidan.
- En la redacción automática se retira la envoltura Markdown del QMD.
  Si hay de 8 a 12 preguntas y otras tantas soluciones, se puede reparar
  una sola etiqueta repetida junto a la original cuando todos los demás
  números son correctos. Se conserva el orden y el texto de cada entrada.
  Evaluación sigue comprobando la correspondencia de las respuestas.
- Ante un desacuerdo con arbitraje activado, un hallazgo alto o crítico
  de cualquiera de las dos lecturas tiene veto vinculante. Se conservan
  ambas lecturas y se omite la consulta al árbitro en ese caso.
- Los jueces reciben el contrato y el documento como prefijo común antes
  del contexto y la rúbrica. La reutilización de ese prefijo depende del
  proveedor. Cada juez sigue emitiendo su propio dictamen.

## Tiempo y consumo

Al iniciar un trabajo, Aula Clara comprueba las rutas y las huellas SHA-256
de las fuentes locales si ya existe un índice. Cuando cambian, descarta el
índice y lo reconstruye en la siguiente consulta. Los controles de coincidencia
literal y similitud comparten la tokenización de cada muestra y del tema.

Brain conserva los dictámenes de contenido en memoria durante un trabajo.
Reutiliza una lectura cuando el QMD y el contexto de ese juez coinciden
exactamente con los de una ronda anterior. Esto incluye sus muestras o
referencias cuando las utiliza. El informe indica de qué ronda procede el
resultado, también cuando el dictamen fue desfavorable. Cada QMD distinto de
los ya evaluados pasa por todos los jueces. Cada trabajo nuevo empieza sin
resultados previos.

Para preparar la revisión visual se generan las imágenes del PDF mientras
LibreOffice convierte el Word. El juez recibe las mismas páginas en el mismo
orden. El ahorro de inferencia depende de cuántas lecturas sean idénticas.
Para medir el tiempo, registra por trabajo la duración, las consultas y la
proporción de temas aprobados en primera ronda con una configuración fija.

## Verificación

Las pruebas de integración simulan un rechazo de Pedagogía y comprueban que
se revisa el plan antes de corregir. También cubren la ejecución concurrente,
el registro de consumo, la separación de muestras y el límite de rondas.
El banco de calibración sirve para ensayar controles. La aceptación de
unidades completas se mide con revisiones docentes independientes según
[CALIDAD.md](../CALIDAD.md).

## Opciones de rendimiento y comparación

- Antes de consultar a los jueces, comprueba los códigos previstos por
  Architect frente a los declarados en la ficha. También verifica que las
  referencias explícitas #act-… señalen encabezados existentes y únicos.
  Las referencias históricas en prosa siguen pasando por la revisión de
  currículo. Estos controles comprueban la estructura. Los jueces valoran la
  evidencia de aprendizaje.
- Presentación conserva en memoria los dictámenes de los lotes durante el
  trabajo. Reutiliza un lote si coinciden el proveedor, la posición, los
  nombres de página y los bytes de todas las imágenes. El informe indica la
  ronda de la que procede.
- La comparación de Originalidad es opcional. Envía al proveedor principal
  el cuerpo, los campos de atribución y las mismas muestras. Guarda el
  dictamen experimental, el tamaño de ambas entradas y la coincidencia del
  resultado. La lectura completa sigue determinando la aprobación. La prueba
  añade una consulta por versión que se evalúe con evidencia de contraste.
- En «Rendimiento de la revisión» se puede probar con uno, dos o tres jueces
  simultáneos. El límite general acota el número total. Los límites por
  proveedor también se aplican a las segundas lecturas y a los arbitrajes.
  La aplicación conserva tres como valor general inicial.

El informe registra tiempo total y por etapa, consultas y tokens comunicados
por rol, bloqueos y aprobación en primera ronda. Los tiempos de etapa miden
tiempo transcurrido. Los tiempos de consultas simultáneas pueden solaparse.

Para comparar, reúne los informes de dos lotes con los mismos encargos,
fuentes, cuentas y modelos en dos carpetas. Usa un informe por encargo y
cambia una sola opción entre lotes.

~~~bash
python3 scripts/comparar_pipeline.py lote-base lote-prueba
~~~

El resumen muestra la mediana de la diferencia de tiempo por encargo,
las consultas, los tokens comunicados, las primeras aprobaciones y las
discrepancias de Originalidad. Si faltan tarifas, el coste queda sin estimar.
La coincidencia entre dictámenes es una medida de acuerdo entre modelos.
La revisión docente independiente permite medir la calidad del resultado.
