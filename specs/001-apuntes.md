# 001 · De la ficha a documentos de aula

El docente redacta y revisa el contenido en una única fuente QMD. El programa
crea la ficha curricular y automatiza la comprobación y la maquetación.
El libro Quarto es una publicación adicional con su propia selección de capítulos.

## Criterios de aceptación

1. Crear un tema en una de las once combinaciones de materia y curso genera
   nombre normalizado, título, número, asignatura, curso, vínculo curricular y
   marca de borrador. Rechazar números duplicados y grupos inexistentes sin
   alterar archivos.
2. Impedir que un borrador, una figura ausente o un anexo desvinculado pasen
   la validación. Comprobar la colección completa y las reglas de solapamiento.
3. Tras completar el borrador, generar Word editable y PDF A4 con título y
   contenido comprobables. Conservar fórmulas, figuras y la identidad elegida.
   Mantener separadas las salidas por centro, materia y curso.
4. Permitir generar un solo formato, también para cuadernos y soluciones.
   Devolver un código de error si falla la conversión y conservar los resultados
   anteriores. El original y el directorio de trabajo quedan libres de residuos.

5. Rechazar YAML inválido y números incoherentes. Extraer texto de PDF con
   Poppler o pdfminer.six y señalar con código de error los archivos fallidos.

## Verificación

Las pruebas de integración usan Quarto real y Poppler en una copia temporal.
La revisión de exactitud académica, licencias y legibilidad final es docente.
