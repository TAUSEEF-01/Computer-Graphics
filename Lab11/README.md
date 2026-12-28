# Lab 11 · General perspective projection

Run from the `Computer-Graphics` folder using its existing virtual environment.

```powershell
& '.\.venv\Scripts\python.exe' '.\Lab11\code.py'
```

| Control | Action |
|---|---|
| Up / Down | Rotate +5° / −5° about X |
| Right / Left | Rotate +5° / −5° about Y |
| A / D | Rotate −5° / +5° about Z |
| Left mouse drag | Move Q in X and Y |
| R | Reset the cube's orientation and Q |
| Esc | Quit |

The Lab 10 cube has a 200-unit edge and is centered at `(0, 0, 0)`.
The projection plane (PP) is parallel to XY and centered at `(0, 0, 200)`.
Q starts at `(50, -70, 400)`. Drag right to increase `Q.x` and up to increase
`Q.y`. `Q.z` stays at 400. The window shows Q and the visible faces as you
drag. The terminal prints the matrices and vertex coordinates at launch, after
each rotation, and when you release the mouse.

## Projection and drawing

1. Rotate the original homogeneous vertices by `R`. Each key press composes
   another turn about a fixed world axis with the current orientation.
2. For a plane with center `C` and unit normal `n`, use the homogeneous plane
   row `π = (n.x, n.y, n.z, -n · C)` and the viewpoint column
   `Qh = (Q.x, Q.y, Q.z, 1)`. The general projection matrix is
   `M = (π Qh) I − Qh π`. For any point `P`, `M P` lies on the plane, since
   `π M P = 0`. It also lies on the line through `Qh` and `P`, since it is a
   linear combination of those vectors.
3. Apply `M` to each rotated vertex and divide the first three coordinates by
   `w`. With the initial Q, vertex A `(100, 100, 100)` becomes
   `(25000, 13000, 60000, 300)` before division and approximately
   `(83.33, 43.33, 200)` afterward. The cube center projects to `(25, -35, 200)`.
4. Use PP's X and Y coordinates for the screen and round to pixels for the
   Bresenham wireframe. A face is visible when its rotated outward normal has
   a positive dot product with the vector from the face to Q. Edges shared by
   any visible face are bright. The remaining edges are drawn faded.

Class 10, slide 19, supplies the homogeneous-coordinate convention. Class 11,
pages 23–25, supplies the rotation matrices. Lab 10 supplies the vertex order,
Bresenham rasterization, and wireframe layout.

## Checks

```powershell
& '.\.venv\Scripts\python.exe' -B -m unittest discover -s Lab11
```
