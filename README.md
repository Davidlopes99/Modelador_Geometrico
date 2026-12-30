# Geometric Modeler

Geometric Modeler is a Python desktop application (PyQt5 and OpenGL) for drawing planar polygon outlines, filling their interior regions with a regular grid via half-edge topology and ray-casting, and exporting the resulting node graph as JSON. The original project was developed for the Scientific Programming course at Universidade Federal Fluminense (UFF).

**[Launch the original Python/PyQt5/OpenGL app (Render Free)](https://modelador-geometrico.onrender.com/)** · [Portfolio case study](https://davidlopes99.github.io/projetos/modelador-geometrico/) · [Secondary JavaScript web adaptation (GitHub Pages)](https://davidlopes99.github.io/Modelador_Geometrico/) · [Desktop build notes](PACKAGING.md)

![OpenGL desktop viewport showing a concave outline, its mesh and controls](images/desktop-concave.png)

## Live demonstrations

1. **Primary — Original Python, PyQt5 & OpenGL application ([modelador-geometrico.onrender.com](https://modelador-geometrico.onrender.com/)):** runs the real academic desktop program inside an isolated Linux/noVNC session per visitor. Start a session, draw a closed contour segment by segment, set the mesh spacing using the first toolbar icon, and export the node graph as JSON.
2. **Secondary — JavaScript browser adaptation ([davidlopes99.github.io/Modelador_Geometrico](https://davidlopes99.github.io/Modelador_Geometrico/)):** a lightweight, AI-assisted Canvas 2D port hosted on GitHub Pages for immediate inspection with no cold start. It is explicitly labeled as a secondary adaptation, not the original desktop program.

### Free-tier hosting limitations (Render Free)

- **Cold start after inactivity:** the Render Free container sleeps when idle; the first visit after sleep can take roughly 30–60+ seconds before the web wrapper responds. No artificial keep-alive pings are used.
- **Session cap and isolation:** the free 512 MB container serves one active isolated session at a time (up to 3 minutes each), returning a clear busy notice if another visitor is currently connected; sessions can be ended manually at any time via **End session / Encerrar sessão**, and each new session starts with a clean empty model.
- **Remote rendering:** streaming OpenGL over noVNC adds network latency compared to running locally via Python 3.12. For crisp zero-latency interaction, run the desktop app locally from source below.

## Explore a mesh

- **Original Desktop (local or Render).** Load a preset or drag segments to draw a contour. Nearby endpoints snap together. Use **Gerar malha** (or the first toolbar icon in the academic UI) to generate the mesh and **Exportar JSON** to save it. Right-drag or use **Mover vista** to pan, scroll to zoom, or press **F** to frame the drawing. Undo/redo use the desktop topology controller.
- **Secondary JavaScript adaptation.** Load a rectangle, triangle, concave polygon, or divided rectangle, or enter a custom simple polygon. Adjust the grid spacing, rotate the planar camera view, zoom, toggle surface triangles, inspect vertex/connection/face counts, and export the node graph as JSON.

[Triangle in the desktop app](images/desktop-triangle.png) · [Browser viewport](images/browser.png)

## Run from source

On Windows x64, use Python 3.12 and a graphics driver with a compatibility OpenGL context.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

The web companion uses JavaScript modules and Canvas 2D with an orthographic projection of the XY plane. It has no runtime packages. For local use, run `python -m http.server 8000 --directory docs` and open `http://localhost:8000`.

## Architecture and mathematics

| Layer | Responsibility |
| --- | --- |
| [Qt and OpenGL](mywindow.py) | Desktop controls, pointer input, orthographic drawing and mesh inspection. |
| [Half-edge model](he/hecontroller.py) | Inserts and splits segments, maintains vertices, edges, oriented half-edges and face loops, and supports undo/redo. |
| [Polygon operations](geometry/patch.py) | Uses odd-even horizontal ray crossing to reject exterior samples and samples inside a hole. |
| [Grid generation](mymodel.py) | Samples the face bounding box at the chosen spacing, then builds symmetric cardinal connections using integer grid indices. |
| [Ear clipping](compgeom/tesselation.py) | Splits a simple face boundary into triangles for rendering. The original source credits Skiena and Revilla. |
| [Browser adaptation](docs/mesh.mjs) | Implements the same ray, grid, connectivity and ear-clipping rules for the supported planar regions. Canvas projects the plane through camera rotations. |

The grid starts at each region's minimum X and Y and excludes the maximum boundary from sampling. Nodes are indexed from one. Every exported connectivity row has a degree followed by four slots, with zero padding. The JSON also contains `coords`, `forces` and `restrs`. The interface exports zero forces and constraints. Surface triangles illustrate the polygon and are separate from the exported node graph.

The browser tests compare coordinates, neighbor relationships, arrays and triangle indices with the Python implementation on convex and concave outlines, adjoining regions, decimal and coarse spacing, and a hole fixture. The reference fixtures test geometry and exported data, independent of the view.

## Verification

```sh
python -m unittest discover -v
npm ci
npm test
npx playwright install chromium
npm run test:browser
```

The desktop smoke test drives the application with a real Qt/OpenGL surface and verifies contour drawing, presets, undo/redo, zoom, pan, resizing, invalid spacing and JSON export. Run it in a graphical Windows session with `python main.py --smoke-test desktop-report.json`. CI also rebuilds the Windows candidate and checks its archive without redistributing it.

## Limits and credits

Geometry and JSON coordinates are planar. Browser rotation is a camera operation. The custom editor accepts one simple loop with up to 48 vertices. The desktop topology can represent multiple faces and holes. Its fill display skips complex faces with holes, while the mesh sampler respects hole boundaries. Both mesh implementations cap candidate samples at 100,000. For borders thinner than the grid spacing, use a finer grid and inspect the result before downstream use.

`Valor_Inicial.py` and `Valor_de_Contorno.py` are historical numerical experiments outside the desktop and browser workflows. They retain fixed probe indices and are outside the simulation validation performed for this update. No Windows binary has been released. The [packaging notes](PACKAGING.md) record the license and redistribution requirements.

The original desktop model, topology, geometry and numerical experiments remain credited in the [project history](https://github.com/Davidlopes99/Modelador_Geometrico/commits/6c97636/), including commits recorded under `MrDemiurgos`. The later portfolio work under David Lopes includes the radius-validation, testing and presentation updates. This stage used AI assistance for the desktop controls, mesh corrections, browser port, tests, documentation and build automation.
