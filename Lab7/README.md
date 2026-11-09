# Lab 7: Cohen-Sutherland line clipping

Run from the Computer-Graphics folder using its existing virtual environment:

```powershell
& '.\.venv\Scripts\python.exe' '.\Lab7\cohen_sutherland.py'
```

Press any letter, Space, arrow key, or function key to generate two random
points and add a new line. All earlier lines and their intersection markers
remain visible, including after resizing the window. Escape or the window's
close button exits. The first line appears after a key press.

- Clipping rectangle: `x_min=-250`, `x_max=249`, `y_min=-200`, `y_max=199`.
  These are the bounds confirmed for this lab.
- Inside `0000`: green, **2 pixels** wide, including the rectangle boundary.
- Outside: light gray, **1 pixel** wide.
- Original endpoints: small red points.
- Boundary crossings: large yellow points with orange borders.

The four boundary lines extend across the window to show the lecture's nine
outcode regions. Markers show crossings of the **original finite segment** with
these displayed lines, including crossings outside the central rectangle.
A corner crossing is marked once. For a segment lying along a boundary line,
the overlapping segment's endpoints are marked as well.

The clipping function follows the lecture's bit order: top/bottom/right/left,
with values `8/4/2/1`. It uses bitwise OR for acceptance, bitwise AND for
rejection, and recalculates an endpoint's outcode after each intersection.
Intersection coordinates retain their fractional values. Ordinary functions
and PyOpenGL/GLUT match the other labs; no additional dependencies are needed.
