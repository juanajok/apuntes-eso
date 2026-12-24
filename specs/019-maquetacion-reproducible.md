# 019. Maquetación reproducible de tablas anchas (UX-69)

Estado: implementada y verificada con la versión `9cb1543e`.

## Problema

El resumen visual de `19c68485` es una tabla de seis columnas con celdas largas: al
exportarla se parten palabras y una fila se corta entre páginas. En `9cb1543e` se
sustituyó por fichas fuera de la aplicación. Antes de UX-69 la tabla volvía a
aparecer al exportar desde el QMD evaluado.

## Objetivo

Que el exportador (`preparar_maquetacion` en `scripts/apunte.py`) convierta esas tablas
en fichas al generar Word y PDF, sin modificar el QMD guardado ni su huella.

## Criterios de aceptación

1. El QMD guardado queda idéntico byte a byte tras exportar.
2. Una tabla ancha de texto se convierte en una ficha por fila: la primera celda es el
   título y cada celda restante lleva delante el nombre de su columna.
3. No se pierde, repite ni reordena ninguna celda. Se comprueba comparando el contenido.
4. No se convierten tablas numéricas, para rellenar (`___`), con casillas ni de pocas
   columnas. Las tablas dentro de bloques de código no se tocan. Tampoco las que
   tienen pie o identificador `#tbl-`, porque la ficha dejaría el pie suelto y la
   referencia sin destino.
5. La regla es determinista: mismo QMD, mismas fichas. No llama a ningún modelo.
6. Al exportar el QMD de `9cb1543e` se obtienen las cinco fichas del resumen, con el
   mismo contenido en Word y PDF. No se exige identidad de bytes: los archivos
   incluyen fechas.
7. Se registra un aviso cuando una tabla se ha convertido.

## Decisiones de presentación

- Se consideran tablas simples con barras exteriores, cinco columnas o más y
  al menos una celda de datos de 60 caracteres o más, sin espacios de borde.
  Ante estructura ambigua se conserva la tabla.
- Si la tabla sigue inmediatamente al título «Resumen visual», se abre
  página antes del título, igual que en `9cb1543e`. Se acepta el espacio
  libre anterior para mantener juntas las cinco obras. El resto de títulos
  conserva su paginación normal.

## Límites

La conversión mejora la legibilidad, no el contenido. La revisión docente de páginas
sigue siendo obligatoria en cada versión.

## Verificación

Las pruebas de `tests/test_maquetacion.py` cubren el umbral, las exclusiones,
el orden de las celdas, las cercas de código y la repetición de la transformación.
En un recorrido de 420 apuntes del catálogo y el QMD de `9cb1543e`, solo se
transformó el resumen de esta unidad. La exportación a un directorio temporal
conservó la huella del QMD y los 66 huecos en cada formato. El XML del cuerpo
de Word coincidió con el de la copia manual. Las 13 páginas del PDF coincidieron
al rasterizarlas con el lado mayor a 950 píxeles. La aplicación incorpora el
aviso al informe y la CLI lo imprime una sola vez por tabla.
