# Windows build candidate

This is a local Windows x64 test candidate. Distribution requires permission and license review covering the application source, the half-edge implementation, the bundled GUI libraries, and any redistributed assets.

## Launch

Extract the entire zip to a folder. Run `GeometricModeler.exe` from the extracted `GeometricModeler` folder. Keep `_internal` beside it. The application bundles Python and its desktop dependencies and requires a Windows graphics driver with a compatible OpenGL context. The test candidate is unsigned.

Compare the archive against `SHA256SUMS.txt` using `Get-FileHash -Algorithm SHA256 .\GeometricModeler-Windows-x64.zip` in PowerShell.

## Rebuild

Use Windows x64 and Python 3.12. Create a fresh virtual environment, install `requirements-build.txt`, then run `pwsh -File scripts/build-windows.ps1 -Python <path-to-venv-python>`. PyInstaller creates a one-directory package so dependencies can be inspected. The GitHub Actions Windows job rebuilds and verifies the package and checksum without uploading the executable as an artifact.

## Distribution gate

- The current source tree has no project-wide license grant. Confirm authorship and distribution rights for the original code, especially the half-edge implementation, and for any included material. The candidate excludes the old toolbar PNGs and the two historical numerical scripts.
- The PyQt5 wheel is provided under GPLv3. Riverbank also offers a commercial license. Qt supplied with the GPL wheels is under LGPL terms. PyOpenGL uses a BSD-style license. PyInstaller's bootloader exception does not replace the other packages' license terms.
- Before shipping under the GPL route, confirm all required permissions and compatible licensing, include applicable notices and license texts, provide corresponding source where required (including applicable bundled components), and review the LGPL requirements for Qt. The private candidate and its checksum are for validation only.

[Riverbank PyQt licensing](https://www.riverbankcomputing.com/software/pyqt/intro/) · [PyInstaller license exception](https://pyinstaller.org/en/stable/license.html) · [PyOpenGL license](https://github.com/mcfletch/pyopengl/blob/master/license.txt)
