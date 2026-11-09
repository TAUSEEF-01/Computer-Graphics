"""Lab 7: Cohen-Sutherland clipping with highlighted boundary crossings."""

import random
import sys
from OpenGL import GL, GLUT


WIDTH = 1000
HEIGHT = 800
X_MIN, X_MAX = -250, 249  # Centered coordinates, as in the lecture.
Y_MIN, Y_MAX = -200, 199
LEFT, RIGHT, BOTTOM, TOP = 1, 2, 4, 8  # Outcode order: top, bottom, right, left.
VIEW_LEFT, VIEW_RIGHT = -WIDTH // 2, WIDTH // 2
VIEW_BOTTOM, VIEW_TOP = -HEIGHT // 2, HEIGHT // 2
lines = []  # Keep every generated line until the program closes.


def out_code(x, y):
    code = 0
    if y > Y_MAX:
        code |= TOP
    elif y < Y_MIN:
        code |= BOTTOM
    if x > X_MAX:
        code |= RIGHT
    elif x < X_MIN:
        code |= LEFT
    return code  # Points on the rectangle are inside: 0000.


def cohen_sutherland(x0, y0, x1, y1):
    code0 = out_code(x0, y0)
    code1 = out_code(x1, y1)

    while True:
        if (code0 | code1) == 0:  # Both endpoints are inside.
            return x0, y0, x1, y1
        if (code0 & code1) != 0:  # Both lie beyond the same edge.
            return None

        code = code0 if code0 != 0 else code1
        if code & TOP:
            y = Y_MAX
            x = x0 + (x1 - x0) * (Y_MAX - y0) / (y1 - y0)
        elif code & BOTTOM:
            y = Y_MIN
            x = x0 + (x1 - x0) * (Y_MIN - y0) / (y1 - y0)
        elif code & RIGHT:
            x = X_MAX
            y = y0 + (y1 - y0) * (X_MAX - x0) / (x1 - x0)
        else:  # LEFT
            x = X_MIN
            y = y0 + (y1 - y0) * (X_MIN - x0) / (x1 - x0)

        # Keep fractional intersections; recompute the changed endpoint's code.
        if code == code0:
            x0, y0 = x, y
            code0 = out_code(x0, y0)
        else:
            x1, y1 = x, y
            code1 = out_code(x1, y1)


def add_intersection(points, x, y):
    for px, py in points:
        if abs(px - x) < 0.000001 and abs(py - y) < 0.000001:
            return  # A corner is one point, even when it hits two edges.
    points.append((x, y))


def boundary_intersections(x0, y0, x1, y1):
    """Find crossings of the segment with the four displayed boundary lines."""
    points = []
    dx, dy = x1 - x0, y1 - y0
    if dx != 0:
        for x in (X_MIN, X_MAX):
            t = (x - x0) / dx
            if 0 <= t <= 1:  # The crossing must lie on the original segment.
                add_intersection(points, x, y0 + t * dy)
    elif x0 == X_MIN or x0 == X_MAX:
        # A segment lying on a boundary overlaps it: mark the overlap endpoints.
        add_intersection(points, x0, y0)
        add_intersection(points, x1, y1)

    if dy != 0:
        for y in (Y_MIN, Y_MAX):
            t = (y - y0) / dy
            if 0 <= t <= 1:
                add_intersection(points, x0 + t * dx, y)
    elif y0 == Y_MIN or y0 == Y_MAX:
        add_intersection(points, x0, y0)
        add_intersection(points, x1, y1)
    return points


def draw_line(x0, y0, x1, y1, width, color):
    GL.glColor3f(*color)
    GL.glLineWidth(width)  # OpenGL width is in screen pixels.
    GL.glBegin(GL.GL_LINES)
    GL.glVertex2f(x0, y0)
    GL.glVertex2f(x1, y1)
    GL.glEnd()


def draw_points(points, size, color):
    GL.glColor3f(*color)
    GL.glPointSize(size)
    GL.glBegin(GL.GL_POINTS)
    for x, y in points:
        GL.glVertex2f(x, y)
    GL.glEnd()


def draw_text(x, y, text, color):
    GL.glColor3f(*color)
    GL.glRasterPos2f(x, y)
    for character in text:
        GLUT.glutBitmapCharacter(GLUT.GLUT_BITMAP_9_BY_15, ord(character))


def draw_boundaries():
    # Extend the four edges to show all nine outcode regions from the PDF.
    gray = (0.28, 0.33, 0.40)
    for x in (X_MIN, X_MAX):
        draw_line(x, VIEW_BOTTOM, x, VIEW_TOP, 1.0, gray)
    for y in (Y_MIN, Y_MAX):
        draw_line(VIEW_LEFT, y, VIEW_RIGHT, y, 1.0, gray)

    # Make the actual clipping rectangle easier to distinguish.
    blue = (0.20, 0.65, 1.0)
    draw_line(X_MIN, Y_MIN, X_MAX, Y_MIN, 1.0, blue)
    draw_line(X_MAX, Y_MIN, X_MAX, Y_MAX, 1.0, blue)
    draw_line(X_MAX, Y_MAX, X_MIN, Y_MAX, 1.0, blue)
    draw_line(X_MIN, Y_MAX, X_MIN, Y_MIN, 1.0, blue)

    xs = ((VIEW_LEFT + X_MIN) / 2, (X_MIN + X_MAX) / 2,
          (X_MAX + VIEW_RIGHT) / 2)
    ys = ((VIEW_BOTTOM + Y_MIN) / 2, (Y_MIN + Y_MAX) / 2,
          (Y_MAX + VIEW_TOP) / 2)
    for x in xs:
        for y in ys:
            code = out_code(x, y)
            color = (0.15, 0.55, 0.35) if code == 0 else (0.40, 0.46, 0.55)
            draw_text(x - 18, y, f"{code:04b}", color)

    draw_text(X_MIN - 45, VIEW_TOP - 25, f"x_min={X_MIN}", blue)
    draw_text(X_MAX - 40, VIEW_TOP - 25, f"x_max={X_MAX}", blue)
    draw_text(VIEW_LEFT + 10, Y_MIN + 8, f"y_min={Y_MIN}", blue)
    draw_text(VIEW_LEFT + 10, Y_MAX + 8, f"y_max={Y_MAX}", blue)


def generate_line():
    x0 = random.randint(VIEW_LEFT + 20, VIEW_RIGHT - 20)
    y0 = random.randint(VIEW_BOTTOM + 20, VIEW_TOP - 20)
    x1, y1 = x0, y0
    while (x0, y0) == (x1, y1):
        x1 = random.randint(VIEW_LEFT + 20, VIEW_RIGHT - 20)
        y1 = random.randint(VIEW_BOTTOM + 20, VIEW_TOP - 20)
    lines.append((x0, y0, x1, y1))  # Add a line without removing earlier lines.


def display():
    GL.glClear(GL.GL_COLOR_BUFFER_BIT)
    GL.glLoadIdentity()
    draw_boundaries()

    for x0, y0, x1, y1 in lines:  # Redraw all saved lines on every refresh.
        draw_line(x0, y0, x1, y1, 1.0, (0.82, 0.84, 0.88))
        clipped = cohen_sutherland(x0, y0, x1, y1)
        if clipped is not None:
            cx0, cy0, cx1, cy1 = clipped
            draw_line(cx0, cy0, cx1, cy1, 2.0, (0.10, 1.0, 0.35))

        draw_points([(x0, y0), (x1, y1)], 5.0, (1.0, 0.35, 0.35))
        crossings = boundary_intersections(x0, y0, x1, y1)
        draw_points(crossings, 12.0, (1.0, 0.45, 0.05))  # Bold orange border.
        draw_points(crossings, 7.0, (1.0, 0.95, 0.25))  # Bright yellow center.

    GLUT.glutSwapBuffers()


def reshape(width, height):
    scale = min(max(1, width) / WIDTH, max(1, height) / HEIGHT)
    viewport_width = max(1, round(WIDTH * scale))
    viewport_height = max(1, round(HEIGHT * scale))
    GL.glViewport((width - viewport_width) // 2, (height - viewport_height) // 2,
                  viewport_width, viewport_height)
    GL.glMatrixMode(GL.GL_PROJECTION)
    GL.glLoadIdentity()
    GL.glOrtho(VIEW_LEFT, VIEW_RIGHT, VIEW_BOTTOM, VIEW_TOP, -1, 1)
    GL.glMatrixMode(GL.GL_MODELVIEW)
    GL.glLoadIdentity()


def keyboard(key, _x, _y):
    if key == b"\x1b":  # Escape exits; any other ordinary key generates a line.
        GLUT.glutLeaveMainLoop()
        return
    generate_line()
    GLUT.glutPostRedisplay()


def special_key(_key, _x, _y):
    generate_line()  # Arrow keys and function keys also generate a new line.
    GLUT.glutPostRedisplay()


def main():
    if X_MIN >= X_MAX or Y_MIN >= Y_MAX:
        raise ValueError("Each minimum boundary must be smaller than its maximum.")
    GLUT.glutInit([sys.argv[0]])
    GLUT.glutInitDisplayMode(GLUT.GLUT_DOUBLE | GLUT.GLUT_RGB)
    GLUT.glutInitWindowSize(WIDTH, HEIGHT)
    GLUT.glutCreateWindow(b"Lab 7 - Cohen-Sutherland | Any key: new line | Esc: quit")
    GLUT.glutSetOption(GLUT.GLUT_ACTION_ON_WINDOW_CLOSE,
                       GLUT.GLUT_ACTION_GLUTMAINLOOP_RETURNS)
    GL.glClearColor(0.025, 0.035, 0.055, 1.0)
    GL.glDisable(GL.GL_DITHER)
    GL.glDisable(GL.GL_LINE_SMOOTH)  # Preserve the requested 1 px / 2 px widths.
    GL.glDisable(GL.GL_POINT_SMOOTH)
    reshape(WIDTH, HEIGHT)
    GLUT.glutDisplayFunc(display)
    GLUT.glutReshapeFunc(reshape)
    GLUT.glutKeyboardFunc(keyboard)
    GLUT.glutSpecialFunc(special_key)
    GLUT.glutMainLoop()


if __name__ == "__main__":
    main()
