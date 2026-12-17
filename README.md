# Aula Clara · Primaria, ESO y Bachillerato

Una fuente QMD por documento. El catálogo inicial reúne 140 temas, 140
cuadernos, 140 solucionarios y 96 figuras de Matemáticas, Física y Química
y Biología y Geología. Se puede publicar sin centro o con los perfiles
de San Gabriel e IES La Fortuna.

## Generación y revisión de temas

Al generar un tema nuevo, Aula Clara reúne el currículo y las fuentes elegidas,
planifica la secuencia didáctica y redacta el QMD. Seis jueces revisan el
contenido en paralelo. Presentación revisa Word y PDF después de generarlos.
El docente decide la aprobación final. Consulta el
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
Sin muestras para la revisión de originalidad, puedes descargar un borrador.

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
3. **Revisar** muestra los dictámenes por dimensión. Haz clic en cada uno
   para ver evidencias y propuestas. Los redactores automáticos admiten hasta tres
   rondas de corrección automática. Los temas existentes y las ediciones
   requieren tus propias correcciones. Al editar se crea otra versión.
4. **Mis apuntes** permite retomar trabajos, abrir el informe JSON y descargar
   Word, PDF y QMD. Abre un trabajo con texto guardado y pulsa **Pasar los siete
   controles con IA**. Elige la cuenta y confirma con **Iniciar los siete controles**.
   Se revisa una copia del texto exacto, conservando las fuentes permitidas. Se
   vuelven a generar Word y PDF si el texto supera los controles previos.
   Para ver las figuras del QMD fuera de la aplicación copia
   también su carpeta `figuras/`. Antes de aprobar, lee las soluciones y
   abre ambos documentos. Los archivos aprobados permanecen en el equipo.

El servicio escucha únicamente en 127.0.0.1. Usa un equipo de confianza.
Los trabajos y sus informes persisten en `salida/aula/<id>/`, fuera de Git.
Los identificadores corresponden a versiones, no a cuentas de usuario.
Solo se procesa un encargo a la vez. Si se interrumpe, podrás volver a
configurarlo desde el historial.

### Mis cuentas y protección de costes

1. La primera vez, elige una cuenta en la bienvenida. Puedes volver desde
   **Mis cuentas**. Si aparece «Instalar y conectar», pulsa el botón para
   instalar el programa oficial y después inicia sesión en la página del
   proveedor. Vuelve a Aula Clara y pulsa **Comprobar mi sesión** si hace
   falta. Si la sesión ya está abierta, pulsa **Usar**. El navegador recordará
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
  páginas tú, los archivos estarán disponibles como borrador.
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
  elige el proveedor, pega la clave y pulsa **Comprobar y ver modelos**.
  Elige un modelo de conversación disponible y pulsa **Guardar en este equipo**.
  El catálogo no garantiza saldo ni capacidad de lectura de imágenes.
  Para usarlo en un apunte, desmarca **Bloquear los servicios de pago**
  y elige el proveedor. Para retirar la clave, vuelve al mismo proveedor
  y pulsa **Eliminar la clave guardada**. Revócala además en su web si procede.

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

Los umbrales de la [especificación](specs/004-aula.md) son provisionales.
Una incidencia alta o crítica bloquea la aprobación. Una revisión incompleta
o sin muestras suficientes queda pendiente. La comparación literal busca
tramos de diez palabras en el corpus local. El juez semántico solo compara
una selección de fragmentos por vocabulario compartido. Estas comprobaciones
no certifican originalidad ni sustituyen el criterio docente.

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
didácticas y el currículo local. Evita introducir datos personales. El programa
completa el texto literal de los criterios, valida el tema y encarga a un
[revisor](prompts/revisor.md) una segunda lectura sin historial. Si hay errores
se admite una corrección y se repiten los controles. Se realizan hasta cuatro
llamadas con la cuenta del cliente elegido. La revisión docente final sigue
siendo necesaria. Consulta la [especificación](specs/002-redaccion.md).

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
```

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
