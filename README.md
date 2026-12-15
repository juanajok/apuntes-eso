# Apuntes de Ciencias · ESO · Comunidad de Madrid

Una fuente QMD por documento. El catálogo inicial reúne 140 temas, 140
cuadernos, 140 solucionarios y 96 figuras de Matemáticas, Física y Química
y Biología y Geología. Se puede publicar sin centro o con los perfiles
de San Gabriel e IES La Fortuna.

## Para docentes · Abrir con doble clic

Abre [Crear apuntes.html](Crear%20apuntes.html) en un navegador moderno.
Puedes llevarte solo ese archivo. Elige asignatura, curso y tema, ajusta las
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
