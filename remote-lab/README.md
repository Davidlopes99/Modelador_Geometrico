# Native Linux rendering laboratory

The GitHub Actions job archives the academic snapshot at `6c97636` and builds a disposable, non-root Linux container. Xvfb supplies a private X display, Mesa supplies an OpenGL compatibility context, and x11vnc/noVNC relays the actual rendered Qt window. The launcher supplies the original toolbar icon paths on Linux. Model geometry and rendering code come from the historical snapshot.

The local Docker port must be bound to `127.0.0.1`. The laboratory serves only one application session per container and is intended for local and CI tests. A production service would need authenticated session admission, an application lifetime limit, isolated state per visitor, bounded input and compute, session-specific export, and a measured hosting budget. The standard noVNC page is served only on runner loopback.

Run from the repository root on a Linux Docker host:

```sh
mkdir academic
git archive 6c97636 | tar -x -C academic
docker build -f remote-lab/Dockerfile -t modeler-render-lab .
docker run --rm --cpus=0.1 --memory=512m --memory-swap=512m --cap-drop=ALL --security-opt=no-new-privileges --network=none modeler-render-lab --verify
docker run --rm --cap-drop=ALL --security-opt=no-new-privileges -p 127.0.0.1:6080:6080 modeler-render-lab
```

For the viewer, open `http://127.0.0.1:6080/vnc_lite.html?autoconnect=1&resize=scale`. Start with a coarse radius such as 100 for a polygon drawn on the initial viewport. The academic code uses a linear neighbor search for every candidate point. Small radii on a wide contour can take a long time. The modern desktop candidate caps the number of sample positions and indexes neighbors.
