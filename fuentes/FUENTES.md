# Catálogo de fuentes

Toda fuente usada para consolidar apuntes se registra aquí **antes** de usarla.
Si una fuente no está en esta tabla, no puede citarse en un apunte.

## Alcance del proyecto

**Matemáticas, Física y Química, y Biología y Geología / Ciencias de la
Naturaleza. Solo ESO. Solo castellano.**

Varias de estas fuentes publican mucho más que eso —Bachillerato,
Selectividad, FP, personas adultas, otras materias, versiones en gallego y
valenciano—. Los descargadores aplican el filtro **por defecto**, no como
opción: bajar el resto son gigas de material que no se va a usar y que además
ensucian las comprobaciones de `scripts/solapamiento.py`, porque el detector
compara contra todo lo que haya en `extraccion/crudo/`.

Donde tiene sentido, cada descargador deja una salida de escape explícita
(`--todo` en Marea Verde, `--bachillerato` en FisQuiWeb y Tiende a infinito).

## Fuentes activas

| id | Nombre | Materias | Licencia | Estado | Cómo obtenerla |
|---|---|---|---|---|---|
| `mareaverde` | Apuntes Marea Verde | Matemáticas, Biología y Geología, Física y Química, y otras materias de ESO y Bachillerato | **CC BY-NC-SA 3.0** | Descargable | `python3 fuentes/mareaverde/descargar.py` |
| `fiquipedia` | FiQuiPedia — elaboración propia, ESO | Física y Química 2º–4º ESO | **CC BY-SA 4.0** | Descargable | `python3 fuentes/fiquipedia/descargar.py` |
| `fisiquimicamente` | FisiQuímicamente — apuntes, ESO | Física y Química 2º–4º ESO | **CC BY-SA 4.0** | Descargable | `python3 fuentes/fisiquimicamente/descargar.py` |
| `edia` | Proyecto EDIA (Cedec / INTEF) | Biología y Geología, Física y Química y Matemáticas de ESO | **CC BY-SA 4.0** | Descargable | `python3 fuentes/edia/descargar.py` |
| `descartes-edad` | ED@D (RED Descartes) | Matemáticas 1º–4º, Ciencias de la Naturaleza 1º–2º, Física y Química 3º–4º | **CC BY-NC-SA 4.0** | Descargable | `python3 fuentes/descartes-edad/descargar.py` |
| `fisquiweb` | FisQuiWeb | Física y Química 2º–4º ESO (+ Bachillerato opcional) | **CC BY-NC-SA 2.5 España** | Descargable | `python3 fuentes/fisquiweb/descargar.py` |
| `edad-ministerio` | ED@D — publicación original del Ministerio (con CIDEAD) | Ciencias de la Naturaleza 1º–2º, **Biología y Geología 3º y 4º ESO** | **CC BY-NC-SA 3.0 España** | Descargable | `python3 fuentes/edad-ministerio/descargar.py` |

### Solo consulta — licencia con cláusula «SinDerivadas» (ND)

Catalogadas y descargables, pero **fuera de `IDS_APROBADOS` a propósito**: su
licencia prohíbe publicar adaptaciones, de forma permanente. Citables en
`modo: original` (donde no se reproduce su texto); en `modo: derivado` el
validador falla siempre, y así debe ser.

| id | Nombre | Materias | Licencia | Cómo obtenerla |
|---|---|---|---|---|
| `tiendeainfinito` | Proyecto Tiende a infinito | Matemáticas, Física y Química de ESO y Bachillerato | **CC BY-NC-ND 4.0** | `python3 fuentes/tiendeainfinito/descargar.py` |
| `fisiquimicamente-frikiexamenes` | FisQuímicamente — frikiexámenes | Física y Química ESO | **CC BY-NC-ND 4.0** | `python3 fuentes/fisiquimicamente/descargar.py` |

### `mareaverde` — precauciones

Colectivo **Apuntes Marea Verde** · <https://www.apuntesmareaverde.org.es/>

La base común del proyecto: libros completos por curso, capítulo a capítulo,
con ejercicios y soluciones. Matemáticas es la materia más desarrollada con
diferencia, pero el sitio cubre también Biología y Geología, Física y Química,
Geografía e Historia, Tecnología, Cultura Clásica, Música y más.

**El recorrido es por listados de directorio, no por enlaces**, y esto no es
un detalle de implementación: varias páginas de índice del sitio enlazan solo
una parte de lo que hay en sus carpetas. `/grupos/fyq/index.html` enlaza 3
documentos mientras que `/grupos/fyq/2eso/` contiene 4, y hay carpetas
enteras (`adultos`, `db`, `ec`, `inf`, `lg_ko`) a las que no llega ningún
enlace. El servidor tiene activado el listado de Apache, así que el script:

1. Enumera cada directorio que devuelva un listado — ahí aparece lo que no
   enlaza nadie.
2. Parsea los enlaces de las páginas que sirven `index.html` en vez del
   listado.
3. **De cada fichero encontrado prueba su carpeta padre.** Basta con conocer
   un fichero para descubrir todos sus hermanos.

Otros dos detalles que costaron su rato:

- **Lengua y Literatura no está en el dominio.** Se mudó a Google Sites y
  publica los libros en Google Drive; sus 6 volúmenes están en la lista
  `EXTRAS` del script, que además sortea la página de aviso de antivirus que
  Drive muestra con archivos grandes.
- **Las URL mezclan dos codificaciones.** Unos enlaces llevan los acentos ya
  percent-encoded y otros los llevan como bytes crudos, y el servidor solo
  responde a la codificación con la que se subió cada fichero. Por eso
  `variantes()` prueba utf-8, latin-1 y cp1252 antes de dar una URL por rota.

En `/grupos/name.zip` los autores publican un volcado del sitio entero
(~3,6 GB). Con `--zip` se descarga y con `--comparar` se contrasta con lo que
trajo el recorrido, dejando un `COMPARACION_zip.csv` — útil para comprobar si
alguno de los dos métodos se deja algo.

### `fiquipedia` — precauciones

Autor: **Enrique García Simón** · <https://www.fiquipedia.es/> ·
[licenciamiento](https://www.fiquipedia.es/licenciamiento)

FiQuiPedia es un **portal de enlaces**, no un repositorio. Su autor lo dice sin
ambigüedad: *"en general no almaceno recursos, sino que los enlazo"*. Rastrear
la web arrastraría material de decenas de dominios ajenos con licencias dispares
—incluida CC BY-NC-ND, que no permite obras derivadas—.

Por eso el descargador **no rastrea la web**. Sus materiales propios están
centralizados en un repositorio GitLab
([`fiquipedia/drive.fiquipedia`](https://gitlab.com/fiquipedia/drive.fiquipedia)),
y el script baja de ahí solo las rutas de elaboración propia de nivel ESO.

Dos matices del propio autor que conviene tener presentes:

- Los materiales anteriores a 2017 pueden llevar **CC BY** en lugar de BY-SA; va
  migrando poco a poco. En ambos casos son compatibles con este proyecto.
- Él **sí aloja** algún material de terceros en ese repositorio (cita ejemplos
  con CC BY-NC-ND). El filtro los excluye por ruta, pero si amplías el alcance
  con `--todo-eso`, revisa el `MANIFIESTO.csv` antes de dar por buena la licencia.

### `fisiquimicamente` — precauciones

Autor: **Rodrigo Alcaraz de la Osa** · <https://fisiquimicamente.com/> ·
[licencia](https://fisiquimicamente.com/licencia/)

Web personal de un profesor, con los apuntes de ESO y Bachillerato de Física y
Química organizados por tema, alojada como sitio estático en GitHub. Igual que
FiQuiPedia, es elaboración propia con licencia clara: los apuntes están bajo
**CC BY-SA 4.0**.

El propio autor separa explícitamente una excepción dentro de esa misma
sección: los **"frikiexámenes"** (exámenes con nombre propio del sitio) llevan
**CC BY-NC-ND 4.0**, más restrictiva que el resto de apuntes — la cláusula
"SinDerivadas" prohíbe adaptarlos bajo cualquier circunstancia.

El descargador los baja igualmente (a petición explícita), pero los cataloga
bajo un **id distinto**: `fisiquimicamente-frikiexamenes`, separado de
`fisiquimicamente`. Ese id **no está** en `IDS_APROBADOS` — a propósito, no
por descuido — así que:

- Es citable como consulta en `modo: original`, igual que cualquier otra
  fuente (ahí no importa la licencia, porque no se reproduce nada).
- `modo: derivado` con esta fuente falla siempre en el validador, y así debe
  ser: el "SinDerivadas" de su licencia lo prohíbe de forma permanente, no
  solo mientras no se revise.

Tampoco baja `unidad-didactica-CERN.pdf` (2º-3º ESO, estructura atómica):
aunque está alojado en el mismo dominio, es material del CERN republicado por
el autor, no elaboración propia suya — su licencia real no está clara desde
aquí, así que se trata como si no formara parte de la fuente aprobada.

El script solo rastrea las páginas de apuntes de 2º, 3º y 4º ESO (no
Bachillerato, ni las secciones de actividades/juegos/prácticas de laboratorio,
que son "cortesía de" otros colaboradores del sitio y quedan fuera de esta
primera incorporación). Tampoco sigue enlaces a otros dominios (p. ej. la guía
del CSN enlazada desde "Radiactividad"): esos ni se descargan ni se catalogan.

### `edia` — precauciones

Coordinación: **Cedec** (Centro Nacional de Desarrollo Curricular en Sistemas
no Propietarios), INTEF, Ministerio de Educación · <https://cedec.intef.es/proyecto-edia/>

La fuente **más sólida del catálogo**: institucional, con autoría nominal por
recurso, licencia CC BY-SA 4.0 declarada en la página "Créditos y descarga"
de cada REA, y con el fuente `.elp` (eXeLearning) publicado junto al recurso.
Es una de las pocas con las que `modo: derivado` es realmente viable.

Los REA no son apuntes al uso, sino **situaciones de aprendizaje**: secuencias
por tareas y retos, con producto final. Como referencia de *alcance y
secuencia* son excelentes, pero si buscas la exposición ordenada de un tema
(definición → ejemplo → ejercicios), Marea Verde o Descartes encajan mejor.
Tenlo en cuenta al elegir qué consultar para cada apunte.

Dos detalles del descargador:

- **El catálogo se construye solo**, vía la API REST de WordPress de
  cedec.intef.es (categoría "Proyecto EDIA"), porque `descargas.intef.es` no
  tiene listado de directorios y la página de "Recursos" se genera con
  JavaScript. Si Cedec publica un REA nuevo, aparece sin tocar el script.
- Se guardan **las dos cosas**: las páginas HTML publicadas (de donde
  `extraccion/extraer_html.py` saca el texto para `solapamiento.py`) y el
  `.elp`, que es lo único que permite reeditar el recurso de verdad.

### `descartes-edad` — precauciones

Autoría: **RED Descartes**, obra derivada del proyecto ED@D del Ministerio de
Educación · <https://proyectodescartes.org/EDAD/>

La cobertura curricular más completa y clásica del catálogo: unidades
didácticas tema a tema para Matemáticas 1º–4º ESO (con las dos variantes,
académicas y aplicadas, en 3º y 4º), Ciencias de la Naturaleza 1º–2º ESO y
Física y Química 3º–4º ESO.

**Ojo con la licencia: CC BY-NC-SA 4.0**, la misma que Marea Verde. Eso
significa que en `modo: derivado` es compatible con Marea Verde pero **no**
con las fuentes CC BY-SA (`edia`, `fiquipedia`, `fisiquimicamente`) — ver
"Compatibilidad de licencias en modo derivado" más abajo. En `modo: original`,
que es el flujo por defecto del proyecto, esto es irrelevante.

Cada unidad es una web interactiva DescartesJS que el servidor empaqueta en
un ZIP generado al vuelo (`descargar.php`), por lo que la descarga de cada
unidad tarda unos segundos. El script descomprime el ZIP, porque lo que
necesita el pipeline son las páginas HTML de dentro, no el ZIP en sí.

El material está etiquetado como LOMCE, no LOMLOE: la secuencia de temas
sigue siendo válida como referencia, pero **no des por buena su alineación
curricular** — el `criterios_evaluacion` de cada apunte hay que sacarlo del
Decreto 65/2022, no de aquí.

### `fisquiweb` — precauciones

Autor: **Luis Ignacio García González** (IES La Magdalena, Avilés) ·
<https://fisquiweb.es/>

Web personal veterana y premiada (CNICE, Educared, RSEF), con apuntes de
Física y Química tema a tema para 2º, 3º y 4º de ESO, en PDF y DOC. Encaja
muy bien como referencia de *exposición ordenada de un tema*, que es
justamente lo que los REA de EDIA no dan.

**La licencia es CC BY-NC-SA 2.5 España, no 4.0** — el badge de cada página
de apuntes enlaza a `by-nc-sa/2.5/es/`. Misma familia NC-SA que Marea Verde y
Descartes, así que en `modo: derivado` son compatibles entre sí, pero no con
las CC BY-SA (`edia`, `fiquipedia`, `fisiquimicamente`).

Detalle técnico: la web está hecha con FrontPage y sirve HTML en Latin-1 sin
declararlo bien. El descargador prueba varias codificaciones al decodificar;
sin eso, los títulos y los nombres de archivo con acentos salen ilegibles.

El script baja solo ESO por defecto; con `--bachillerato` añade 1º y 2º.
Con `--solo-pdf` omite los `.doc` (hay versión PDF de casi todo).

### `tiendeainfinito` — solo consulta, nunca adaptación

Autor: **Manuel Del Reino Iniesta** · <https://tiendeainfinito.com/>

Apuntes de Matemáticas, Física y Química de ESO y Bachillerato con un formato
muy trabajado: teoría resumida, ejemplos resueltos paso a paso y ejercicios
clasificados por dificultad, con soluciones. Como referencia de *cómo graduar
la dificultad de los ejercicios* es de lo mejor del catálogo.

**Licencia CC BY-NC-ND 4.0.** La cláusula "SinDerivadas" es el punto clave:
el autor permite redistribuir sus PDF tal cual ("imprime, fotocopia lo que
necesites, pero conserva mi nombre"), no adaptarlos. Por eso:

- `tiendeainfinito` **no está** en `IDS_APROBADOS`, y no es un descuido.
- En `modo: original` se cita sin problema: ahí la licencia es irrelevante
  porque no se reproduce nada de su texto.
- En `modo: derivado` el validador falla **siempre**. No es cuarentena
  pendiente de revisión: no hay aprobación posible que lo desbloquee.

El descargador ignora los enlaces marcadores de posición
(`CAMBIAR-URL-TEORIA`, "todavía en revisión") de los temas que el autor aún
no ha publicado, y los enlaces a simuladores de GeoGebra, que son de terceros.

## Cuarentena: enlaces externos de FiQuiPedia

`fuentes/fiquipedia-enlaces/descargar.py` baja lo que FiQuiPedia **enlaza pero
no aloja**: fisiquimicamente.com, fisquiweb.es, blogs de otros profesores,
portales autonómicos... Cada enlace es de un autor distinto, con una licencia
casi siempre no declarada, y al menos uno de ellos es explícitamente material
con derechos reservados de una editorial (la propia página de 3º ESO enlaza a
un PDF que dice *"MATERIAL FOTOCOPIABLE © SANTILLANA EDUCACIÓN, S.L."*).

Por eso este material vive aparte, en `fuentes/fiquipedia-enlaces/archivos/`,
y **no está en la lista blanca** (`IDS_APROBADOS` de `scripts/validar.py`).
Ningún apunte puede citarlo hasta que:

1. Revises `fuentes/fiquipedia-enlaces/MANIFIESTO.csv` — presta atención
   primero a las filas con algo en la columna `aviso` (indicios de editorial o
   de derechos reservados; heurística, no veredicto).
2. Confirmes la licencia real de cada archivo que quieras usar.
3. Añadas ese archivo concreto, con su licencia verificada, a la tabla de
   "Fuentes activas" de este documento y a `IDS_APROBADOS`.

El script tampoco rastrea las páginas externas que no son un archivo directo
(un blog, la portada de una web): las cataloga en `CATALOGO_paginas_externas.csv`
sin descargar nada, porque rastrear sitios de terceros con estructura
desconocida —cada uno con su robots.txt, su paginación, su forma de organizar
el contenido— es un problema distinto y más grande que este proyecto no
resuelve automáticamente. Revísalo a mano y decide caso a caso.

## Cuarentena: Palomeras-Vallecas (blog)

Aula Clara consulta únicamente las cinco páginas HTML de curso del blog indicadas en
`recomendadas.json` para detectar coincidencias literales. No sigue enlaces.
La cuarentena se aplica a los archivos del manifiesto de descargas.


`fuentes/palomeras-vallecas/descargar.py` baja la página de descargas de
[Recursos Palomeras-Vallecas](https://palomeras-vallecas.blogspot.com/p/descargas.html)
(Abel Carenas, IES Palomeras-Vallecas, Madrid).

**Riesgo más alto que cualquier otra fuente del proyecto.** A diferencia de
FiQuiPedia, donde el material propio está separado de lo enlazado, aquí la
página no declara ninguna licencia en ningún sitio (comprobado: no aparecen
"licencia", "creative commons", "copyright", "©" ni "derechos"), y la mayor
parte del contenido son bancos de ejercicios **escaneados de libros de texto
comerciales**, organizados literalmente bajo epígrafes "Ejercicios de Anaya",
"Ejercicios de Santillana", "Ejercicios SM", "Ejercicios Editex". También hay
un libro de texto completo de la editorial Elzevir, exámenes oficiales de la
Comunidad de Madrid (PAU, Grado Medio, Grado Superior) y documentos
administrativos internos del centro (decreto de convivencia, partes
disciplinarios) sin relación con apuntes de ciencias.

Por eso, a diferencia de `fuentes/fiquipedia-enlaces/`, aquí **no hay
distinción entre archivo/página que decida qué descargar**: se baja todo lo
enlazado en esa página concreta, pero:

- Todo cae en `fuentes/palomeras-vallecas/archivos/`, organizado en carpetas
  por categoría heurística (`editorial_anaya/`, `documento_administrativo.../`,
  `prueba_oficial.../`, `sin_clasificar/`).
- Todo se marca licencia **SIN VERIFICAR** y con un aviso de **alto riesgo por
  defecto** en `MANIFIESTO.csv`, no solo lo que la heurística detecta.
- `palomeras-vallecas` **no está** en `IDS_APROBADOS` de `scripts/validar.py`.
  Nada de aquí es citable en un apunte sin revisión y aprobación explícita,
  archivo por archivo.
- Los archivos categorizados como `editorial: <nombre>` muy probablemente **no
  sean aprobables nunca**: el copyright de un banco de ejercicios de Anaya o
  Santillana es de la editorial, no del profesor que lo cuelga en su espacio
  de EducaMadrid, así que él no tiene nada que darte licencia sobre eso, por
  buena voluntad que tenga.
- Los enlaces a `app.box.com` no se descargan (son páginas de previsualización,
  no descargas directas); el script los lista aparte para revisión manual.

No se han rastreado las páginas de nivel del propio blog (FyQ 2º/3º/4º ESO),
que podrían contener apuntes de elaboración propia del profesor en mejor
situación que este banco de ejercicios de editoriales — quedan fuera a
propósito, pendientes de una revisión separada si se decide ampliar esta fuente.

### `edad-ministerio` — precauciones

**Ministerio de Educación, Cultura y Deporte**, proyecto ED@D con CIDEAD ·
<http://recursostic.educacion.es/secundaria/edad/>

Es el **mismo proyecto que `descartes-edad`, pero no el mismo catálogo**, y
esa diferencia es la razón de que esté aquí. La versión que mantiene RED
Descartes en proyectodescartes.org cubre Matemáticas, Ciencias de la
Naturaleza 1º-2º y Física y Química 3º-4º; **no tiene Biología y Geología**.
La publicación original del Ministerio sí:

| | 1º | 2º | 3º | 4º |
|---|---|---|---|---|
| Ciencias de la Naturaleza | ✓ | ✓ | | |
| Biología y Geología | | | ✓ | **✓** |

Biología y Geología de 4º ESO era la única casilla del proyecto sin ninguna
fuente aprobada: los pocos ficheros que había venían de cuarentena (material
editorial de Palomeras-Vallecas y de BioGeosfera). Esta fuente la cubre.

Este descargador **no baja Matemáticas ni Física y Química** aunque el sitio
las tenga: para eso está `descartes-edad`, que es la versión mantenida y
adaptada a HTML5. Aquí solo lo que falta.

**El material es de 2011 y sigue el currículo LOE, no la LOMLOE.** Como
referencia de alcance, secuencia y nivel es perfectamente válido —la
genética mendeliana y la tectónica de placas no han cambiado desde 2011—,
pero no saques de aquí la alineación curricular: los `criterios_evaluacion`
salen del Decreto 65/2022.

El servidor es antiguo y va lento; el descargador usa un timeout de 180 s y
espera entre descargas. Cada curso es un ZIP con el libro entero en HTML,
que se descomprime en su carpeta.

## Cuarentena: libros de texto comerciales

`fuentes/libros-texto/` es un hueco preparado, de momento vacío, para PDF de
libros de editoriales (Anaya, Santillana, SM, Oxford…) a los que se tenga
**acceso legítimo**: comprados, del departamento, del centro.

Sin descargador, y no lo habrá: se incorporan a mano, copiando el PDF a
`archivos/` y añadiendo su fila al manifiesto. El detalle está en
`fuentes/libros-texto/NOTA.md`.

Tratamiento idéntico al resto de la cuarentena: `libros-texto` **no está**
en `IDS_APROBADOS`, así que es citable como consulta en `modo: original` y
queda bloqueado en `modo: derivado` — permanentemente, no a la espera de
revisión. Adaptar el texto de un libro comercial es justo lo que su licencia
no permite.

**Ojo con la distinción**, porque es la que decide qué entra aquí: tener
acceso legítimo a un libro no es lo mismo que descargarlo de una web que lo
redistribuye sin ser titular de los derechos. Por eso este proyecto no
incorpora sitios como matematicasinclusivas.com, que ofrece los libros de
media docena de editoriales en PDF y cuyo `robots.txt` además prohíbe
expresamente rastrear los PDF (`Disallow: /*.pdf$`). La diferencia no está
en el uso posterior, sino en el origen de la copia.

## Cuarentena: BioGeosfera (blog)

`fuentes/biogeosfera/descargar.py` baja el material de
[BioGeosfera](https://biogeosfera.com/) (BioGeoPablo), blog personal de
Biología y Geología de ESO y Bachillerato.

El pie de la web dice explícitamente **"Todos los derechos reservados"** — no
hay ninguna licencia Creative Commons declarada — y el sitio activa además
una protección anti-copia en el navegador (aparece el texto "Content is
protected !!" filtrado en el HTML de cada página). Esa protección es de cara
al usuario del navegador, no un bloqueo técnico de acceso: no hay login, no
hay CAPTCHA, y `robots.txt` permite expresamente rastrear todo el sitio. Pero
confirma que el autor no autoriza la reutilización libre de su material, así
que esta fuente entra directamente en cuarentena, sin heurística de por
medio: **todo** lo que baja el script queda marcado licencia "Todos los
derechos reservados" y aviso de alto riesgo.

Los apuntes en sí (presentaciones, actividades) no están alojados en el
propio dominio: son PDF en Google Drive enlazados desde las páginas del
blog. El script:

1. Lee `post-sitemap.xml` y `page-sitemap.xml` para encontrar todas las
   páginas del sitio sin adivinar rutas.
2. Visita cada página y extrae los enlaces a `drive.google.com/file/d/...`
   (ignora YouTube y cualquier otro dominio).
3. Descarga cada fichero de Drive saltando la página de aviso de "no se
   puede analizar en busca de virus" — el mismo mecanismo que ya usa
   `fuentes/mareaverde/descargar.py` para el material de Lengua.

`biogeosfera` **no está** en `IDS_APROBADOS` de `scripts/validar.py`. Citable
como consulta en `modo: original`; en `modo: derivado` no tiene sentido
(no hay licencia que adaptar).

## Cuarentena: Science Bits (fascículos en papel)

Fascículos en papel de la plataforma comercial [Science Bits](https://science-bits.com/)
(© International Science Teaching Foundation & Learning Bits S.L.), compartidos
por el usuario tras descargarlos de su propia licencia de centro/profesorado.
Física y Química, 3º ESO, de momento.

Fuente **atípica** en dos sentidos:

1. **Incorporación manual, no automatizada.** No hay `descargar.py`: Science
   Bits es una plataforma con licencias de pago por centro/alumno, sin catálogo
   público ni API. Los PDF llegaron como enlaces `share.google` que las
   herramientas del proyecto no pudieron resolver (redirección por JavaScript);
   el usuario subió los archivos directamente. Ver `fuentes/science-bits/NOTA.md`
   para el detalle.
2. **Licencia explícita pero muy restrictiva**, no una ausencia de licencia como
   Palomeras-Vallecas. Cada PDF trae impresa una nota que permite copiarlo *sin
   modificar*, en el aula, gratis, solo si ya se tiene acceso legal a la versión
   digital. Eso cubre fotocopiar el fascículo para clase; no cubre ni remotamente
   generar contenido nuevo a partir de él fuera de esa cesión concreta.

Por eso:

- Todo vive en `fuentes/science-bits/archivos/`, con `fuentes/science-bits/MANIFIESTO.csv`
  y `fuentes/science-bits/NOTA.md` (transcripción literal de la licencia).
- `science-bits` **no está** en `IDS_APROBADOS` de `scripts/validar.py`.
- En `modo: original` es citable como consulta de alcance/secuencia/nivel —el
  validador solo avisa— siempre que `scripts/solapamiento.py` no encuentre
  coincidencias literales.
- En `modo: derivado` está bloqueado **de forma permanente**, no como una
  cuarentena pendiente de revisión: ninguna licencia posible aquí autoriza
  adaptar el contenido, así que no hay un "apruébala en FUENTES.md" al que
  llegar para esta fuente.
- **No hay descarga masiva posible.** El catálogo completo de Science Bits
  (Biología y Geología, Física y Química, Química, Matemáticas de otros
  cursos) está detrás de licencias de pago por centro o alumno; no existe una
  vía pública ni automatizable para ampliar esta fuente. La única forma de
  añadir más fascículos es que quien tenga acceso a esa licencia los exporte y
  los suba aquí, igual que los tres actuales.

## Fuentes candidatas (verificar licencia antes de incorporar)

| id | Nombre | Materias | Licencia declarada | Pendiente |
|---|---|---|---|---|
| `edia` | Proyecto EDIA (CeDeC / INTEF) | Ciencias, Matemáticas | CC BY-SA | Localizar REA de ESO alineados con Madrid |
| `educamadrid` | EducaMadrid | Varias | Variable por autor | Solo recursos con licencia explícita |

## Los dos modos de trabajo

Cada apunte declara en su front matter un campo `modo`. La diferencia no es
cosmética: determina si el apunte es obra derivada y, por tanto, qué licencia
puede llevar.

### `modo: derivado`

El apunte **adapta** la fuente: reutiliza su redacción, sus ejemplos, sus
situaciones, sus ejercicios o sus ilustraciones.

Es obra derivada y **hereda la licencia** de la fuente. Si viene de Marea Verde,
el apunte es obligatoriamente CC BY-NC-SA 4.0. El validador lo comprueba y falla
si no cuadra.

### `modo: original`

Las fuentes se consultan solo como referencia de **alcance, secuencia y nivel**:
qué entra en el tema, en qué orden y con qué exigencia. Todo lo demás —texto,
ejemplos, situaciones, ejercicios— es de elaboración propia.

No es obra derivada, no hereda nada y **la licencia la eliges tú**. Se citan las
fuentes igualmente, por honestidad intelectual, pero como consulta.

Esto funciona porque el copyright protege la **expresión**, no las ideas ni los
hechos. Los criterios de divisibilidad, el algoritmo del m.c.m. o los saberes
básicos del currículo no son de nadie. Lo que sí tiene autoría es *cómo* se
cuentan: una situación inventada, un enunciado concreto, una ilustración.

> El límite es real y hay que respetarlo. Un LLM al que le pones el texto fuente
> delante tiende a parafrasear muy pegado, y "reescribir con sinónimos" no es
> contenido nuevo. Por eso `modo: original` se comprueba, no se declara: ver
> más abajo.

### Cómo se comprueba `modo: original`

`scripts/solapamiento.py` compara los n-gramas del apunte con el texto extraído
en `extraccion/crudo/` y localiza los tramos de palabras idénticos. El validador
falla si encuentra alguno de **10 palabras o más**.

Ese umbral está calibrado sobre el tema piloto. Por debajo de 9 palabras solo
aparecen formulaciones estándar e inevitables de una definición matemática; a
partir de 10 empiezan a salir frases con autoría reconocible. Las secuencias
mayoritariamente numéricas (una lista de primos, una tabla de resultados) se
ignoran: son datos, no expresión.

## Compatibilidad de licencias en modo derivado

Solo aplica a `modo: derivado`. Marea Verde es CC BY-NC-SA, y eso implica:

1. **El apunte hereda NC-SA.** No puede relicenciarse, ni publicarse bajo CC BY,
   ni usarse con fines comerciales.
2. **CC BY-SA y CC BY-NC-SA no se pueden fusionar** en un mismo documento. SA
   obliga a mantener esa licencia; NC-SA obliga a mantener la suya, y BY-NC-SA
   no está en la lista de licencias compatibles de BY-SA. Si necesitas material
   de EDIA (BY-SA) y de Marea Verde (BY-NC-SA) en el mismo tema, la salida es
   `modo: original`.
3. **CC BY sí es compatible** hacia NC-SA: puedes incorporar material CC BY
   (FiQuiPedia) en un apunte NC-SA citando su autoría por separado.
4. Una **colección** es distinto de una adaptación: si los materiales van
   yuxtapuestos y cada uno conserva su licencia, no hay conflicto.

Esto es cómo funcionan las licencias CC en la práctica, no asesoramiento legal.

## Cómo registrar el uso de una fuente

En el front matter de cada apunte:

```yaml
modo: original
licencia: "CC BY-SA 4.0"
fuentes:
  - id: mareaverde
    documento: "mat/LOMLOE/1ESO/1 02 DIVISIBILIDAD.pdf"
    autoria: "Fernanda Ramos"
    uso: "consulta del alcance y la secuencia del tema. Contenido de elaboración propia."
```

El campo `uso` obliga a ser explícito sobre qué se ha tomado de verdad. Escríbelo
con precisión, no con un genérico "consulta": si mañana alguien reclama, ese
campo es tu documentación.
