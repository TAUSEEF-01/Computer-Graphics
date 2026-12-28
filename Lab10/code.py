"""Lab 10: project a 3D cube rotating about the Y axis onto the 2D screen.

The cube is modelled around (0, 0, 0) with vertices at (+-s, +-s, +-s), so its
edge is 2 * s and every starting coordinate is an integer. On every key press
all eight 3D vertices are rotated about the Y axis with the matrix from
Class_11_Transformation-3d.pdf (page 24) and projected to 2D orthographically,
with the 2D points rounded to whole pixels.
The projection drops z, so the front and back planes overlap. The cube is a
transparent wireframe drawn with Bresenham's line algorithm: edges of faces
turned toward the viewer are bright, and edges behind them are faded. The top
and bottom faces stay edge-on and are never seen.
"""

import math
import sys
from dataclasses import dataclass

from OpenGL import GL, GLUT


WIDTH, HEIGHT = 1000, 800
S = 100  # Vertices are at (+-s, +-s, +-s), so the cube's edge is 2 * s = 200.
SCREEN_CENTER = (0, 0)  # Where the cube's center is drawn; (0, 0) is the window middle.
ANGLE_STEP = 5.0
EPSILON = 1e-9  # A face whose normal z is within this of 0 is edge-on (hidden).

# PDF's homogeneous vector: (x, y, z, 1) for points, (x, y, z, 0) for directions.
Point3D = tuple[float, float, float, float]
Point2D = tuple[int, int]  # Whole screen pixels.
Matrix = tuple[tuple[float, ...], ...]
Color = tuple[float, float, float]

BACKGROUND_COLOR = (0.025, 0.035, 0.055)
TEXT_COLOR = (0.85, 0.89, 0.95)
AXIS_COLOR = (0.45, 0.50, 0.58)
HIDDEN_FADE = 0.5  # Hidden edges keep this fraction of their color's brightness.
FRONT_COLOR = (0.25, 0.80, 1.0)
BACK_COLOR = (1.0, 0.55, 0.30)
SIDE_COLOR = (0.55, 0.90, 0.45)
VERTEX_COLOR = (1.0, 0.88, 0.24)
VERTEX_NAMES = "ABCDEFGH"
CHAR_WIDTH, LINE_HEIGHT = 8, 16  # GLUT_BITMAP_8_BY_13 glyph width; text line spacing.
LABEL_GAP = 10  # Horizontal space between a vertex and a label at its side.
AXIS_MARGIN = 20  # Gap between the axes' ends and the window border.
AXIS_TOP = HEIGHT // 2 - 110  # The Y axis stops below the header text.


@dataclass(frozen=True)
class Face:
    name: str
    vertices: tuple[int, int, int, int]  # Indices in order around the face.
    normal: Point3D                      # Outward normal, a direction (w = 0).


# Vertex indices: 0-3 are the front plane (z = +s), 4-7 the back plane (z = -s).
EDGES = (
    (0, 1), (1, 2), (2, 3), (3, 0),  # Front plane
    (4, 5), (5, 6), (6, 7), (7, 4),  # Back plane
    (0, 4), (1, 5), (2, 6), (3, 7),  # Edges joining the two planes
)
EDGE_COLORS = (FRONT_COLOR,) * 4 + (BACK_COLOR,) * 4 + (SIDE_COLOR,) * 4
FACES = (
    Face("Front", (0, 1, 2, 3), (0.0, 0.0, 1.0, 0.0)),
    Face("Back", (4, 5, 6, 7), (0.0, 0.0, -1.0, 0.0)),
    Face("Right", (0, 3, 7, 4), (1.0, 0.0, 0.0, 0.0)),
    Face("Left", (1, 5, 6, 2), (-1.0, 0.0, 0.0, 0.0)),
    Face("Top", (0, 4, 5, 1), (0.0, 1.0, 0.0, 0.0)),
    Face("Bottom", (3, 2, 6, 7), (0.0, -1.0, 0.0, 0.0)),
)
# Orthographic projection onto the z = 0 plane: (x, y, z, 1) -> (x, y, 0, 1).
ORTHOGRAPHIC = (
    (1.0, 0.0, 0.0, 0.0),
    (0.0, 1.0, 0.0, 0.0),
    (0.0, 0.0, 0.0, 0.0),
    (0.0, 0.0, 0.0, 1.0),
)

angle = 0.0
cube_3d: list[Point3D] = []       # Original vertices, centered at (0, 0, 0).
rotated_3d: list[Point3D] = []    # cube_3d after the Y-axis rotation.
projected_2d: list[Point2D] = []  # Screen coordinates of every rotated vertex.
visible_faces: list[Face] = []
visible_edges: list[int] = []     # Indices into EDGES on a visible face.
hidden_edges: list[int] = []      # Indices into EDGES behind the cube; drawn faded.
visible_vertices: set[int] = set()


def cube_vertices(s: int) -> list[Point3D]:
    """Front plane at z = +s, back plane at z = -s; the edge length is 2 * s."""
    front = [(s, s, s, 1), (-s, s, s, 1), (-s, -s, s, 1), (s, -s, s, 1)]
    back = [(x, y, -z, w) for x, y, z, w in front]
    return front + back


def rotation_y_matrix(angle_degrees: float) -> Matrix:
    """Class 11, page 24: rotation about the Y axis.

    The slide's text for Znew (and the page 27 example) uses Yold, but the
    matrix row (-sin, 0, cos, 0) gives Znew = -Xold * sin + Zold * cos, used
    here. The page 27 example matches either way only because cos 90 = 0.
    """
    theta = math.radians(angle_degrees)
    cosine, sine = math.cos(theta), math.sin(theta)
    return (
        (cosine, 0.0, sine, 0.0),
        (0.0, 1.0, 0.0, 0.0),
        (-sine, 0.0, cosine, 0.0),
        (0.0, 0.0, 0.0, 1.0),
    )


def transform_point(matrix: Matrix, point: Point3D) -> Point3D:
    """Evaluate all four rows of M * (x, y, z, w)."""
    x, y, z, w = point
    r0, r1, r2, r3 = (row[0] * x + row[1] * y + row[2] * z + row[3] * w
                      for row in matrix)
    return r0, r1, r2, r3


def project_point(point: Point3D) -> Point2D:
    """Orthographically project a 3D vertex, shift it to the screen center, and
    round it to whole pixels."""
    x, y, _z, _w = transform_point(ORTHOGRAPHIC, point) #  Drop z and w.
    return round(SCREEN_CENTER[0] + x), round(SCREEN_CENTER[1] + y) # Shift to the screen center and round to whole pixels.


def tidy(value: float, digits: int) -> float:
    """Round for printing; adding 0.0 turns -0.0 into 0.0."""
    return round(value, digits) + 0.0


def format_3d(point: Point3D, digits: int = 2) -> str:
    x, y, z, _w = point
    return "(" + ", ".join(f"{tidy(value, digits):8.{digits}f}" for value in (x, y, z)) + ")"


def format_2d(point: Point2D) -> str:
    return f"({point[0]:8d}, {point[1]:8d})"


def print_calculations(rotation: Matrix, normal_z: list[float]) -> None:
    """Print the rotation, face visibility, and all 3D and 2D vertex values."""
    output = [
        "\n" + "=" * 96,
        f"theta = {angle:+.0f} degrees about Y | s = {S} (edge 2s = {2 * S}) | "
        f"center = ({SCREEN_CENTER[0]:g}, {SCREEN_CENTER[1]:g})",
        "R_y(theta):",
    ]
    output.extend("  [" + " ".join(f"{tidy(value, 5):9.5f}" for value in row) + "]"
                  for row in rotation)
    output.append("Faces: visible when the rotated outward normal has z > 0 "
                  "(it points at the viewer)")
    for face, z in zip(FACES, normal_z):
        state = "visible" if z > EPSILON else "hidden"
        output.append(f"  {face.name:<7} normal z = {tidy(z, 5):+.5f}  {state}")
    output.append("Visible edges (bright): " + edge_names(visible_edges))
    output.append("Hidden edges (faded):   " + (edge_names(hidden_edges) or "none"))
    output.append("Rotated 3D = R_y(theta) * Original 3D;  2D = round(center + (x, y)), z is dropped")
    output.append(f"{'Vertex':<7} {'Original 3D (x, y, z)':<30} "
                  f"{'Rotated 3D (x, y, z)':<30} {'Projected 2D (x, y)':<22} Visible")
    for index, (original, rotated, flat) in enumerate(zip(cube_3d, rotated_3d,
                                                          projected_2d)):
        visible = "yes" if index in visible_vertices else "no (behind)"
        output.append(f"{VERTEX_NAMES[index]:<7} {format_3d(original, digits=0):<30} "
                      f"{format_3d(rotated):<30} {format_2d(flat):<22} {visible}")
    print("\n".join(output), flush=True)


def edge_names(indices: list[int]) -> str:
    return ", ".join(VERTEX_NAMES[EDGES[i][0]] + VERTEX_NAMES[EDGES[i][1]] for i in indices)


def update_cube() -> None:
    """Recompute every 3D and 2D vertex and the visible faces for the angle."""
    global rotated_3d, projected_2d, visible_faces, visible_edges, hidden_edges
    global visible_vertices
    rotation = rotation_y_matrix(angle)
    # Rotate the original cube each time so repeated presses do not drift.
    rotated_3d = [transform_point(rotation, point) for point in cube_3d]
    projected_2d = [project_point(point) for point in rotated_3d]

    # The viewer looks from +z toward the origin. Normals are directions
    # (w = 0), so the same rotation matrix turns them with the cube.
    normal_z = [transform_point(rotation, face.normal)[2] for face in FACES]
    visible_faces = [face for face, z in zip(FACES, normal_z) if z > EPSILON]
    face_edges = {frozenset(pair) for face in visible_faces
                  for pair in zip(face.vertices, face.vertices[1:] + face.vertices[:1])}
    visible_edges = [index for index, edge in enumerate(EDGES)
                     if frozenset(edge) in face_edges]
    hidden_edges = [index for index in range(len(EDGES)) if index not in visible_edges]
    visible_vertices = {index for face in visible_faces for index in face.vertices}
    print_calculations(rotation, normal_z)


def draw_text(x: float, y: float, text: str, color: Color = TEXT_COLOR) -> None:
    GL.glColor3f(*color)
    GL.glRasterPos2f(x, y)
    for character in text:
        GLUT.glutBitmapCharacter(GLUT.GLUT_BITMAP_8_BY_13, ord(character))


def draw_bresenham_line(start: Point2D, end: Point2D) -> None:
    """Plot an endpoint-inclusive Bresenham line in any of the eight octants."""
    x0, y0 = start
    x1, y1 = end
    dx = abs(x1 - x0)
    dy = -abs(y1 - y0)
    step_x = 1 if x0 < x1 else -1
    step_y = 1 if y0 < y1 else -1
    error = dx + dy

    GL.glBegin(GL.GL_POINTS)
    while True:
        GL.glVertex2i(x0, y0)
        if x0 == x1 and y0 == y1:
            break

        twice_error = 2 * error
        if twice_error >= dy:
            error += dy
            x0 += step_x
        if twice_error <= dx:
            error += dx
            y0 += step_y
    GL.glEnd()


def draw_axes() -> None:
    """Draw the X and Y axes through the cube center (the 3D origin)."""
    cx, cy = SCREEN_CENTER
    x_end, y_end = WIDTH // 2 - AXIS_MARGIN, AXIS_TOP
    GL.glColor3f(*AXIS_COLOR)
    GL.glPointSize(1.0)
    draw_bresenham_line((-(WIDTH // 2) + AXIS_MARGIN, cy), (x_end, cy))
    draw_bresenham_line((cx, -(HEIGHT // 2) + AXIS_MARGIN), (cx, y_end))
    # Arrowheads mark the positive directions.
    draw_bresenham_line((x_end - 10, cy + 5), (x_end, cy))
    draw_bresenham_line((x_end - 10, cy - 5), (x_end, cy))
    draw_bresenham_line((cx - 5, y_end - 10), (cx, y_end))
    draw_bresenham_line((cx + 5, y_end - 10), (cx, y_end))
    draw_text(x_end - 8, cy + 10, "X", AXIS_COLOR)
    draw_text(cx + 10, y_end - 8, "Y", AXIS_COLOR)
    draw_text(cx + 6, cy + 6, "O", AXIS_COLOR)


def fade(color: Color) -> Color:
    """Blend a color toward the background so an edge reads as behind the cube."""
    r, g, b = (back + (value - back) * HIDDEN_FADE
               for value, back in zip(color, BACKGROUND_COLOR))
    return r, g, b


def draw_cube() -> None:
    """Draw the transparent wireframe and label the visible vertices."""
    GL.glPointSize(2.0)
    # Faded edges first, so bright visible edges stay on top where they overlap.
    for index in hidden_edges:
        start, end = EDGES[index]
        GL.glColor3f(*fade(EDGE_COLORS[index]))
        draw_bresenham_line(projected_2d[start], projected_2d[end])
    for index in visible_edges:
        start, end = EDGES[index]
        GL.glColor3f(*EDGE_COLORS[index])
        draw_bresenham_line(projected_2d[start], projected_2d[end])

    GL.glColor3f(*VERTEX_COLOR)
    GL.glPointSize(7.0)
    GL.glBegin(GL.GL_POINTS)
    for index in sorted(visible_vertices):
        GL.glVertex2i(*projected_2d[index])
    GL.glEnd()

    for text, x, y in place_labels():
        # A background box keeps the label readable where an axis passes behind it.
        GL.glColor3f(*BACKGROUND_COLOR)
        GL.glRectf(x - 2, y - 3, x + len(text) * CHAR_WIDTH + 2, y + LINE_HEIGHT - 3)
        draw_text(x, y, text, VERTEX_COLOR)


def labels_overlap(first: tuple[str, float, float], second: tuple[str, float, float]) -> bool:
    """Check whether two (text, x, y) labels' bounding boxes intersect."""
    text1, x1, y1 = first
    text2, x2, y2 = second
    return (x1 < x2 + len(text2) * CHAR_WIDTH and x2 < x1 + len(text1) * CHAR_WIDTH
            and y1 < y2 + LINE_HEIGHT and y2 < y1 + LINE_HEIGHT)


def place_labels() -> list[tuple[str, float, float]]:
    """Return (text, x, y) for every visible vertex so that no labels overlap.

    In each row (top and bottom) the leftmost label goes left of its vertex,
    the rightmost goes right, and a middle label is centered on its vertex.
    A label that would overlap one already placed moves one line further
    away from the cube until it is clear.
    """
    placed: list[tuple[str, float, float]] = []
    for top_row in (True, False):
        row = sorted((index for index in visible_vertices
                      if (projected_2d[index][1] >= SCREEN_CENTER[1]) == top_row),
                     key=lambda index: projected_2d[index][0])
        for position, index in enumerate(row):
            x, y = projected_2d[index]
            text = f"{VERTEX_NAMES[index]} ({x}, {y})"
            width = len(text) * CHAR_WIDTH
            if position == 0:
                label_x = x - LABEL_GAP - width
            elif position == len(row) - 1:
                label_x = x + LABEL_GAP
            else:
                label_x = x - width / 2
            label_y = y + 8 if top_row else y - 18
            step = LINE_HEIGHT if top_row else -LINE_HEIGHT
            while any(labels_overlap((text, label_x, label_y), other) for other in placed):
                label_y += step
            placed.append((text, label_x, label_y))
    return placed


def display() -> None:
    GL.glClear(GL.GL_COLOR_BUFFER_BIT)
    GL.glLoadIdentity()
    left, top = -WIDTH / 2 + 20, HEIGHT / 2 - 25
    draw_text(left, top, f"Right arrow: +{ANGLE_STEP:g} degrees | "
                         f"Left arrow: -{ANGLE_STEP:g} degrees | Esc: quit")
    draw_text(left, top - 20, f"Rotation about Y = {angle:+.0f} degrees | "
                              f"s = {S} (edge 2s = {2 * S})")
    draw_text(left, top - 40, "Visible faces: "
              + ", ".join(face.name for face in visible_faces))
    x = left
    for label, color in (("Front plane A-D", FRONT_COLOR), ("Back plane E-H", BACK_COLOR),
                         ("Connecting edges", SIDE_COLOR),
                         ("Faded = behind", fade(TEXT_COLOR))):
        draw_text(x, top - 60, label, color)
        x += (len(label) + 4) * CHAR_WIDTH
    draw_axes()
    draw_cube()
    GLUT.glutSwapBuffers()


def reshape(width: int, height: int) -> None:
    width, height = max(1, width), max(1, height)
    scale = min(width / WIDTH, height / HEIGHT)
    viewport_width, viewport_height = max(1, round(WIDTH * scale)), max(1, round(HEIGHT * scale))
    GL.glViewport((width - viewport_width) // 2, (height - viewport_height) // 2,
                  viewport_width, viewport_height)
    GL.glMatrixMode(GL.GL_PROJECTION)
    GL.glLoadIdentity()
    GL.glOrtho(-WIDTH / 2, WIDTH / 2, -HEIGHT / 2, HEIGHT / 2, -1, 1)
    GL.glMatrixMode(GL.GL_MODELVIEW)
    GL.glLoadIdentity()


def special_keys(key: int, _x: int, _y: int) -> None:
    global angle
    if key == GLUT.GLUT_KEY_RIGHT:
        step = ANGLE_STEP
    elif key == GLUT.GLUT_KEY_LEFT:
        step = -ANGLE_STEP
    else:
        return
    angle = math.remainder(angle + step, 360.0)  # Keep the angle in [-180, 180].
    update_cube()
    GLUT.glutPostRedisplay()


def keyboard(key: bytes, _x: int, _y: int) -> None:
    if key == b"\x1b":
        GLUT.glutLeaveMainLoop()


def main() -> None:
    global cube_3d
    if not isinstance(S, int) or S <= 0:
        raise ValueError("S must be a positive integer.")
    if not all(isinstance(value, int) for value in SCREEN_CENTER):
        raise ValueError("SCREEN_CENTER must be two integers.")
    # The widest view is at 45 degrees, where two corners are s * sqrt(2) from
    # the Y axis. Rotation about Y never changes the height.
    if (abs(SCREEN_CENTER[0]) + S * math.sqrt(2.0) > WIDTH / 2
            or abs(SCREEN_CENTER[1]) + S > HEIGHT / 2):
        raise ValueError("The cube would leave the window; use a smaller S "
                         "or a SCREEN_CENTER nearer (0, 0).")
    if not math.isfinite(ANGLE_STEP) or ANGLE_STEP <= 0:
        raise ValueError("ANGLE_STEP must be positive and finite.")

    cube_3d = cube_vertices(S)
    print(f"3D cube vertices (center 0, 0, 0; s = {S}, edge 2s = {2 * S}):")
    for name, point in zip(VERTEX_NAMES, cube_3d):
        print(f"  {name} = {format_3d(point, digits=0)}")
    print("Edges: " + ", ".join(VERTEX_NAMES[a] + VERTEX_NAMES[b] for a, b in EDGES))

    GLUT.glutInit([sys.argv[0]])
    GLUT.glutInitDisplayMode(GLUT.GLUT_DOUBLE | GLUT.GLUT_RGB)
    GLUT.glutInitWindowSize(WIDTH, HEIGHT)
    GLUT.glutCreateWindow(b"Lab 10 - 3D cube projection")
    GLUT.glutSetOption(GLUT.GLUT_ACTION_ON_WINDOW_CLOSE,
                       GLUT.GLUT_ACTION_GLUTMAINLOOP_RETURNS)
    GL.glClearColor(*BACKGROUND_COLOR, 1.0)
    reshape(WIDTH, HEIGHT)
    GLUT.glutDisplayFunc(display)
    GLUT.glutReshapeFunc(reshape)
    GLUT.glutKeyboardFunc(keyboard)
    GLUT.glutSpecialFunc(special_keys)
    update_cube()
    GLUT.glutMainLoop()


if __name__ == "__main__":
    main()
