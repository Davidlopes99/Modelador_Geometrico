# Geometric Modeler

A Python desktop application for drawing geometry and exporting mesh data as JSON. Built for the Scientific Programming course at Universidade Federal Fluminense (UFF).

## Run on Windows

From the repository root, with Python 3 installed:

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install PyQt5 PyOpenGL
.\.venv\Scripts\python.exe main.py
```

Launch from the repository root so the application can find its toolbar icons. The canvas uses Qt and OpenGL.

## How it works

- [main.py](main.py) starts the application and opens the main window.
- [mywindow.py](mywindow.py) connects the toolbar to the canvas and model.
- [mycanvas.py](mycanvas.py) handles pointer interaction and rendering.
- [mymodel.py](mymodel.py) manages geometry and serializes mesh data.

After generating a non-empty mesh, use the JSON toolbar action. The model writes `input.json` to the working directory with coordinates, connectivity, forces, and constraints. The window then closes.

## Example mesh

![OpenGL canvas showing a square region and its generated mesh](modelador-capture.png)

The image was captured from the application's OpenGL framebuffer after inserting four boundary segments and generating a mesh with a radius of 0.5.

## Checks

Run `python -m unittest discover -v` from the repository root. The model tests cover radius validation and check that invalid input leaves an existing mesh intact. GitHub Actions runs these tests and compiles the Python source on each push and pull request.
