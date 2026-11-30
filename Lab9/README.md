# Lab 9: wheels rotating in opposite directions

Run from the `Computer-Graphics` folder with its existing virtual environment.

```powershell
& '.\.venv\Scripts\python.exe' '.\Lab9\rotating_wheels.py'
```

The left wheel rotates clockwise and the right wheel rotates counterclockwise.
The window has a 2x2 grid, with the wheels centered in its upper-left and
upper-right cells. The horizontal and vertical grid lines use Bresenham's
algorithm as well.
Each wheel has an inner circle, an outer circle, and eight connecting spokes.
The yellow spoke and its outer endpoint identify the vertex traced in the
terminal. The window shows the wheels, their directions and current signed
angles, and controls.
Circles use `GL_LINE_LOOP` with `glVertex2f`. Spokes use Bresenham's line
algorithm to select integer pixels between the transformed inner and outer
endpoints. Those pixels are plotted using `GL_POINTS` and `glVertex2i`.
The algorithm supports all eight octants and includes both endpoints.
Coordinates are rounded only when rasterizing a spoke, so the matrix
calculations and terminal output retain their fractional values.

Space pauses/resumes the animation. N advances one 1-degree step and pauses.
Escape or the window close button exits. Steps run every 16 ms, plus the time
needed to render and print, targeting about 60 degrees per second. N also prints
the full vertex table for that step. Adjust the radii, spoke count, step angle, or
timer interval using the constants at the top of the Python file. The circle
segment count must be divisible by the spoke count.

## Mapping to Class_10_Transformations.pdf

- Slide 7 specifies positive angles for counterclockwise motion and negative
  angles for clockwise motion.
- Slides 19-21 define homogeneous coordinates `(x, y, 1)` and the 3x3
  translation and rotation matrices used by the code.
- Slides 32-34 rotate about a pivot by applying `T(-cx, -cy)`, then
  `R(theta)`, then `T(cx, cy)`. The composite matrix is
  `M = T(cx, cy) * R(theta) * T(-cx, -cy)` with column vectors.
- Slides 5 and 10 apply the transformation to every vertex before redrawing.

The calculation is implemented with explicit matrix multiplication in Python.
At every animation step the terminal prints a numbered block with the three
numeric matrices, their composite matrix, and a row-by-column calculation for
the marked vertex. Press N to pause and print a table containing intermediate
coordinates for every sampled outer and inner circle vertex. Spokes share
these vertices. The trace includes the initial step and is printed once per step.

The code and terminal output use the PDF's 2D homogeneous vectors
`(xnew, ynew, 1)`. In the row calculations, `wnew` refers to the final
homogeneous coordinate, which is 1.
Each step uses its total signed angle and the original geometry, avoiding
accumulated floating point drift.
