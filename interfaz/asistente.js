"use strict";
let motores;
const nombresPlan={chatgpt:"ChatGPT",claude:"Claude",codex:"Codex",agy:"Google",grok:"Grok",ollama:"Ollama"};
const requisitosPlan={
  chatgpt:{coste:"Usa tu plan",para:"Entras con tu cuenta de ChatGPT, como en su web."},
  claude:{coste:"Usa tu suscripción",detalle:"Instala Claude Code",para:"Para quien paga una suscripción de Claude."},
  codex:{coste:"Usa tu plan de ChatGPT",detalle:"Instala Codex",para:"Otra forma de usar ChatGPT. Si no conoces Codex, elige «Conectar ChatGPT»."},
  agy:{coste:"Requiere acceso",detalle:"Instala Google Antigravity",para:"Necesita Google Antigravity. Tener Gemini en el centro puede no ser suficiente."},
  grok:{coste:"Requiere plan con Grok Build",detalle:"Instala Grok Build",para:"Necesita un plan de Grok que incluya Grok Build."}
};
const descripcionPlan={
  chatgpt:"Inicia sesión con tu cuenta de ChatGPT. No requiere instalar otro programa. Al usarla se consumirá la cuota de tu plan; Aula Clara no cobra por consulta.",
  claude:"Usaremos Claude Code, el programa oficial de Anthropic, con tu suscripción de Claude. Se consumirá la cuota de tu plan.",
  codex:"Usaremos el programa oficial Codex con tu plan de ChatGPT. Se consumirá la cuota de tu plan.",
  agy:"Necesitas acceso a Google Antigravity. Algunas cuentas educativas solo permiten usar el chat de Gemini. Si no puedes entrar, consulta al responsable del centro. Solo revisa texto: para las páginas de Word y PDF necesitarás otra cuenta.",
  grok:"Necesitas un plan que incluya Grok Build. El acceso al chat de Grok por sí solo puede ser insuficiente. Solo revisa texto: para las páginas de Word y PDF necesitarás otra cuenta."
};
const descripcionGestion={
  claude:"Para cerrar sesión, usa la opción de cerrar sesión de Claude Code o de claude.ai. Después pulsa «Comprobar de nuevo».",
  codex:"Para cerrar sesión, usa la opción de cerrar sesión de Codex o de chatgpt.com. Después pulsa «Comprobar de nuevo».",
  agy:"Para cerrar sesión, usa la opción de cerrar sesión de Google Antigravity o cierra sesión en tu cuenta de Google. Después pulsa «Comprobar de nuevo».",
  grok:"Para cerrar sesión, usa la opción de cerrar sesión de Grok Build o cierra sesión en tu cuenta de xAI. Después pulsa «Comprobar de nuevo»."
};
let borradoresApi={};
let estadoGuia="";
let intentoChatgpt=false;
let enlaceChatgpt="";

function accion(titulo,fn,clase="cuenta"){
  const b=nodo("button",titulo,clase);b.type="button";b.onclick=fn;return b;
}
function volverLink(texto,fn){return accion(texto,fn,"link volver");}
function campoGuia(titulo,input){const l=nodo("label",titulo);l.append(input);return l;}
function capacidad(p){return motores.texto.includes(p)?"Solo texto":"Texto y páginas";}
function esApi(p){return Boolean(motores.servicios&&Object.hasOwn(motores.servicios,p));}
function descartarBorradores(){borradoresApi={};}
function claveSinGuardar(){
  return Object.keys(borradoresApi).find(p=>borradoresApi[p]&&borradoresApi[p].validada)||"";
}
function cerrarGuiaAhora(){
  descartarBorradores();estadoGuia="";intentoChatgpt=false;enlaceChatgpt="";
  try{localStorage.setItem("aula.bienvenida","vista")}catch{}
  const modal=$("modal");if(modal&&modal.open)modal.close();
}
function cerrarGuia(){
  if(estadoGuia==="confirmar-cierre"){
    const p=claveSinGuardar();estadoGuia="";
    if(p)formularioApi(p);else cerrarGuiaAhora();
    return;
  }
  const p=claveSinGuardar();
  if(p){confirmarCierre(p);return;}
  cerrarGuiaAhora();
}
function confirmarCierre(p){
  estadoGuia="confirmar-cierre";
  const nombre=motores.servicios[p]?.nombre||p;
  pasoGuia("¿Cerrar sin guardar la clave?","Clave sin guardar",
    nodo("p","Has comprobado la clave de "+nombre+", pero aún no la has guardado en este equipo. Si cierras ahora, tendrás que volver a escribirla."),
    nodo("p","El proveedor ya ha validado la clave; Aula Clara no la ha guardado ni ha iniciado ninguna consulta de redacción.","note"),
    accion("Seguir configurando",()=>{estadoGuia="";formularioApi(p);},"primary"),
    accion("Cerrar sin guardar",()=>{descartarBorradores();estadoGuia="";cerrarGuiaAhora();},"cuenta"));
}
function pasoGuia(titulo,paso,...elementos){
  const aviso=nodo("p","","mensajeGuia");aviso.id="mensajeGuia";aviso.setAttribute("role","status");
  const indicador=paso?nodo("div",/^\d/.test(paso)?"Paso "+paso:paso,"eyebrow"):null;
  if(indicador&&/^\d/.test(paso)){
    indicador.setAttribute("role","group");
    indicador.setAttribute("aria-label","Paso "+paso.replace(" · ",": "));
  }
  panel(titulo,indicador,...elementos,aviso);
  $("modal").scrollTop=0;
  $("cabecera").tabIndex=-1;$("cabecera").focus();
}
function atras(){return volverLink("← Volver a mis cuentas",()=>inicioGuia(false));}
function operacion(titulo,espera,ejecutar,clase="primary"){
  const b=accion(titulo,async()=>{
    const salida=$("mensajeGuia");
    if(!salida)return;
    salida.setAttribute("role","status");
    salida.tabIndex=-1;
    salida.textContent=espera;
    b.disabled=true;
    let exito=false;
    try{
      await ejecutar(salida);
      exito=true;
      if(salida.isConnected)salida.setAttribute("role","status");
    }catch(e){
      if(salida.isConnected){
        salida.setAttribute("role","alert");
        salida.tabIndex=-1;
        salida.textContent=e.message;
        salida.scrollIntoView({block:"nearest"});
        salida.focus({preventScroll:true});
      }
    }finally{
      b.disabled=false;
      if(exito&&salida.isConnected&&b.isConnected&&(document.activeElement===document.body||document.activeElement===null)){
        b.focus({preventScroll:true});
      }
    }
  },clase);
  return b;
}
function anunciarUso(texto){
  let aviso=document.getElementById("avisoUsoCuenta");
  if(!aviso){
    aviso=nodo("p","","note");
    aviso.id="avisoUsoCuenta";aviso.setAttribute("role","status");
    $("inicio").querySelector(".grid").before(aviso);
  }
  aviso.textContent=texto;
  // Al elegir la cuenta en el diálogo, el resultado debe quedar a la vista.
  if($("modal").open)aviso.scrollIntoView({block:"center"});
}
function limpiarAnuncioUso(){
  const aviso=document.getElementById("avisoUsoCuenta");
  if(aviso)aviso.remove();
}
function serviciosSeleccionados(){
  const p=nuevo()?$("proveedor")?.value:"local";
  const r=$("revisor")?.value||"local";
  const v=$("visual")?.value||"local";
  let extras=[];
  try{if(typeof reparto==="function"&&typeof revisoresExtra==="function")extras=revisoresExtra(reparto());}catch{}
  return [...new Set([p,r,v,...extras].filter(Boolean))];
}
function hayPagoSeleccionado(){return serviciosSeleccionados().some(p=>esApi(p));}
function reajustarSeguro(){
  if($("seguro").checked)return false;
  if(hayPagoSeleccionado())return false;
  $("seguro").checked=true;
  return true;
}
function usarPlan(p){
  descartarBorradores();
  recordar(p);manual=false;
  proveedores(true);
  $("proveedor").value=p;
  if(nuevo())$("revisor").value=p;
  refrescar();
  if(reajustarSeguro()){proveedores();if(nuevo())$("revisor").value=p;refrescar();}
  if(nuevo()){
    anunciarUso(capacidad(p)==="Solo texto"
      ?"Se usará "+etiquetasIA[p]+" para revisar solo el texto. Falta una cuenta para las páginas de Word y PDF."
      :"Se usará "+etiquetasIA[p]+" para redactar y revisar el texto y las páginas.");
  }else{
    anunciarUso(nombresPlan[p]+" está lista. Para crear un tema con esta cuenta, elige «Nuevo con IA». Los temas del catálogo se comprueban en este equipo y no la usan, salvo que la elijas en «¿Cómo quieres revisar el apunte?».");
  }
  cerrarGuia();
}
function usarApi(p){
  if(soloRecomendadas()&&!catalogo.motores_recomendados.includes(p)){
    mostrarIncompatible();
    return;
  }
  const desdeFormulario=!$("modal").open;
  descartarBorradores();
  $("seguro").checked=false;
  manual=false;
  recordar(p);
  proveedores();
  $("proveedor").value=p;
  if(nuevo()||desdeFormulario)$("revisor").value=p;
  refrescar();
  const solo=capacidad(p)==="Solo texto";
  if((nuevo()||desdeFormulario)&&solo){
    $("explica").textContent+=" Este servicio solo revisa texto. Elige otra cuenta para comprobar las páginas de Word y PDF.";
  }
  const nombre=motores.servicios[p].nombre;
  if(nuevo()||desdeFormulario){
    anunciarUso("Se usará "+nombre+(solo?" (solo texto)":"")+" para revisar "+(solo?"el texto":"el texto y las páginas")+" y se han permitido los cargos.");
  }else{
    anunciarUso(nombre+" está lista y has permitido sus cargos. Para crear un tema con esta cuenta, elige «Nuevo con IA». Los temas del catálogo se comprueban en este equipo y no la usan, salvo que la elijas en «¿Cómo quieres revisar el apunte?».");
  }
  cerrarGuia();
}
function mostrarIncompatible(){
  pasoGuia("Esta cuenta no admite las fuentes seleccionadas","Cuenta no compatible",
    nodo("p","Para mantener la búsqueda limitada a sitios recomendados, elige otra cuenta compatible o desmarca «Limitar la búsqueda a sitios recomendados». La revisión con IA se elige en el formulario."),
    accion("Cambiar las fuentes en el formulario",()=>{descartarBorradores();if($("modal").open)window.focoTrasCerrarGuia="#soloRecomendadas";cerrarGuia();$("soloRecomendadas").focus({preventScroll:true});},"primary"),
    atras(),
    volverLink("Volver al apunte",()=>{descartarBorradores();cerrarGuia();}));
}
async function datosGuia(){
  [cuentas,motores]=await Promise.all([api("cuentas"),api("motores")]);
  etiquetasIA.ollama="Ollama · "+(cuentas.ollama||"En este equipo");
  for(const [p,s] of Object.entries(motores.servicios)){
    etiquetasIA[p]=s.nombre+" · API"+(cuentas[p]?" · "+cuentas[p]:"");
  }
}
async function misCuentas(){
  const espera=nodo("p","Buscando cuentas y modelos en este equipo…");
  panel("Mis cuentas",espera);
  try{
    await datosGuia();
    if(!espera.isConnected)return;
    proveedores();refrescar();inicioGuia(false);
  }catch(e){
    if(!espera.isConnected)return;
    const error=nodo("p",e.message,"warn");
    error.setAttribute("role","alert");error.tabIndex=-1;
    panel("Mis cuentas",error,accion("Reintentar",misCuentas));
    error.focus({preventScroll:true});
  }
}
function preferirManual(){
  const modal=$("modal");
  const radio=document.querySelector('input[name="modo"][value="nuevo"]');
  if(radio)radio.checked=true;
  if($("soloRecomendadas")?.checked)$("soloRecomendadas").checked=false;
  manual=true;
  proveedores(true);
  $("proveedor").value="gemini-web";
  descartarBorradores();
  if(modal&&modal.open)window.focoTrasCerrarGuia="#titulo";
  cerrarGuia();
  refrescar();
  const titulo=$("titulo");
  if(titulo&&!titulo.hidden&&!titulo.closest("[hidden]"))titulo.focus({preventScroll:true});
  anunciarUso("Redacción manual con Gemini seleccionada. Aula Clara no generará cargos; el mensaje se prepara para que lo envíes desde tu cuenta.");
}
window.preferirManual=preferirManual;
function tarjeta(titulo,detalle,etiquetas,fn){
  const b=accion("",fn,"planIA");
  b.append(nodo("span",titulo,"tituloTarjeta"),nodo("small",detalle));
  const fila=nodo("span","","chips");
  for(const e of etiquetas.filter(Boolean))fila.append(nodo("span",e,"chip"));
  if(fila.childElementCount)b.append(fila);
  return b;
}
function grupoTarjetas(titulo,...tarjetas){
  const zona=nodo("section","","grupoCuentas");
  zona.append(nodo("h3",titulo),...tarjetas);
  return zona;
}
function cuentaConectada({nombre,estado,detalle,enUso,botones}){
  const zona=nodo("div","","cuentaConectada"),cabecera=nodo("div","","cabeceraCuenta");
  cabecera.append(nodo("strong",nombre));
  if(enUso)cabecera.append(nodo("span","En uso en este apunte","chip activo"));
  const fila=nodo("div","","botonesCuenta");
  fila.append(...botones.filter(Boolean));
  zona.append(cabecera,nodo("p","✓ "+estado,"listo"),nodo("p",detalle,"note"),fila);
  return zona;
}
const queRevisa=p=>capacidad(p)==="Solo texto"
  ?"Solo texto: tendrás que revisar tú cómo quedan las páginas de Word y PDF."
  :"Texto y páginas: también puede revisar cómo quedan el Word y el PDF.";
function tarjetaPlan(p){
  const req=requisitosPlan[p];
  const instalar=p==="chatgpt"?"Sin instalar nada":motores.programas[p].instalado?"Programa ya instalado":req.detalle;
  return tarjeta("Conectar "+(p==="codex"?"Codex":nombresPlan[p]),req.para,[req.coste,instalar,capacidad(p)],()=>conectarPlan(p));
}
function inicioGuia(primera){
  const compatible=p=>!soloRecomendadas()||catalogo.motores_recomendados.includes(p);
  const planes=suscripciones.filter(p=>cuentas[p]),claves=Object.keys(motores.servicios).filter(p=>cuentas[p]);
  const enUso=nuevo()?serviciosSeleccionados():[];
  const conectadas=[];
  for(const p of planes.filter(compatible)){
    const nombre=p==="ollama"?"Ollama":etiquetasIA[p];
    conectadas.push(cuentaConectada({nombre,estado:nombresPlan[p]+" conectado",enUso:enUso.includes(p),
      detalle:(p==="ollama"?"Funciona en este equipo, sin coste. ":"Usa la cuota de tu plan, sin cargos por consulta. ")+queRevisa(p),
      botones:[accion("Usar "+nombre,()=>usarPlan(p)),p!=="ollama"&&gestionar(p)]}));
  }
  for(const p of claves.filter(compatible)){
    const nombre=motores.servicios[p].nombre;
    conectadas.push(cuentaConectada({nombre,estado:"Clave guardada · Modelo "+cuentas[p],enUso:enUso.includes(p),
      detalle:"De pago: puede cobrar por consulta. "+queRevisa(p),
      botones:[botonUsarApi(p,{volver:()=>inicioGuia(false)}),accion("Configurar "+nombre,()=>formularioApi(p))]}));
  }
  const n=conectadas.length,piezas=[];
  piezas.push(nodo("p",primera
    ?"Aquí preparas apuntes en Word y PDF. Puedes empezar ahora mismo sin cuenta, o conectar tu IA para crear temas nuevos."
    :n?(n===1?"Tienes 1 cuenta lista para usar.":"Tienes "+n+" cuentas listas para usar.")
      :"Todavía no hay ninguna cuenta conectada. Sin cuenta puedes usar los temas ya preparados.","estadoCuentas"));
  if(n)piezas.push(grupoTarjetas("Tus cuentas",...conectadas));
  if([...planes,...claves].some(p=>!compatible(p))){
    piezas.push(nodo("p","Hay cuentas o claves guardadas que no se pueden usar mientras «Limitar la búsqueda a sitios recomendados» esté marcada. Desmárcala en el formulario o elige otro servicio.","note"));
  }
  const manual=tarjeta("Crear un tema nuevo sin configurar cuentas",
    "Copias un mensaje, lo pegas en Gemini o Claude en otra pestaña y traes la respuesta. Te guiamos paso a paso."
      +(soloRecomendadas()?" Se desactivará «Limitar la búsqueda a sitios recomendados».":""),
    ["Sin coste","Sin instalar nada"],()=>preferirManual());
  const sinCuenta=[];
  if(primera)sinCuenta.push(tarjeta("Continuar sin IA","Usa los temas ya preparados. Podrás conectar una cuenta cuando quieras.",["Sin coste"],cerrarGuia));
  sinCuenta.push(manual);
  const pendientes=suscripciones.filter(p=>p!=="ollama"&&!cuentas[p]&&compatible(p));
  const habituales=["chatgpt","claude"].filter(p=>pendientes.includes(p)).map(tarjetaPlan);
  habituales.push(tarjeta("Tengo una clave de acceso (API)","Para quien ya tiene una clave de DeepSeek, OpenAI, Google u otro servicio.",
    ["De pago por consulta"],()=>formularioApi()));
  const grupoConectar=grupoTarjetas(n?"Conectar otra cuenta":"Conectar tu cuenta",
    nodo("p","Conectar no envía ni cobra nada. Los planes usan la cuota de tu suscripción; las claves pueden cobrar por consulta. Solo se instala un programa si lo eliges y lo confirmas.","note"),...habituales);
  const otras=pendientes.filter(p=>!["chatgpt","claude"].includes(p));
  if(otras.length){
    const mas=nodo("details","","masCuentas");
    mas.append(nodo("summary","Ver más opciones: "+otras.map(p=>nombresPlan[p]).join(", ")),...otras.map(tarjetaPlan));
    grupoConectar.append(mas);
  }
  const ayuda=nodo("details","","ayudaCuentas");
  ayuda.append(nodo("summary","¿No sabes cuál elegir?"),
    nodo("p","Si ya usas ChatGPT, elige «Conectar ChatGPT»: es lo más sencillo, porque no hay que instalar nada. Si tu cuenta es gratuita, puede que no permita usar aplicaciones conectadas."),
    nodo("p","Si pagas Claude, elige «Conectar Claude». Hay que instalar un programa en este ordenador."),
    nodo("p","Si solo tienes la cuenta de Google de tu centro, elige «Crear un tema nuevo sin configurar cuentas» y usa Gemini."),
    nodo("p","Si no sabes qué es una clave de API, no la necesitas."));
  const grupoSin=grupoTarjetas("Sin conectar nada",...sinCuenta);
  piezas.push(ayuda,...(primera?[grupoSin,grupoConectar]:[grupoConectar,grupoSin]),volverLink("Volver al apunte",cerrarGuia));
  pasoGuia(primera?"Te damos la bienvenida a Aula Clara":"Mis cuentas","",...piezas);
}
function gestionar(p){
  const b=accion("Gestionar",()=>p==="chatgpt"?gestionarChatgpt():gestionarPlan(p));
  b.setAttribute("aria-label","Gestionar "+(p==="chatgpt"?"ChatGPT":etiquetasIA[p]));
  return b;
}
function completado(p){
  const solo=capacidad(p)==="Solo texto";
  const conNuevo=nuevo();
  const piezas=[];
  if(solo){
    piezas.push(nodo("p","Hemos encontrado tu sesión. Cuenta lista para texto; falta una cuenta para las páginas de Word y PDF. Si la usas para revisar, se usará la cuota de tu plan."));
    piezas.push(nodo("p","Este servicio solo revisa texto. Podrás descargar un borrador; para revisar las páginas de Word y PDF, elige otra cuenta en el formulario."+(conNuevo?"":" En «Del catálogo» la revisión es local; para usar esta cuenta, elige «Nuevo con IA» o selecciónala en el formulario.")));
  }else{
    piezas.push(nodo("p","Hemos encontrado tu sesión. Al usar esta cuenta se usará la cuota de tu plan. Comprueba los límites de tu cuenta."));
    piezas.push(nodo("p","Revisa las soluciones y las páginas antes de compartir los documentos. "+(conNuevo
      ?"Podrás redactar y revisar el texto y las páginas."
      :"Podrás redactar y revisar el texto y las páginas cuando elijas «Nuevo con IA» o selecciones esta cuenta en el formulario; en «Del catálogo» la revisión es local.")));
  }
  piezas.push(accion("Usar esta cuenta",()=>usarPlan(p),"primary"),atras());
  pasoGuia(solo?"Cuenta lista para texto":"Tu cuenta está lista",solo?"2 de 2 · Cuenta lista para texto":"2 de 2 · Todo preparado",...piezas);
}
function conectarPlan(p){
  if(p==="chatgpt"){
    if(cuentas.chatgpt){gestionarChatgpt();return;}
    const piezas=[nodo("p",descripcionPlan.chatgpt)];
    if(!intentoChatgpt){
      piezas.push(nodo("p","Autoriza el uso de tu plan y vuelve a esta pestaña. Después podrás comprobar tu sesión."),
        operacion("Continuar con ChatGPT","Abriendo ChatGPT…",async salida=>{
          const ventana=window.open("about:blank","_blank");
          if(ventana)ventana.opener=null;
          try{
            const url=await api("conectar",{});
            if(ventana)ventana.location.replace(url);
            enlaceChatgpt=url;intentoChatgpt=true;
            if(salida.isConnected)conectarPlan("chatgpt");
          }catch(e){if(ventana)ventana.close();throw e}
        },"login"));
    }else{
      piezas.push(nodo("p","Ya hemos abierto el acceso a ChatGPT. Completa el inicio de sesión en la otra pestaña y pulsa «Comprobar mi sesión»."),
        operacion("Comprobar mi sesión","Buscando tu sesión…",async salida=>{
          if(!intentoChatgpt)throw Error("Primero pulsa «Continuar con ChatGPT» y completa el inicio de sesión.");
          await datosGuia();
          if(!cuentas.chatgpt)throw Error("Aún no encontramos tu sesión. Completa el inicio de sesión en ChatGPT y vuelve a comprobarla.");
          intentoChatgpt=false;enlaceChatgpt="";
          if(salida.isConnected)completado("chatgpt");
        },"cuenta"));
      if(enlaceChatgpt)piezas.push(externo("Si no se abrió, pulsa aquí para entrar en ChatGPT",enlaceChatgpt));
    }
    piezas.push(atras());
    pasoGuia("Conectar ChatGPT","1 de 2 · Conecta tu cuenta",...piezas);
    return;
  }
  const programa=motores.programas[p];
  const piezas=[nodo("p",descripcionPlan[p])];
  if(!programa.instalado){
    piezas.push(nodo("p","Se descargará el instalador oficial de "+programa.nombre+" y se ejecutará para tu usuario de Linux. Puede añadir accesos y ajustar el inicio de la terminal. Instálalo solo si tienes permiso del centro."),
      operacion("Instalar "+programa.nombre,"Instalando… Puede tardar unos minutos.",async salida=>{
        await api("instalar",{proveedor:p,confirmar:true});
        await datosGuia();if(salida.isConnected)conectarPlan(p);
      }));
  }else{
    piezas.push(nodo("p","✓ "+programa.nombre+" ya está instalado. Se abrirá la página del proveedor. Inicia sesión allí y vuelve aquí. Aula Clara no necesita tu contraseña."),
      operacion("Iniciar sesión en "+nombresPlan[p],"Esperando a que termines en el navegador…",async salida=>{
        cuentas=await api("entrar",{proveedor:p,confirmar:true});
        if(!cuentas[p])throw Error("No hemos podido confirmar la suscripción. Comprueba que tu plan admite "+programa.nombre+".");
        if(salida.isConnected)completado(p);
      }),
      operacion("Comprobar mi sesión","Buscando tu sesión…",async salida=>{
        if(!motores.programas[p]?.instalado)throw Error("Primero instala "+programa.nombre+".");
        await datosGuia();
        if(!cuentas[p])throw Error("Aún no encontramos tu sesión. Pulsa «Iniciar sesión en "+nombresPlan[p]+"» y vuelve a comprobarla.");
        if(salida.isConnected)completado(p);
      },"cuenta"));
  }
  piezas.push(atras());
  pasoGuia("Conectar "+nombresPlan[p],"1 de 2 · Conecta tu cuenta",...piezas);
}
function gestionarChatgpt(){
  pasoGuia("Gestionar ChatGPT","Tu cuenta",
    nodo("p","ChatGPT conectado. Aula Clara usará la cuota de tu plan cuando elijas ChatGPT para redactar o revisar. No guarda tu contraseña."),
    nodo("p","Para cambiar de cuenta, desconecta y vuelve a conectar. Si quieres revisar el uso de tu plan, abre la web de ChatGPT.","note"),
    externo("Gestionar uso en ChatGPT","https://chatgpt.com/settings/usage"),
    accion("Desconectar ChatGPT",()=>confirmarDesconectarChatgpt(),"cuenta"),
    atras());
}
function confirmarDesconectarChatgpt(){
  pasoGuia("¿Desconectar ChatGPT?","Tu cuenta",
    nodo("p","Dejarás de usar tu plan de ChatGPT en Aula Clara. Se borrará la sesión guardada en este equipo; podrás volver a conectarla cuando quieras."),
    operacion("Sí, desconectar ChatGPT","Cerrando la sesión…",async salida=>{
      cuentas=await api("desconectar",{});
      if(cuentas.chatgpt)throw Error("No hemos podido cerrar la sesión de ChatGPT en este equipo. Inténtalo de nuevo o cierra sesión en tu cuenta de ChatGPT.");
      if(preferida()==="chatgpt")recordar("");
      proveedores();refrescar();
      if(salida.isConnected)pasoGuia("ChatGPT desconectado","Tu cuenta",
        nodo("p","Hemos borrado la sesión de ChatGPT de este equipo. Ya no se usará tu plan hasta que vuelvas a conectarlo."),
        accion("Volver a mis cuentas",()=>inicioGuia(false),"primary"),
        volverLink("Volver al apunte",cerrarGuia));
    },"primary"),
    volverLink("No, volver",()=>gestionarChatgpt()));
}
function gestionarPlan(p){
  const programa=motores.programas[p];
  const nombre=programa?.nombre||nombresPlan[p];
  pasoGuia("Gestionar "+etiquetasIA[p],"Tu cuenta",
    nodo("p","La sesión de "+nombre+" se gestiona desde el propio programa o desde la web del proveedor. Aula Clara no guarda tu contraseña ni puede cerrar esa sesión por ti."),
    nodo("p",descripcionGestion[p]||"Para cerrar sesión, usa la opción de cerrar sesión del programa o de la web del proveedor. Después pulsa «Comprobar de nuevo»."),
    nodo("p","Cuando cierres la sesión allí, pulsa «Comprobar de nuevo» para confirmar que Aula Clara ya no la detecta.","note"),
    operacion("Comprobar de nuevo","Comprobando la sesión…",async salida=>{
      await datosGuia();
      if(cuentas[p])throw Error("Seguimos detectando la sesión de "+nombre+". Ciérrala desde el programa o la web del proveedor y vuelve a comprobarla.");
      if(salida.isConnected)pasoGuia("Sesión cerrada","Tu cuenta",
        nodo("p","Ya no detectamos la sesión de "+nombre+". Puedes volver a conectar la cuenta cuando quieras."),
        accion("Volver a mis cuentas",()=>inicioGuia(false),"primary"),
        volverLink("Volver al apunte",cerrarGuia));
    },"cuenta"),
    atras());
}
function botonUsarApi(p,{clase="cuenta",volver=()=>inicioGuia(false)}={}){
  const nombre=motores.servicios[p].nombre;
  const texto="Permitir cargos y usar "+nombre+(capacidad(p)==="Solo texto"?" (solo texto)":"")+"…";
  return accion(texto,()=>confirmarUsarApi(p,volver),clase);
}
function confirmarUsarApi(p,volver){
  const nombre=motores.servicios[p].nombre;
  const solo=capacidad(p)==="Solo texto";
  const conIA=nuevo();
  const texto=conIA
    ?"Al permitir cargos se desmarca «Bloquear los servicios de pago» y "+nombre+" podrá usarse en este apunte. Cada trabajo puede generar varias consultas y el coste total se desconoce."+(solo?" Este servicio solo revisa texto: falta una cuenta para las páginas de Word y PDF.":"")
    :"En «Del catálogo» la revisión del apunte es local. Al permitir cargos, "+nombre+" quedará disponible para cuando elijas «Nuevo con IA» o lo selecciones en el formulario; cada consulta puede generar un cargo.";
  pasoGuia("¿Permitir cargos y usar "+nombre+"?","Permitir cargos",
    nodo("p",texto),
    nodo("p","Guardar la clave no inicia ninguna consulta. Esta autorización permite usar la clave en los trabajos que inicies.","note"),
    accion("Sí, permitir cargos y usar "+nombre,()=>usarApi(p),"primary"),
    volverLink("No, volver",volver));
}
const serviciosHabituales=["deepseek","openai","anthropic","gemini","xai","mistral"];
function rellenarServicios(select,actual){
  select.replaceChildren();
  const grupos=[["Servicios más habituales",serviciosHabituales],
    ["Otros proveedores",Object.keys(motores.servicios).filter(p=>!serviciosHabituales.includes(p))]];
  for(const [etiqueta,lista] of grupos){
    const grupo=document.createElement("optgroup");grupo.label=etiqueta;
    for(const p of lista){if(motores.servicios[p])grupo.append(new Option(motores.servicios[p].nombre,p));}
    if(grupo.childElementCount)select.append(grupo);
  }
  if(motores.servicios[actual])select.value=actual;
  else{
    const vacio=new Option("Elige un servicio","",true,true);vacio.disabled=true;
    select.prepend(vacio);select.value="";
  }
}
function selectorServicio(actual){
  const servicio=nodo("select","");servicio.id="servicioApi";
  rellenarServicios(servicio,actual);
  servicio.onchange=()=>{formularioApi(servicio.value);$("servicioApi").focus();};
  return servicio;
}
// Sin servicio preseleccionado: así ninguna clave se envía por error a otro proveedor.
function elegirServicio(){
  pasoGuia("Configura una clave de API","1 de 3 · Acceso con clave",
    nodo("p","Una clave de API es una contraseña larga que da el proveedor para usar su IA desde otros programas. Suele ser de pago. Si solo tienes una cuenta de chat, vuelve a «Mis cuentas»."),
    campoGuia("¿Con qué servicio quieres usar la clave?",selectorServicio("")),
    nodo("p","Elige el mismo servicio que aparece en la web donde has creado la clave. Si te han dado una clave de DeepSeek, elige DeepSeek.","note"),
    atras());
}
function formularioApi(actual){
  if(!actual){const pendientes=Object.keys(borradoresApi);actual=pendientes[0]||"";}
  if(!motores.servicios[actual]){elegirServicio();return;}
  const borrador=borradoresApi[actual];
  const clave=nodo("input","");clave.type="password";clave.autocomplete="off";clave.id="claveApi";
  clave.spellcheck=false;clave.maxLength=4096;
  if(borrador?.clave)clave.value=borrador.clave;
  const servicio=selectorServicio(actual);
  const nombre=motores.servicios[actual].nombre;
  const solo=capacidad(actual)==="Solo texto";
  const incompatible=soloRecomendadas()&&!catalogo.motores_recomendados.includes(actual);
  const guardada=motores.guardados.includes(actual);
  const intro=nodo("p","Una clave de API te la da el proveedor del servicio (no es tu contraseña web). Puede generar cargos por consulta. Si tienes una suscripción de chat, vuelve a «Mis cuentas».");
  const campo_servicio=campoGuia("¿Con qué servicio quieres usar la clave?",servicio);
  const ayuda_servicio=nodo("p","Elige el mismo servicio que aparece en la web donde has creado la clave. Si te han dado una clave de DeepSeek, elige DeepSeek.","note");
  const ayudaClave=nodo("details","");
  ayudaClave.append(nodo("summary","¿Qué es una clave de API?"),
    nodo("p","Es una contraseña larga que genera el proveedor para programas como Aula Clara. No es tu contraseña de la web ni la clave de tu cuenta del centro. La obtienes en la web del proveedor (enlace más abajo) y puedes anularla allí cuando quieras."));
  const avisoIncompatible=incompatible
    ?nodo("p","Con «Limitar la búsqueda a sitios recomendados» activado, esta clave no se puede usar. Desmarca esa opción en el formulario o elige otro servicio compatible.","warn")
    :null;
  const bloqueActual=[];
  if(cuentas[actual]){
    bloqueActual.push(nodo("p","Modelo actual · "+cuentas[actual],"indicacion"),
      nodo("p",solo?"Solo texto: no revisa las páginas de Word y PDF.":"Puede revisar el texto y las páginas de Word y PDF, según el modelo.","note"));
    if(!incompatible)bloqueActual.push(botonUsarApi(actual,{volver:()=>formularioApi(actual)}));
  }
  const consultarModelos=guardada=>async salida=>{
    const secreto=guardada?"":clave.value.trim();
    if(!guardada&&!secreto)throw Error("Pega la clave en el recuadro.");
    if(guardada)delete borradoresApi[actual];
    const acceso=guardada?{proveedor:actual,usar_guardada:true}:{proveedor:actual,clave:secreto};
    const modelos=await api("modelos",acceso);
    if(!salida.isConnected)return;
    if(!guardada)borradoresApi[actual]={clave:secreto,validada:true};
    clave.value="";
    mostrarModelos(actual,modelos,{guardada,claveSecreta:secreto});
  };
  const grupo=[intro];
  let ver;
  if(guardada){
    // Con clave guardada, las acciones sobre el modelo actual van arriba y una sola es primaria.
    grupo.push(...bloqueActual);
    grupo.push(operacion("Cambiar modelo con la clave guardada","Buscando modelos…",consultarModelos(true),"primary"));
    ver=operacion("Comprobar la clave","Consultando los modelos disponibles…",consultarModelos(false),"cuenta");
    grupo.push(campo_servicio,ayuda_servicio,ayudaClave);
    if(avisoIncompatible)grupo.push(avisoIncompatible);
  }else{
    grupo.push(campo_servicio,ayuda_servicio,ayudaClave);
    if(avisoIncompatible)grupo.push(avisoIncompatible);
    grupo.push(...bloqueActual);
    ver=operacion("Comprobar la clave","Consultando los modelos disponibles…",consultarModelos(false));
  }
  clave.onkeydown=e=>{if(e.key==="Enter"){e.preventDefault();ver.click();}};
  grupo.push(externo("¿Aún no la tienes? Abrir "+nombre+" para crear una clave ↗",motores.servicios[actual].enlace),
    campoGuia(guardada?"Nueva clave (solo si quieres sustituir la guardada)":"Pega tu clave de API aquí",clave),mostrarClave(clave));
  grupo.push(nodo("p",guardada?"Solo enviaremos la nueva clave al proveedor elegido si pulsas «Comprobar la clave». No se enviará ningún apunte.":"Solo enviaremos la clave al proveedor elegido para consultar el catálogo. No se enviará ningún apunte.","note"));
  if(borrador?.clave)grupo.push(nodo("p","Se conserva la clave que escribiste mientras no cierres este diálogo.","note"));
  grupo.push(ver);
  if(guardada){
    grupo.push(accion("Eliminar la clave guardada",()=>pasoGuia("¿Eliminar la clave de "+nombre+"?","Clave guardada",
      nodo("p","Se eliminará de este equipo. Si quieres anular la clave tendrás que hacerlo también en la web del proveedor."),
      operacion("Sí, eliminar de este equipo","Eliminando…",async()=>{
        await api("borrar-api",{proveedor:actual,confirmar:true});
        delete borradoresApi[actual];
        await misCuentas();
        if(reajustarSeguro()){proveedores();refrescar();}
      }),
      volverLink("← Volver a la clave de API",()=>formularioApi(actual))),"link volver"));
  }
  pasoGuia("Configura una clave de API",guardada?"Clave guardada":"1 de 3 · Acceso con clave",...grupo,atras());
}
function mostrarClave(campo){
  const casilla=nodo("input",""),etiqueta=nodo("label","","seguro");
  casilla.type="checkbox";casilla.onchange=()=>{campo.type=casilla.checked?"text":"password";};
  etiqueta.append(casilla,"Mostrar la clave para comprobar que está completa");
  return etiqueta;
}
function mostrarModelos(actual,modelos,{guardada=false,claveSecreta=""}={}){
  const nombre=motores.servicios[actual].nombre;
  const selector=nodo("select","");selector.id="modeloApi";
  const buscar=nodo("input","");buscar.type="search";buscar.placeholder="Filtrar por nombre";buscar.id="buscarModelo";
  const estado=nodo("p","","note");estado.setAttribute("role","status");
  let guardar;
  const falta=nodo("p","Elige un modelo de la lista para poder guardar.","note");falta.id="faltaModelo";
  const revisar=()=>{if(guardar)guardar.disabled=!selector.value;falta.hidden=Boolean(selector.value);};
  function filtrar(){
    const coincidencias=modelos.filter(m=>m.toLowerCase().includes(buscar.value.trim().toLowerCase()));
    const elegido=selector.value||(guardada?cuentas[actual]:"");
    selector.replaceChildren(new Option("Selecciona un modelo",""),...coincidencias.map(m=>new Option(m,m)));
    if(coincidencias.includes(elegido))selector.value=elegido;
    else if(coincidencias.length===1)selector.value=coincidencias[0];
    estado.textContent=coincidencias.length?coincidencias.length+" de "+modelos.length+" disponibles":"Sin coincidencias. Prueba otro nombre.";
    selector.disabled=!coincidencias.length;
    revisar();
  }
  guardar=operacion("Guardar en este equipo","Guardando…",async resultado=>{
    if(!selector.value)throw Error("Elige el modelo que quieres utilizar.");
    const clave=guardada?"":(claveSecreta||borradoresApi[actual]?.clave||"");
    if(!guardada&&!clave)throw Error("Vuelve a escribir la clave para guardar el modelo.");
    const acceso=guardada?{proveedor:actual,usar_guardada:true}:{proveedor:actual,clave};
    cuentas=await api("guardar-api",{...acceso,modelo:selector.value,confirmar:true});
    delete borradoresApi[actual];
    await datosGuia();proveedores();refrescar();
    if(resultado.isConnected)guardadoApi(actual,selector.value);
  });
  buscar.oninput=filtrar;selector.onchange=revisar;guardar.setAttribute("aria-describedby","faltaModelo");filtrar();
  pasoGuia("Elige el modelo","2 de 3 · Elige el modelo",
    nodo("p","La clave funciona. Falta elegir el modelo: la versión concreta de la IA que escribirá y revisará. Unos son más caros que otros y no todos leen imágenes."),
    nodo("p","Si la clave es del centro, pregunta a quien te la dio qué modelo usar. Si es tuya, consulta los modelos y precios en la web de "+nombre+": Aula Clara no puede comprobarlos.","note"),
    campoGuia("Buscar modelo",buscar),estado,campoGuia("Modelo que quieres usar",selector),
    nodo("p","La clave se guardará en un archivo privado de tu usuario, sin cifrar. Evita guardarla en una sesión compartida."),
    guardar,falta,
    volverLink("← Volver a la clave de API",()=>formularioApi(actual)));
}
function guardadoApi(actual,modelo){
  const nombre=motores.servicios[actual].nombre;
  const solo=capacidad(actual)==="Solo texto";
  pasoGuia("Servicio guardado","3 de 3 · Servicio guardado",
    nodo("p",nombre+" · "+modelo+". Cada trabajo puede generar varios cargos. Guardar la clave no inicia ninguna consulta de redacción."),
    solo
      ?nodo("p","Este servicio solo revisa texto: falta una cuenta para las páginas de Word y PDF. Podrás descargar un borrador.")
      :nodo("p","Comprueba en la web del proveedor si el modelo elegido admite imágenes y qué precio tiene. Esta lista no verifica esas capacidades.","note"),
    botonUsarApi(actual,{clase:"primary",volver:()=>guardadoApi(actual,modelo)}),
    volverLink("Volver al apunte",cerrarGuia),
    atras());
}

const modalGuia=document.getElementById("modal");
if(modalGuia){
  modalGuia.addEventListener("cancel",e=>{
    const p=claveSinGuardar();
    if(!p)return;
    e.preventDefault();e.stopImmediatePropagation();
    if(estadoGuia==="confirmar-cierre"){estadoGuia="";formularioApi(p);}
    else confirmarCierre(p);
  },true);
  modalGuia.addEventListener("close",()=>{
    descartarBorradores();estadoGuia="";intentoChatgpt=false;enlaceChatgpt="";
  });
}
document.getElementById("formulario")?.addEventListener("input",limpiarAnuncioUso);
// Al volver de la pestaña de ChatGPT se busca la sesión sin que haya que pedirlo.
let buscandoSesion=false;
window.addEventListener("focus",async()=>{
  if(!intentoChatgpt||buscandoSesion)return;
  const salida=$("mensajeGuia");
  if(!salida||!$("modal").open)return;
  buscandoSesion=true;
  try{
    await datosGuia();
    if(cuentas.chatgpt&&intentoChatgpt&&salida.isConnected){intentoChatgpt=false;enlaceChatgpt="";completado("chatgpt");}
  }catch{/* El botón «Comprobar mi sesión» muestra el error si lo hay. */}
  finally{buscandoSesion=false;}
});
