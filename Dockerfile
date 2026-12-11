FROM debian:bookworm-slim

ENV DEBIAN_FRONTEND=noninteractive \
    GAME_DIR=/app \
    FS_BASEPATH=/data \
    FS_HOMEPATH=/config \
    SERVER_CFG=server_opm.cfg \
    COM_TARGET_GAME=0 \
    PANEL_PORT=8080

RUN apt-get update && apt-get install -y --no-install-recommends \
    bash ca-certificates curl unzip python3 python3-pip procps \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Panel deps
COPY panel/requirements.txt /app/panel/requirements.txt
RUN pip3 install --no-cache-dir --break-system-packages -r /app/panel/requirements.txt

# Server scripts + panel
COPY install.sh run_server.sh server_opm.cfg /app/
COPY panel /app/panel
RUN chmod +x /app/install.sh /app/run_server.sh

# Download OpenMoHAA server binaries during build (linux amd64 by default)
ARG OPENMOHAA_VERSION=latest
RUN /app/install.sh ${OPENMOHAA_VERSION}

# Create expected dirs
RUN mkdir -p /data /config/main

EXPOSE 8080/tcp 12203/udp 12300/udp

# Run the web panel (it manages the game server process)
CMD ["python3", "/app/panel/app.py"]
