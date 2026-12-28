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

**Note on the PDF.** The equations on page 24 and the worked example on page
27 both write `Znew = Yold*cos - Xold*sin`. The matrix on page 24 says
otherwise: its third row `(-sin, 0, cos, 0)` gives `Znew = -Xold*sin + Zold*cos`.
The code follows the matrix, because the written equation is not a rotation:

- **The page 27 example cannot tell them apart.** With t = 90 degrees,
  cos 90 = 0 removes the cos term, so both formulas give (1, 2, 3) -> (3, 2, -1).
- **At 5 degrees they disagree on the cube.** Vertex C = (-100, -100, 100):
  - matrix: z' = -0.08716*(-100) + 0.99619*100 = **108.335**
  - written equation: z' = 0.99619*(-100) - 0.08716*(-100) = **-90.904**

  They only agree on vertices where y = z, such as A = (100, 100, 100).
- **A rotation about Y must leave the Y axis fixed.** The point (0, 1, 0) stays
  (0, 1, 0) with the matrix. The written equation moves it to (0, 1, 0.996),
  since z' = 1*cos 5 - 0.
- **A rotation keeps distances.** C is 173.205 from the origin. The matrix keeps
  it at 173.205; the written equation shrinks it to 162.871, which would
  distort the cube.

So `Yold` in the written equation is a typo for `Zold`.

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

Line numbers (**L…**) refer to the current [code.py](code.py). Short lines are
quoted in full; long ones are described.

### L1–18: docstring and imports

- **L1–12** Module docstring: a summary of what the program does.
- **L14** `import math` gives `radians`, `sin`, `cos`, `sqrt`, `isfinite` and `remainder`.
- **L15** `import sys` gives `sys.argv[0]`, the program name, which GLUT wants at startup.
- **L16** `from dataclasses import dataclass` is used to define `Face`.
- **L18** `from OpenGL import GL, GLUT`: `GL` draws points, rectangles and colours; `GLUT` opens the window, reads the keyboard and draws text.

### L21–45: settings and constants

- **L21** `WIDTH, HEIGHT = 1000, 800` is the window size in pixels.
- **L22** `S = 100` is half the cube's edge. Vertices are at (±100, ±100, ±100), so the edge is 2S = 200 and no coordinate is a fraction.
- **L23** `SCREEN_CENTER = (0, 0)` is where the cube's center is drawn. (0, 0) is the middle of the window.
- **L24** `ANGLE_STEP = 5.0` is the number of degrees turned per arrow key press.
- **L25** `EPSILON = 1e-9`: a face counts as visible only if its rotated normal z is greater than this. Top and bottom give exactly 0, and at 90 degrees the front gives cos 90 = 0.00000000000000006 because of floating point. Both count as edge-on, not visible.
- **L27–31** Type names, for readability only. `Point3D` is the PDF's homogeneous `(x, y, z, 1)`; `Point2D` is a pair of whole pixels; `Matrix` is a tuple of rows; `Color` is (red, green, blue).
- **L33–40** Colours as (red, green, blue), each from 0 to 1: background, text, axes, front plane, back plane, connecting edges, vertex dots.
- **L36** `HIDDEN_FADE = 0.5`: a faded edge keeps half of its colour (Step 8).
- **L41** `VERTEX_NAMES = "ABCDEFGH"`: vertex index 0 is A, 1 is B, …, 7 is H.
- **L42** `CHAR_WIDTH, LINE_HEIGHT = 8, 16`: each character of the 8x13 font is 8 pixels wide; labels are spaced 16 pixels apart vertically.
- **L43** `LABEL_GAP = 10` is the space between a vertex and a label placed beside it.
- **L44** `AXIS_MARGIN = 20` is the space between the axes' ends and the window border.
- **L45** `AXIS_TOP = HEIGHT // 2 - 110` = 400 − 110 = 290, so the Y axis stops below the header text.

### L48–85: cube data and state

- **L48** `@dataclass(frozen=True)` makes `Face` a simple read-only record.
- **L49–52** `class Face`: a name, the four vertex indices in order around the face (so neighbouring indices form an edge), and the outward normal written as a direction `(x, y, z, 0)`.
- **L56–60** `EDGES`: the 12 edges as pairs of vertex indices. L57 is the front plane (A-B, B-C, C-D, D-A), L58 the back plane (E-F, F-G, G-H, H-E), and L59 the edges joining them (A-E, B-F, C-G, D-H).
- **L61** `EDGE_COLORS`: one colour per edge in the same order: four blue, four orange, four green.
- **L62–69** `FACES`: the six faces. Front (A, B, C, D) has normal +z, back (E, F, G, H) −z, right (A, D, H, E) +x, left (B, F, G, C) −x, top (A, E, F, B) +y, bottom (D, C, G, H) −y.
- **L71–76** `ORTHOGRAPHIC`: the 4x4 projection matrix of Step 4. Rows 1, 2 and 4 copy x, y and 1; row 3 is all zeros, which drops z.
- **L78** `angle = 0.0` is the current rotation in degrees.
- **L79** `cube_3d` holds the 8 original vertices. It is filled once in `main`.
- **L80** `rotated_3d` holds the 8 vertices after rotation (Step 3).
- **L81** `projected_2d` holds the 8 integer screen points (Step 4).
- **L82–85** `visible_faces`, `visible_edges`, `hidden_edges` and `visible_vertices` record what faces the viewer (Steps 5 and 6).

### L88–92: `cube_vertices` (Step 1)

- **L90** `front = [(s, s, s, 1), (-s, s, s, 1), (-s, -s, s, 1), (s, -s, s, 1)]` is the front plane exactly as given in the lab, at z = +s.
- **L91** `back = [(x, y, -z, w) for x, y, z, w in front]` copies each front vertex and flips the sign of z, giving the back plane at z = −s.
- **L92** `return front + back`: indices 0–3 are A–D and 4–7 are E–H.

### L95–109: `rotation_y_matrix` (Step 2)

- **L96–101** Docstring, including the note about the PDF's `Yold` typo (Step 2 explains it).
- **L102** `theta = math.radians(angle_degrees)`: Python's trig functions use radians. 5 degrees = 5π/180 = 0.08727 rad.
- **L103** `cosine, sine = math.cos(theta), math.sin(theta)`: for 5 degrees, 0.99619 and 0.08716.
- **L104–109** Returns the four rows of the page 24 matrix: `(cos, 0, sin, 0)`, `(0, 1, 0, 0)`, `(-sin, 0, cos, 0)`, `(0, 0, 0, 1)`.

### L112–117: `transform_point` (matrix × point)

- **L114** `x, y, z, w = point` unpacks the point.
- **L115–116** For each matrix row, computes `row[0]*x + row[1]*y + row[2]*z + row[3]*w`, a dot product. The four results are unpacked into `r0, r1, r2, r3`.
- **L117** `return r0, r1, r2, r3` is the transformed point. Step 3 shows this with numbers for vertex A.

### L120–124: `project_point` (Step 4)

- **L123** Multiplies by `ORTHOGRAPHIC` and keeps x and y. The `_z` and `_w` names mark values that are not used.
- **L124** `return round(SCREEN_CENTER[0] + x), round(SCREEN_CENTER[1] + y)` shifts to the screen center and rounds to whole pixels, e.g. 108.335 becomes 108.

### L127–138: formatting helpers

- **L129** `return round(value, digits) + 0.0` rounds for printing. Adding `0.0` turns `-0.0` into `0.0`, so the output never shows `-0.00`.
- **L133–134** `format_3d` writes `(x, y, z)` with each value 8 characters wide and `digits` decimals (`8.{digits}f`). With `digits=0` the original integers print without decimals.
- **L138** `format_2d` writes the integer 2D point, each value 8 characters wide (`8d`).

### L141–166: `print_calculations` (Step 10)

- **L143–148** Starts the report: a line of 96 `=` signs, then theta (`+.0f` prints a sign and no decimals, e.g. `+5`), s, the edge length and the center.
- **L149–150** The four rows of the rotation matrix, 5 decimals each.
- **L151–155** For each face, its rotated normal z and `visible` (z > EPSILON) or `hidden`.
- **L156–157** The bright and faded edge lists. `or "none"` prints `none` if the list is empty.
- **L158** A reminder of the formulas used.
- **L159–160** The table header. `:<30` pads a column to 30 characters, so columns line up.
- **L161–165** One row per vertex. `zip` walks the original, rotated and projected lists together; `enumerate` supplies the index, which gives the name and the visible flag.
- **L166** `print("\n".join(output), flush=True)` prints the whole report at once. `flush=True` makes it appear immediately.

### L169–170: `edge_names`

- **L170** Turns edge indices into text, e.g. index 0 = (0, 1) becomes `AB`.

### L173–192: `update_cube` (runs at start and on every key press)

- **L175–176** `global …`: these module variables are reassigned inside the function, so Python must be told they are not local.
- **L177** `rotation = rotation_y_matrix(angle)` builds the matrix for the current angle.
- **L179** Rotates all 8 vertices, always from the original `cube_3d` (Step 3). Starting from the original each time stops errors from building up over many presses.
- **L180** Projects all 8 rotated vertices to integer screen points (Step 4).
- **L184** Rotates each face's normal with the same matrix and keeps index `[2]`, the z value (Step 5).
- **L185** Keeps the faces whose normal z is greater than `EPSILON`.
- **L186–187** Collects the edges of the visible faces. `zip(v, v[1:] + v[:1])` pairs each vertex with the next one, wrapping from the last back to the first. `frozenset` makes (0, 1) and (1, 0) the same edge.
- **L188–189** `visible_edges`: the indices in `EDGES` whose edge is on a visible face. Keeping `EDGES` order keeps the colours matched.
- **L190** `hidden_edges`: every other edge (Step 6).
- **L191** `visible_vertices`: every vertex of a visible face. Only these get a dot and a label.
- **L192** Prints the report (Step 10).

### L195–199: `draw_text`

- **L196** `GL.glColor3f(*color)` sets the colour; `*` unpacks the (r, g, b) tuple into three arguments.
- **L197** `GL.glRasterPos2f(x, y)` puts the text cursor at (x, y), the left end of the text's baseline.
- **L198–199** Draws each character with the 8x13 bitmap font. `ord` gives the character's code number.

### L202–225: `draw_bresenham_line` (Step 7)

- **L204–205** `x0, y0 = start` and `x1, y1 = end`: integer start and end pixels.
- **L206** `dx = abs(x1 - x0)` is the horizontal distance.
- **L207** `dy = -abs(y1 - y0)` is the vertical distance, stored as a negative number. This lets one error term handle every slope.
- **L208–209** `step_x` and `step_y` are +1 or −1, the direction toward the end point.
- **L210** `error = dx + dy` starts the error term.
- **L212** `GL.glBegin(GL.GL_POINTS)`: every vertex sent until `glEnd` is drawn as a point.
- **L214** `GL.glVertex2i(x0, y0)` plots the current pixel.
- **L215–216** Stops once the end pixel has been plotted, so both endpoints are drawn.
- **L218** `twice_error = 2 * error`.
- **L219–221** If `2*error >= dy`, the line has moved far enough horizontally: add `dy` to the error and step x.
- **L222–224** If `2*error <= dx`, it has moved far enough vertically: add `dx` to the error and step y. When both tests pass, the step is diagonal.
- **L225** `GL.glEnd()` finishes the batch of points.

### L228–243: `draw_axes`

- **L230** `cx, cy = SCREEN_CENTER`: the axes cross at the cube's center, (0, 0).
- **L231** `x_end` = 500 − 20 = 480 and `y_end` = 290 are the positive ends of the axes.
- **L232–233** Axis colour, points 1 pixel wide.
- **L234** The X axis from (−480, 0) to (480, 0).
- **L235** The Y axis from (0, −380) to (0, 290).
- **L237–238** Two short lines from (470, ±5) to the tip (480, 0) make the X arrowhead.
- **L239–240** Two short lines from (±5, 280) to the tip (0, 290) make the Y arrowhead.
- **L241–243** The labels `X`, `Y` and `O` (the origin).

### L246–250: `fade` (Step 8)

- **L248–249** For each channel, `back + (value - back) * HIDDEN_FADE` moves the colour half way toward the background. For example, red 0.25 becomes 0.025 + (0.25 − 0.025) × 0.5 = 0.1375.
- **L250** Returns the faded (r, g, b).

### L253–277: `draw_cube`

- **L255** `GL.glPointSize(2.0)`: edges are drawn with 2-pixel points.
- **L257–260** Hidden edges first, in faded colours. `EDGES[index]` gives the two vertex indices, and `projected_2d` gives their screen points.
- **L261–264** Visible edges in full colour, drawn after the faded ones so they stay on top where lines overlap.
- **L266–271** Yellow dots, 7 pixels wide, for the visible vertices only.
- **L273–277** For each label from `place_labels`: fill a background-coloured rectangle from (x − 2, y − 3) to (x + width + 2, y + 13) with `glRectf`, then draw the text on it. The box hides an axis line passing behind the text.

### L280–285: `labels_overlap`

- **L282–283** Unpack the two labels as (text, x, y).
- **L284–285** Two boxes overlap only if they overlap both left-to-right and bottom-to-top. Each box is `len(text) * 8` pixels wide and 16 pixels tall.

### L288–316: `place_labels` (Step 9)

- **L296** `placed` collects labels that already have a position.
- **L297** Handles the top row first (`True`), then the bottom row (`False`).
- **L298–300** Picks the visible vertices in this row (y ≥ center y means top) and sorts them left to right by x.
- **L301** `enumerate` gives each vertex's position in the row: 0 is leftmost.
- **L302–304** Builds the text, e.g. `F (-108, 100)`, and its width (13 characters × 8 = 104 px).
- **L305–306** Leftmost: the label ends 10 px left of the vertex: `x - 10 - width`.
- **L307–308** Rightmost: the label starts 10 px right of the vertex: `x + 10`.
- **L309–310** Any vertex in between: the label is centred: `x - width / 2`.
- **L311** Top-row labels go 8 px above the vertex; bottom-row labels 18 px below.
- **L312** The direction to move if there is a clash: up (+16) for the top row, down (−16) for the bottom row.
- **L313–314** While the label overlaps any placed label, move it one line further from the cube.
- **L315** Records the final position.
- **L316** Returns all labels.

### L319–337: `display` (draws one frame)

- **L320** `glClear` fills the window with the background colour.
- **L321** `glLoadIdentity` resets any leftover drawing transform.
- **L322** `left, top` = (−480, 375): the top-left corner for the header text.
- **L323–324** Line 1: the controls.
- **L325–326** Line 2: the current angle and s.
- **L327–328** Line 3: the visible faces, e.g. `Front, Left`.
- **L329–334** Line 4: the colour legend. After each item, x moves right by (length + 4) × 8 pixels.
- **L335** Draws the axes first, so the cube appears on top of them.
- **L336** Draws the cube.
- **L337** `glutSwapBuffers` shows the finished frame. The frame is drawn off screen first (double buffering), so it doesn't flicker.

### L340–350: `reshape` (window size and coordinates)

- **L341** Guards against a zero-sized window.
- **L342** `scale` is the smaller of width/1000 and height/800, so the whole 1000x800 picture fits.
- **L343** The size of the drawing area after scaling.
- **L344–345** `glViewport` centres that area in the window, leaving bars at the sides or top if the shape differs.
- **L346–348** `GL.glOrtho(-WIDTH / 2, WIDTH / 2, -HEIGHT / 2, HEIGHT / 2, -1, 1)`, i.e. (−500, 500, −400, 400), makes window coordinates run −500 to 500 across and −400 to 400 up and down, so (0, 0) is the middle and one unit is one pixel. This only maps coordinates to the screen; the cube's 3D-to-2D projection is done by hand in `project_point`.
- **L349–350** Switches back to the normal drawing matrix and resets it.

### L353–363: `special_keys` (arrow keys)

- **L354** `global angle`: the function changes the module's angle.
- **L355–356** Right arrow: `step = +5`.
- **L357–358** Left arrow: `step = -5`.
- **L359–360** Any other special key: do nothing.
- **L361** `math.remainder(angle + step, 360.0)` keeps the angle between −180 and 180. For example, 180 + 5 = 185 becomes −175.
- **L362** `update_cube()` recalculates all 3D and 2D values and prints them.
- **L363** `glutPostRedisplay()` asks GLUT to call `display` and redraw.

### L366–368: `keyboard` (ordinary keys)

- **L367–368** If the key is Esc (`b"\x1b"`), leave the main loop, which ends the program.

### L371–405: `main` (startup)

- **L372** `global cube_3d`: `main` fills the module's vertex list.
- **L373–374** `S` must be a positive integer.
- **L375–376** `SCREEN_CENTER` must be two integers, so the 2D points stay integers.
- **L377–382** The cube must fit in the window at every angle. Its widest view is at 45 degrees, where corners are S·√2 = 141.4 from the Y axis; 141.4 ≤ 500 and 100 ≤ 400, so it fits.
- **L383–384** `ANGLE_STEP` must be a positive, finite number.
- **L386** `cube_3d = cube_vertices(S)` builds the 8 vertices (Step 1).
- **L387–390** Prints the starting vertices and the list of 12 edges.
- **L392** `glutInit` starts GLUT.
- **L393** Asks for double buffering and RGB colour.
- **L394–395** Sets the window size and creates the window with its title.
- **L396–397** Closing the window makes the main loop return instead of killing Python abruptly.
- **L398** Sets the background colour used by `glClear`.
- **L399** Sets up the coordinates once with `reshape`.
- **L400–403** Registers the callbacks: `display` to draw, `reshape` on resize, `keyboard` for Esc, `special_keys` for the arrows.
- **L404** `update_cube()` computes and prints the first frame at 0 degrees.
- **L405** `glutMainLoop()` waits for events. Each arrow press runs `special_keys` → `update_cube` → `display`.

### L408–409: entry point

- **L408–409** `if __name__ == "__main__":` followed by `main()` runs `main` only when the file is run directly, not when another file imports it.
