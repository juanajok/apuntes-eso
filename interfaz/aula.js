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
function grupos(id){
  opciones("grupo",catalogo.grupos.filter(g=>g.materia===$("materia").value).map(g=>[g.id,g.curso]),id);
}
function temas(id){
  opciones("tema",grupo().temas.map(t=>[t.id,t.titulo]),id);
}
let cuentas;
const etiquetasIA={"gemini-web":"Gemini Educación · Copiar y pegar","claude-web":"Claude · Copiar y pegar",
  local:"Local · Sin IA",chatgpt:"ChatGPT · Mi plan",ollama:"Ollama · En este equipo",
  gemini:"Gemini API · Centro",anthropic:"Claude API · Centro"};
const pago=p=>["gemini","anthropic"].includes(p);
const asistido=p=>p.endsWith("-web");
function proveedores(){
  const auto=["chatgpt","ollama","gemini","anthropic"].filter(p=>cuentas[p]&&(!pago(p)||!$("seguro").checked));
  const lista=ps=>ps.map(p=>[p,etiquetasIA[p]]);
  opciones("proveedor",lista(["gemini-web","claude-web",...auto]),$("proveedor").value);
  opciones("revisor",lista(["local",...auto]),$("revisor").value);
}
function refrescar(){
  const ia=nuevo(), p=ia?$("proveedor").value:"local", r=$("revisor").value;
  $("deIA").hidden=$("redaccion").hidden=!ia;$("deLista").hidden=ia;
  $("titulo").required=ia;$("sesiones").disabled=!ia;
  $("nombre").textContent=ia?$("titulo").value.trim()||"Tu nuevo tema":tema().titulo;
  const n=ia?Number($("sesiones").value):tema().sesiones;
  $("ficha").textContent=[grupo().materia,grupo().curso,n+(n===1?" sesión":" sesiones")].join(" · ");
  $("nombreCentro").textContent=catalogo.centros[$("centro").value];
  $("plan").hidden=![p,r].includes("chatgpt");
  $("limite").textContent=$("seguro").checked?"Bloquea las API de pago. Tu suscripción puede consumir cuota o créditos.":
    "Las API configuradas por el centro pueden generar cargos por cada consulta.";
  $("explica").textContent=r==="local"?"Obtendrás un borrador con comprobaciones de estructura y "+
    (catalogo.fuentes?"coincidencias en "+catalogo.fuentes+" fuentes locales.":"un aviso por falta de fuentes locales."):
    "Siete revisiones con "+etiquetasIA[r]+". Se comparten el tema, indicaciones, currículo, extractos y páginas."+
    (catalogo.fuentes?"":" Sin fuentes quedará como borrador.");
  $("pie").textContent=(asistido(p)?"Copia las instrucciones y vuelve con la respuesta. ":
    ia?"El redactor recibe el encargo y el currículo. Puede recibir informes para tres correcciones. ":"")+
    ([p,r].every(x=>["local","ollama"].includes(x))?"Todo se procesa en este equipo.":"Evita datos personales. Cada consulta consume cuota.");
  $("empezar").disabled=false;
  $("empezar").querySelector("span").textContent=asistido(p)?"Ver instrucciones":ia?"Redactar apunte":r==="local"?"Preparar apunte":"Revisar apunte";
}
function externo(texto,url){
  const a=nodo("a",texto);a.href=url;a.target="_blank";a.rel="noopener noreferrer";return a;
}
async function misCuentas(){
  try{
    cuentas=await api("cuentas");proveedores();refrescar();
    const entrar=nodo("button",cuentas.chatgpt?"Desconectar ChatGPT":"Continuar con ChatGPT","login");
    entrar.onclick=async()=>{
      entrar.disabled=true;
      try{
        if(cuentas.chatgpt){await api("desconectar",{});await misCuentas()}
        else{
          const ventana=window.open("about:blank","_blank");
          if(ventana)ventana.opener=null;
          const url=await api("conectar",{});
          if(ventana)ventana.location.replace(url);
          else $("contenido").append(externo("Abrir inicio de sesión",url));
        }
      }catch(e){$("contenido").append(nodo("p",e.message,"warn"))}
      finally{entrar.disabled=false}
    };
    panel("Mis cuentas",nodo("p","Gemini Educación y Claude se usan en otra pestaña. Selecciona «Nuevo con IA» para copiar el encargo y traer la respuesta."),
      nodo("h3",cuentas.chatgpt?"ChatGPT conectado":"ChatGPT"),entrar,
      nodo("p","Se utilizará la cuota de tu plan si lo seleccionas. Al terminar la conexión vuelve a esta pestaña."),
      externo("Gestionar uso de ChatGPT","https://chatgpt.com/settings/usage"),
      nodo("h3","En este equipo"),nodo("p",cuentas.ollama?"Ollama · "+cuentas.ollama:"Ollama sin configurar. Para revisar páginas se necesita un modelo con visión."),
      nodo("h3","API del centro"),...["gemini","anthropic"].map(p=>nodo("p",etiquetasIA[p]+" · "+(cuentas[p]||"Sin configurar"))),
      nodo("p","El responsable del centro puede configurar los modelos siguiendo la guía de instalación. Para usarlos desmarca la protección de costes."));
  }catch(e){aviso(e)}
}
async function asistir(d){
  try{
    const prompt=await api("encargo",d), gemini=d.proveedor==="gemini-web";
    const texto=nodo("textarea","");texto.value=prompt;texto.readOnly=true;texto.rows=3;
    texto.setAttribute("aria-label","Instrucciones para la IA");
    const copiar=nodo("button","Copiar instrucciones","primary");
    copiar.onclick=async()=>{
      try{await navigator.clipboard.writeText(prompt);copiar.textContent="✓ Instrucciones copiadas"}
      catch{texto.select();copiar.textContent="Texto seleccionado · Usa Copiar"}
    };
    const entrada=nodo("textarea","");entrada.rows=6;entrada.id="respuesta";
    entrada.placeholder="Pega aquí la respuesta completa";entrada.setAttribute("aria-label",entrada.placeholder);
    const enviar=nodo("button","Comprobar y preparar apunte","primary");
    enviar.disabled=true;entrada.oninput=()=>{enviar.disabled=!entrada.value.trim()};
    enviar.onclick=async()=>{enviar.disabled=true;await crear({...d,respuesta:entrada.value});enviar.disabled=false};
    panel(gemini?"Redactar con Gemini":"Redactar con Claude",nodo("h3","1. Copia el encargo"),
      nodo("p","Incluye el currículo y tus indicaciones. Revisa que puedas compartirlos."),texto,copiar,
      nodo("h3","2. Pégalo en un chat nuevo y envíalo"),
      externo(gemini?"Abrir Gemini ↗":"Abrir Claude ↗",gemini?"https://gemini.google.com/app":"https://claude.ai/new"),
      nodo("h3","3. Copia el bloque completo y vuelve aquí"),entrada,
      nodo("p","Revisión elegida · "+etiquetasIA[d.revisor]),enviar);
  }catch(e){aviso(e)}
}
function encargo(){
  return {grupo:grupo().id,tema:nuevo()?"":tema().id,titulo:$("titulo").value,
    centro:$("centro").value,proveedor:nuevo()?$("proveedor").value:"local",revisor:$("revisor").value,sin_coste:$("seguro").checked,
    sesiones:nuevo()?Number($("sesiones").value):tema().sesiones,
    contexto:nuevo()?$("apoyo").value+". "+$("contexto").value:""};
}
async function crear(datos){
  $("empezar").disabled=true;
  try{
    const t=await api("crear",datos);
    if($("modal").open)$("modal").close();
    $("seguro").checked=true;proveedores();abrir(t.id);
  }catch(e){if($("modal").open)$("contenido").append(nodo("p",e.message,"warn"));else aviso(e)}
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
      permiso.hidden=!pago(r);
      guardar.onclick=()=>crear({id:t.id,cuerpo:campo.value,sin_coste:!aceptar.checked});
      panel("Revisar el contenido",nodo("p","Se creará otra versión con la misma revisión. Conserva los títulos, las imágenes y el formato de los ejercicios."+(["local","ollama"].includes(r)?"":" Se enviará a "+etiquetasIA[r]+" y se consumirá cuota.")),campo,permiso,guardar);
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
  $("materia").value=catalogo.grupos.find(g=>g.id===d.grupo).materia;
  grupos(d.grupo);temas(d.tema);
  document.querySelector('input[value="'+(d.tema?"catalogo":"nuevo")+'"]').checked=true;
  $("titulo").value=d.tema?"":d.titulo;
  $("centro").value=d.centro;$("sesiones").value=d.sesiones;
  $("seguro").checked=true;proveedores();
  $("proveedor").value=d.proveedor;$("revisor").value=d.revisor||"local";proveedores();
  const [enfoque,...resto]=d.contexto.split(". ");
  $("apoyo").value=enfoque||"Equilibrado";$("contexto").value=resto.join(". ");
  mostrar("inicio");refrescar();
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
  cuentas=await api("cuentas");proveedores();
  $("cuentas").onclick=misCuentas;
  window.addEventListener("focus",async()=>{
    if($("modal").open && $("cabecera").textContent==="Mis cuentas")await misCuentas();
  });
  if(["#bienvenida","#fallo","#conectada"].includes(location.hash)){
    const fallo=location.hash==="#fallo";
    panel(fallo?"No se pudo conectar":"ChatGPT conectado",nodo("p",fallo?
      "Comprueba los permisos del plan e inténtalo otra vez desde Mis cuentas.":
      "Puedes cerrar esta pestaña. Las solicitudes que dirijas a ChatGPT usarán tu plan."),
      externo("Gestionar uso","https://chatgpt.com/settings/usage"));
    history.replaceState(null,"","/");
  }
  opciones("materia",[...new Set(catalogo.grupos.map(g=>g.materia))].map(m=>[m,m]));
  grupos();temas("06-celula");opciones("centro",Object.entries(catalogo.centros));
  $("materia").onchange=()=>{grupos();temas();refrescar()};
  $("grupo").onchange=()=>{temas();refrescar()};
  $("formulario").oninput=e=>{if(e.target.id==="seguro")proveedores();if(!["materia","grupo"].includes(e.target.id))refrescar()};
  $("formulario").onsubmit=e=>{e.preventDefault();const d=encargo();if(asistido(d.proveedor))asistir(d);else crear(d)};
  $("crear").onclick=()=>mostrar("inicio");
  $("historial").onclick=$("volver").onclick=()=>{mostrar("anteriores");consultar()};
  $("cerrar").onclick=()=>$("modal").close();
  $("ayuda").onclick=()=>panel("Cómo preparar un apunte",
    nodo("p","Elige un tema del catálogo para trabajar sobre una copia. Para redactar uno nuevo indica el título, las sesiones y el apoyo que necesita tu grupo."),
    nodo("p","Con la revisión local puedes descargar borradores sin conexión. Para la revisión completa elige un modelo con visión en Mis cuentas."),
    nodo("p","En Mis apuntes puedes retomar una revisión, consultar sus evidencias y corregir el texto. Las revisiones automáticas pueden equivocarse. Comprueba las soluciones y la presentación antes de compartir."));
  etapas(0);refrescar();
}
iniciar().catch(aviso);
