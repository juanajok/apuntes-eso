"""Instalación voluntaria e inicio de sesión con los programas oficiales."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import threading

PROGRAMAS = {
    "claude": ("Claude Code", "https://claude.ai/install.sh",
               "2c5506d110560bf618bbe88f678f2c2a0047c86a9c6585fc84976120b1de0b44",
               ["auth", "login", "--claudeai"]),
    "codex": ("Codex", "https://chatgpt.com/codex/install.sh",
              "a1b306ce2341477eb7d1394055936020e2e1e2889ef02381b2265b57b37b991d", ["login"]),
    "agy": ("Google Antigravity", "https://antigravity.google/cli/install.sh",
            "62966c07365423bd4dc209355060744058fb30d60f5323e2d360e39de64e5042", ["login"]),
    "grok": ("Grok Build", "https://x.ai/cli/unified/install.sh",
             "c514f922e7a3d1ad321d394886d8e376fea0e4d1efa3fff745fecd837d88600c", ["login", "--oauth"])
}
LOCK = threading.Lock()


def programa(p):
    if not isinstance(p, str) or p not in PROGRAMAS:
        raise ValueError("Programa desconocido.")
    return PROGRAMAS[p]


def ejecutar(p, instalar=False):
    nombre, url, huella, login = programa(p)
    if not LOCK.acquire(blocking=False):
        raise ValueError("Ya hay una instalación o inicio de sesión en curso.")
    try:
        with tempfile.TemporaryDirectory() as carpeta:
            def ejecutar_aqui(cmd):
                return subprocess.run(cmd, cwd=carpeta, stdin=subprocess.DEVNULL,
                                      capture_output=True, timeout=300, check=True)
            if instalar:
                if shutil.which(p):
                    return
                contenido = ejecutar_aqui(["curl", "-fsSL", "--proto", "=https", "--proto-redir",
                                            "=https", "--max-time", "40", url]).stdout
                if hashlib.sha256(contenido).hexdigest() != huella:
                    raise ValueError("El instalador oficial ha cambiado. Pide al centro que actualice Aula Clara.")
                ruta = Path(carpeta)/"instalar.sh"
                ruta.write_bytes(contenido)
                ejecutar_aqui(["bash", str(ruta)])
                if not shutil.which(p):
                    raise ValueError("No se encontró el programa tras instalarlo. Reinicia Aula Clara.")
            else:
                if not shutil.which(p):
                    raise ValueError("Instala primero "+nombre+".")
                ejecutar_aqui([p, *login])
    except (OSError, subprocess.SubprocessError):
        raise ValueError("No se pudo completar la operación con "+nombre+
                         ". Comprueba la conexión y vuelve a intentarlo.") from None
    finally:
        LOCK.release()


def sesion(p):
    if not shutil.which(p):
        return False
    if p == "agy":
        if any(os.getenv(k) for k in ("AGY_ADC_AUTH", "GOOGLE_API_KEY", "GEMINI_API_KEY")):
            return False
        cmd = ["agy","login","--status"]
    else:
        if any(os.getenv(k) for k in ("XAI_API_KEY","GROK_API_KEY","GROK_BASE_URL")):
            return False
        cmd = ["grok","about","--json"]
    try:
        with tempfile.TemporaryDirectory() as carpeta:
            r = subprocess.run(cmd, cwd=carpeta, timeout=10, capture_output=True, text=True,
                               stdin=subprocess.DEVNULL, check=True)
        if p == "agy":
            return True
        datos = json.loads(r.stdout)
        return isinstance(datos,dict) and bool(datos.get("userEmail") and datos.get("subscriptionTier"))
    except (OSError, ValueError, subprocess.SubprocessError):
        return False


def consultar(p, prompt):
    if not sesion(p):
        raise RuntimeError("Comprueba tu sesión de "+programa(p)[0]+" en Mis cuentas.")
    with tempfile.TemporaryDirectory() as carpeta:
        entrada = ""
        if p == "grok":
            ruta = Path(carpeta)/"mensaje.txt"
            ruta.write_text(prompt,encoding="utf-8")
            cmd = ["grok","--prompt-file",str(ruta),"--tools","","--no-subagents",
                   "--no-memory","--disable-web-search","--max-turns","1"]
        else:
            cmd = ["agy","--mode","plan","--sandbox","--disable-slash-commands",
                   "--input-format","stream-json","--output-format","stream-json"]
            entrada = json.dumps(dict(event="user", message=dict(content=prompt)))+"\n"
        try:
            r = subprocess.run(cmd, cwd=carpeta, input=entrada, text=True,
                               capture_output=True, timeout=600, check=True)
        except (OSError, subprocess.SubprocessError):
            raise RuntimeError("No se pudo completar la consulta con "+programa(p)[0]+
                               ". Revisa los permisos y los límites de tu cuenta.") from None
        if p == "agy":
            for linea in r.stdout.splitlines():
                evento = json.loads(linea)
                if evento.get("event") == "result":
                    resultado = evento["result"]
                    if resultado.get("status") == "SUCCESS" and resultado.get("response"):
                        return resultado["response"]
            raise RuntimeError("Google no completó la respuesta.")
        if not r.stdout.strip():
            raise RuntimeError("La cuenta no devolvió texto.")
        return r.stdout
