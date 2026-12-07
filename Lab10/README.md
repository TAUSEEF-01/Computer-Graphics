# Lab 10: rotating 3D cube projected to 2D

Run from the `Computer-Graphics` folder with its existing virtual environment.

```powershell
& '.\.venv\Scripts\python.exe' '.\Lab10\code.py'
```

| Key | Action |
|---|---|
| Right arrow | rotate +5 degrees about the Y axis |
| Left arrow | rotate -5 degrees about the Y axis |
| Esc / close button | quit |

Every key press prints the rotation matrix, the visibility of each face, and a
table of all eight vertices (original 3D, rotated 3D, projected 2D) in the
terminal. Settings are constants at the top of `code.py`: `S` (half the edge,
so the edge is `2*S`), `SCREEN_CENTER`, and `ANGLE_STEP`.

---

## 1. Workflow at a glance

```
program start (main)
  |  build the 8 vertices (+-S, +-S, +-S)             cube_vertices
  |  open the window, register callbacks              main
  |  update_cube() once                               -> first frame at 0 degrees
  v
wait for a key press  <-----------------------------------------------+
  |                                                                   |
  |  right arrow: angle += 5     left arrow: angle -= 5               |
  v                                                                   |
update_cube()                                                         |
  1. R = rotation_y_matrix(angle)                                     |
  2. rotated_3d[i]   = R * cube_3d[i]        (all 8 vertices)         |
  3. projected_2d[i] = round(center + (x, y) of rotated_3d[i])        |
  4. normal_z[f]     = (R * normal_f).z      (all 6 faces)            |
  5. face visible if normal_z > 0  ->  bright edges / faded edges     |
  6. print the full calculation table to the terminal                 |
  v                                                                   |
display()  (glutPostRedisplay asks for it)                            |
  clear -> header text -> axes -> faded edges -> bright edges         |
  -> vertex dots -> labels -> swap buffers -----------------------------+
```

The rest of this file follows one key press with real numbers. All numbers
below were produced by running `code.py`, so they match the terminal output.

---

## 2. Step-by-step calculation (first press of the right arrow: theta = +5)

### Step 1: the 3D vertices (`cube_vertices`)

With `S = 100` the front plane is at z = +100 and the back plane at z = -100.
The back plane is the front plane with the sign of z flipped. Every value is an
integer.

| Vertex | Index | (x, y, z) |
|---|---|---|
| A | 0 | (100, 100, 100) |
| B | 1 | (-100, 100, 100) |
| C | 2 | (-100, -100, 100) |
| D | 3 | (100, -100, 100) |
| E | 4 | (100, 100, -100) |
| F | 5 | (-100, 100, -100) |
| G | 6 | (-100, -100, -100) |
| H | 7 | (100, -100, -100) |

A 3D point is stored in homogeneous form `(x, y, z, 1)`, as in the PDF, so a
4x4 matrix can transform it.

### Step 2: the rotation matrix (`rotation_y_matrix`)

Class 11 page 24 (rotation about the Y axis):

```
[ cos t   0   sin t   0 ]
[   0     1     0     0 ]
[-sin t   0   cos t   0 ]
[   0     0     0     1 ]
```

For t = 5 degrees: cos 5 = 0.99619, sin 5 = 0.08716.

```
[  0.99619   0.00000   0.08716   0.00000 ]
[  0.00000   1.00000   0.00000   0.00000 ]
[ -0.08716   0.00000   0.99619   0.00000 ]
[  0.00000   0.00000   0.00000   1.00000 ]
```

Note on the PDF: the text of page 24 writes `Znew = Yold*cos - Xold*sin`,
but the matrix on the same page, and the worked example on page 27, use Zold.
The code follows the matrix: `Znew = -Xold*sin + Zold*cos`. Check with the
page 27 example: (1, 2, 3) rotated 90 degrees about Y gives (3, 2, -1).

### Step 3: rotate every vertex (`transform_point`)

Each rotated coordinate is a row of the matrix times the point
`(x, y, z, 1)`. For vertex A = (100, 100, 100):

```
x' = 0.99619*100 + 0*100 + 0.08716*100 + 0*1 = 99.619 + 8.716  = 108.335
y' = 0*100       + 1*100 + 0*100       + 0*1 = 100
z' = -0.08716*100 + 0*100 + 0.99619*100 + 0*1 = -8.716 + 99.619 =  90.904
w' = 0*100 + 0*100 + 0*100 + 1*1 = 1
```

For vertex F = (-100, 100, -100):

```
x' = 0.99619*(-100) + 0.08716*(-100)  = -108.335
y' = 100
z' = -0.08716*(-100) + 0.99619*(-100) =  -90.904
```

The same is done for all 8 vertices, always starting from the **original**
`cube_3d`, never from the previous rotation. This keeps rounding errors from
building up over many key presses.

| Vertex | Original (x, y, z) | Rotated (x, y, z) |
|---|---|---|
| A | (100, 100, 100) | (108.34, 100.00, 90.90) |
| B | (-100, 100, 100) | (-90.90, 100.00, 108.34) |
| C | (-100, -100, 100) | (-90.90, -100.00, 108.34) |
| D | (100, -100, 100) | (108.34, -100.00, 90.90) |
| E | (100, 100, -100) | (90.90, 100.00, -108.34) |
| F | (-100, 100, -100) | (-108.34, 100.00, -90.90) |
| G | (-100, -100, -100) | (-108.34, -100.00, -90.90) |
| H | (100, -100, -100) | (90.90, -100.00, -108.34) |

### Step 4: project to 2D (`project_point`)

Orthographic projection onto the z = 0 plane keeps x and y and drops z. As a
matrix (`ORTHOGRAPHIC`):

```
[ 1 0 0 0 ]   [x]   [x]
[ 0 1 0 0 ] * [y] = [y]
[ 0 0 0 0 ]   [z]   [0]      <- z is dropped, which is why the front and
[ 0 0 0 1 ]   [1]   [1]         back planes overlap on the screen
```

Then the screen center `(0, 0)` is added and the result is rounded to whole
pixels (Python's `round`):

```
A: (108.335, 100) + (0, 0) -> round -> (108, 100)
B: (-90.904, 100) + (0, 0) -> round -> (-91, 100)
F: (-108.335, 100) + (0, 0) -> round -> (-108, 100)
```

| Vertex | Projected 2D (integers) |
|---|---|
| A | (108, 100) |
| B | (-91, 100) |
| C | (-91, -100) |
| D | (108, -100) |
| E | (91, 100) |
| F | (-108, 100) |
| G | (-108, -100) |
| H | (91, -100) |

At 0 degrees the back plane's 2D points equal the front plane's, so the two
squares overlap exactly. After a turn they separate.

### Step 5: which faces point at the viewer

The viewer looks from +z toward the origin. A face is turned toward the viewer
when its **outward normal**, after rotation, has a positive z component. A
normal is a direction, so it is stored as `(nx, ny, nz, 0)` and rotated with
the same matrix. The z row of the matrix is `(-sin, 0, cos, 0)`:

```
normal z' = -sin*nx + cos*nz
```

| Face | Normal (x, y, z) | z' = -0.08716*nx + 0.99619*nz | Visible (z' > 0)? |
|---|---|---|---|
| Front | (0, 0, 1) | +0.99619 | yes |
| Back | (0, 0, -1) | -0.99619 | no |
| Right | (1, 0, 0) | -0.08716 | no |
| Left | (-1, 0, 0) | +0.08716 | yes |
| Top | (0, 1, 0) | 0 | no (edge-on) |
| Bottom | (0, -1, 0) | 0 | no (edge-on) |

Top and bottom have `ny = 1` or `-1` and nothing else, so z' is always 0 for
any Y rotation. They are edge-on and are never visible. That is why you never
see the top or bottom of the cube.

At 5 degrees the visible faces are **Front and Left**.

### Step 6: sort the 12 edges into bright and faded

Each visible face contributes its four edges (consecutive vertices, wrapping
around). Front = A-B, B-C, C-D, D-A. Left = B-F, F-G, G-C, C-B (the face
`(1, 5, 6, 2)`). The union is **bright**; all other edges are **faded**:

```
bright: AB, BC, CD, DA, FG, BF, CG
faded:  EF, GH, HE, AE, DH
```

An edge shared by a visible and a hidden face counts as bright. Because the
cube is a transparent wireframe, the faded edges are still drawn, so the back
plane stays visible.

### Step 7: draw the lines (`draw_bresenham_line`)

Edges are rasterised with Bresenham's algorithm: integer arithmetic only,
choosing the pixel closest to the true line. With `dx = |x1-x0|`,
`dy = -|y1-y0|` (negative), and `error = dx + dy`, each loop:

1. plot `(x0, y0)`; stop if it is the end point
2. `e2 = 2*error`
3. if `e2 >= dy`: `error += dy`, `x0 += step_x`
4. if `e2 <= dx`: `error += dx`, `y0 += step_y`

Worked example, a line from (0, 0) to (6, 3): `dx = 6`, `dy = -3`, `error = 3`.

| Plot | error | 2*error | Action |
|---|---|---|---|
| (0, 0) | 3 | 6 | step x and y |
| (1, 1) | 6 | 12 | step x |
| (2, 1) | 3 | 6 | step x and y |
| (3, 2) | 6 | 12 | step x |
| (4, 2) | 3 | 6 | step x and y |
| (5, 3) | 6 | 12 | step x |
| (6, 3) | 3 | | end point reached |

Because the cube only rotates about Y, every projected edge here is exactly
horizontal or vertical on screen (y never changes along a rotation; the
connecting edges only differ in x). For example, edge A-B runs from (108, 100)
to (-91, 100): `dy = 0`, so `2*error = 2*dx` is never `<= dx` and y never
steps. The code still handles any slope in all eight octants, since the
algorithm is general.

### Step 8: draw order and the faded colour (`draw_cube`, `fade`)

1. Faded edges, in a dimmed colour.
2. Bright edges on top, in full colour.
3. Yellow vertex dots for the visible vertices only.
4. Labels for the visible vertices only.

The faded colour moves each colour channel half way toward the background:

```
fade(c) = background + (c - background) * 0.5          (HIDDEN_FADE = 0.5)

front blue (0.25, 0.80, 1.00), background (0.025, 0.035, 0.055)
red:   0.025 + (0.25 - 0.025) * 0.5 = 0.1375
green: 0.035 + (0.80 - 0.035) * 0.5 = 0.4175
blue:  0.055 + (1.00 - 0.055) * 0.5 = 0.5275      -> faded blue (0.1375, 0.4175, 0.5275)
```

### Step 9: place the vertex labels without overlap (`place_labels`)

Each label is the vertex name and its 2D point, for example `F (-108, 100)`.
Text is drawn with an 8-pixel-wide font, so a label is `len(text) * 8` pixels
wide. The top row (y >= 0) and bottom row (y < 0) are placed separately, sorted
left to right:

| Rule | Position of the label |
|---|---|
| leftmost in the row | `x - 10 - width` (left of its vertex) |
| rightmost in the row | `x + 10` (right of its vertex) |
| in between | `x - width/2` (centred on its vertex) |
| y, top row / bottom row | `y + 8` / `y - 18` |

Top row at 5 degrees (visible vertices F, B, A):

```
F: text "F (-108, 100)" = 13 chars -> width 104
   x = -108 - 10 - 104 = -222,  y = 100 + 8 = 108
B: text "B (-91, 100)"  = 12 chars -> width 96
   x = -91 - 96/2 = -139,       y = 108
   B's box (x -139 to -43) overlaps F's box (x -222 to -118) in the same row
   -> move up one line (16 px): y = 124
A: x = 108 + 10 = 118,          y = 108
```

Bottom row (G, C, D) works the same way: G at (-230, -118); C first lands at
(-143, -118), overlaps G, and moves down to (-143, -134); D at (118, -118).

### Step 10: the terminal table

`print_calculations` prints, for the same press: the matrix, each face's
rotated normal z and visibility, the bright and faded edge lists, and the table
of all 8 vertices with original 3D, rotated 3D, projected 2D (integers), and
whether the vertex is on a visible face. Hidden vertices keep their 2D values
in the table, but they are marked `no (behind)` and get no dot or label on
screen.

### What happens at other angles

| Angle | Visible faces | Notes |
|---|---|---|
| 0 | Front | back plane overlaps front exactly, drawn faded underneath |
| +5 / +20 / +45 | Front + Left | the Left strip grows |
| +90 | Left | only B, C, F, G are on a visible face |
| +135 | Back + Left | |
| +180 / -180 | Back | the back plane E-H is now in front |
| -5 | Front + Right | |
| -90 | Right | |

The angle is kept in [-180, 180] with `math.remainder(angle + step, 360)`, so
for example 175 + 5 = 180, and 180 + 5 = 185 becomes -175.

---

## 3. Line-by-line walk-through of `code.py`

### Imports and constants

```python
import math                      # sin, cos, radians, sqrt, remainder
import sys                       # sys.argv[0] is passed to GLUT
from dataclasses import dataclass
from OpenGL import GL, GLUT      # drawing (GL) and window/keyboard (GLUT)

WIDTH, HEIGHT = 1000, 800        # window size in pixels
S = 100                          # vertices at (+-S, +-S, +-S); edge = 2*S
SCREEN_CENTER = (0, 0)           # where the cube's center is drawn on screen
ANGLE_STEP = 5.0                 # degrees per key press
EPSILON = 1e-9                   # normal z within this of 0 means edge-on
```

`Point3D`, `Point2D`, `Matrix`, `Color` are type aliases only. The colour
constants are (red, green, blue) from 0 to 1. `HIDDEN_FADE = 0.5` is how much
of its colour a faded edge keeps. `CHAR_WIDTH, LINE_HEIGHT = 8, 16` are the font
glyph width and line spacing used for label boxes. `LABEL_GAP`, `AXIS_MARGIN`
and `AXIS_TOP` are layout distances for labels and axes.

### Cube data

```python
@dataclass(frozen=True)
class Face:
    name: str
    vertices: tuple[int, int, int, int]   # indices around the face, in order
    normal: Point3D                       # outward normal (w = 0)
```

A read-only record for one face.

```python
EDGES = ((0,1),(1,2),(2,3),(3,0),   # front plane
         (4,5),(5,6),(6,7),(7,4),   # back plane
         (0,4),(1,5),(2,6),(3,7))   # edges joining the planes
EDGE_COLORS = (FRONT_COLOR,)*4 + (BACK_COLOR,)*4 + (SIDE_COLOR,)*4
```

12 edges as pairs of vertex indices and one colour per edge in the same order.

```python
FACES = (Face("Front", (0,1,2,3), (0,0,1,0)), Face("Back", (4,5,6,7), (0,0,-1,0)),
         Face("Right", (0,3,7,4), (1,0,0,0)),  Face("Left", (1,5,6,2), (-1,0,0,0)),
         Face("Top", (0,4,5,1), (0,1,0,0)),    Face("Bottom", (3,2,6,7), (0,-1,0,0)))
```

The six faces with their outward normals (front +z, back -z, right +x, left
-x, top +y, bottom -y).

```python
ORTHOGRAPHIC = ((1,0,0,0), (0,1,0,0), (0,0,0,0), (0,0,0,1))
```

The projection matrix of Step 4.

```python
angle = 0.0
cube_3d = []; rotated_3d = []; projected_2d = []
visible_faces = []; visible_edges = []; hidden_edges = []; visible_vertices = set()
```

State that changes at every key press: current angle, the three vertex lists
(original, rotated, projected) and what is visible.

### Math functions

```python
def cube_vertices(s):
    front = [(s, s, s, 1), (-s, s, s, 1), (-s, -s, s, 1), (s, -s, s, 1)]
    back = [(x, y, -z, w) for x, y, z, w in front]
    return front + back
```

Builds the front plane from the lab's definition, then the back plane by
negating z.

```python
def rotation_y_matrix(angle_degrees):
    theta = math.radians(angle_degrees)
    cosine, sine = math.cos(theta), math.sin(theta)
    return ((cosine, 0, sine, 0), (0, 1, 0, 0), (-sine, 0, cosine, 0), (0, 0, 0, 1))
```

Converts degrees to radians (Python's trig functions use radians) and returns
the matrix of Step 2.

```python
def transform_point(matrix, point):
    x, y, z, w = point
    r0, r1, r2, r3 = (row[0]*x + row[1]*y + row[2]*z + row[3]*w for row in matrix)
    return r0, r1, r2, r3
```

Matrix times point: each result is one matrix row dotted with `(x, y, z, w)`.

```python
def project_point(point):
    x, y, _z, _w = transform_point(ORTHOGRAPHIC, point)
    return round(SCREEN_CENTER[0] + x), round(SCREEN_CENTER[1] + y)
```

Applies the projection matrix, shifts to the screen center, rounds to integer
pixels.

### Printing helpers

`tidy(value, digits)` rounds and adds `0.0` so `-0.0` prints as `0.0`.
`format_3d` and `format_2d` produce fixed-width text so the table columns line
up (`format_3d(point, digits=0)` prints the original integers without
decimals). `edge_names` turns edge indices into text such as `AB, BC`.
`print_calculations` builds the whole terminal report as a list of lines and
prints them in one call.

### `update_cube`: the calculation for one key press

```python
rotation = rotation_y_matrix(angle)
rotated_3d = [transform_point(rotation, point) for point in cube_3d]      # Step 3
projected_2d = [project_point(point) for point in rotated_3d]             # Step 4
normal_z = [transform_point(rotation, face.normal)[2] for face in FACES]  # Step 5
visible_faces = [face for face, z in zip(FACES, normal_z) if z > EPSILON]
face_edges = {frozenset(pair) for face in visible_faces
              for pair in zip(face.vertices, face.vertices[1:] + face.vertices[:1])}
visible_edges = [i for i, edge in enumerate(EDGES) if frozenset(edge) in face_edges]
hidden_edges = [i for i in range(len(EDGES)) if i not in visible_edges]  # Step 6
visible_vertices = {i for face in visible_faces for i in face.vertices}
print_calculations(rotation, normal_z)                                    # Step 10
```

`zip(v, v[1:] + v[:1])` pairs each vertex with the next, wrapping from the last
back to the first. `frozenset` makes edge (0, 1) equal to (1, 0).

### Drawing functions

`draw_text` sets the colour, positions the text cursor with `glRasterPos2f`, and
draws each character with GLUT's 8x13 bitmap font.

`draw_bresenham_line(start, end)` is Step 7: `x0, y0 = start`, `x1, y1 = end`,
`dx = abs(x1-x0)`, `dy = -abs(y1-y0)`, `step_x`/`step_y` = +1 or -1 toward the
end, `error = dx + dy`, then the loop of plot, test the end, update by
`2*error`. Points are sent with `glVertex2i` between `glBegin(GL_POINTS)` and
`glEnd`.

`draw_axes` draws the X axis and the Y axis through the cube center with the
same Bresenham routine, four short lines for the arrowheads, and the text
labels X, Y and O (the origin).

`fade(color)` is Step 8's blend toward the background. `draw_cube` draws faded
edges, then bright edges, then the yellow dots (`glVertex2i`, 7 pixels wide),
then each label over a small background-coloured rectangle (`glRectf`) so an axis
behind it does not hurt readability.

`labels_overlap` tests whether two text boxes intersect on both the x and y
ranges. `place_labels` is Step 9.

### Window callbacks

```python
def display():
    GL.glClear(GL.GL_COLOR_BUFFER_BIT)   # erase the previous frame
    GL.glLoadIdentity()
    ...header lines, legend...
    draw_axes()
    draw_cube()
    GLUT.glutSwapBuffers()               # show the finished frame (double buffering)
```

```python
def reshape(width, height):
    ...fit a 1000x800 area into the new window, keeping the aspect ratio...
    GL.glOrtho(-WIDTH/2, WIDTH/2, -HEIGHT/2, HEIGHT/2, -1, 1)
```

`glOrtho` makes the window coordinates run from -500 to 500 across and -400 to
400 up and down, so (0, 0) is the middle and one unit is one pixel.

```python
def special_keys(key, _x, _y):
    global angle
    if key == GLUT.GLUT_KEY_RIGHT:   step = ANGLE_STEP
    elif key == GLUT.GLUT_KEY_LEFT:  step = -ANGLE_STEP
    else:                            return
    angle = math.remainder(angle + step, 360.0)   # keep in [-180, 180]
    update_cube()                                 # recalculate everything
    GLUT.glutPostRedisplay()                      # ask GLUT to call display()
```

```python
def keyboard(key, _x, _y):
    if key == b"\x1b":               # Esc
        GLUT.glutLeaveMainLoop()
```

### `main`

1. Checks the settings: `S` must be a positive integer, `SCREEN_CENTER` two
   integers, the cube must fit in the window at its widest point (45 degrees,
   where the corners are `S*sqrt(2)` from the Y axis), and `ANGLE_STEP` must be
   positive. Otherwise it raises an error.
2. `cube_3d = cube_vertices(S)`, then prints the 8 starting vertices and the
   edge list.
3. Creates the window: `glutInit`, double-buffered RGB mode, size, title, and
   closing the window makes the main loop return.
4. Sets the background colour, the first view, and registers the four callbacks:
   `display`, `reshape`, `keyboard`, `special_keys`.
5. `update_cube()` computes and prints the first frame (0 degrees).
6. `glutMainLoop()` waits for events; each arrow key press runs
   `special_keys` -> `update_cube` -> `display`.

The `if __name__ == "__main__": main()` guard runs `main` only when the file is
run directly, not when it is imported.
