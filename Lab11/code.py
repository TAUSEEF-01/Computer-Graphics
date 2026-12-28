"""Lab 11: rotate the Lab 10 cube and project it from a movable viewpoint."""

import math
import sys
from dataclasses import dataclass
from typing import Literal

from OpenGL import GL, GLUT


WIDTH, HEIGHT = 1000, 800
S = 100  # Half the edge length. The cube is centered at the origin.
PP_CENTER = (0.0, 0.0, 200.0)
PP_NORMAL = (0.0, 0.0, 1.0)
INITIAL_Q = (50.0, -70.0, 400.0)
ANGLE_STEP = 5.0
EPSILON = 1e-9

Point3D = tuple[float, float, float]
Point2D = tuple[int, int]
Vector4 = tuple[float, float, float, float]
Matrix = tuple[Vector4, Vector4, Vector4, Vector4]
Color = tuple[float, float, float]
Axis = Literal["X", "Y", "Z"]

IDENTITY: Matrix = (
    (1.0, 0.0, 0.0, 0.0),
    (0.0, 1.0, 0.0, 0.0),
    (0.0, 0.0, 1.0, 0.0),
    (0.0, 0.0, 0.0, 1.0),
)

BACKGROUND_COLOR = (0.025, 0.035, 0.055)
TEXT_COLOR = (0.85, 0.89, 0.95)
AXIS_COLOR = (0.45, 0.50, 0.58)
FRONT_COLOR = (0.25, 0.80, 1.0)
BACK_COLOR = (1.0, 0.55, 0.30)
SIDE_COLOR = (0.55, 0.90, 0.45)
VERTEX_COLOR = (1.0, 0.88, 0.24)
HIDDEN_FADE = 0.5
VERTEX_NAMES = "ABCDEFGH"
CHAR_WIDTH, LINE_HEIGHT = 8, 16


@dataclass(frozen=True)
class Face:
    name: str
    vertices: tuple[int, int, int, int]
    normal: Vector4  # Directions have homogeneous w = 0.


@dataclass(frozen=True)
class Frame:
    rotated: tuple[Vector4, ...]
    projected: tuple[Point3D, ...]
    projection: Matrix
    visible_faces: tuple[Face, ...]
    visible_edges: frozenset[int]
    visible_vertices: frozenset[int]


# Vertex order and edge colors follow Lab 10.
EDGES = (
    (0, 1), (1, 2), (2, 3), (3, 0),
    (4, 5), (5, 6), (6, 7), (7, 4),
    (0, 4), (1, 5), (2, 6), (3, 7),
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
ARROW_ROTATIONS: dict[int, tuple[Axis, float]] = {
    GLUT.GLUT_KEY_UP: ("X", ANGLE_STEP),
    GLUT.GLUT_KEY_DOWN: ("X", -ANGLE_STEP),
    GLUT.GLUT_KEY_RIGHT: ("Y", ANGLE_STEP),
    GLUT.GLUT_KEY_LEFT: ("Y", -ANGLE_STEP),
}


def cube_vertices(s: int) -> tuple[Vector4, ...]:
    """Build the front and back faces with homogeneous w = 1."""
    front = ((s, s, s, 1), (-s, s, s, 1), (-s, -s, s, 1), (s, -s, s, 1))
    back = tuple((x, y, -z, w) for x, y, z, w in front)
    return front + back


def rotation_matrix(axis: Axis, degrees: float) -> Matrix:
    """Build a right-handed rotation about one of the fixed world axes."""
    theta = math.radians(degrees)
    c, s = math.cos(theta), math.sin(theta)
    if axis == "X":
        return (
            (1.0, 0.0, 0.0, 0.0),
            (0.0, c, -s, 0.0),
            (0.0, s, c, 0.0),
            IDENTITY[3],
        )
    if axis == "Y":
        return (
            (c, 0.0, s, 0.0),
            (0.0, 1.0, 0.0, 0.0),
            (-s, 0.0, c, 0.0),
            IDENTITY[3],
        )
    return (
        (c, -s, 0.0, 0.0),
        (s, c, 0.0, 0.0),
        (0.0, 0.0, 1.0, 0.0),
        IDENTITY[3],
    )


def transform_point(matrix: Matrix, point: Vector4) -> Vector4:
    """Evaluate all four rows of M times a homogeneous column vector."""
    x, y, z, w = point
    r0, r1, r2, r3 = (row[0] * x + row[1] * y + row[2] * z + row[3] * w
                      for row in matrix)
    return r0, r1, r2, r3


def multiply_matrices(left: Matrix, right: Matrix) -> Matrix:
    """Transform each column of the right matrix and assemble the product."""
    r0, r1, r2, r3 = right
    c0, c1, c2, c3 = (transform_point(left, column) for column in zip(r0, r1, r2, r3))
    row0, row1, row2, row3 = zip(c0, c1, c2, c3)
    return row0, row1, row2, row3


def projection_matrix(center: Point3D, normal: Point3D, eye: Point3D) -> Matrix:
    """Build M = (plane dot Q) * I - Q * plane for perspective projection."""
    length = math.hypot(*normal)
    if length == 0:
        raise ValueError("The projection plane needs a nonzero normal.")
    nx, ny, nz = (component / length for component in normal)
    cx, cy, cz = center
    plane_offset = -(nx * cx + ny * cy + nz * cz)
    qx, qy, qz = eye
    distance = nx * qx + ny * qy + nz * qz + plane_offset
    if abs(distance) <= EPSILON:
        raise ValueError("Q must lie off the projection plane.")

    return (
        (distance - qx * nx, -qx * ny, -qx * nz, -qx * plane_offset),
        (-qy * nx, distance - qy * ny, -qy * nz, -qy * plane_offset),
        (-qz * nx, -qz * ny, distance - qz * nz, -qz * plane_offset),
        (-nx, -ny, -nz, distance - plane_offset),
    )


def project_point(matrix: Matrix, point: Vector4) -> Point3D:
    """Apply the projection and divide by w to recover coordinates on PP."""
    x, y, z, w = transform_point(matrix, point)
    if abs(w) <= EPSILON:
        raise ValueError("The line from Q to the point has no unique finite intersection.")
    return x / w, y / w, z / w


def face_toward_eye(face: Face, rotation: Matrix, vertices: tuple[Vector4, ...],
                    eye: Point3D) -> bool:
    nx, ny, nz, _ = transform_point(rotation, face.normal)
    x, y, z, _ = vertices[face.vertices[0]]
    qx, qy, qz = eye
    return nx * (qx - x) + ny * (qy - y) + nz * (qz - z) > EPSILON


def calculate_frame(rotation: Matrix, eye: Point3D) -> Frame:
    """Rotate the original cube, project its vertices and find visible faces."""
    rotated = tuple(transform_point(rotation, point) for point in CUBE_3D)
    projection = projection_matrix(PP_CENTER, PP_NORMAL, eye)
    projected = tuple(project_point(projection, point) for point in rotated)
    visible_faces = tuple(face for face in FACES if face_toward_eye(face, rotation, rotated, eye))
    face_edges = {frozenset(pair) for face in visible_faces
                  for pair in zip(face.vertices, face.vertices[1:] + face.vertices[:1])}
    visible_edges = frozenset(index for index, edge in enumerate(EDGES)
                              if frozenset(edge) in face_edges)
    visible_vertices = frozenset(index for face in visible_faces for index in face.vertices)
    return Frame(rotated, projected, projection, visible_faces, visible_edges, visible_vertices)


CUBE_3D = cube_vertices(S)
rotation = IDENTITY
eye = INITIAL_Q
frame = calculate_frame(rotation, eye)
view_scale = 1.0
drag_position: Point2D | None = None


def format_3d(point: Point3D) -> str:
    return "(" + ", ".join(f"{round(value, 2) + 0.0:g}" for value in point) + ")"


def print_calculations() -> None:
    """Show the matrices and the original, rotated and projected vertices."""
    print(f"\nQ = {format_3d(eye)} | PP center = {format_3d(PP_CENTER)} | Edge = {2 * S}")
    for name, matrix in (("Rotation R", rotation), ("Projection M", frame.projection)):
        print(name)
        for row in matrix:
            print("  [" + " ".join(f"{value + 0.0:10.4f}" for value in row) + "]")
    print(f"{'Vertex':<7} {'Original (x, y, z)':<27} {'Rotated (x, y, z)':<27} Projected (x, y, z)")
    for name, original, turned, projected in zip(VERTEX_NAMES, CUBE_3D, frame.rotated, frame.projected):
        print(f"{name:<7} {format_3d(original[:3]):<27} {format_3d(turned[:3]):<27} "
              f"{format_3d(projected)}")
    print("Visible faces = " + ", ".join(face.name for face in frame.visible_faces), flush=True)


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
    """Draw the axes through the center of the projection plane."""
    x_end, y_end = WIDTH // 2 - 20, HEIGHT // 2 - 120
    GL.glColor3f(*AXIS_COLOR)
    GL.glPointSize(1.0)
    draw_bresenham_line((-x_end, 0), (x_end, 0))
    draw_bresenham_line((0, -(HEIGHT // 2) + 20), (0, y_end))
    for start, end in (((x_end - 10, 5), (x_end, 0)), ((x_end - 10, -5), (x_end, 0)),
                       ((-5, y_end - 10), (0, y_end)), ((5, y_end - 10), (0, y_end))):
        draw_bresenham_line(start, end)
    draw_text(x_end - 8, 10, "X", AXIS_COLOR)
    draw_text(10, y_end - 8, "Y", AXIS_COLOR)
    draw_text(6, 6, "PP center", AXIS_COLOR)


def fade(color: Color) -> Color:
    r, g, b = (base + (value - base) * HIDDEN_FADE
               for base, value in zip(BACKGROUND_COLOR, color))
    return r, g, b


def place_labels(pixels: tuple[Point2D, ...]) -> list[tuple[str, float, float]]:
    """Place visible vertex labels beside their points and space them apart."""
    placed: list[tuple[str, float, float]] = []
    center_y = sum(y for _, y in pixels) / len(pixels)
    for top_row in (True, False):
        row = sorted((index for index in frame.visible_vertices
                      if (pixels[index][1] >= center_y) == top_row),
                     key=lambda index: pixels[index][0])
        for position, index in enumerate(row):
            x, y = pixels[index]
            text = f"{VERTEX_NAMES[index]} ({x}, {y})"
            width = len(text) * CHAR_WIDTH
            if position == 0:
                label_x = x - 10 - width
            elif position == len(row) - 1:
                label_x = x + 10
            else:
                label_x = x - width / 2
            label_y = y + 8 if top_row else y - 18
            step = LINE_HEIGHT if top_row else -LINE_HEIGHT
            while any(label_x < other_x + len(other) * CHAR_WIDTH
                      and other_x < label_x + width and abs(label_y - other_y) < LINE_HEIGHT
                      for other, other_x, other_y in placed):
                label_y += step
            placed.append((text, label_x, label_y))
    return placed


def draw_cube() -> None:
    pixels = tuple((round(x - PP_CENTER[0]), round(y - PP_CENTER[1]))
                   for x, y, _ in frame.projected)
    GL.glPointSize(2.0)
    # Draw the hidden edges first so visible edges stay bright at crossings.
    for visible in (False, True):
        for index, (start, end) in enumerate(EDGES):
            if (index in frame.visible_edges) == visible:
                color = EDGE_COLORS[index]
                GL.glColor3f(*(color if visible else fade(color)))
                draw_bresenham_line(pixels[start], pixels[end])

    GL.glColor3f(*VERTEX_COLOR)
    GL.glPointSize(7.0)
    GL.glBegin(GL.GL_POINTS)
    for index in sorted(frame.visible_vertices):
        GL.glVertex2i(*pixels[index])
    GL.glEnd()

    for text, x, y in place_labels(pixels):
        GL.glColor3f(*BACKGROUND_COLOR)
        GL.glRectf(x - 2, y - 3, x + len(text) * CHAR_WIDTH + 2, y + LINE_HEIGHT - 3)
        draw_text(x, y, text, VERTEX_COLOR)


def display() -> None:
    GL.glClear(GL.GL_COLOR_BUFFER_BIT)
    GL.glLoadIdentity()
    draw_axes()
    draw_cube()

    left, top = -WIDTH / 2 + 20, HEIGHT / 2 - 25
    GL.glColor3f(*BACKGROUND_COLOR)
    GL.glRectf(-WIDTH / 2, top - 78, WIDTH / 2, HEIGHT / 2)
    draw_text(left, top, "Left drag moves Q | Up/Down: X | Left/Right: Y | A/D: Z | R: reset | Esc: quit")
    draw_text(left, top - 20, f"Q = {format_3d(eye)} | PP center = {format_3d(PP_CENTER)} | Edge = {2 * S}")
    draw_text(left, top - 40, "Visible faces: " + ", ".join(face.name for face in frame.visible_faces))
    x = left
    for label, color in (("Front edges A-D", FRONT_COLOR), ("Back edges E-H", BACK_COLOR),
                         ("Connecting edges", SIDE_COLOR), ("Faded = hidden", fade(TEXT_COLOR))):
        draw_text(x, top - 60, label, color)
        x += (len(label) + 4) * CHAR_WIDTH
    GLUT.glutSwapBuffers()


def reshape(width: int, height: int) -> None:
    global view_scale
    width, height = max(1, width), max(1, height)
    view_scale = min(width / WIDTH, height / HEIGHT)
    view_width = max(1, round(WIDTH * view_scale))
    view_height = max(1, round(HEIGHT * view_scale))
    GL.glViewport((width - view_width) // 2, (height - view_height) // 2, view_width, view_height)
    GL.glMatrixMode(GL.GL_PROJECTION)
    GL.glLoadIdentity()
    GL.glOrtho(-WIDTH / 2, WIDTH / 2, -HEIGHT / 2, HEIGHT / 2, -1, 1)
    GL.glMatrixMode(GL.GL_MODELVIEW)
    GL.glLoadIdentity()


def update_cube(*, trace: bool = True) -> None:
    global frame
    frame = calculate_frame(rotation, eye)
    if trace:
        print_calculations()
    GLUT.glutPostRedisplay()


def rotate_cube(axis: Axis, degrees: float) -> None:
    global rotation
    rotation = multiply_matrices(rotation_matrix(axis, degrees), rotation)
    update_cube()


def special_keys(key: int, _x: int, _y: int) -> None:
    turn = ARROW_ROTATIONS.get(key)
    if turn is not None:
        rotate_cube(*turn)


def keyboard(key: bytes, _x: int, _y: int) -> None:
    global eye, rotation, drag_position
    key = key.lower()
    if key == b"\x1b":
        GLUT.glutLeaveMainLoop()
    elif key in (b"a", b"d"):
        rotate_cube("Z", -ANGLE_STEP if key == b"a" else ANGLE_STEP)
    elif key == b"r":
        eye, rotation, drag_position = INITIAL_Q, IDENTITY, None
        update_cube()


def mouse_button(button: int, state: int, x: int, y: int) -> None:
    global drag_position
    if button != GLUT.GLUT_LEFT_BUTTON:
        return
    if state == GLUT.GLUT_DOWN:
        drag_position = x, y
    elif state == GLUT.GLUT_UP and drag_position is not None:
        mouse_motion(x, y)
        drag_position = None
        print_calculations()


def mouse_motion(x: int, y: int) -> None:
    global eye, drag_position
    if drag_position is None or drag_position == (x, y):
        return
    previous_x, previous_y = drag_position
    qx, qy, qz = eye
    # GLUT's mouse y increases downward. Projection-plane y increases upward.
    eye = qx + (x - previous_x) / view_scale, qy + (previous_y - y) / view_scale, qz
    drag_position = x, y
    update_cube(trace=False)


def main() -> None:
    GLUT.glutInit([sys.argv[0]])
    GLUT.glutInitDisplayMode(GLUT.GLUT_DOUBLE | GLUT.GLUT_RGB)
    GLUT.glutInitWindowSize(WIDTH, HEIGHT)
    GLUT.glutCreateWindow(b"Lab 11 - General perspective projection")
    GLUT.glutSetOption(GLUT.GLUT_ACTION_ON_WINDOW_CLOSE, GLUT.GLUT_ACTION_GLUTMAINLOOP_RETURNS)
    GL.glClearColor(*BACKGROUND_COLOR, 1.0)
    reshape(WIDTH, HEIGHT)
    GLUT.glutDisplayFunc(display)
    GLUT.glutReshapeFunc(reshape)
    GLUT.glutKeyboardFunc(keyboard)
    GLUT.glutSpecialFunc(special_keys)
    GLUT.glutMouseFunc(mouse_button)
    GLUT.glutMotionFunc(mouse_motion)
    print_calculations()
    GLUT.glutMainLoop()


if __name__ == "__main__":
    main()
