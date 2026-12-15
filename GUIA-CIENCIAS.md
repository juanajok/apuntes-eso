# Apuntes de Ciencias — ESO (Comunidad de Madrid)

Pipeline *Docs as Code* para consolidar apuntes de Matemáticas, Física y Química
y Biología y Geología a partir de materiales educativos abiertos.

La idea: las fuentes son datos, los apuntes son código, y el checklist
didáctico de [`APUNTES.md`](APUNTES.md) es la suite de tests.

## El flujo, de un vistazo

```
  fuentes/          FUENTES.md — catálogo con licencias. Nada entra sin registrarse.
      │
      ▼  extraccion/extraer.py
  extraccion/crudo/ PDF → markdown crudo. Material intermedio, no se versiona.
      │
      ▼  el LLM redacta siguiendo APUNTES.md
  apuntes/          Un .qmd por tema. Esto es lo que se mantiene a mano.
      │
      ▼  scripts/validar.py  (+ scripts/solapamiento.py)
  validación        Estructura, objetivos, soluciones, licencias, originalidad.
      │
      ▼  quarto render
  _publicado/       Web + PDF.
```

## Política: las fuentes enseñan, no se copian

**Modo por defecto de todo el proyecto: `modo: original`, siempre.** Cualquier
fuente —tenga licencia CC o esté en cuarentena con copyright de terceros— se
lee solo para entender alcance, secuencia, nivel y tipo de ejercicios. Nada de
su texto se traslada al apunte. El copyright protege la expresión concreta, no
las ideas ni los hechos, así que se puede aprender de una fuente sin
reproducirla. El detalle completo está en `APUNTES.md`,
"Uso de fuentes: enseñan, no se copian" — léelo antes de generar nada.

Esto es lo que permite que este pipeline pueda usar como referencia tanto
Marea Verde o FiQuiPedia (CC) como los materiales en cuarentena de
`fuentes/fiquipedia-enlaces/` o `fuentes/palomeras-vallecas/` (con copyright de
editoriales, sin licencia declarada): en modo original no importa la licencia
de lo que se consulta, porque no se reproduce.

`modo: derivado` existe como excepción, solo para cuando se quiere adaptar de
verdad el texto de una fuente concreta con licencia CC y heredar esa licencia.
No es el flujo por defecto; solo tiene sentido pedirlo explícitamente.

| | `modo: original` (por defecto) | `modo: derivado` (excepción) |
|---|---|---|
| Qué toma de la fuente | Solo alcance, secuencia y nivel | Redacción, ejemplos, ejercicios |
| ¿Obra derivada? | No | Sí |
| Fuentes citables | Cualquiera, incluida cuarentena | Solo lista blanca de `IDS_APROBADOS` |
| Licencia | La eliges tú | La hereda (Marea Verde → BY-NC-SA) |
| Cómo se comprueba | Detector de solapamiento literal | Compatibilidad de licencias |

**Hay que comprobarlo, no basta con declararlo.** Un LLM con el texto fuente
delante parafrasea muy pegado, y eso no es contenido nuevo.

`scripts/solapamiento.py` compara n-gramas del apunte contra el texto extraído y
localiza los tramos idénticos. En modo original, cualquier coincidencia de 10
palabras o más hace fallar la validación. Detalles y calibración del umbral en
[`fuentes/FUENTES.md`](fuentes/FUENTES.md).

```bash
python3 scripts/solapamiento.py apuntes/matematicas/1eso/02-divisibilidad.qmd
python3 scripts/solapamiento.py --umbral 7 <archivo>   # más exigente
python3 scripts/prueba_solapamiento.py                 # pruebas del detector
```

Como es la única red de seguridad que sostiene la política del proyecto, tiene
pruebas propias. Se ejecutan solas, no necesitan nada instalado y tardan un
segundo. Conviene lanzarlas después de tocar el detector.

### Rendimiento

El detector mantiene **un índice de n-gramas de todo el corpus**, construido una
sola vez por ejecución y guardado en memoria. Con 425 fuentes y 36 apuntes:

| | Antes (un índice por fuente y por apunte) | Ahora |
|---|---|---|
| `scripts/validar.py` completo | ~73 s | **~3 s** |
| Memoria | ~50 MB | ~190 MB |

El coste antes crecía con el producto de apuntes por fuentes; ahora, con la
suma. La memoria es el precio, y está acotada por el tamaño de
`extraccion/crudo/`: unos 140 MB de índice por cada millón de palabras
extraídas. Si algún día el corpus creciera mucho —extraer Marea Verde entero,
por ejemplo— habría que pasar el índice a disco en lugar de tenerlo en RAM.

## Puesta en marcha

```bash
# 1. Quarto (una sola vez): https://quarto.org/docs/get-started/
quarto check

# 2. Para PDF, también una sola vez
quarto install tinytex

# 3. Fuentes abiertas (las principales; ver fuentes/FUENTES.md)
#    ALCANCE: Matemáticas, Física y Química y Biología/CCNN, solo ESO y solo
#    castellano. Los descargadores ya filtran por defecto.

# 3.1 Marea Verde — la base común: libros completos por curso,
#     CC BY-NC-SA 3.0. Por defecto solo mat/fyq/cn de ESO en castellano
#     (--todo para el espejo completo del sitio, ~3 GB).
python3 fuentes/mareaverde/descargar.py --listar
python3 fuentes/mareaverde/descargar.py --hilos 8

# 3.2 Proyecto EDIA (Cedec/INTEF) — BG, FyQ y Matemáticas ESO, CC BY-SA 4.0.
#     La más recomendable: institucional y con fuente .elp reeditable.
python3 fuentes/edia/descargar.py --listar
python3 fuentes/edia/descargar.py

# 3.3 Descartes ED@D — Matemáticas 1º-4º, CC.NN. 1º-2º, FyQ 3º-4º.
#     CC BY-NC-SA 4.0 (como Marea Verde). La cobertura más completa.
python3 fuentes/descartes-edad/descargar.py --listar
python3 fuentes/descartes-edad/descargar.py

# 3.4 ED@D del Ministerio — CC.NN. 1º-2º y BIOLOGÍA Y GEOLOGÍA 3º-4º ESO,
#     CC BY-NC-SA 3.0 España. Es lo único que cubre Biología de 4º ESO.
#     Ojo: currículo LOE (2011), sirve de referencia pero no para los
#     criterios de evaluación.
python3 fuentes/edad-ministerio/descargar.py --listar
python3 fuentes/edad-ministerio/descargar.py

# 3.5 FiQuiPedia — Física y Química ESO, CC BY-SA
python3 fuentes/fiquipedia/descargar.py --listar
python3 fuentes/fiquipedia/descargar.py

# 3.6 FisiQuímicamente — apuntes propios de FyQ ESO, CC BY-SA 4.0
python3 fuentes/fisiquimicamente/descargar.py --listar
python3 fuentes/fisiquimicamente/descargar.py

# 3.7 FisQuiWeb — FyQ 2º-4º ESO tema a tema, CC BY-NC-SA 2.5 España
python3 fuentes/fisquiweb/descargar.py --listar
python3 fuentes/fisquiweb/descargar.py

# 3.8 Tiende a infinito — Mates/Física/Química de ESO, CC BY-NC-ND 4.0.
#     OJO: cláusula SinDerivadas. Solo consulta en modo original; el
#     validador la bloquea en modo derivado de forma permanente.
#     (--bachillerato añade 1º y 2º de Bach)
python3 fuentes/tiendeainfinito/descargar.py --listar
python3 fuentes/tiendeainfinito/descargar.py

# --- Cuarentena: material sin licencia abierta. Se consulta, no se copia.
#     Nada de esto está en IDS_APROBADOS. Ver fuentes/FUENTES.md.

# 3.9 Lo que FiQuiPedia ENLAZA en otros dominios (licencia SIN VERIFICAR)
python3 fuentes/fiquipedia-enlaces/descargar.py --listar
python3 fuentes/fiquipedia-enlaces/descargar.py

# 3.10 Blog Palomeras-Vallecas (ALTO RIESGO — mayoría material editorial)
python3 fuentes/palomeras-vallecas/descargar.py --listar
python3 fuentes/palomeras-vallecas/descargar.py

# 3.11 Blog BioGeosfera (ALTO RIESGO — todos los derechos reservados). Los
#     PDF están en Google Drive; el script los localiza vía sitemap.
python3 fuentes/biogeosfera/descargar.py --listar
python3 fuentes/biogeosfera/descargar.py

# 3.12 Libros de texto comerciales a los que tengas acceso legítimo
#      (comprados, del departamento). Sin descargador: copia el PDF a
#      fuentes/libros-texto/archivos/ y añade su fila al manifiesto.
#      Ver fuentes/libros-texto/NOTA.md

# 3.13 Science Bits: sin descargador, es una plataforma de pago sin catálogo
#     público. Los PDF de fuentes/science-bits/archivos/ se incorporan a mano
#     (subir el archivo y añadir su fila a fuentes/science-bits/MANIFIESTO.csv)

# 4. Extracción del texto de las fuentes (necesaria para solapamiento.py)
pip install pdfminer.six                  # solo para el extractor de PDF

# 4a. PDF → markdown
python3 extraccion/extraer.py fuentes/mareaverde/archivos/mat/LOMLOE/1ESO
python3 extraccion/extraer.py fuentes/fiquipedia/archivos
python3 extraccion/extraer.py fuentes/fisquiweb/archivos
python3 extraccion/extraer.py fuentes/tiendeainfinito/archivos

# 4b. HTML → markdown (EDIA, Descartes y ED@D son webs, no PDF)
python3 extraccion/extraer_html.py fuentes/edia/archivos
python3 extraccion/extraer_html.py fuentes/descartes-edad/archivos
python3 extraccion/extraer_html.py fuentes/edad-ministerio/archivos

# 5. Figuras (solo si has tocado scripts/figuras.py)
python3 scripts/figuras.py

# 6. Validar y publicar
python3 scripts/prueba_solapamiento.py    # solo si has tocado el detector
python3 scripts/validar.py
quarto render
quarto preview          # servidor local con recarga automática
```

> **Para el PDF hace falta `librsvg`.** LaTeX no sabe incrustar SVG: Quarto los
> convierte por el camino con `rsvg-convert`, que viene en `librsvg2-bin`
> (Debian/Ubuntu) o `librsvg` (brew, Arch). Sin él, `quarto render` genera bien
> el HTML y falla al llegar al PDF. En HTML el SVG va tal cual y no hace falta
> nada.

## Estructura

| Carpeta | Qué contiene | ¿Se versiona? |
|---|---|---|
| `fuentes/` | Catálogo, descargadores y manifiestos | Todo menos `archivos/` |
| `extraccion/` | Scripts PDF→md y HTML→md, y su salida cruda | Solo los scripts |
| `apuntes/` | Los apuntes en Quarto Markdown y sus `figuras/` en SVG | Sí — es el producto |
| `curriculo/` | El currículo oficial transcrito, por materia y curso | Sí |
| `scripts/` | Validador, detector de solapamiento, sus pruebas y el generador de figuras | Sí |
| `estilo/` | CSS | Sí |
| `_publicado/` | Web y PDF generados | No |

## Cómo crear un apunte nuevo

1. Reúne las fuentes que quieras usar de referencia (registradas en
   `fuentes/FUENTES.md`; da igual que tengan licencia CC o sean de cuarentena,
   se van a leer, no a copiar).
2. Extrae su texto: `python3 extraccion/extraer.py <pdf>`. Hazlo con todas las
   que uses como consulta, no solo con las aprobadas: es lo que permite que
   `scripts/solapamiento.py` compruebe que no se ha copiado nada de ninguna.
3. Pide al LLM: *"siguiendo APUNTES.md, redacta un apunte ORIGINAL de \<tema\>
   para \<curso\>. Puedes consultar `extraccion/crudo/<archivo>.md` para el
   alcance y el nivel, pero no copies enunciados ni frases de ahí — escribe
   ejemplos, situaciones y ejercicios propios."*
4. Guárdalo en `apuntes/<asignatura>/<curso>/<NN>-<tema>.qmd` con
   `modo: original` y la licencia que elijas para el proyecto.
5. `python3 scripts/validar.py` hasta que pase — presta atención especial a
   los errores de `scripts/solapamiento.py`, son los que de verdad protegen
   contra el copyright.
6. Añádelo a `_quarto.yml` en su parte correspondiente.
7. Revisa a mano el rigor de los contenidos. El validador no lo hace.

## Qué comprueba el validador

Automatizable, y por tanto automatizado:

- Front matter completo: `title`, `asignatura`, `curso`, `modo`, `licencia`, `objetivos`, `fuentes`
- Cada fuente con `id`, `documento` y `uso` — trazabilidad real, no genérica
- **Lista blanca de fuentes** solo en modo derivado: adaptar exige una fuente
  de `IDS_APROBADOS`, con licencia conocida y compatible (si es Marea Verde,
  BY-NC-SA). En modo original cualquier fuente es citable como consulta —el
  aviso que emite el validador para fuentes de cuarentena es informativo, no
  bloquea
- **Originalidad** en modo original: ninguna coincidencia literal de 10 palabras
  o más con las fuentes extraídas, vengan de donde vengan
- Objetivos entre 3 y 6, sin verbos no observables (*conocer*, *entender*, *saber*…)
- Secciones obligatorias presentes y en orden (soluciones después de la autoevaluación)
- Al menos un «Error frecuente» señalado
- Ejercicios marcados por nivel ●/●●/●●● y con ejercicios básicos
- Entre 8 y 12 preguntas de autoevaluación, todas con solución
- Imágenes enlazadas que existen

Lo que **no** comprueba, y hay que revisar a mano: que las matemáticas estén
bien, que los ejemplos sean adecuados al curso y que el texto se entienda. Para
lo primero, escribe un script de comprobación como el que se usó con el tema
piloto (verificar m.c.d., m.c.m. y factorizaciones con `math.gcd`).

## Alineación curricular

`curriculo/` guarda el currículo oficial transcrito, una ficha por materia y
curso, con los criterios de evaluación completos y el reparto por temas. El
campo `criterios_evaluacion` del front matter de cada apunte repite los códigos
que le tocan con su texto literal, más un campo `donde` que dice en qué parte
del apunte se trabaja cada uno. Sin ese `donde` la alineación es decorativa.

Ojo con la procedencia: el PDF del BOCM publica el Decreto 65/2022 en un
documento de más de mil páginas y los extractores de texto se detienen antes de
llegar al anexo por materias, así que la transcripción viene de una fuente
secundaria fiable (FiQuiPedia, que documenta el cotejo entre borrador, proyecto
y decreto). Cada ficha de `curriculo/` lo dice en su cabecera. **Antes de llevar
estos códigos a una programación didáctica, cotéjalos con el boletín.**

Falta todavía la ficha de Matemáticas 1º ESO: `02-divisibilidad.qmd` sigue con
el `POR COMPLETAR`, a propósito — es preferible un hueco visible a un código
inventado.

### Cómo transcribir una materia nueva

El anexo II del Decreto 65/2022 está en el PDF del BOCM y **no se deja leer con
las herramientas normales**: pesa 6 MB, tiene 321 páginas y va a dos columnas,
de modo que un extractor corriente entrelaza los fragmentos y destroza frases
enteras. Lo que sí funciona:

```bash
pdftotext -layout BOCM-20220726-2.pdf decreto.txt
grep -nE "^[1-4]º ESO\.$" decreto.txt     # localiza cada curso de cada materia
```

`-layout` respeta las columnas. Sin esa opción, un criterio como el 3.2 de
Biología sale con las palabras barajadas. Dos avisos más: los criterios de la
primera competencia específica se numeran `1.1` **sin punto final** y el resto
`2.1.` **con** punto, así que una expresión regular ingenua se salta los dos
primeros; y el boletín arrastra erratas reales —«normas de uso de uso», «los
seres no sienten»— que conviene dejar tal cual y anotar, no «corregir».

## Licencia

Los apuntes en `modo: original` (el caso normal) son elaboración propia: no
son obra derivada de ninguna fuente, así que la licencia la elige quien los
escribe. El tema piloto usa **CC BY-SA 4.0**; es la recomendada por defecto
para el resto del proyecto, salvo que se decida otra cosa.

Los apuntes en `modo: derivado` (la excepción) heredan la licencia de la
fuente que adaptan — por ejemplo, CC BY-NC-SA 4.0 si adaptan Marea Verde.

Los scripts del repositorio pueden usarse libremente.
