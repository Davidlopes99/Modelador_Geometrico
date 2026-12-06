# Geometric Modeler

Geometric Modeler is a Python desktop application for drawing planar outlines, filling their regions with a regular grid and exporting the resulting node graph. The original project was developed for the Scientific Programming course at Universidade Federal Fluminense (UFF).

**[Open the interactive browser demo](https://davidlopes99.github.io/Modelador_Geometrico/)** · [Desktop build and distribution notes](PACKAGING.md)

![OpenGL desktop viewport showing a concave outline, its mesh and controls](images/desktop-concave.png)

## Explore a mesh

- **Browser.** Load a rectangle, triangle, concave polygon or divided rectangle, or enter a custom simple polygon. Change the grid spacing, rotate the planar view, zoom, toggle surface triangles and inspect vertex, connection and face counts. Export the node graph as JSON.
- **Desktop.** Load a preset or drag segments to draw a contour. Nearby endpoints snap together. Use **Gerar malha** to generate the mesh and **Exportar JSON** to save it. Right-drag or use **Mover vista** to pan, scroll to zoom, or press **F** to frame the drawing. Undo/redo use the desktop topology controller.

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
