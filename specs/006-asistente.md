# 006 · Primera ejecución y motores
- La primera visita ofrece conectar una suscripción, usar una clave del centro o continuar sin IA. Mis cuentas permite volver al asistente.
- Solo tras confirmación se descarga el instalador del programa elegido. Se comprueba su huella antes de ejecutarlo como usuario. El inicio de sesión se realiza en el programa oficial. La comprobación no pide generar contenido.
- Las claves se introducen localmente. Solo viajan al destino fijo del proveedor elegido. Se valida el catálogo, se elige un modelo y se guarda con permisos privados. El docente puede borrar la configuración. Los informes nunca incluyen claves.
- Las API requieren autorización de gasto en cada trabajo, también para las páginas y al editar. Un motor de texto permite seis dictámenes. Se necesita una revisión visual adicional para aprobar.
- Las pruebas usan programas y servicios simulados, además de navegadores reales y documentos de prueba.

## Primer contacto, seguridad de la clave y foco (UX diciembre 2026)

Criterios verificables:

1. La bienvenida explica antes de cualquier clic qué opciones usan cuota de un plan, cuáles instalan un programa y cuáles son claves de API que pueden cobrar; cada tarjeta incluye requisito y capacidad («Solo texto» o «Texto y páginas»). La vía manual (Gemini o Claude en otra pestaña) y «Tengo una clave de acceso (API)» son visibles sin scroll en 320×750. Se conserva «Continuar sin IA» con una nota de que no desactiva nada y se ofrece «Volver al apunte».
2. La clave escrita se conserva en memoria mientras el diálogo siga abierto y solo se vuelve a mostrar en el campo de contraseña del mismo proveedor; nunca aparece en el HTML renderizado ni en informes. Al guardar, borrar o cerrar el diálogo se descarta. Cerrar con una clave validada sin guardar pide confirmación accesible dentro del diálogo.
3. Las operaciones asíncronas del diálogo (`operacion`) anuncian el error en `#mensajeGuia` con `role="alert"`, `tabindex="-1"` y foco; tras éxito sin cambio de pantalla devuelven el foco al botón; con cambio de pantalla lo deja en el título del paso. El servidor traduce 401/403 a «La clave no es válida o ha caducado. Vuelve a copiarla desde la web del proveedor.» y conserva el código y la pista de cuenta/modelo/cuota para el resto de errores HTTP.
4. «Comprobar mi sesión» no se ofrece antes de instalar el programa o, en ChatGPT, antes de iniciar el acceso; el mensaje de sesión ausente nombra la acción pendiente. Instalar un programa solo ocurre tras confirmación y el diálogo avisa de que se ejecutará para el usuario de Linux.
5. La numeración de pasos del diálogo es coherente (1 bienvenida/Mis cuentas, 2 conexión/acceso/modelo, 3 cuenta o servicio listo), no repite «3 de 3» y el eyebrow se expone como «Paso N de 3».
6. En 320 px no hay desbordamiento horizontal ni del diálogo. Los botones de volver llevan la clase `volver`; las acciones principales son de al menos 44 px y el foco no queda en `body` tras errores o cierres.
7. La bienvenida y «Mis cuentas» ofrecen la vía manual y la clave de API en zona visible, marcan la capacidad de cada cuenta y recalcan que conectar no inicia ningún trabajo.
