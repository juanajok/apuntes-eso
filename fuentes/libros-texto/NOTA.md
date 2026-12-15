# Libros de texto comerciales — cuarentena

Aquí van los PDF de libros de texto de editoriales (Anaya, Santillana, SM,
Edelvives, Oxford, Bruño, Vicens Vives, Edebé, McGraw Hill, Editex…) a los
que tengas **acceso legítimo**: comprados, del departamento, del centro.

No hay descargador y no lo va a haber. Se incorporan a mano.

## Cómo añadir un libro

1. Copia el PDF a `archivos/`, con un nombre que diga de qué es:

   ```
   archivos/anaya-3eso-fyq-2023.pdf
   archivos/santillana-1eso-matematicas-2022.pdf
   ```

2. Añade su fila a `MANIFIESTO.csv` (las columnas están abajo).

3. Extrae su texto, que es lo que necesita el detector de solapamiento:

   ```bash
   python3 extraccion/extraer.py fuentes/libros-texto/archivos
   ```

Nada más. `archivos/` está gitignorado por la regla `fuentes/*/archivos/`,
así que los PDF no se suben al repositorio; solo se versiona el manifiesto,
que es el registro de qué se consultó.

## Cómo se pueden usar

Igual que el resto de la cuarentena, y esto no es una zona gris del
proyecto sino su política central (ver `APUNTES.md`, "Uso de fuentes:
enseñan, no se copian"):

- **`modo: original` — sí.** Se leen para entender qué entra en el tema, en
  qué orden, con qué nivel de exigencia y qué tipo de ejercicios son
  habituales. Eso son ideas y hechos, no expresión, y no los protege el
  copyright. El apunte se escribe desde cero.
- **`modo: derivado` — nunca.** El validador lo bloquea porque
  `libros-texto` no está en `IDS_APROBADOS`, y no debe añadirse: adaptar el
  texto de un libro de texto comercial es exactamente lo que su licencia no
  permite.

El control de verdad no es la lista blanca, es `scripts/solapamiento.py`:
compara el apunte contra el texto extraído de **todas** las fuentes, y en
modo original cualquier coincidencia literal de 10 palabras hace fallar la
validación. Por eso el paso 3 de arriba no es opcional — si no extraes el
texto, el detector no puede vigilar esta fuente.

## Cómo citarlo en un apunte

```yaml
modo: original
licencia: "CC BY-SA 4.0"
fuentes:
  - id: libros-texto
    documento: "anaya-3eso-fyq-2023.pdf"
    autoria: "Anaya (todos los derechos reservados)"
    uso: "consulta del alcance y la secuencia del tema. Contenido de elaboración propia."
```

El validador emitirá un aviso informativo recordando que es una fuente de
cuarentena. Es correcto que lo haga: no bloquea, avisa.

## Qué NO poner aquí

Material descargado de webs que redistribuyen libros de editoriales sin ser
las titulares de los derechos. No es lo mismo tener acceso legítimo a un
libro que bajarlo de un sitio que no tenía derecho a publicarlo. La
diferencia no está en cómo se use después, sino en de dónde sale.

## Columnas del manifiesto

| columna | qué poner |
|---|---|
| `ruta_local` | `archivos/<fichero>.pdf` |
| `titulo` | título del libro o del tema |
| `editorial` | Anaya, Santillana, SM… |
| `materia` | Matemáticas, Física y Química, Biología y Geología |
| `curso` | 1º ESO, 2º ESO… |
| `anio` | año de edición, si se sabe |
| `origen` | de dónde salió tu copia (comprado, departamento…) |
| `fecha_incorporacion` | AAAA-MM-DD |
| `aviso` | déjalo en el valor por defecto |
