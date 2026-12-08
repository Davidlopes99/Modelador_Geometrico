# syntax=docker/dockerfile:1
FROM python:3.12-slim-bookworm

RUN apt-get update && apt-get install -y --no-install-recommends \
    fonts-dejavu-core libdbus-1-3 libegl1 libfontconfig1 libgl1 libgl1-mesa-dri libglu1-mesa \
    libxkbcommon-x11-0 libxcb-icccm4 libxcb-image0 libxcb-keysyms1 libxcb-randr0 \
    libxcb-render-util0 libxcb-shape0 libxcb-xinerama0 libxcb-xkb1 \
    novnc tigervnc-standalone-server websockify x11-utils xauth xdotool xvfb \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt /tmp/requirements-modeler.txt
RUN pip install --no-cache-dir -r /tmp/requirements-modeler.txt aiohttp==3.14.5 \
    && useradd --create-home --uid 10001 modeler \
    && install -d -m 1777 /tmp/.X11-unix \
    && install -d -o modeler -g modeler /session

ADD --checksum=sha256:0640b1012f268d4aefa7a01521d2b68ac76bf4045c1352182fc57d8523337412 https://codeload.github.com/Davidlopes99/Modelador_Geometrico/tar.gz/6c9763608d7acafc4e5b581fc739ca917607aa55 /tmp/academic.tar.gz
RUN mkdir -p /opt/academic \
    && tar -xzf /tmp/academic.tar.gz --strip-components=1 -C /opt/academic \
    && find /opt/academic -type d -name __pycache__ -prune -exec rm -rf {} + \
    && rm /tmp/academic.tar.gz
COPY scripts/academic-window.py /opt/modeler/academic-window.py
COPY scripts/check-academic-render.py /opt/modeler/check-academic-render.py
COPY remote-lab/start.sh /opt/modeler/start.sh
COPY remote-lab/serve.py /opt/modeler/serve.py
COPY remote-lab/viewer /opt/modeler/viewer

USER modeler
ENV DISPLAY=:99 QT_QPA_PLATFORM=xcb LIBGL_ALWAYS_SOFTWARE=1 LP_NUM_THREADS=1
EXPOSE 6080
ENTRYPOINT ["/bin/sh", "/opt/modeler/start.sh"]
CMD ["--serve"]
