# Lab 11: cube projected with the general-purpose projection matrix

Run from the `Computer-Graphics` folder with its existing virtual environment.

```powershell
& '.\.venv\Scripts\python.exe' '.\Lab11\code.py'
```

| Control | Action |
|---|---|
| Left mouse drag | change `Q.dx` and `Q.dy` (move the viewpoint) |
| Right mouse drag | rotate the cube about Y (sideways) and X (up/down) |
| Up / Down | rotate +5 / −5 degrees about X |
| Right / Left | rotate +5 / −5 degrees about Y |
| D / A | rotate +5 / −5 degrees about Z |
| R | reset the orientation and Q |
| Esc / close button | quit |

The terminal prints the matrices and a table of all eight vertices at start,
after each key press, and when a mouse button is released.

Settings are constants at the top of `code.py`: `S` (half the edge), `ZP`,
`VIEWPOINT`, `ANGLE_STEP`, `DRAG_DEGREES`, and `QDX_LIMIT` / `QDY_LIMIT`
(dragging stops at ±400 and ±300 so the cube stays in the window).

---

## 1. Workflow at a glance

```
program start (main)
  |  build the 8 vertices (+-S, +-S, +-S)              cube_vertices
  |  open the window, register callbacks               main
  |  update_cube() once
  v
wait for input  <----------------------------------------------------------+
  |  key / right drag: rotation = new turn * rotation   rotate_cube        |
  |  left drag:        change Q*dx, Q*dy                move_viewpoint     |
  v                                                                        |
update_cube()                                                              |
  1. Q, (dx, dy, dz) from (Q*dx, Q*dy, Q*dz)            projection_parameters
  2. M = M_general(zp, Q, dx, dy, dz)                   general_projection_matrix
  3. rotated[i] = rotation * original[i]                                   |
  4. (X, Y, Z, W) = M * rotated[i], then divide by W    project_point      |
  5. face visible if normal . (viewpoint - vertex) > 0                     |
  v                                                                        |
display(): text -> axes -> labels -> edges -> vertex dots -> Q marker -----+
```

---

## 2. Step-by-step calculation (at startup)

### Step 1: the cube

The edge is 200 (`S = 100`) and the center is (0, 0, 0). Vertices A–D are the
front face (z = +100) and E–H the back face (z = −100), in the same order as
Lab 10.

### Step 2: the viewpoint as Q and (dx, dy, dz)

The general formulation (Foley and van Dam) places the viewpoint at a distance
`Q` from the PP center `(0, 0, zp)` along a unit direction:

```
viewpoint = (0, 0, zp) + Q * (dx, dy, dz)
```

Here `zp = 200`, and the lab's Q, (50, −70, 400), is the viewpoint. So:

```
(Q*dx, Q*dy, Q*dz) = (50, -70, 400) - (0, 0, 200) = (50, -70, 200)
Q = sqrt(50^2 + 70^2 + 200^2) = 217.7154
(dx, dy, dz) = (0.22966, -0.32152, 0.91863)
```

> If your course instead means `(Q*dx, Q*dy, Q*dz) = (50, -70, 400)`, the
> viewpoint is at z = 600: set `VIEWPOINT = (50.0, -70.0, 600.0)`. The numbers
> below, and the expected values in the tests, are for z = 400.

### Step 3: the general-purpose projection matrix

```
            [ 1  0    -dx/dz        zp*dx/dz        ]     [ 1  0  -0.25    50 ]
M_general = [ 0  1    -dy/dz        zp*dy/dz        ]  =  [ 0  1   0.35   -70 ]
            [ 0  0  -zp/(Q*dz)  zp^2/(Q*dz) + zp    ]     [ 0  0  -1      400 ]
            [ 0  0   -1/(Q*dz)    zp/(Q*dz) + 1     ]     [ 0  0  -0.005    2 ]
```

### Step 4: project a vertex

```
A = (100, 100, 100, 1)

X = 100 - 0.25*100 + 50  = 125
Y = 100 + 0.35*100 - 70  =  65
Z =      -1*100    + 400 = 300
W =   -0.005*100   + 2   = 1.5

(X, Y, Z) / W = (83.33, 43.33, 200)  ->  screen (83, 43)
```

The result always has z = 200, so it lies on the PP. The nearer front face has
a smaller W than the back face (1.5 against 2.5) and is drawn larger.

| Vertex | Original | W | On the PP | Screen |
|---|---|---|---|---|
| A | (100, 100, 100) | 1.5 | (83.33, 43.33, 200) | (83, 43) |
| B | (−100, 100, 100) | 1.5 | (−50, 43.33, 200) | (−50, 43) |
| C | (−100, −100, 100) | 1.5 | (−50, −90, 200) | (−50, −90) |
| D | (100, −100, 100) | 1.5 | (83.33, −90, 200) | (83, −90) |
| E | (100, 100, −100) | 2.5 | (70, −2, 200) | (70, −2) |
| F | (−100, 100, −100) | 2.5 | (−10, −2, 200) | (−10, −2) |
| G | (−100, −100, −100) | 2.5 | (−10, −82, 200) | (−10, −82) |
| H | (100, −100, −100) | 2.5 | (70, −82, 200) | (70, −82) |

### Step 5: rotation

The matrices are those of Class 11, pages 23–25. Each turn is multiplied onto
the turns before it (`rotation = turn * rotation`), so it is about a fixed world
axis. The vertices are always recomputed from the originals, which keeps the
cube from distorting. For Y, the slide's matrix is used; its written `Znew`
equation has `Yold` where it should have `Zold`.

### Step 6: visible faces

In perspective, a face is seen when its rotated outward normal points to the
viewpoint's side: `normal . (viewpoint - vertex) > 0`. At startup only the
front face passes (+300). Edges of visible faces are bright, and the rest are
faded.

### Step 7: what a drag changes

A left drag of 1 pixel changes `Q.dx` or `Q.dy` by 1 unit, while `Q.dz` stays
at 200. `Q`, `dx`, `dy` and `dz` are recomputed. The pink `+` marks
`(Q.dx, Q.dy)`. For example, dragging 50 right and 40 up gives
`(Q.dx, Q.dy) = (100, -30)`:

```
[ 1  0  -0.5    100 ]
[ 0  1   0.15   -30 ]        A -> (150, 85, 300, 1.5) -> (100, 56.67, 200)
[ 0  0  -1      400 ]
[ 0  0  -0.005    2 ]
```

---

## Checks

```powershell
& '.\.venv\Scripts\python.exe' -B -m unittest discover -s Lab11
```
