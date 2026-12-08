#!/bin/sh
set -eu

if [ "${1:-}" = "--serve" ]; then
    exec python /opt/modeler/serve.py
fi

session="${MODELER_SESSION_DIR:-/session}"
export XAUTHORITY="$session/.Xauthority"
touch "$XAUTHORITY"
chmod 600 "$XAUTHORITY"
xauth add "$DISPLAY" . "$(mcookie)"
Xvfb "$DISPLAY" -screen 0 960x680x24 -nolisten tcp -auth "$XAUTHORITY" &
xvfb_pid=$!
app_pid=
vnc_pid=
proxy_pid=
cleanup() {
    for pid in "$proxy_pid" "$vnc_pid" "$app_pid" "$xvfb_pid"; do
        [ -z "$pid" ] || kill "$pid" 2>/dev/null || true
    done
    wait || true
}
trap cleanup EXIT
trap 'exit 130' INT TERM
i=0
until xdpyinfo >/dev/null 2>&1; do
    i=$((i + 1))
    [ "$i" -lt 100 ] || exit 1
    sleep 0.1
done

cp -R /opt/academic/. "$session/"
if [ "${1:-}" = "--verify" ]; then
    python /opt/modeler/check-academic-render.py --project /session --output /session/results
    cat /session/results/academic.json
    exit 0
fi

python /opt/modeler/academic-window.py "$session" &
app_pid=$!
# Prioritize input on the small free instance. Send the frame after the drag.
x11vnc -display "$DISPLAY" -auth "$XAUTHORITY" -localhost -rfbport "${MODELER_VNC_PORT:-5900}" \
    -forever -nopw -nosel -allinput -nodragging -nowireframe -noscrollcopyrect -wait 80 -defer 35 -quiet &
vnc_pid=$!
if [ "${1:-}" != "--session" ]; then
    websockify --web /usr/share/novnc 0.0.0.0:6080 127.0.0.1:5900 &
    proxy_pid=$!
fi
wait "$app_pid"
