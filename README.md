# Servidor dedicado OpenMoHAA + Panel web

Este directorio contiene lo necesario para **instalar y ejecutar un servidor dedicado** de [OpenMoHAA](https://github.com/openmoh/openmohaa) (reimplementación abierta de Medal of Honor: Allied Assault / Spearhead / Breakthrough) y un **panel web** para cambiar opciones rápidamente (mapa, bots, puntos, modo de juego, etc.).

> **Importante:** OpenMoHAA no incluye los datos del juego. Necesitas una copia legítima de MOH:AA (y opcionalmente Spearhead/Breakthrough) para obtener los archivos `.pk3`.

## Estado actual en este repo

- Los datos del juego ya fueron extraídos del zip a: `main/`, `mainta/`, `maintt/`.
- El zip original sigue en `Medal of Honor.zip` (puedes borrarlo si ya no lo necesitas).

## Opción A — Docker (recomendado)

Construye y levanta el contenedor (descarga los binarios de OpenMoHAA durante el build):

```bash
docker compose up -d --build
```

Luego abre el panel en: `http://<IP-DE-ESTA-MAQUINA>:8080`

Puertos expuestos:
- `8080/tcp` panel web
- `12203/udp` servidor de juego
- `12300/udp` GameSpy (listado, opcional)

Variables útiles (en `docker-compose.yml`):
- `COM_TARGET_GAME`: `0` Allied Assault, `1` Spearhead, `2` Breakthrough
- `PANEL_SECRET`: cambia el secreto de la sesión del panel

Volúmenes:
- `./:/data:ro` monta los datos del juego (contiene `main/mainta/maintt`)
- `./home:/config` guarda la config y estado persistente (`home/main/server_opm.cfg`)

Notas:
- La imagen instala los binarios en `bin/` dentro del contenedor. Los datos del juego **no** se copian a la imagen: se montan como volumen.
- Para ver logs: `docker logs -f openmohaa-server` (y el log del juego en `home/` / `/var/log/omohaaded.log` dentro del contenedor).

## Opción B — Sin Docker (directo en el host)

1. Instalar binarios:
   ```bash
   ./install.sh          # última versión
   # ./install.sh v0.82.1
   ```
2. (Datos del juego ya están en `main/mainta/maintt/`).
3. Levantar el panel:
   ```bash
   python3 -m pip install -r panel/requirements.txt
   python3 panel/app.py
   ```
   Panel en `http://localhost:8080` (el panel lanza/detiene el servidor con `run_server.sh`).

También puedes lanzar solo el servidor (sin panel):
```bash
./run_server.sh      # AA
./run_server.sh 1    # Spearhead
./run_server.sh 2    # Breakthrough
```

## Panel web: qué puedes cambiar

Desde el panel (http://host:8080) puedes:
- Cambiar **nombre** del servidor, **password**, **RCON**.
- Elegir **modo de juego** (`g_gametype`: FFA/TDM/Round/Objective/Tug-of-War/Liberation).
- Ajustar **max clientes**, **bots** (`sv_maxbots`, `sv_minPlayers`), **timelimit/fraglimit/roundlimit**.
- Activar/desactivar fuego amigo, healthdrop, sprint, anti-wallhack, listado GameSpy.
- Definir la **rotación** (`sv_maplist`) y el **mapa inicial**.
- Botones de **cambiar mapa rápido** (reinicia el servidor y aplica el mapa).
- Iniciar / Detener / Reiniciar el servidor y ver el log.

> Los cambios se escriben en `home/main/server_opm.cfg`. Para aplicarlos de forma segura el panel reinicia el servidor (botón "Guardar y reiniciar" o "Cambiar mapa").

## Firewall

Abre los puertos UDP del juego (si quieres acceso desde otras máquinas/red):
```bash
sudo ufw allow 12203/udp
sudo ufw allow 12300/udp   # opcional (GameSpy/listado)
sudo ufw allow 8080/tcp    # panel (restringe por IP si es público)
```

## Archivos

- `install.sh` – descarga binarios de OpenMoHAA a `bin/`
- `run_server.sh` – lanza `omohaaded`
- `server_opm.cfg` – plantilla de configuración
- `panel/` – app Flask del panel web
- `Dockerfile`, `docker-compose.yml` – contenedorización
- `main/ mainta/ maintt/` – datos del juego (no commitear)

Más documentación: https://docs.openmohaa.org/
