# Seguimiento de las mejoras de experiencia docente

Las notas de los jueces se explican como valoraciones de IA. Cada observación ofrece acceso al editor de apartados cuando hay texto guardado. El editor también permite acceder al texto completo. La búsqueda de temas filtra las propuestas del currículo y conserva el título editable.

La revisión de un apunte guardado permite elegir una cuenta para el texto y otra para las páginas. El formulario informa de los destinos y de que el coste previo es desconocido. Las opciones de recuperación se agrupan por intención. Los documentos pendientes se identifican como borradores y la aprobación recuerda comprobar contenido, soluciones, fuentes y páginas.

El detalle de fuentes distingue los sitios elegidos, páginas consultadas y sitios sin página consultada. Los textos explican el alcance de la comparación de originalidad. El progreso recibe cada dictamen de texto cuando termina, indica las esperas largas y usa el inicio de la operación para el tiempo transcurrido. La biblioteca ordena juntas las versiones relacionadas y señala la última.

En móvil se añade acceso a la acción principal con un resumen de título y curso. Los ajustes de concurrencia permanecen en una sección avanzada y se ha simplificado su lenguaje. La selección de modelos advierte que la lista no verifica precio ni capacidad de visión.

Las tarifas dependen del servicio y del uso. La aplicación no inventa una estimación previa cuando carece de datos. El editor por apartados conserva la sintaxis del documento y requiere revisión, y no sustituye un editor visual completo. La búsqueda de temario filtra el texto curricular disponible sin generar etiquetas abreviadas. Las versiones relacionadas se muestran juntas con su orden, sin convertir la biblioteca en carpetas.

La mejora de accesibilidad debe validarse con docentes y con tecnologías de apoyo. Las pruebas automatizadas no acreditan conformidad formal, comprensión ni calidad pedagógica. La generación de cada apunte sigue requiriendo revisión del docente.

## Pruebas de usuario masivas (18 de diciembre de 2026)

Nueve perfiles simulados recorrieron la aplicación con el banco aislado y
proveedores simulados. El listado consolidado, las capturas y el estado de cada
hallazgo están en [pruebas-usuario-masivas.md](pruebas-usuario-masivas.md) y
los informes por perfil en [simulaciones-2026-12-18/](simulaciones-2026-12-18/).
Se corrigieron, entre otros, la edición por secciones y el guardado sin
cambios, la aprobación de versiones anteriores, el recuento de calidad, el
aviso de repetición de controles, la búsqueda en la biblioteca y buena parte de
la accesibilidad móvil y del asistente de cuentas. También se cerró el
circuito de «Yo revisaré las páginas»: el docente registra su revisión de
páginas como control de Presentación y puede aprobar; si indica defectos, la
versión queda bloqueada. Cuando no hay fuentes adecuadas, Originalidad se
muestra como «No comprobada · No había fuentes adecuadas para comparar», sin
nota, y no impide completar el resto ni aprobar con aviso explícito. Se añadió
un presupuesto de alcance configurable, una pre-revisión separada con
hallazgos registrados, comprobaciones deterministas y un tope que impide que
las correcciones aumenten la carga. La primera ejecución real detectó dos
límites de ese diseño: la corrección de la pre-revisión puede invalidar el QMD
al perder una sección obligatoria y la guarda de carga puede bloquear una
corrección que aún cabría en el presupuesto; quedan registrados como UX-50 y
UX-51 y en la observación de 2026-12-19. Tras corregirlos y repetir tres veces
la creación, las tres siguen bloqueadas; aparecen UX-52 (el recorte puede bajar
de 5.000 palabras) y UX-53 (el QMD puede perder criterios tras rediseñar el
plan). Se decidió fijar el rango 5.000-6.000 (4.000-5.000 en Primaria), impedir
que las correcciones bajen del mínimo y validar los criterios del plan en cada
corrección con reintento; no se lanzaron más repeticiones a ciegas antes de
revisar el alcance del tema. El mínimo de 5.000 palabras queda como hipótesis y aviso, no como barrera; se añade la selección de criterios de la unidad y la trazabilidad del resto en la programación (UX-54). La primera unidad acotada (`6fcfb21c`, 5 criterios) funcionó en el flujo y la trazabilidad, pero los jueces suspendieron las cinco dimensiones; la guarda rechazó una corrección de +43 palabras (UX-55). La revisión posterior detectó falta de materiales verificables y de alternativas accesibles, términos sin definir, una ampliación dentro de una sesión completa y una afirmación jurídica poco matizada; se añaden versiones auditables y propuestas rechazadas (UX-56), materiales y reglas de contenido (UX-57, parcial). No se ha lanzado otra generación. Después se preparó un dossier de fuentes escritas y se lanzó una única prueba de flujo (`983185a5`): mejoró la percepción de materiales (los jueces ven A-E) y las notas finales (80/89/85/93/94), pero 1.1, 1.2 y 4.3 siguen sin cubrirse del todo y la pre-revisión no pudo aplicarse; se registra UX-58. Sin nuevas llamadas a modelos se ha abordado la arquitectura: presupuestos separados, selección de la mejor versión, agente de viabilidad y cobertura parcial, y margen del 3 % en UX-55; quedan pendientes las correcciones localizadas (UX-62), ya implementadas con protección de evidencias y reevaluación selectiva (probadas con modelo simulado). En la generación controlada del 2026-12-22 (`aae244d9`) la unidad de cuatro criterios llegó a jueces con los cuatro criterios en cobertura parcial, la selección conservó la mejor versión y solo Rigor quedó en 95/98; no hubo dictámenes reutilizados y no se aprobó. Después, UX-66 superó los cinco jueces de contenido en tres muestras (rango máximo 4 puntos); la presentación corregida está en `salida/ux66-presentacion/` y falta la revisión docente de páginas. La variabilidad de los jueces pasa a ser la prioridad P2 (UX-67). La presentación corregida ya está en la versión `19c68485`, pendiente de revisión docente; la primera parte de P2 (segunda lectura, arbitraje y coincidencia literal) está implementada y probada. La siguiente fase es medir estabilidad en otras asignaturas y etapas (spec 018, UX-68), sin generar documentos. Siguen pendientes el editor
visual, la URL estable por versión, la estimación previa de coste, los títulos
curriculares truncados y la validación con docentes y tecnologías de apoyo.
