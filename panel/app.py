#!/usr/bin/env python3
import os
import re
import subprocess
from pathlib import Path
from typing import Dict, List

from flask import Flask, redirect, render_template, request, url_for, flash

APP = Flask(__name__)
APP.secret_key = os.environ.get("PANEL_SECRET", "openmohaa-panel-secret")

# Paths (work both in Docker and local)
GAME_DIR = Path(os.environ.get("GAME_DIR", Path(__file__).resolve().parent.parent))  # repo root / app dir
FS_BASEPATH = Path(os.environ.get("FS_BASEPATH", str(GAME_DIR)))
FS_HOMEPATH = Path(os.environ.get("FS_HOMEPATH", str(GAME_DIR / "home")))
HOME_MAIN = Path(os.environ.get("HOME_MAIN", str(FS_HOMEPATH / "main")))
CFG_NAME = os.environ.get("SERVER_CFG", "server_opm.cfg")
CFG_PATH = HOME_MAIN / CFG_NAME
PROCESS_NAME = "omohaaded"
LOG_PATH = Path(os.environ.get("SERVER_LOG", "/tmp/omohaaded.log"))

GAMETYPES = [
    ("1", "1 - Free For All"),
    ("2", "2 - Team Deathmatch"),
    ("3", "3 - Round Based"),
    ("4", "4 - Objective"),
    ("5", "5 - Tug-of-War (Spearhead)"),
    ("6", "6 - Liberation (Breakthrough)"),
]

SETTINGS = [
    ("sv_hostname", "Nombre del servidor", "text", "Mi Servidor OpenMoHAA", "Nombre visible en el navegador."),
    ("g_password", "Password (vacío = público)", "text", "", "Contraseña para entrar al server."),
    ("rconpassword", "RCON password", "text", "CAMBIA_ESTO", "Contraseña de administración RCON."),
    ("g_gametype", "Modo de juego", "select", "4", "Tipo de partida."),
    ("sv_maxclients", "Max jugadores", "int", "16", "Slots totales."),
    ("sv_maxbots", "Max bots", "int", "4", "Bots máximos (OpenMoHAA)."),
    ("sv_minPlayers", "Min jugadores (rellena con bots)", "int", "0", "Rellena hasta este número con bots."),
    ("timelimit", "Timelimit (min)", "int", "10", "Duración del mapa en minutos."),
    ("fraglimit", "Fraglimit", "int", "100", "Puntos para ganar (modos de frags)."),
    ("roundlimit", "Roundlimit", "int", "0", "0 = sin límite de rondas."),
    ("g_teamdamage", "Fuego amigo", "bool", "0", "Permite dañar a compañeros."),
    ("g_healthdrop", "Soltar salud al morir", "bool", "1", "Los jugadores sueltan botiquín."),
    ("g_inactivekick", "Kick por inactividad (seg)", "int", "900", "Expulsa jugadores inactivos (0 desactiva)."),
    ("sv_gamespy", "Listar en servidor público (GameSpy)", "bool", "1", "Anuncia el servidor en el navegador."),
    ("sv_sprinton", "Permitir correr (sprint)", "bool", "1", "Habilita sprint."),
    ("sv_antiwh", "Anti-wallhack", "bool", "1", "Protección anti-wallhack (OpenMoHAA)."),
    ("sv_maplist", "Rotación de mapas (sv_maplist)", "text", "obj/obj_team1 obj/obj_team2 dm/mohdm1 dm/mohdm3 dm/mohdm7", "Lista de mapas separada por espacios."),
    ("map", "Mapa actual / inicial", "text", "obj/obj_team1", "Mapa que se carga al iniciar / al aplicar."),
]

SET_RE = re.compile(r'^\s*(?:seta|set|sets)\s+(\S+)\s+(.*?)(?:\s*//.*)?\s*$', re.IGNORECASE)
MAP_RE = re.compile(r'^\s*map\s+("?)([^"\s]+)\1(?:\s*//.*)?\s*$', re.IGNORECASE)


def ensure_cfg_exists() -> None:
    HOME_MAIN.mkdir(parents=True, exist_ok=True)
    if not CFG_PATH.exists():
        # seed from template next to app if present, else minimal default
        template = GAME_DIR / "server_opm.cfg"
        if template.exists():
            CFG_PATH.write_text(template.read_text(encoding="utf-8", errors="ignore"), encoding="utf-8")
        else:
            CFG_PATH.write_text(
                'seta sv_hostname "Mi Servidor OpenMoHAA"\n'
                'seta g_gametype 4\nseta sv_maxclients 16\nseta sv_maxbots 4\n'
                'seta sv_minPlayers 0\nseta timelimit 10\nseta fraglimit 100\n'
                'seta sv_gamespy 1\n'
                'seta sv_maplist "obj/obj_team1 obj/obj_team2 dm/mohdm1 dm/mohdm3"\n'
                'map obj/obj_team1\n',
                encoding="utf-8",
            )


def parse_cfg() -> Dict[str, str]:
    ensure_cfg_exists()
    values: Dict[str, str] = {}
    for line in CFG_PATH.read_text(encoding="utf-8", errors="ignore").splitlines():
        m = MAP_RE.match(line)
        if m:
            values["map"] = m.group(2)
            continue
        m = SET_RE.match(line)
        if not m:
            continue
        key = m.group(1)
        raw = m.group(2).strip()
        if len(raw) >= 2 and ((raw[0] == '"' and raw[-1] == '"') or (raw[0] == "'" and raw[-1] == "'")):
            raw = raw[1:-1]
        values[key] = raw
    return values


def render_value(key: str, value: str) -> str:
    if value == "" or any(ch.isspace() for ch in value) or key in ("sv_hostname", "sv_maplist", "g_password", "rconpassword", "sv_keywords", "sv_privatepassword"):
        return '"' + value.replace('"', '\\"') + '"'
    return value


def write_cfg(updates: Dict[str, str]) -> None:
    ensure_cfg_exists()
    lines = CFG_PATH.read_text(encoding="utf-8", errors="ignore").splitlines()
    seen = set()
    out: List[str] = []

    for line in lines:
        m = MAP_RE.match(line)
        if m and "map" in updates:
            out.append(f"map {render_value('map', updates['map'])}")
            seen.add("map")
            continue
        m = SET_RE.match(line)
        if m:
            key = m.group(1)
            if key in updates:
                out.append(f"seta {key} {render_value(key, updates[key])}")
                seen.add(key)
                continue
        out.append(line)

    for key, value in updates.items():
        if key == "map" or key in seen:
            continue
        out.append(f"seta {key} {render_value(key, value)}")

    if "map" in updates and "map" not in seen:
        out.append(f"map {render_value('map', updates['map'])}")

    CFG_PATH.write_text("\n".join(out).rstrip() + "\n", encoding="utf-8")


def server_running() -> bool:
    r = subprocess.run(["pgrep", "-f", PROCESS_NAME], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return r.returncode == 0


def start_server() -> str:
    if server_running():
        return "El servidor ya está corriendo."
    run_script = GAME_DIR / "run_server.sh"
    if not run_script.exists():
        return f"No se encontró {run_script}."
    LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    log = open(LOG_PATH, "ab")
    env = os.environ.copy()
    env["FS_BASEPATH"] = str(FS_BASEPATH)
    env["FS_HOMEPATH"] = str(FS_HOMEPATH)
    env["CONFIG"] = CFG_NAME
    cmd = ["/bin/bash", str(run_script), os.environ.get("COM_TARGET_GAME", "0")]
    subprocess.Popen(cmd, cwd=str(GAME_DIR), stdout=log, stderr=log, env=env)
    return "Servidor iniciado."


def stop_server() -> str:
    if not server_running():
        return "El servidor no está corriendo."
    subprocess.run(["pkill", "-f", PROCESS_NAME], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return "Servidor detenido."


def restart_server() -> str:
    stop_server()
    # small wait to release port
    try:
        import time
        time.sleep(1)
    except Exception:
        pass
    return start_server()


def _is_multiplayer_map(name: str) -> bool:
    n = name.lower().strip().strip("/")
    # Common MP prefixes used by MOHAA/SH/BT
    mp_prefixes = ("dm/", "obj/", "ffa/", "ft/", "lib/", "tut/")
    if n.startswith(mp_prefixes):
        return True
    # Explicitly exclude obvious single-player mission/cinematic maps
    sp_prefixes = ("m1", "m2", "m3", "m4", "m5", "m6", "briefing", "training")
    base = n.split("/", 1)[-1]
    if base.startswith(sp_prefixes) or n.startswith(sp_prefixes):
        return False
    # Fallback: only include names that look like mp map tokens
    mp_tokens = ("mohdm", "obj_team", "mp_", "_dm", "_obj", "_tow", "_lib", "_ft")
    return any(t in n for t in mp_tokens)


def list_maps() -> List[str]:
    common = [
        # Objective (AA)
        "obj/obj_team1", "obj/obj_team2", "obj/obj_team3", "obj/obj_team4",
        # DM / TDM / FFA (AA)
        "dm/mohdm1", "dm/mohdm2", "dm/mohdm3", "dm/mohdm4", "dm/mohdm5", "dm/mohdm6", "dm/mohdm7",
        # Spearhead / Breakthrough (solo si están instalados)
        "obj/mp_druckkammern_tow", "obj/mp_flughafen_tow", "obj/mp_ardennes_tow", "obj/mp_berlin_tow",
        "lib/mp_anzio_lib", "lib/mp_bizerteharbor_lib", "lib/mp_ship_lib", "lib/mp_tunisia_lib",
    ]
    maps: List[str] = []
    # discover .bsp names inside pk3 files (pk3 are zips)
    for pk3_dir in [FS_BASEPATH / "main", FS_BASEPATH / "mainta", FS_BASEPATH / "maintt"]:
        if not pk3_dir.exists():
            continue
        for pk3 in sorted(pk3_dir.glob("*.pk3")):
            try:
                import zipfile
                with zipfile.ZipFile(pk3) as z:
                    for name in z.namelist():
                        ln = name.lower()
                        if ln.startswith("maps/") and ln.endswith(".bsp"):
                            rel = name[5:-4]  # strip maps/ and .bsp
                            maps.append(rel)
            except Exception:
                continue
    # merge: common first, then discovered (only MP-looking maps)
    out: List[str] = []
    seen = set()
    for m in common + maps:
        m = m.strip().strip("/")
        if not m or m.lower() in seen:
            continue
        if not _is_multiplayer_map(m):
            continue
        seen.add(m.lower())
        out.append(m)
    return out


@APP.route("/", methods=["GET"])
def index():
    cfg = parse_cfg()
    values = {}
    for key, _, _, default, _ in SETTINGS:
        values[key] = cfg.get(key, default)
    if "map" not in values:
        values["map"] = cfg.get("map", "obj/obj_team1")
    status = "corriendo" if server_running() else "detenido"
    log_tail = ""
    if LOG_PATH.exists():
        try:
            log_tail = "\n".join(LOG_PATH.read_text(encoding="utf-8", errors="ignore").splitlines()[-120:])
        except Exception:
            log_tail = "(no se pudo leer el log)"
    return render_template(
        "index.html",
        settings=SETTINGS,
        values=values,
        gametypes=GAMETYPES,
        maps=list_maps(),
        status=status,
        cfg_path=str(CFG_PATH),
        log_tail=log_tail,
        basepath=str(FS_BASEPATH),
    )


@APP.route("/save", methods=["POST"])
def save():
    updates = {}
    for key, _, kind, default, _ in SETTINGS:
        if kind == "bool":
            updates[key] = "1" if request.form.get(key) == "1" else "0"
        else:
            updates[key] = request.form.get(key, default).strip()
    write_cfg(updates)
    action_name = request.form.get("action", "save")
    if action_name == "save_restart":
        msg = restart_server()
        flash(f"Configuración guardada. {msg}")
    else:
        flash("Configuración guardada en server_opm.cfg. Reinicia el servidor para aplicar.")
    return redirect(url_for("index"))


@APP.route("/action/<name>", methods=["POST"])
def action(name):
    if name == "start":
        flash(start_server())
    elif name == "stop":
        flash(stop_server())
    elif name == "restart":
        flash(restart_server())
    else:
        flash("Acción desconocida.")
    return redirect(url_for("index"))


@APP.route("/rcon", methods=["POST"])
def rcon():
    new_map = request.form.get("map", "").strip()
    if not new_map:
        flash("Mapa vacío.")
        return redirect(url_for("index"))
    cfg = parse_cfg()
    cfg["map"] = new_map
    maplist = cfg.get("sv_maplist", "").split()
    if new_map not in maplist:
        maplist.insert(0, new_map)
        cfg["sv_maplist"] = " ".join(maplist)
    write_cfg(cfg)
    flash(restart_server() + f" Mapa: {new_map}")
    return redirect(url_for("index"))


if __name__ == "__main__":
    ensure_cfg_exists()
    LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    APP.run(host="0.0.0.0", port=int(os.environ.get("PANEL_PORT", "8080")))
