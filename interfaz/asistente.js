"use strict";
let motores;
const nombresPlan={chatgpt:"ChatGPT",claude:"Claude",codex:"Codex",agy:"Google",grok:"Grok",ollama:"Ollama"};
const descripcionPlan={
  chatgpt:"Inicia sesión con tu cuenta de ChatGPT. No requiere instalar otro programa.",
  claude:"Usaremos Claude Code, el programa oficial de Anthropic, con tu suscripción de Claude.",
  codex:"Usaremos el programa oficial Codex con tu plan de ChatGPT.",
  agy:"Necesitas acceso a Google Antigravity. Algunas cuentas educativas solo permiten usar el chat de Gemini. Si no puedes entrar, consulta al responsable del centro.",
  grok:"Necesitas un plan que incluya Grok Build. El acceso al chat de Grok por sí solo puede ser insuficiente."
};
function accion(titulo,fn,clase="cuenta"){
  const b=nodo("button",titulo,clase);b.type="button";b.onclick=fn;return b;
}
function cerrarGuia(){
  try{localStorage.setItem("aula.bienvenida","vista")}catch{}
  $("modal").close();
}
function pasoGuia(titulo,paso,...elementos){
  const aviso=nodo("p","","mensajeGuia");aviso.id="mensajeGuia";aviso.setAttribute("role","status");
  panel(titulo,nodo("div",paso,"eyebrow"),...elementos,aviso);
  $("modal").scrollTop=0;
  $("cabecera").tabIndex=-1;$("cabecera").focus();
}
function atras(){
  return accion("← Volver a mis cuentas",()=>inicioGuia(false),"link");
}
function operacion(titulo,espera,ejecutar,clase="primary"){
  const b=accion(titulo,async()=>{
    const salida=$("mensajeGuia");
    salida.textContent=espera;b.disabled=true;
    try{await ejecutar(salida)}
    catch(e){salida.textContent=e.message;salida.scrollIntoView({block:"nearest"})}
    finally{b.disabled=false}
  },clase);
  return b;
}
function usarPlan(p){
  recordar(p);manual=false;proveedores(true);
  $("proveedor").value=p;$("revisor").value=p;
  cerrarGuia();refrescar();
}
function usarApi(p){
  $("seguro").checked=false;
  if(soloRecomendadas()&&!catalogo.motores_recomendados.includes(p)){
    pasoGuia("Esta cuenta no admite las fuentes seleccionadas","Mis cuentas",
      nodo("p","Para mantener la búsqueda limitada a sitios recomendados, elige otra cuenta compatible. Puedes cambiar las fuentes en el formulario."),atras());
    $("seguro").checked=true;
    return;
  }
  manual=false;
  document.querySelector('input[value="nuevo"]').checked=true;
  proveedores();
  $("proveedor").value=p;
  $("revisor").value=p;
  refrescar();
  cerrarGuia();
  if(motores.texto.includes(p)){
    $("explica").textContent+=" Este servicio solo revisa texto. Elige otra cuenta para comprobar las páginas de Word y PDF.";
  }
}
async function datosGuia(){
  [cuentas,motores]=await Promise.all([api("cuentas"),api("motores")]);
  for(const [p,s] of Object.entries(motores.servicios))etiquetasIA[p]=s.nombre+" · API";
}
async function misCuentas(){
  try{await datosGuia();proveedores();refrescar();inicioGuia(false)}
  catch(e){aviso(e)}
}
function inicioGuia(primera){
  const lista=nodo("div","","planes");
  for(const p of suscripciones){
    if(soloRecomendadas()&&!catalogo.motores_recomendados.includes(p))continue;
    if(p==="ollama"&&!cuentas[p])continue;
    const b=accion((cuentas[p]?"Usar ":"Conectar ")+etiquetasIA[p],
      ()=>cuentas[p]?usarPlan(p):conectarPlan(p),"planIA");
    const estado=cuentas[p]?nombresPlan[p]+" conectado":p==="chatgpt"?"Continuar con ChatGPT":
      motores.programas[p].instalado?"Iniciar sesión":"Instalar y conectar";
    b.append(nodo("small",estado,cuentas[p]?"listo":""));lista.append(b);
  }
  const opciones=[nodo("p","Elige la cuenta que escribirá y revisará tus apuntes. Podrás cambiarla en «Mis cuentas»."),
    lista,accion("Tengo una clave de acceso (API)",()=>formularioApi(),"cuenta")];
  const activas=Object.keys(motores.servicios).filter(p=>cuentas[p]);
  if(activas.length)opciones.push(nodo("p","Servicios configurados · "+activas.map(p=>motores.servicios[p].nombre).join(", ")));
  if(cuentas.chatgpt)opciones.push(accion("Gestionar o desconectar ChatGPT",()=>conectarPlan("chatgpt"),"link"));
  opciones.push(accion(primera?"Continuar sin IA":"Volver al apunte",cerrarGuia,"link"));
  pasoGuia(primera?"Te damos la bienvenida a Aula Clara":"Mis cuentas","1 de 3 · Elige cómo trabajar",...opciones);
}
function completado(p){
  pasoGuia("Tu cuenta está lista","3 de 3 · Todo preparado",
    nodo("h3",etiquetasIA[p]),nodo("p","Hemos encontrado tu sesión. Al pulsar «Redactar y revisar» se usará la cuota de tu plan. Comprueba los límites de tu cuenta."),
    nodo("p",motores.texto.includes(p)?"Esta opción revisa el texto. Elige otra cuenta para comprobar las páginas o descarga un borrador.":"Revisa las soluciones y las páginas antes de compartir los documentos."),
    accion("Usar esta cuenta",()=>usarPlan(p),"primary"),atras());
}
function conectarPlan(p){
  const programa=motores.programas[p];
  const piezas=[nodo("p",descripcionPlan[p])];
  if(p==="chatgpt"){
    if(cuentas.chatgpt){
      piezas.push(externo("Gestionar uso en ChatGPT","https://chatgpt.com/settings/usage"),
        operacion("Desconectar ChatGPT","Cerrando la sesión…",async()=>{
          cuentas=await api("desconectar",{});if(preferida()===p)recordar("");
          proveedores(true);refrescar();inicioGuia(false);
        }));
    }else{
      piezas.push(nodo("p","Autoriza el uso de tu plan y vuelve a esta pestaña. Después pulsa «Comprobar mi sesión»."),
        operacion("Continuar con ChatGPT","Abriendo ChatGPT…",async salida=>{
          const ventana=window.open("about:blank","_blank");
          if(ventana)ventana.opener=null;
          try{
            const url=await api("conectar",{});
            if(ventana)ventana.location.replace(url);
            salida.replaceChildren(externo("Si no se abrió, pulsa aquí para entrar en ChatGPT",url));
          }catch(e){if(ventana)ventana.close();throw e}
        },"login"));
    }
  }else if(!programa.instalado){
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
      }));
  }
  piezas.push(operacion("Comprobar mi sesión","Buscando tu sesión…",async salida=>{
    await datosGuia();
    if(!cuentas[p])throw Error("Aún no encontramos tu sesión. Termina de iniciar sesión y vuelve a comprobarla.");
    if(salida.isConnected)completado(p);
  },"cuenta"),atras());
  pasoGuia("Conectar "+nombresPlan[p],"2 de 3 · Conecta tu cuenta",...piezas);
}
function formularioApi(actual="openai"){
  const clave=nodo("input","");clave.type="password";clave.autocomplete="off";clave.id="claveApi";
  clave.spellcheck=false;clave.maxLength=4096;
  const servicio=nodo("select","");servicio.id="servicioApi";
  for(const [p,s] of Object.entries(motores.servicios))servicio.add(new Option(s.nombre,p));
  servicio.value=actual;servicio.onchange=()=>formularioApi(servicio.value);
  const nombre=motores.servicios[actual].nombre;
  const campo=(titulo,input)=>{const l=nodo("label",titulo);l.append(input);return l};
  const grupo=[nodo("p","Una clave de API permite que Aula Clara use un servicio que puede cobrar por consulta. Si tienes una suscripción de chat, vuelve al paso anterior."),
    campo("¿Quién te ha dado la clave?",servicio)];
  if(cuentas[actual])grupo.push(nodo("p","Modelo actual · "+cuentas[actual],"indicacion"),
    accion("Usar "+nombre+" para redactar y revisar",()=>usarApi(actual),"primary"));
  const ver=operacion("Comprobar y ver modelos","Consultando los modelos disponibles…",async salida=>{
    const secreto=clave.value.trim();
    if(!secreto)throw Error("Pega la clave en el recuadro.");
    const modelos=await api("modelos",{proveedor:actual,clave:secreto});
    if(!salida.isConnected)return;
    clave.value="";
    const selector=nodo("select","");selector.id="modeloApi";
    selector.add(new Option("Selecciona un modelo",""));
    for(const id of modelos)selector.add(new Option(id,id));
    if(modelos.length===1)selector.value=modelos[0];
    const guardar=operacion("Guardar en este equipo","Guardando…",async resultado=>{
      if(!selector.value)throw Error("Elige el modelo que quieres utilizar.");
      cuentas=await api("guardar-api",{proveedor:actual,clave:secreto,modelo:selector.value,confirmar:true});
      await datosGuia();proveedores();refrescar();
      if(resultado.isConnected)pasoGuia("Servicio guardado","3 de 3 · "+nombre,
        nodo("p","El bloqueo de pago sigue activo de forma predeterminada. Para usar esta clave, desmarca «Bloquear los servicios de pago» en el formulario y elige "+nombre+". Cada trabajo puede hacer varias consultas."),
        accion("Usar "+nombre+" para redactar y revisar",()=>usarApi(actual),"primary"),
        accion("Volver al apunte",cerrarGuia,"link"),atras());
    });
    pasoGuia("Elige el modelo","3 de 3 · "+nombre,
      nodo("p","Hemos recibido la lista del proveedor. La consulta del catálogo no comprueba saldo ni genera texto. Elige un modelo de conversación. Para revisar las páginas debe admitir imágenes."),
      campo("Modelo que quieres usar",selector),nodo("p","La clave se guardará en un archivo privado de tu usuario, sin cifrar. Evita guardarla en una sesión compartida."),guardar,atras());
  });
  grupo.push(externo("Abrir "+nombre+" para obtener una clave ↗",motores.servicios[actual].enlace),
    campo("Pega tu clave de API aquí",clave),nodo("p","Solo enviaremos la clave al proveedor elegido para consultar el catálogo. No se enviará ningún apunte."),ver);
  if(motores.guardados.includes(actual)){
    grupo.push(accion("Eliminar la clave guardada",()=>pasoGuia("¿Eliminar la clave de "+nombre+"?","Mis cuentas",
      nodo("p","Se eliminará de este equipo. Si quieres anular la clave tendrás que hacerlo también en la web del proveedor."),
      operacion("Sí, eliminar de este equipo","Eliminando…",async()=>{
        await api("borrar-api",{proveedor:actual,confirmar:true});await misCuentas();
      }),atras()),"link"));
  }
  pasoGuia("Configura una clave de API","2 de 3 · Acceso al servicio",...grupo,atras());
}
