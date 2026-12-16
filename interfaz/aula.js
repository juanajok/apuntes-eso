"use strict";
const $=id=>document.getElementById(id);
const nombres={cola:"En espera",trabajando:"En proceso",error:"Interrumpido",bloqueado:"Corregir",
  revision:"Por aprobar",borrador:"Borrador",aprobado:"Aprobado"};
let catalogo, tareas=[], elegido="", reloj, vista="inicio";
const activo=t=>["trabajando","cola"].includes(t.estado);
const grupo=()=>catalogo.grupos.find(g=>g.id===$("grupo").value);
const tema=()=>grupo().temas.find(t=>t.id===$("tema").value);
const nuevo=()=>document.querySelector("input[name=modo]:checked").value==="nuevo";

function nodo(tipo,valor,clase=""){
  const n=document.createElement(tipo);
  n.className=clase;n.textContent=valor;return n;
}
function opciones(id,datos,valor){
  $(id).replaceChildren(...datos.map(([v,t])=>new Option(t,v)));
  if(datos.some(([v])=>v===valor)) $(id).value=valor;
}
function aviso(err){
  $("error").textContent=err.message;
  $("error").hidden=false;
  $("error").scrollIntoView({block:"center"});
}
async function api(url,datos){
  const res=await fetch("/"+url,datos?{method:"POST",headers:{"X-Aula":"1","Content-Type":"application/json"},
    body:JSON.stringify(datos)}:{});
  if(!res.ok){
    if(res.status===400)throw Error((await res.json()).error);
    throw Error("No se pudo completar la operación. Comprueba que Aula Clara está abierta.");
  }
  return res.json();
}
function etapas(paso){
  $("pasos").replaceChildren(...["Configurar","Preparar","Revisar","Descargar"].map((nombre,i)=>{
    const li=nodo("li","",i===paso?"activo":i<paso?"hecho":"");
    li.append(nodo("span",i<paso?"✓":i+1),nombre);
    if(i===paso)li.setAttribute("aria-current","step");
    return li;
  }));
}
function mostrar(id){
  clearTimeout(reloj);vista=id;
  for(const v of ["inicio","anteriores","trabajo"])$(v).hidden=id!==v;
  $("avance").hidden=id==="anteriores";
  $("error").hidden=true;
  $("crear").removeAttribute("aria-current");$("historial").removeAttribute("aria-current");
  $(id==="anteriores"?"historial":"crear").setAttribute("aria-current","page");
  etapas(0);window.scrollTo(0,0);
}
function panel(titulo,...contenido){
  $("cabecera").textContent=titulo;
  $("contenido").replaceChildren(...contenido);
  $("modal").showModal();
}
function materias(valor){
  const lista=catalogo.grupos.filter(g=>g.etapa===$("etapa").value).map(g=>g.materia);
  opciones("materia",[...new Set(lista)].sort((a,b)=>a.localeCompare(b,"es")).map(m=>[m,m]),valor);
}
function grupos(id){
  opciones("grupo",catalogo.grupos.filter(g=>g.etapa===$("etapa").value&&g.materia===$("materia").value).map(g=>[g.id,g.curso]),id);
}
function temas(id){
  opciones("tema",grupo().temas.map(t=>[t.id,t.titulo]),id);
}
let cuentas, manual=false;
const suscripciones=["chatgpt","claude","codex","agy","grok","ollama"];
function preferida(){
  try{return localStorage.getItem("aula.redactor")||""}catch{return ""}
}
function recordar(p){
  try{localStorage.setItem("aula.redactor",p)}catch{}
}
const etiquetasIA={agy:"Google · Antigravity",grok:"Grok · Grok Build",claude:"Claude Code · Mi suscripción",codex:"Codex · Mi ChatGPT",
  "gemini-web":"Gemini con mi cuenta del centro","claude-web":"Claude con mi cuenta",
  local:"Comprobación básica en mi equipo",chatgpt:"ChatGPT · Mi plan",ollama:"Ollama · En este equipo",
  gemini:"Gemini del centro · Automático",anthropic:"Claude del centro · Automático"};
const pago=p=>Object.hasOwn(motores.servicios,p);
const asistido=p=>p.endsWith("-web");
const soloRecomendadas=()=>$("soloRecomendadas").checked;
const sitiosMarcados=()=>Array.from($("sitiosAprobados").querySelectorAll(":checked"),c=>c.value);
function cargarSitios(){
  const bancos=catalogo.bancos_docentes;
  const docentes=nodo("fieldset","","tipoSitio"), apoyo=nodo("fieldset","","tipoSitio");
  docentes.append(nodo("legend","Bancos y materiales docentes"));
  apoyo.append(nodo("legend","Fuentes especializadas de apoyo"));
  for(const [sitio,nombre] of Object.entries(catalogo.sitios_recomendados)){
    const etiqueta=nodo("label","","seguro"), casilla=nodo("input","");
    casilla.type="checkbox";casilla.value=sitio;casilla.checked=true;
    etiqueta.append(casilla,nombre);
    (bancos[sitio]?docentes:apoyo).append(etiqueta);
  }
  $("sitiosAprobados").append(docentes,apoyo);
  const enlaces=nodo("details","");
  enlaces.append(nodo("summary","Abrir los bancos de recursos"));
  for(const [sitio,url] of Object.entries(bancos)){
    enlaces.append(externo(catalogo.sitios_recomendados[sitio],url));
  }
  $("sitiosAprobados").append(enlaces);
  const manuales=nodo("details","");
  manuales.append(nodo("summary","Fuentes para consultar manualmente"));
  for(const ficha of catalogo.referencias_manuales){
    manuales.append(externo(ficha.nombre,ficha.url),nodo("p",ficha.detalle,"note"));
  }
  $("sitiosAprobados").append(manuales);
}
function proveedores(reiniciar=false){
  const auto=[...suscripciones,...Object.keys(motores.servicios)].filter(p=>cuentas[p]&&(!pago(p)||!$("seguro").checked)
    &&(!soloRecomendadas()||catalogo.motores_recomendados.includes(p)));
  const lista=ps=>ps.map(p=>[p,etiquetasIA[p]]);
  const anterior=$("proveedor").value;
  const preferencia=preferida();
  const seleccion=reiniciar||!anterior?preferencia:anterior;
  const disponibles=manual?["gemini-web","claude-web"]:auto;
  opciones("proveedor",lista(disponibles),seleccion);
  if(!manual&&suscripciones.includes(seleccion)&&!auto.includes(seleccion)){
    $("proveedor").add(new Option("Selecciona otra cuenta","",true,true),0);
    $("proveedor").value="";
  }
  const predeterminado=nuevo()&&!manual?$("proveedor").value:"local";
  const revisor=reiniciar||!anterior?predeterminado:$("revisor").value;
  opciones("revisor",lista(["local",...auto]),revisor);

}
function refrescar(){
  const ia=nuevo(), p=ia?$("proveedor").value:"local", r=$("revisor").value;
  const falta=ia&&!p, sinTema=!ia&&!tema();
  $("sinTemas").hidden=!sinTema;
  $("deLista").hidden=ia||sinTema;
  $("campoProgramacion").hidden=!ia||!grupo().programacion;
  $("programacion").required=!$("campoProgramacion").hidden;
  $("deIA").hidden=!ia;
  $("sitiosAprobados").hidden=$("ayudaSitios").hidden=!soloRecomendadas();
  $("tipoFlujo").hidden=$("cambiarModo").hidden=!ia;
  $("tipoFlujo").textContent=manual?"Redacción manual en otra pestaña":"Redacción automática";
  $("cambiarModo").hidden=!ia||soloRecomendadas();
  $("cambiarModo").textContent=manual?"Volver a la redacción automática":"Prefiero usar Gemini o Claude manualmente";
  $("redaccion").hidden=!ia||!$("proveedor").options.length;
  $("revisionIA").hidden=$("explica").hidden=falta;
  $("empezar").formNoValidate=falta||sinTema;
  $("titulo").required=ia;$("sesiones").disabled=!ia;
  $("nombre").textContent=ia?$("titulo").value.trim()||"Tu nuevo tema":tema()?.titulo||"Tu nuevo tema";
  const n=ia?Number($("sesiones").value):tema()?.sesiones||3;
  $("ficha").textContent=[grupo().materia,grupo().curso,n+(n===1?" sesión":" sesiones")].join(" · ");
  $("nombreCentro").textContent=catalogo.centros[$("centro").value];
  const anterior=$("visual").dataset.revisor;
  const visual=anterior===r?$("visual").value:r;
  const disponibles=Array.from($("revisor").options).filter(o=>!motores.texto.includes(o.value));
  opciones("visual",disponibles.map(o=>[o.value,o.value==="local"?"Yo revisaré las páginas · Borrador":o.text]),visual);
  $("visual").dataset.revisor=r;
  $("campoVisual").hidden=falta||r==="local";
  const v=$("visual").value;
  $("plan").hidden=![p,r,v].includes("chatgpt");
  const nombre=p==="gemini-web"?"Gemini":"Claude";
  $("guiaIA").hidden=!ia;
  $("guiaIA").textContent=falta?
    "Abre Mis cuentas para elegir tu suscripción o guardar una clave de API. Si ya guardaste una clave, desmarca el bloqueo de pago para usarla. Después, Aula Clara podrá escribir, revisar y corregir el apunte sin que tengas que cambiar de pestaña.":
    asistido(p)?
    "Aula Clara prepara el mensaje. Tú lo envías a "+nombre+" en otra pestaña y traes aquí la respuesta. Te guiaremos paso a paso.":
    "Aula Clara enviará tus indicaciones y el currículo a "+etiquetasIA[p]+" y recibirá el apunte automáticamente. Puede pedir hasta tres correcciones.";
  $("limite").textContent=$("seguro").checked?"Tu cuenta personal mantiene sus propios límites de uso y posibles cargos.":
    "Cada consulta con una clave de API puede generar un cargo. La revisión requiere varias consultas.";
  $("explica").textContent=r==="local"?"Comprobamos la estructura y los criterios del curso. "+
    (catalogo.fuentes?"Buscamos frases repetidas en "+catalogo.fuentes+" documentos. ":"No hay documentos para comparar el texto. ")+
    "Descargarás un borrador. Tendrás que revisar el contenido y las soluciones.":
    "La IA revisará el texto, tus indicaciones, el currículo y fragmentos de otras fuentes. "+
    (v==="local"?"Sin revisión de páginas obtendrás un borrador.":"Se enviarán imágenes de las páginas a "+etiquetasIA[v]+".")+
    (catalogo.fuentes?"":" Sin fuentes para comparar, el resultado será un borrador.");
  $("pie").textContent=falta?"Tus datos de clase se conservarán mientras conectas tu cuenta.":
    ia&&!manual&&r!=="local"?"Redacción con "+etiquetasIA[p]+". Revisión de texto con "+etiquetasIA[r]+(v==="local"?". Obtendrás un borrador.":". Páginas con "+etiquetasIA[v]+"."):
    asistido(p)?"Primero te mostraremos el mensaje para "+nombre+". Todavía no se enviará nada.":
    [p,r,v].every(x=>["local","ollama"].includes(x))?"Todo se procesa en este equipo.":"Evita datos personales. Cada consulta cuenta para el límite de tu cuenta.";
  $("empezar").disabled=false;
  $("empezar").querySelector("span").textContent=sinTema?"Crear un apunte nuevo":falta?"Configurar mi cuenta":
    asistido(p)?"Empezar con "+nombre:ia?(r==="local"?"Redactar borrador":"Redactar y revisar"):r==="local"?"Preparar apunte":"Revisar apunte";
}
function externo(texto,url){
  const a=nodo("a",texto);a.href=url;a.target="_blank";a.rel="noopener noreferrer";return a;
}
async function asistir(d){
  try{
    const prompt=await api("encargo",d), gemini=d.proveedor==="gemini-web";
    const nombre=gemini?"Gemini":"Claude";
    const texto=nodo("textarea","");texto.value=prompt;texto.readOnly=true;texto.rows=4;
    texto.setAttribute("aria-label","Mensaje preparado para "+nombre);
    const ver=nodo("details","");
    ver.append(nodo("summary","Leer el mensaje antes de copiarlo"),texto);
    const copiar=nodo("button","Copiar el mensaje para "+nombre,"primary");
    const estado=nodo("p","","indicacion");estado.setAttribute("role","status");
    copiar.onclick=async()=>{
      try{
        await navigator.clipboard.writeText(prompt);
        copiar.textContent="✓ Mensaje copiado";
        estado.textContent="Ya puedes abrir "+nombre+" en el paso 2.";
      }catch{
        ver.open=true;texto.focus();texto.select();
        estado.textContent="El navegador ha seleccionado el mensaje. Pulsa Ctrl + C (⌘ + C en Mac). En el móvil, toca «Copiar».";
      }
    };
    const abrir=externo("Abrir "+nombre+" en otra pestaña ↗",gemini?"https://gemini.google.com/app":"https://claude.ai/new");
    abrir.className="abrirChat";
    const entrada=nodo("textarea","");entrada.rows=4;entrada.id="respuesta";
    entrada.placeholder="Pega aquí la respuesta de "+nombre;
    const etiqueta=nodo("label",entrada.placeholder);etiqueta.htmlFor=entrada.id;
    const enviar=nodo("button","Comprobar el texto y crear Word y PDF","primary");
    const error=nodo("div","");error.id="errorRespuesta";error.setAttribute("role","alert");
    enviar.disabled=true;
    entrada.oninput=()=>{enviar.disabled=!entrada.value.trim();error.replaceChildren()};
    enviar.onclick=async()=>{
      enviar.disabled=true;enviar.textContent="Comprobando la respuesta…";
      await crear({...d,respuesta:entrada.value});
      enviar.disabled=false;enviar.textContent="Comprobar el texto y crear Word y PDF";
    };
    panel("Tu apunte con "+nombre,
      nodo("h3","1. Copia el mensaje que hemos preparado"),
      nodo("p","Incluye el tema «"+d.titulo+"», tus indicaciones y el currículo. Puedes copiarlo tal cual. Evita los datos personales del alumnado."),
      ver,copiar,estado,
      nodo("h3","2. Pide a "+nombre+" que escriba el apunte"),
      nodo("p","Deja abierta esta página. Pulsa el enlace y, si te lo pide, inicia sesión con "+(gemini?"la cuenta de Google de tu centro.":"tu cuenta de Claude.")),
      abrir,
      nodo("p","En una conversación nueva, pulsa donde escribirías un mensaje. Pega el texto con Ctrl + V (⌘ + V en Mac) y pulsa la flecha de enviar. En el móvil, mantén pulsado el recuadro y elige «Pegar»."),
      nodo("h3","3. Trae la respuesta a Aula Clara"),
      nodo("p","Espera a que "+nombre+" termine. Pulsa «Copiar» junto a su respuesta completa. Vuelve a esta pestaña y pega el texto en el recuadro igual que antes."),
      etiqueta,entrada,error,
      nodo("p",d.revisor==="local"?"Obtendrás un borrador para revisar antes de compartirlo.":"También enviaremos el apunte a "+etiquetasIA[d.revisor]+" para revisarlo."),enviar);
    $("modal").scrollTop=0;
  }catch(e){aviso(e)}
}
function encargo(){
  return {grupo:grupo().id,tema:nuevo()?"":tema().id,titulo:$("titulo").value,
    centro:$("centro").value,proveedor:nuevo()?$("proveedor").value:"local",revisor:$("revisor").value,visual:$("visual").value,sin_coste:$("seguro").checked,
    sesiones:nuevo()?Number($("sesiones").value):tema().sesiones,
    solo_recomendadas:soloRecomendadas(),sitios_recomendados:sitiosMarcados(),
    programacion:nuevo()&&grupo().programacion?$("programacion").value:"",
    contexto:nuevo()?$("apoyo").value+". "+$("contexto").value:""};
}
async function crear(datos){
  $("empezar").disabled=true;
  try{
    const t=await api("crear",datos);
    if($("modal").open)$("modal").close();
    $("seguro").checked=true;proveedores();abrir(t.id);
  }catch(e){
    if($("modal").open && $("errorRespuesta")){
      const detalle=nodo("details","");
      detalle.append(nodo("summary","Ver el motivo"),nodo("p",e.message));
      $("errorRespuesta").replaceChildren(nodo("p","No hemos podido preparar el apunte. Comprueba que has pegado toda la respuesta, desde la primera hasta la última línea. Si sigue fallando, pide a la IA que repita la respuesta completa con el formato solicitado.","warn"),detalle);
      $("errorRespuesta").scrollIntoView({block:"center"});
    }else if($("modal").open)$("contenido").append(nodo("p",e.message,"warn"));
    else aviso(e);
  }
  finally{refrescar()}
}
function enlace(t,archivo,texto){
  const a=nodo("a",texto);
  a.href="/tareas/"+t.id+"/"+archivo;
  a.download="";return a;
}
function mostrarTarea(t){
  const d=t.datos, r=d.revisor||d.proveedor;
  $("tituloTrabajo").textContent=d.titulo;
  const g=catalogo.grupos.find(x=>x.id===d.grupo);
  $("detalle").textContent=[g.materia,g.curso,catalogo.centros[d.centro],d.tema?"Catálogo":etiquetasIA[d.proveedor]||d.proveedor,"Revisión con "+(etiquetasIA[r]||r)].join(" · ");
  etapas(t.estado==="aprobado"?3:activo(t)&&!t.jueces.length?1:2);
  $("estado").textContent=t.paso;
  $("spinner").hidden=!activo(t);
  $("avisos").replaceChildren();
  if(t.vuelta)$("avisos").append(nodo("p","Corrección "+t.vuelta+" de 3"));
  for(const msg of [...t.avisos,...(t.errores||[]).filter(s=>!s.startsWith("{"))])$("avisos").append(nodo("p",msg));
  $("resultados").replaceChildren();
  if(t.comprobado){
    const estado=nodo("p","✓ Estructura y códigos curriculares comprobados.","control");
    $("resultados").append(estado);
  }
  for(const [nombre,min] of Object.entries(catalogo.jueces)){
    const j=t.jueces.find(j=>j.nombre===nombre);
    const fila=nodo("details","");
    const sum=nodo("summary",nombre);
    const estado=j?j.puntos+"/100 · "+(j.ok?"Superado":"Corregir"):activo(t)&&r!=="local"?"Pendiente":"Sin verificar";
    sum.append(nodo("span",estado,"badge "+(j?j.ok?"ok":"warn":"")));
    fila.append(sum,nodo("p","Mínimo "+min+"/100. "+(j?j.evidencia:r==="local"?"Selecciona una revisión completa para evaluar esta dimensión.":"Sin dictamen disponible.")));
    if(j){
      for(const p of j.problemas)fila.append(nodo("p",p.apartado+" · "+p.gravedad+" · "+p.evidencia+" "+p.correccion));
      if(!j.ok)fila.open=true;
    }
    $("resultados").append(fila);
  }
  $("fuentes").textContent=t.fuentes? "Comparación literal con "+t.fuentes+" fuentes. "+(t.muestras?.length?"Muestras para el juez de originalidad: "+t.muestras.join(", "):""):"Sin comparación disponible.";
  if(d.solo_recomendadas){
    $("fuentes").append(nodo("p","Páginas recomendadas consultadas"));
    if(!t.paginas_consultadas?.length)$("fuentes").append(nodo("span","Solo currículo disponible."));
    for(const f of t.paginas_consultadas||[])$("fuentes").append(externo(f.titulo+(f.solo_contraste?" · Solo contraste de originalidad":""),f.url));
  }
  $("avisoDoc").textContent=activo(t)?"Aquí aparecerán los documentos al terminar. Puedes consultar el progreso en Mis apuntes.":
    t.estado==="aprobado"?"Versión aprobada por el docente.":t.estado==="revision"?"Abre los borradores y comprueba el informe antes de aprobar.":
    t.estado==="borrador"?"Puedes descargar el borrador. La aprobación requiere completar las siete revisiones.":"Corrige el contenido o revisa la configuración para continuar.";
  $("enlaces").replaceChildren();
  const etiquetas={"tema.docx":"Descargar Word","tema.pdf":"Descargar PDF","tema.qmd":"Descargar fuente QMD"};
  if(!activo(t)){
    for(const f of ["tema.docx","tema.pdf","tema.qmd"])if(t.archivos.includes(f))$("enlaces").append(enlace(t,f,etiquetas[f]));
    $("enlaces").append(enlace(t,"informe.json","Descargar informe"));
  }
  $("editar").hidden=activo(t)||!t.archivos.includes("tema.qmd");
  $("aprobar").hidden=t.estado!=="revision";
  $("reintentar").hidden=activo(t);
  $("reintentar").onclick=()=>configurar(d);
  $("editar").onclick=async()=>{
    try{
      const campo=nodo("textarea","");campo.id="editor";campo.setAttribute("aria-label","Texto del tema");
      campo.value=(await api("tareas/"+t.id+"/editar")).trim();
      const guardar=nodo("button","Guardar y volver a revisar","primary");
      const permiso=nodo("label","","seguro"), aceptar=nodo("input","");
      aceptar.type="checkbox";permiso.append(aceptar,"Autorizo el coste de esta revisión");
      permiso.hidden=!pago(r)&&!pago(d.visual);
      guardar.onclick=()=>crear({id:t.id,cuerpo:campo.value,sin_coste:!aceptar.checked});
      panel("Revisar el contenido",nodo("p","Se creará otra versión con la misma revisión. Conserva los títulos, las imágenes y el formato de los ejercicios."+(["local","ollama"].includes(r)?"":" Se enviará a "+etiquetasIA[r]+" y se consumirá cuota.")+(d.visual&&d.visual!==r&&d.visual!=="local"?" Las páginas se enviarán a "+etiquetasIA[d.visual]+".":"")),campo,permiso,guardar);
    }catch(e){aviso(e)}
  };
  $("aprobar").onclick=()=>{
    const aceptar=nodo("button","Confirmar aprobación","primary");
    aceptar.onclick=async()=>{
      try{await api("aprobar",{id:t.id});$("modal").close();abrir(t.id)}
      catch(e){$("modal").close();aviso(e)}
    };
    panel("Aprobación docente",nodo("p","Confirma que has revisado los documentos, las soluciones y las observaciones del informe. Los archivos permanecerán en este equipo."),aceptar);
  };
}
function configurar(d){
  const seleccion=catalogo.grupos.find(g=>g.id===d.grupo);
  $("etapa").value=seleccion.etapa;materias(seleccion.materia);
  $("programacion").value=d.programacion||"";
  grupos(d.grupo);temas(d.tema);
  document.querySelector('input[value="'+(d.tema?"catalogo":"nuevo")+'"]').checked=true;
  $("titulo").value=d.tema?"":d.titulo;
  $("centro").value=d.centro;$("sesiones").value=d.sesiones;
  $("soloRecomendadas").checked=d.solo_recomendadas===true;
  if(d.solo_recomendadas){
    for(const c of $("sitiosAprobados").querySelectorAll("input")){
      c.checked=d.sitios_recomendados.includes(c.value);
    }
  }
  manual=asistido(d.proveedor);$("seguro").checked=true;proveedores(true);
  $("proveedor").value=d.proveedor;$("revisor").value=d.revisor||"local";proveedores();
  const [enfoque,...resto]=d.contexto.split(". ");
  $("apoyo").value=enfoque||"Equilibrado";$("contexto").value=resto.join(". ");
  mostrar("inicio");refrescar();
  if(d.visual&&Array.from($("visual").options).some(o=>o.value===d.visual)){
    $("visual").value=d.visual;refrescar();
  }
}
function abrir(id){elegido=id;mostrar("trabajo");consultar()}
async function consultar(){
  clearTimeout(reloj);
  try{
    tareas=await api("tareas");
    if(vista==="trabajo"){
      const t=tareas.find(t=>t.id===elegido);
      mostrarTarea(t);
      if(activo(t))reloj=setTimeout(consultar,1500);
    }else if(vista==="anteriores"){
      $("lista").replaceChildren();
      for(const t of tareas){
        const b=nodo("button","","item");
        const nombre=nodo("span",t.datos.titulo);
        nombre.append(nodo("small",new Date(t.fecha).toLocaleString("es-ES")+" · "+catalogo.centros[t.datos.centro]));
        b.append(nombre,nodo("span",nombres[t.estado],"badge"+(t.estado==="aprobado"?" ok":"")));
        b.onclick=()=>abrir(t.id);$("lista").append(b);
      }
      if(tareas.some(activo))reloj=setTimeout(consultar,2500);
    }
  }catch(e){aviso(e)}
}
async function iniciar(){
  catalogo=await api("catalogo");
  cargarSitios();await datosGuia();proveedores();
  $("cuentas").onclick=misCuentas;
  const retorno=Boolean(location.hash);
  $("modal").addEventListener("close",()=>{$("contenido").replaceChildren()});
  if(["#bienvenida","#fallo","#conectada"].includes(location.hash)){
    const fallo=location.hash==="#fallo";
    panel(fallo?"No se pudo conectar":"ChatGPT conectado",nodo("p",fallo?
      "Comprueba los permisos del plan e inténtalo otra vez desde Mis cuentas.":
      "Puedes cerrar esta pestaña. Las solicitudes que dirijas a ChatGPT usarán tu plan."),
      externo("Gestionar uso","https://chatgpt.com/settings/usage"));
    history.replaceState(null,"","/");
  }
  materias("Biología y Geología");
  $("etapa").onchange=()=>{materias();grupos();temas();refrescar()};
  grupos();temas("06-celula");opciones("centro",Object.entries(catalogo.centros));
  $("materia").onchange=()=>{grupos();temas();refrescar()};
  $("grupo").onchange=()=>{temas();refrescar()};
  $("cambiarModo").onclick=()=>{manual=!manual;proveedores(true);refrescar()};
  $("formulario").oninput=e=>{
    if(e.target.name==="modo"){manual=false;proveedores(true)}
    if(e.target.id==="seguro")proveedores();
    if(e.target.id==="soloRecomendadas"){manual=false;proveedores(true)}
    if(e.target.id==="proveedor"&&!manual){
      $("revisor").value=$("proveedor").value||"local";
      if(suscripciones.includes($("proveedor").value))recordar($("proveedor").value);
    }
    if(!["etapa","materia","grupo"].includes(e.target.id))refrescar();
  };
  $("formulario").onsubmit=e=>{e.preventDefault();
    if(!nuevo()&&!tema()){
      document.querySelector('input[value="nuevo"]').checked=true;
      proveedores(true);refrescar();$("titulo").focus();return;
    }
    const d=encargo();if(!d.proveedor)return misCuentas();if(asistido(d.proveedor))asistir(d);else crear(d)};
  $("crear").onclick=()=>mostrar("inicio");
  $("historial").onclick=$("volver").onclick=()=>{mostrar("anteriores");consultar()};
  $("cerrar").onclick=cerrarGuia;
  $("modal").addEventListener("cancel",()=>{try{localStorage.setItem("aula.bienvenida","vista")}catch{}});
  $("ayuda").onclick=()=>panel("Cómo preparar un apunte",
    nodo("p","Elige un tema del catálogo para trabajar sobre una copia. Para redactar uno nuevo indica el título, las sesiones y el apoyo que necesita tu grupo."),
    nodo("p","En Mis cuentas puedes conectar tu suscripción o guardar una clave de API. La comprobación básica permite descargar un borrador. Si la IA elegida solo lee texto, selecciona otra cuenta para revisar las páginas."),
    nodo("p","En Mis apuntes puedes retomar una revisión, consultar sus evidencias y corregir el texto. Las revisiones automáticas pueden equivocarse. Comprueba las soluciones y la presentación antes de compartir."));
  etapas(0);refrescar();
  if(!retorno){
    try{if(!localStorage.getItem("aula.bienvenida"))inicioGuia(true)}
    catch{inicioGuia(true)}
  }
}
iniciar().catch(aviso);
