# Science Bits — cuarentena

Fascículos en papel de la plataforma [Science Bits](https://science-bits.com/),
compartidos por Juanjo vía enlaces cortos `share.google` (redirección por
JavaScript, no resoluble con las herramientas automáticas del proyecto — por
eso esta fuente se ha incorporado subiendo los PDF directamente, no con un
`descargar.py` como las demás).

## Licencia — transcrita literalmente del propio documento

Cada PDF trae impresa esta nota, idéntica en los tres archivos:

> Este fascículo constituye la versión en papel de una unidad de aprendizaje
> multimedia de Science Bits. Su contenido procede de una obra digital
> multimedia disponible en science-bits.com...
>
> Se consiente la copia y reproducción de esta obra sin necesidad de
> autorización bajo las siguientes condiciones simultáneas:
> - Su utilización complementará el uso legal de la versión digital multimedia.
> - Su uso quedará restringido al ámbito escolar y educativo.
> - En caso de distribución, se realizará de forma gratuita.
> - **En ningún caso se modificará su contenido.**
>
> Para cualquier otro uso, queda prohibida la reproducción, distribución,
> comunicación pública o transformación de esta obra sin la autorización de
> los titulares del copyright.
>
> **Copyright: © International Science Teaching Foundation & Learning Bits
> S.L., 2025.**

Esto **no es una licencia abierta**. Es un permiso muy concreto (reproducir el
PDF sin modificarlo, en el aula, gratis, y solo si ya se tiene acceso legal a
la versión digital) que no cubre en absoluto lo que hace este proyecto:
generar contenido nuevo inspirado en el material. La cláusula "en ningún caso
se modificará su contenido" cierra la puerta a cualquier adaptación.

## Cómo se puede usar aquí

Exactamente igual que el resto de la cuarentena (`fuentes/fiquipedia-enlaces/`,
`fuentes/palomeras-vallecas/`): como **material de consulta** para que el LLM
entienda el alcance, la secuencia y el nivel de los temas de física y química,
nunca como texto a copiar. Ver `APUNTES.md`, "Uso de fuentes: enseñan, no se
copian".

- `science-bits` **no está** en `IDS_APROBADOS` de `scripts/validar.py`.
- En `modo: original`, un apunte puede citar `science-bits` como fuente
  consultada (el validador emite un aviso informativo, no bloquea), siempre
  que `scripts/solapamiento.py` no encuentre coincidencias literales.
- En `modo: derivado` sigue bloqueado sin excepción: esta fuente no tiene
  licencia que permita adaptar su contenido, así que el modo derivado nunca es
  aplicable aquí, no solo mientras no se apruebe.

## Contenido

| Archivo | Título | Materia | Curso probable |
|---|---|---|---|
| `l5e5403_es.pdf` | El movimiento | Física | 3º ESO (a confirmar) |
| `l5e5405_es.pdf` | Fuerzas | Física | 3º ESO (a confirmar) |
| `l5e5563_es.pdf` | Elementos y compuestos | Química | 3º ESO (a confirmar) |

El curso es una estimación por el contenido (cinemática y dinámica básicas,
tabla periódica); Science Bits no lo indica en la propia portada del
fascículo. Confirmar contra el currículo LOMLOE de Madrid antes de fiarse de
la etiqueta de curso al redactar un apunte.

## De los 11 enlaces originales

El usuario pasó 9 URLs `share.google` únicas (dos de las once líneas eran
repetidas). Ninguna se pudo resolver automáticamente: el fetch simple del
proyecto devuelve contenido vacío (redirección por JavaScript) y Claude in
Chrome no estaba conectado en ese momento. De ahí salieron estos 3 documentos
únicos (algunos enlaces apuntaban al mismo fascículo). Si quedan enlaces con
contenido distinto sin resolver, la vía que funciona es: abrir el enlace en un
navegador y subir el PDF resultante aquí, igual que estos tres.
