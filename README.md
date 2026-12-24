# Aula Clara · Primaria, ESO y Bachillerato

Una fuente QMD por documento. El catálogo inicial reúne 140 temas, 140
cuadernos, 140 solucionarios y 96 figuras de Matemáticas, Física y Química
y Biología y Geología. Se puede publicar sin centro o con los perfiles
de San Gabriel e IES La Fortuna.

## Generación y revisión de temas

Al generar un tema nuevo, Aula Clara reúne el currículo y las fuentes elegidas,
planifica la secuencia didáctica y redacta el QMD. Seis jueces revisan el
contenido en paralelo y Presentación inspecciona Word y PDF después de
generarlos. El docente decide la aprobación final. Consulta el
[diseño del pipeline editorial](specs/009-pipeline-editorial.md) y cómo
[interpretar los controles](CALIDAD.md).

## Catálogo curricular de Madrid

Elige una etapa, una asignatura y un curso. «Del catálogo» muestra los apuntes
ya preparados. En «Nuevo con IA», abre **Elegir del temario** para elegir una
unidad o un contenido del currículo local. Puedes adaptar el título o escribir
uno propio. El listado extrae propuestas de los encabezados y viñetas del currículo,
sin consultas a la IA. La lista es orientativa y el encargo incluye el currículo
del grupo completo.
Los 140 temas de ciencias y matemáticas siguen disponibles. Las combinaciones
añadidas parten de los extractos curriculares del BOCM o del BOE. Primaria usa
el ciclo correspondiente. Para las optativas que concreta el centro, pega
los criterios de su programación antes de redactar.

Las referencias se registran por materia y curso en
[`curriculo/catalogo-cam.json`](curriculo/catalogo-cam.json). El fichero
[`curriculo/curriculos-cam.json`](curriculo/curriculos-cam.json) contiene
extractos de criterios y contenidos. Estas fichas apoyan la redacción.
Consulta la disposición enlazada para comprobar la oferta de tu centro y
la redacción oficial de los anexos.

## Búsqueda en sitios recomendados

Activa **Limitar la búsqueda a sitios recomendados** y marca los sitios que
quieras combinar. Aula Clara selecciona páginas por materia, etapa y tema
de [`fuentes/recomendadas.json`](fuentes/recomendadas.json). No sigue enlaces
ni redirecciones. Si no marcas sitios o no hay páginas disponibles para
esa materia, conserva el currículo como referencia y lo indica en el informe.
Si no hay fuentes adecuadas para comparar, Originalidad queda como **«No
comprobada · No había fuentes adecuadas para comparar»**: no se le asigna nota
ni se marca como superada, el resto de jueces continúa y la versión puede
revisarse y aprobarse con ese aviso si los demás controles están superados.

La búsqueda se resuelve antes de llamar a la IA. Aula Clara selecciona por
curso y tema en el registro y en los `MANIFIESTO.csv` de Cedec/Proyecto EDIA,
FiQuiPedia, FisQuiWeb y Tiende a infinito. Usa primero la copia descargada que identifica el
manifiesto. Si falta, consulta su URL registrada. Al modelo le llegan hasta
tres fragmentos breves. En el caso de BioGeosfera y Tiende a infinito, los
fragmentos se reservan para contrastar la originalidad.

Las fichas antiguas de Recursostic se cubren con los materiales de ED@D
publicados por Red Descartes. El IES Palomeras-Vallecas y Science Bits
figuran en **Fuentes para consultar manualmente**. Aula Clara no envía al
modelo los archivos de terceros del blog ni los fascículos de acceso privado.

El informe incluye las páginas utilizadas. El selector ofrece Cedec / INTEF,
EducaMadrid, Marea Verde, FisiQuímicamente, Red Descartes, el IGN, el INE, el
Instituto Cervantes, el Banco de España, NASA Ciencia y el Museo Reina Sofía.
El selector agrupa los bancos y materiales docentes. Incluye
[REA Andalucía](https://edea.juntadeandalucia.es/utilidadesbr/banco?from_gateway=true),
[Procomún](https://procomun.intef.es/), el banco de
[situaciones de aprendizaje de Canarias](https://www3.gobiernodecanarias.org/medusa/ecoescuela/sa/)
y [Código Escuela 4.0 de EducaMadrid](https://mediateca.educa.madrid.org/centro/ce40.madrid).
El enlace de un banco sirve para explorarlo en el navegador. La consulta
automática usa únicamente los recursos concretos registrados.
Cada sitio aporta páginas concretas de apoyo. Para ampliar la cobertura,
añade al registro páginas que hayas revisado y clasifícalas por etapa y materia.
Los motores con herramientas
de navegación propias o los chats abiertos en otra pestaña quedan fuera de
este modo.

## Aula Clara · Preparar, revisar y descargar

En este equipo ejecuta **[Abrir Aula Clara.sh](Abrir%20Aula%20Clara.sh)**.
También puedes iniciar `python3 scripts/aula.py` desde la carpeta del proyecto.
Se abrirá [Aula Clara](http://127.0.0.1:8741) en el navegador. Mantén abierto
el proceso mientras trabajas. Ctrl+C cierra el servicio. Para instalarlo en
otro equipo Linux necesitas Python 3.10+, PyYAML, Quarto con Typst y Poppler.
La revisión visual completa necesita también LibreOffice Writer. Para instalar
las dependencias de Python, incluida la verificación de identidad de ChatGPT,
ejecuta desde el repositorio en Linux

```sh
python3 -m venv .venv/asistente
.venv/asistente/bin/python -m pip install -r requirements.txt
bash "Abrir Aula Clara.sh"
```

1. **Del catálogo** prepara una copia de un tema. Elige la asignatura, el curso,
   el tema y el membrete. La opción local funciona sin conexión y permite
   descargar borradores. Comprueba la estructura y las coincidencias literales
   con los textos disponibles en `extraccion/crudo/`. Para revisar la copia con IA,
   pulsa **Activar los siete controles con IA**. Para una redacción nueva sobre la
   misma unidad, pulsa **Crear un apunte nuevo con IA sobre este tema**.
2. **Nuevo con IA** permite indicar título, sesiones y apoyos. Antes de empezar
   comprueba qué cuenta vas a usar. Los proveedores elegidos pueden recibir el contenido,
   el currículo, las instrucciones, hasta seis fragmentos de 70 palabras de
   fuentes afines y las imágenes de las páginas. Usa solo materiales que
   puedas enviar al proveedor y evita datos personales. Cada consulta puede
   consumir cuota. El proceso puede durar varios minutos.
3. **Revisar** empieza con **Qué hacer ahora**, que indica el siguiente paso.
   Debajo están los siete controles. Haz clic en cada uno
   para ver evidencias y propuestas. Los redactores automáticos admiten hasta tres
   rondas de corrección automática. Los temas existentes y las ediciones
   requieren tus propias correcciones. Al editar se crea otra versión.
4. **En curso** indica cuántos trabajos se están preparando o esperan turno.
   Si hay uno, pulsa el indicador para abrirlo. También puedes elegir
   **En curso y en espera** en el filtro de **Mis apuntes**.
5. **Mis apuntes** permite buscar por título, asignatura o curso y filtrar por
   estado. Puedes volver a un trabajo con los botones del navegador o recargar
   su página sin iniciar otra generación. Desde cada versión puedes abrir el
   informe JSON y descargar Word, PDF y QMD. Abre un trabajo con texto guardado
   y pulsa **Pasar los siete controles con IA** (o **Repetir los siete controles**
   si ya los tiene). Elige la cuenta de texto y la de páginas —o **Yo revisaré
   las páginas**— y confirma con **Iniciar los siete controles**. Se revisa una
   copia del texto exacto, conservando las fuentes permitidas. Se vuelven a
   generar Word y PDF si el texto supera los controles previos.
   Para ver las figuras del QMD fuera de la aplicación copia
   también su carpeta `figuras/`. Antes de aprobar, lee las soluciones y
   abre ambos documentos. Los archivos aprobados permanecen en el equipo.
6. Si eliges **Yo revisaré las páginas**, la versión queda en «Borrador
   disponible» con las seis revisiones de texto. Abre Word y PDF, revisa las
   páginas y pulsa **Registrar mi revisión de páginas** en la ficha: tu
   revisión cuenta como control de Presentación (el séptimo). Si indicas que
   la presentación está correcta, la versión pasa a «Pendiente de tu
   aprobación» y puedes aprobarla; si indicas defectos, queda bloqueada para
   que los corrijas en una versión nueva. La revisión docente de páginas se
   guarda con fecha y no es una valoración de IA.

El servicio escucha únicamente en 127.0.0.1. Usa un equipo de confianza.
Los trabajos y sus informes persisten en `salida/aula/<id>/`, fuera de Git.
Los identificadores corresponden a versiones, no a cuentas de usuario.
Solo se procesa un encargo a la vez. Si se interrumpe, podrás volver a
configurarlo desde el historial.

### Mis cuentas y protección de costes

1. La primera vez, elige una cuenta en la bienvenida. Puedes volver desde
   **Mis cuentas**, que muestra primero lo que ya tienes conectado. ChatGPT no
   requiere instalar nada. Claude y las cuentas de **Ver más opciones** necesitan
   su programa oficial: Aula Clara lo instala si lo confirmas. Inicia sesión en la
   página del proveedor, vuelve a Aula Clara y pulsa **Comprobar mi sesión** si
   hace falta. Si la cuenta ya está conectada, pulsa **Usar**. El navegador recordará
   tu elección. Para empezar con el catálogo elige **Continuar sin IA**.
2. En **Nuevo con IA**, indica el tema y el curso. Comprueba qué cuenta
   aparece para redactar y revisar. Puedes elegir una distinta para cada tarea.
3. Pulsa **Redactar y revisar**. Aula Clara solicita el texto, realiza las
   siete revisiones, pide correcciones si hacen falta y prepara los archivos.
   Cuando termine, abre los documentos y revisa el resultado antes de aprobar.

**Configuración de cada opción**

- **Claude Code y Codex**. El equipo debe tener instalado el programa oficial
  y el docente debe haber iniciado sesión en él con su plan. Aula Clara
  comprueba el estado antes de cada consulta. No guarda las credenciales de
  esos programas. Si detecta una clave de API o no puede confirmar la sesión,
  detiene el trabajo. En equipos compartidos utiliza un usuario del sistema
  distinto por docente.
- **Google y Grok**. Se usan Google Antigravity y Grok Build respectivamente.
  La cuenta debe tener acceso al programa correspondiente. Compruébalo con
  el responsable del centro si tu cuenta educativa solo da acceso a Gemini.
  Estos dos conectores y DeepSeek sirven para redactar y hacer seis revisiones
  de texto. En «¿Quién comprobará las páginas de Word y PDF?» elige otra
  cuenta que admita imágenes para completar la séptima. Si revisas las
  páginas tú, registra tu revisión de páginas en la ficha para completar el
  séptimo control y poder aprobar.
- **Pagos bloqueados y API configurada**. Mientras **Bloquear los servicios de
  pago** esté marcado, las claves de API de pago configuradas no aparecen en
  los selectores. El bloque «Tienes una clave de pago guardada, pero bloqueada» explica
  cuáles son y permite autorizarlas y seleccionarlas con un clic; también puedes
  desmarcar la casilla. Al iniciar cada trabajo el bloqueo se reactiva. Los
  servicios de solo texto, como DeepSeek, no se ofrecen para comprobar las
  páginas: el selector de páginas solo muestra cuentas que pueden leer
  imágenes.
- **Gemini Educación o Claude web**. El acceso al chat se ofrece por separado.
  En «Nuevo con IA», elige «Prefiero usar Gemini o Claude manualmente».
  Sigue los tres pasos para enviar el mensaje y traer la respuesta. Esta
  opción requiere intervención del docente en cada redacción.
- **ChatGPT**. Pulsa «Mis cuentas» y «Continuar con ChatGPT». Autoriza el uso
  del plan, vuelve a la pestaña original y elige ChatGPT para redactar o revisar.
  Se usa el primer modelo visible del plan. La disponibilidad depende de los
  permisos de la cuenta. La sesión se guarda en
  `~/.config/aula-clara/cuenta.json` con permisos 0600. Usa «Desconectar
  ChatGPT» al terminar en un ordenador compartido. Si la revocación remota
  falla, revisa las conexiones desde tu cuenta. Solo hay una sesión a la vez.
- **Ollama**. El responsable del equipo debe instalar y arrancar Ollama en
  127.0.0.1, puerto 11434, descargar un modelo local y definir
  `AULA_OLLAMA_MODEL` con su nombre exacto antes de abrir la aplicación.
  Para la revisión completa el modelo debe admitir imágenes y suficiente
  contexto para el tema y los lotes de páginas.
- **Claves de API**. En **Mis cuentas → Tengo una clave de acceso (API)**,
  elige el proveedor, pega la clave y pulsa **Comprobar la clave**.
  Filtra los modelos por nombre, elige uno de conversación y pulsa
  **Guardar en este equipo**. Para cambiarlo, abre el servicio en **Mis cuentas**
  y pulsa **Cambiar modelo con la clave guardada**. El servidor local consulta
  el catálogo del proveedor sin devolver la clave al navegador.
  El catálogo no garantiza saldo ni capacidad de lectura de imágenes.
  Tras cada envío se bloquean los pagos de nuevo. La clave permanece guardada.
  Para usarla en otro apunte, pulsa **Permitir cargos y usar…** o desmarca
  **Bloquear los servicios de pago** y elige el proveedor. Antes de empezar,
  comprueba en el resumen qué modelos de pago has seleccionado. Para retirar
  la clave, vuelve al mismo proveedor y pulsa **Eliminar la clave guardada**. Revócala además en su web si procede.

La API de OpenAI permite elegir modelos GPT y Codex disponibles para la clave.
También puedes utilizar Anthropic, Google Gemini, xAI, DeepSeek, Mistral,
Groq, OpenRouter, Moonshot, Z.ai, Fireworks AI y Together AI. Los destinos
se definen en `scripts/motores.py`. Las claves quedan en
`~/.config/aula-clara/motores.json` sin cifrar, con permisos 0600. Se admiten
también variables como `GEMINI_API_KEY` y `AULA_GEMINI_MODEL`. La configuración
guardada desde el asistente tiene prioridad sobre las variables del entorno.

La instalación de clientes requiere Linux, Bash, curl y conexión a internet.
Se ejecuta con el usuario actual y puede modificar su entorno. Se verifica
la huella SHA-256 de los instaladores oficiales en `scripts/clientes.py`.
Si un proveedor cambia su instalador, el asistente detiene la descarga antes
de ejecutarla. El responsable técnico debe revisar el cambio y actualizar
la huella o instalar el programa oficial por separado. El inicio de sesión,
cambio de cuenta y cierre de sesión de los programas se realizan con el
proveedor. El asistente no recibe las contraseñas.

La protección de costes excluye las API institucionales por defecto. Desmárcala
solo si puedes autorizar cargos. Se reactiva al crear cada trabajo. Las cuotas,
créditos y posibles recargas de tu plan se gestionan en el proveedor. En un flujo
mixto, el revisor recibe el documento y el redactor automático puede recibir
hallazgos de la revisión. Si un servicio falla, el proceso se detiene.

### Qué significan los resultados

En **Mis apuntes** puedes consultar la calidad observada y las pruebas técnicas.
La [guía de calidad](CALIDAD.md) explica cómo registrar correcciones docentes,
repartir la revisión entre varias cuentas, calibrar los jueces y medir el consumo.

Seis revisiones de texto comprueban currículo,
rigor, pedagogía, originalidad, accesibilidad y evaluación. El séptimo juez
inspecciona imágenes de las páginas del PDF y de la impresión del Word con
LibreOffice en lotes de seis. La puntuación visual queda limitada por el peor lote y los defectos acumulados.
La visualización de Word puede cambiar según las fuentes del equipo.

El séptimo control (Presentación) puede ser automático, con una cuenta que lea
imágenes, o una revisión docente de páginas registrada desde la ficha. En este
segundo caso la ficha muestra «Revisión docente» en Presentación, sin nota de
IA; esa revisión se guarda una vez por versión, con su fecha y observaciones.
Si indicas defectos, la versión queda bloqueada y no se puede aprobar; corregir
el texto crea una versión nueva que necesita otra revisión de páginas o la
revisión automática.

### Antes de los jueces: alcance, pre-revisión y comprobaciones

El diseño y la redacción reciben un **presupuesto de alcance** configurable en
[`config/limites.json`](config/limites.json): por defecto 7 actividades y entre
5.000 y 6.000 palabras (6 actividades y entre 4.000 y 5.000 en Primaria),
además de 55 minutos por sesión. Se puede ajustar por etapa, asignatura y
grupo; el orden es por defecto → etapa → asignatura → grupo. Los valores
iniciales están en el rango de 6-7 actividades y 5.000-6.000 palabras y se
irán ajustando con pruebas por etapa y asignatura. El máximo es un techo; el
mínimo de palabras es una **hipótesis y un aviso**, no una barrera: la longitud
debe depender del contenido, la edad y el uso previsto, y no se fuerza a
alcanzar una cifra a costa de claridad o carga de lectura. Si un borrador queda
por debajo, se avisa y se observa. Las claves de
`por_asignatura` usan el identificador de la materia (por ejemplo,
`fisica-quimica`) y las de `por_grupo`, el grupo completo (`fisica-quimica/3eso`).
El plan debe declarar `minutos` por actividad y no superar el tiempo de la
sesión. La carga se mide sobre el cuerpo del QMD (sin la ficha YAML), sus
anclas `#act-...` y los pasos del plan.

La unidad puede indicar en **Personalizar el apunte → Criterios de evaluación** (o en `criterios` de la
petición) qué códigos va a trabajar y evaluar; el plan y la ficha deben usar
exactamente esos. El resto no se pierde: la ficha y `programacion-criterios.json`
muestran los criterios de la unidad y los que quedan para otras unidades de la
programación ([014](specs/014-criterios-unidad.md)).

En una redacción automática, antes de los jueces se hace una **pre-revisión**
separada con [prompts/control.md](prompts/control.md) y las rúbricas de
contenido. No asigna notas: devuelve hallazgos concretos. Sus hallazgos y su
estado quedan registrados en el informe y en la ficha; si hay alguno, el
redactor corrige una vez y después los jueces evalúan la versión corregida de
forma independiente. La pre-revisión no se ejecuta al revisar un guardado (no
hay redactor) ni en el comando individual `redactar`, que mantiene su revisor
propio.

Las correcciones pueden aumentar hasta un 3 % de palabras sin superar el máximo
(UX-55 revisada); actividades y pasos del plan no crecen. Si se incumple, se
reintenta una vez con un objetivo explícito de recorte o fusión; si vuelve a
incumplirse, no se aplica y se conserva la versión previa con el motivo. El
mínimo de palabras no bloquea una reducción ni obliga a crecer: queda como
aviso. Las propuestas rechazadas se guardan con su motivo en
`versiones/rechazos/` para poder revisarlas.

Los presupuestos de formato, extensión y calidad son independientes; las
correcciones de presupuesto no consumen rondas de jueces. Los jueces pueden
pedir correcciones localizadas por fragmentos (`operacion`, `objetivo`,
`preservar`): Python aplica solo ese fragmento, protege criterios, actividades y
autoevaluación, y reevalúa únicamente las dimensiones afectadas; las demás
reutilizan su dictamen. El pipeline guarda la
mejor versión evaluada y, si una corrección empeora el resultado, la conserva
como principal. Antes del redactor, un agente de viabilidad construye la matriz
criterio → contenido → fuente → actividad → producto → instrumento → tiempo y
declara qué criterios se evalúan, cuáles se trabajan parcialmente y cuáles
quedan pendientes. Véase [016-arquitectura-pipeline.md](specs/016-arquitectura-pipeline.md).

Cada creación guarda además `versiones/inicial.qmd` (primera versión completa,
antes de la pre-revisión), las versiones aceptadas y un
`versiones/registro.jsonl`, de modo que el recorte y las propuestas rechazadas
se puedan auditar aunque no lleguen a los jueces.

La unidad puede declarar **Materiales que usarás en clase** (enlaces, fragmentos,
descripciones, procedencia y alternativas accesibles). Si no se aportan, el
prompt no permite pedir observar imágenes o sonidos ni describirlos como vistos:
se trabaja con fuentes textuales verificables o se declara la limitación. Los
prompts incluyen también reglas sobre términos definidos antes de usarlos,
ampliaciones de tiempo fuera de una sesión ya completa y afirmaciones sobre
citas, licencias y derechos de autor. Si una corrección pierde una sección obligatoria
(por ejemplo, «Para ampliar»), no compone o no conserva los criterios del plan
vigente, se reintenta una corrección completa que conserve «Ficha de la
unidad», «¿Qué vas a aprender?», «¿Qué necesitas recordar?», «Resumen visual»,
«Autoevaluación», «Soluciones» y «Para ampliar», y que actualice
`criterios_evaluacion` y `trazabilidad` conforme al plan. Así no se satisface a
un juez empeorando la carga que verá otro. El presupuesto excedido en una
redacción automática se devuelve al redactor antes de los jueces; en una
revisión de un guardado se señala como aviso.

La ficha muestra las **comprobaciones deterministas**: qué se ha verificado
(estructura, criterios y referencias internas, autoevaluación, cálculos, carga,
tiempos si el plan los declara, fuentes disponibles) y qué queda pendiente de
valoración (evidencia curricular, rigor y solucionario, carga cognitiva,
accesibilidad, evaluación, originalidad y presentación visual). No sustituyen
a los jueces: delimitan lo que estos deben valorar.

Solo puede aprobarse la última versión de cada trabajo. La ficha indica
«Versión N de M»; las versiones anteriores se conservan, se marcan como tales
en **Mis apuntes** y no ofrecen el botón de aprobación. **Archivar este
apunte** lo quita de la lista con todas sus versiones, sin borrar nada; se
recupera desde el filtro **Archivados**. Editar el texto o
cambiar la configuración crea una versión nueva enlazada; guardar sin cambios
no se permite y cerrar el editor con cambios sin guardar pide confirmación.
En el editor, **¿Qué significan los símbolos del texto?** explica los que
aparecen en el apartado abierto.
«Reintentar» o «Volver a configurar» también crea una versión nueva, no un
trabajo suelto. En **Calidad de los apuntes** se cuenta la primera versión de
cada trabajo que se aprueba o recibe una revisión docente; las revisiones
posteriores no se suman. El diálogo de revisión indica si la versión cuenta,
si la evaluación es independiente y, en una versión ya aprobada, que un error
importante retira la aprobación.

Los umbrales de la [especificación](specs/004-aula.md) son provisionales.
Una incidencia alta o crítica bloquea la aprobación. Si falta algún control
distinto de Originalidad, la versión queda pendiente. La comparación literal
busca tramos de diez palabras en el corpus local. El juez semántico solo
compara una selección de fragmentos por vocabulario compartido. Estas
comprobaciones no certifican originalidad ni sustituyen el criterio docente.

Cuando no hay fuentes adecuadas para comparar (por ejemplo, una búsqueda
limitada a sitios recomendados sin páginas para ese curso), Originalidad no se
envía a ningún juez: la ficha y la biblioteca muestran **«No comprobada · No
había fuentes adecuadas para comparar»**, sin nota y sin «Superado». El aviso
se conserva en el informe y en la versión. El resto de jueces continúa y la
versión puede llegar a «Pendiente de tu aprobación» si los demás controles se
superan; el diálogo de aprobación muestra el aviso, exige marcar que se ha
leído y deja claro que la aprobación no certifica la originalidad. No se
recurre a muestras del corpus local poco relacionadas para simular esa
comprobación: las muestras locales solo se usan en el modo sin limitación de
sitios. Si se repite la revisión con fuentes adecuadas, Originalidad se vuelve
a evaluar con normalidad.

La interfaz adapta con HTML y CSS locales los patrones de formularios y
seguimiento de [Atlassian Design System](https://atlassian.design/),
seleccionado en [Design Systems Surf](https://designsystems.surf/design-systems).
El asistente portátil y los comandos individuales conservan su propio flujo
simplificado. Solo la aplicación local exige los siete dictámenes para marcar
una versión como aprobada.

## Asistente portátil · Solo para preparar mensajes

Abre [Crear apuntes.html](Crear%20apuntes.html) en un navegador moderno.
Para crear Word y PDF con la aplicación local, pulsa «Abrir Aula Clara».
Para preparar solo el mensaje, puedes llevarte el archivo HTML por separado. Elige asignatura, curso y tema, ajusta las
sesiones y pulsa **Copiar mensaje**. Pégalo en el chat de IA que prefieras.
El formulario funciona sin internet y los enlaces a los chats necesitan conexión.
Revisa la respuesta antes de pasarla a Word. En Más opciones puedes solicitar
el formato de entrada del generador QMD.

## Generar Word y PDF

Desde la raíz del repositorio, con Python 3.10 o posterior y Quarto
(probado con 1.10.18, que incluye Typst y Pandoc):

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python scripts/apunte.py generar apuntes/fisica-quimica/3eso/02-gases-modelo-cinetico.qmd --centro sangabriel
```

El resultado aparece en `salida/sangabriel/fisica-quimica/3eso/`.
Por defecto se generan ambos formatos. Usa `--formato docx` o `--formato pdf`
para elegir uno. Los centros disponibles son `neutro` (por defecto),
`sangabriel` e `ieslafortuna`. El DOCX usa la plantilla Word del centro.
El PDF A4 se compone por separado con Typst, nombre y logo del centro.
La paginación puede variar. No hace falta instalar Word, LibreOffice ni LaTeX.

También puedes pasar la ruta de un cuaderno o de un solucionario en
`apuntes/<materia>/<curso>/ejercicios/`. Revisa qué documento compartes
con el alumnado. Los temas incluyen soluciones de autoevaluación.

## Redactar y exportar con IA

Con Claude Code o Codex instalado, autenticado y con conexión al proveedor,
elige un número libre e invoca directamente `redactar`. No ejecutes antes
`crear` para ese número. Ambos comandos protegen los temas existentes.

```bash
.venv/bin/python scripts/apunte.py redactar fisica-quimica/3eso 13 "Energía en casa" \
  --sesiones 3 --contexto "Reforzar las conversiones de unidades" \
  --proveedor claude --exportar --centro sangabriel
```

Para usar Codex cambia a `--proveedor codex`. Si omites `--modelo`, se utiliza
el configurado en el cliente elegido. Las sesiones por defecto son tres.
Sin `--exportar` se guarda únicamente el QMD validado. Si la exportación falla,
usa `generar` sobre el QMD guardado.

El [redactor](prompts/redactor.md) recibe la ficha, el contexto, las pautas
didácticas, el currículo local y el presupuesto de alcance (`config/limites.json`).
Evita introducir datos personales. El programa completa el texto literal de los
criterios, valida el tema y encarga a un [revisor](prompts/revisor.md) una
segunda lectura sin historial. Si hay errores se admite una corrección y se
repiten los controles. Se realizan hasta cuatro llamadas con la cuenta del
cliente elegido. La revisión docente final sigue siendo necesaria. Consulta la
[especificación](specs/002-redaccion.md) y, para el flujo de la app, la
[013](specs/013-control-previo-y-alcance.md).

Para inspeccionar el encargo sin hacer llamadas, selecciona `--proveedor prompt`.
Para importar una respuesta obtenida por otro medio, usa `--proveedor entrada`.
Esta vía aplica los controles locales y omite la revisión del segundo modelo.
Puedes reproducir el ejemplo sin conexión en una copia de pruebas con el tema 13 libre.

```bash
.venv/bin/python scripts/apunte.py redactar fisica-quimica/3eso 13 "Energía en casa" \
  --proveedor entrada --exportar --centro sangabriel < tests/fixtures/energia.txt
```

## Crear una plantilla para redactar a mano

```bash
.venv/bin/python scripts/apunte.py crear fisica-quimica/3eso 13 "Energía en casa"
.venv/bin/python scripts/apunte.py crear --help
```

1. El primer comando crea `apuntes/fisica-quimica/3eso/13-energia-en-casa.qmd`.
   Usa un número libre. El segundo comando muestra los grupos disponibles.
2. Redacta el contenido siguiendo [APUNTES.md](APUNTES.md). Completa la
   ficha, criterios, fuentes, ejemplos, actividades y soluciones. Guarda las
   imágenes en `figuras/` junto al tema. La creación prepara un borrador,
   la redacción y la revisión académica corresponden al docente o a su asistente.
3. Retira la marca `<!-- BORRADOR -->` tras completar la ficha y el cuerpo.
4. Valida y publica el archivo.

```bash
tema=apuntes/fisica-quimica/3eso/13-energia-en-casa.qmd
.venv/bin/python scripts/validar.py "$tema"
.venv/bin/python scripts/apunte.py generar "$tema" --centro ieslafortuna
```

La exportación vuelve a validar el archivo y se detiene si encuentra errores.
Cada ejecución correcta sustituye los formatos seleccionados de ese tema y
centro. Haz las correcciones en el QMD para conservarlas en futuras ediciones.

## Fuentes y comprobaciones

Consulta el [catálogo](fuentes/FUENTES.md) y la [guía de fuentes y del libro](GUIA-CIENCIAS.md).
En modo original, escribe explicaciones y ejercicios propios. Para incorporar
una referencia local, utiliza `python3 extraccion/extraer.py ruta/documento.pdf`
con Poppler o pdfminer.six. El material descargado y `extraccion/crudo/` quedan
fuera de Git. En un clon limpio el validador avisa de que no puede comparar
con ese material hasta que se extraiga. El detector tiene pruebas independientes.

El libro heredado usa la selección explícita de `_quarto.yml`. Para incluir
un tema nuevo en el libro añade su ruta a ese índice. El PDF del libro usa
XeLaTeX. La exportación individual es independiente de dicho índice.

## Desarrollo y pruebas

Instala también Poppler (`poppler-utils` en Debian/Ubuntu). Ejecuta los mismos
controles que [la integración continua](.github/workflows/verificar.yml).

```bash
.venv/bin/python scripts/prueba_solapamiento.py
.venv/bin/python scripts/validar.py
.venv/bin/python -m unittest discover -s tests -v
.venv/bin/python tests/navegador_ux.py chromium
```

`tests/navegador_ux.py` recorre la experiencia docente, incluidas la
pre-revisión y las comprobaciones deterministas, la revisión docente de páginas
y la revisión de un guardado sin cuenta con visión, con servidor temporal,
cuentas e IA simuladas; `tests/navegador_cuentas.py`, `tests/navegador_aula.py`
y `tests/navegador.py` cubren cuentas, creación/revisión y el asistente
portátil. El detalle de las pruebas de usuario de diciembre de 2026 y los
hallazgos pendientes está en
[auditorias/pruebas-usuario-masivas.md](auditorias/pruebas-usuario-masivas.md).

Los avisos se convierten en errores con `scripts/validar.py --estricto`.
Para cada cambio de comportamiento, actualiza la [especificación](specs/001-apuntes.md),
escribe una prueba que reproduzca la carencia y comprueba que falla antes de
implementar el cambio. Las pruebas generan documentos reales en carpetas temporales.

## Procedencia

Se importaron los archivos de trabajo versionados de `apuntes-ciencias-eso`
(e74842e) y la plantilla didáctica, los perfiles y el ajuste de estilos de
`apuntes-sangabriel` (c36ce0b). Se conserva la versión de Ciencias para los
enlaces de anexos y la descripción de la figura de Boyle. El repositorio de
presentaciones HTML es independiente y puede leer la carpeta `apuntes/`.
Consulta la licencia de cada ficha y las condiciones de sus recursos antes
de distribuirlos. Los logotipos y las plantillas son específicos de cada centro.

## Mantenimiento del asistente

Al cambiar el temario, los criterios o el prompt del redactor, ejecuta
`python scripts/actualizar_asistente.py` para regenerar los datos dentro del HTML.
La [especificación](specs/003-asistente.md) describe el flujo. Para probarlo en
Linux con Python 3, venv, Node.js y acceso a internet, ejecuta
`bash scripts/probar_asistente.sh`. El script instala los motores de Playwright
en el proyecto. Las capturas se guardan en `capturas/`. La integración continua
instala también las bibliotecas de sistema necesarias en Ubuntu.
