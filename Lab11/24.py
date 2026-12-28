"""Lab 11: project the Lab 10 cube with the general-purpose projection matrix.

The cube is modelled around (0, 0, 0) with vertices at (+-s, +-s, +-s). The
projection plane (PP) is z = zp, centered at (0, 0, zp). As in the general
formulation of projections (Foley and van Dam), the viewpoint (center of
projection) lies at a distance Q from the PP center along the unit direction
(dx, dy, dz):

    viewpoint = (0, 0, zp) + Q * (dx, dy, dz)

The cube is turned about the X, Y and Z axes with the matrices from
Class_11_Transformation-3d.pdf (pages 23-25), multiplied by

                [ 1  0    -dx/dz         zp*dx/dz        ]
    M_general = [ 0  1    -dy/dz         zp*dy/dz        ]
                [ 0  0  -zp/(Q*dz)   zp^2/(Q*dz) + zp    ]
                [ 0  0   -1/(Q*dz)     zp/(Q*dz) + 1     ]

and divided by w. Dragging the mouse changes Q*dx and Q*dy.
"""

import math
import sys
from dataclasses import dataclass

from OpenGL import GL, GLUT


WIDTH, HEIGHT = 1000, 800
S = 100  # Vertices are at (+-s, +-s, +-s), so the cube's edge is 2 * s = 200.
ZP = 200.0  # The projection plane is z = ZP and its center is (0, 0, ZP).
VIEWPOINT = (50.0, -70.0, 400.0)  # The lab's Q: the initial center of projection.
ANGLE_STEP = 5.0  # Degrees per key press.
DRAG_DEGREES = 0.5  # Degrees per pixel of a right-button drag.
QDX_LIMIT, QDY_LIMIT = 400.0, 300.0  # Dragging stops here to keep the cube in view.
EPSILON = 1e-9

# PDF's homogeneous vector: (x, y, z, 1) for points, (x, y, z, 0) for directions.
Point3D = tuple[float, float, float, float]
Point2D = tuple[int, int]  # Whole screen pixels.
Vector3 = tuple[float, float, float]
Matrix = tuple[tuple[float, ...], ...]
Color = tuple[float, float, float]

IDENTITY: Matrix = (
    (1.0, 0.0, 0.0, 0.0),
    (0.0, 1.0, 0.0, 0.0),
    (0.0, 0.0, 1.0, 0.0),
    (0.0, 0.0, 0.0, 1.0),
)
# (Q*dx, Q*dy, Q*dz): the vector from the PP center to the viewpoint.
INITIAL_Q_OFFSET: Vector3 = (VIEWPOINT[0], VIEWPOINT[1], VIEWPOINT[2] - ZP)

BACKGROUND_COLOR = (0.025, 0.035, 0.055)
TEXT_COLOR = (0.85, 0.89, 0.95)
AXIS_COLOR = (0.45, 0.50, 0.58)
HIDDEN_FADE = 0.5  # Hidden edges keep this fraction of their color's brightness.
FRONT_COLOR = (0.25, 0.80, 1.0)
BACK_COLOR = (1.0, 0.55, 0.30)
SIDE_COLOR = (0.55, 0.90, 0.45)
VERTEX_COLOR = (1.0, 0.88, 0.24)
MARKER_COLOR = (1.0, 0.45, 0.75)
VERTEX_NAMES = "ABCDEFGH"
CHAR_WIDTH, LINE_HEIGHT = 8, 16  # GLUT_BITMAP_8_BY_13 glyph width; text line spacing.
LABEL_GAP = 10  # Horizontal space between a vertex and a label at its side.
AXIS_MARGIN = 20  # Gap between the axes' ends and the window border.
AXIS_TOP = HEIGHT // 2 - 110  # The Y axis stops below the header text.
MARKER_SIZE = 6  # Half the width of the (Q*dx, Q*dy) cross.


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

rotation: Matrix = IDENTITY       # All the turns so far, combined.
q_offset: Vector3 = INITIAL_Q_OFFSET
cube_3d: list[Point3D] = []       # Original vertices, centered at (0, 0, 0).
rotated_3d: list[Point3D] = []    # rotation * cube_3d.
projected_3d: list[Point3D] = []  # Where each rotated vertex lands on the PP.
projected_2d: list[Point2D] = []  # projected_3d as screen pixels.
w_values: list[float] = []        # Homogeneous w before the divide.
visible_faces: list[Face] = []
visible_edges: list[int] = []     # Indices into EDGES on a visible face.
hidden_edges: list[int] = []      # Indices into EDGES behind the cube; drawn faded.
visible_vertices: set[int] = set()
view_scale = 1.0                  # Window pixels per drawing unit.
drag: tuple[int, int, int] | None = None  # (button, last x, last y) while dragging.


def cube_vertices(s: int) -> list[Point3D]:
    """Front plane at z = +s, back plane at z = -s; the edge length is 2 * s."""
    front = [(s, s, s, 1), (-s, s, s, 1), (-s, -s, s, 1), (s, -s, s, 1)]
    back = [(x, y, -z, w) for x, y, z, w in front]
    return front + back


def rotation_x_matrix(angle_degrees: float) -> Matrix:
    """Class 11, page 23: rotation about the X axis."""
    theta = math.radians(angle_degrees)
    cosine, sine = math.cos(theta), math.sin(theta)
    return (
        (1.0, 0.0, 0.0, 0.0),
        (0.0, cosine, -sine, 0.0),
        (0.0, sine, cosine, 0.0),
        (0.0, 0.0, 0.0, 1.0),
    )


def rotation_y_matrix(angle_degrees: float) -> Matrix:
    """Class 11, page 24: rotation about the Y axis.

    The matrix on the slide is used. Its written Znew equation has Yold where
    it should have Zold.
    """
    theta = math.radians(angle_degrees)
    cosine, sine = math.cos(theta), math.sin(theta)
    return (
        (cosine, 0.0, sine, 0.0),
        (0.0, 1.0, 0.0, 0.0),
        (-sine, 0.0, cosine, 0.0),
        (0.0, 0.0, 0.0, 1.0),
    )


def rotation_z_matrix(angle_degrees: float) -> Matrix:
    """Class 11, page 25: rotation about the Z axis."""
    theta = math.radians(angle_degrees)
    cosine, sine = math.cos(theta), math.sin(theta)
    return (
        (cosine, -sine, 0.0, 0.0),
        (sine, cosine, 0.0, 0.0),
        (0.0, 0.0, 1.0, 0.0),
        (0.0, 0.0, 0.0, 1.0),
    )


def transform_point(matrix: Matrix, point: Point3D) -> Point3D:
    """Evaluate all four rows of M * (x, y, z, w)."""
    x, y, z, w = point
    r0, r1, r2, r3 = (row[0] * x + row[1] * y + row[2] * z + row[3] * w
                      for row in matrix)
    return r0, r1, r2, r3


def multiply_matrices(left: Matrix, right: Matrix) -> Matrix:
    """left * right, which applies right first and then left."""
    columns = list(zip(*right))
    return tuple(tuple(sum(a * b for a, b in zip(row, column)) for column in columns)
                 for row in left)


def viewpoint() -> Vector3:
    """The center of projection: (0, 0, zp) + Q * (dx, dy, dz)."""
    qdx, qdy, qdz = q_offset
    return qdx, qdy, ZP + qdz


def projection_parameters(offset: Vector3) -> tuple[float, Vector3]:
    """Split (Q*dx, Q*dy, Q*dz) into the distance Q and the unit (dx, dy, dz)."""
    q = math.hypot(*offset)
    if q <= EPSILON:
        raise ValueError("The viewpoint must not be at the PP center.")
    qdx, qdy, qdz = offset
    return q, (qdx / q, qdy / q, qdz / q)


def general_projection_matrix(zp: float, q: float, direction: Vector3) -> Matrix:
    """The general-purpose projection matrix onto the plane z = zp."""
    dx, dy, dz = direction
    q_dz = q * dz
    if abs(q_dz) <= EPSILON:
        raise ValueError("The viewpoint must not lie on the projection plane.")
    return (
        (1.0, 0.0, -dx / dz, zp * dx / dz),
        (0.0, 1.0, -dy / dz, zp * dy / dz),
        (0.0, 0.0, -zp / q_dz, zp * zp / q_dz + zp),
        (0.0, 0.0, -1.0 / q_dz, zp / q_dz + 1.0),
    )


def project_point(matrix: Matrix, point: Point3D) -> tuple[Point3D, float]:
    """Multiply by the projection matrix and divide by w.

    Return the point on the projection plane and the w that was divided out.
    """
    x, y, z, w = transform_point(matrix, point)
    if abs(w) <= EPSILON:
        raise ValueError("A point level with the viewpoint has no projection.")
    return (x / w, y / w, z / w, 1.0), w


def tidy(value: float, digits: int) -> float:
    """Round for printing; adding 0.0 turns -0.0 into 0.0."""
    return round(value, digits) + 0.0


def format_vector(vector: Vector3, digits: int = 2) -> str:
    return "(" + ", ".join(f"{tidy(value, digits):g}" for value in vector) + ")"


def format_3d(point: Point3D, digits: int = 2) -> str:
    x, y, z, _w = point
    return "(" + ", ".join(f"{tidy(value, digits):7.{digits}f}" for value in (x, y, z)) + ")"


def format_2d(point: Point2D) -> str:
    return f"({point[0]:5d}, {point[1]:5d})"


def format_matrix(matrix: Matrix) -> list[str]:
    return ["  [" + " ".join(f"{tidy(value, 5):10.5f}" for value in row) + "]"
            for row in matrix]


def edge_names(indices: list[int]) -> str:
    return ", ".join(VERTEX_NAMES[EDGES[i][0]] + VERTEX_NAMES[EDGES[i][1]] for i in indices)


def print_calculations(matrix: Matrix, facing: list[float]) -> None:
    """Print the parameters, matrices, face visibility and every vertex."""
    q, direction = projection_parameters(q_offset)
    output = [
        "\n" + "=" * 118,
        f"viewpoint = {format_vector(viewpoint())} | PP center = (0, 0, {ZP:g}) | "
        f"s = {S} (edge 2s = {2 * S})",
        f"(Q*dx, Q*dy, Q*dz) = {format_vector(q_offset)} | Q = {q:.4f} | "
        f"(dx, dy, dz) = {format_vector(direction, digits=5)}",
        "R (all rotations so far):",
    ]
    output.extend(format_matrix(rotation))
    output.append("M_general:")
    output.extend(format_matrix(matrix))
    output.append("Faces: visible when rotated normal . (viewpoint - vertex) > 0")
    for face, value in zip(FACES, facing):
        state = "visible" if value > EPSILON else "hidden"
        output.append(f"  {face.name:<7} {tidy(value, 2):+9.2f}  {state}")
    output.append("Visible edges (bright): " + edge_names(visible_edges))
    output.append("Hidden edges (faded):   " + (edge_names(hidden_edges) or "none"))
    output.append("Rotated = R * Original;  (X, Y, Z, W) = M_general * Rotated;  "
                  "On PP = (X, Y, Z) / W;  2D = round(x, y)")
    output.append(f"{'Vertex':<7} {'Original (x, y, z)':<27} {'Rotated (x, y, z)':<27} "
                  f"{'W':<7} {'On PP (x, y, z)':<27} {'2D (x, y)':<15} Visible")
    for index, (original, turned, w, on_plane, flat) in enumerate(
            zip(cube_3d, rotated_3d, w_values, projected_3d, projected_2d)):
        visible = "yes" if index in visible_vertices else "no (behind)"
        output.append(f"{VERTEX_NAMES[index]:<7} {format_3d(original, digits=0):<27} "
                      f"{format_3d(turned):<27} {w:<7.4f} {format_3d(on_plane):<27} "
                      f"{format_2d(flat):<15} {visible}")
    print("\n".join(output), flush=True)


def update_cube(*, trace: bool = True) -> None:
    """Rotate and project every vertex and find the faces seen from the viewpoint."""
    global rotated_3d, projected_3d, projected_2d, w_values
    global visible_faces, visible_edges, hidden_edges, visible_vertices
    q, direction = projection_parameters(q_offset)
    matrix = general_projection_matrix(ZP, q, direction)
    # Rotate the original cube each time so repeated turns do not distort it.
    rotated_3d = [transform_point(rotation, point) for point in cube_3d]
    projections = [project_point(matrix, point) for point in rotated_3d]
    projected_3d = [point for point, _ in projections]
    w_values = [w for _, w in projections]
    # The PP center is (0, 0) on the screen, so x and y are used directly.
    projected_2d = [(round(x), round(y)) for x, y, _z, _w in projected_3d]

    # In perspective a face is seen when its outward normal points toward the
    # viewpoint's side of the face.
    eye = viewpoint()
    facing = []
    for face in FACES:
        normal = transform_point(rotation, face.normal)
        corner = rotated_3d[face.vertices[0]]
        facing.append(sum(normal[i] * (eye[i] - corner[i]) for i in range(3)))
    visible_faces = [face for face, value in zip(FACES, facing) if value > EPSILON]
    face_edges = {frozenset(pair) for face in visible_faces
                  for pair in zip(face.vertices, face.vertices[1:] + face.vertices[:1])}
    visible_edges = [index for index, edge in enumerate(EDGES)
                     if frozenset(edge) in face_edges]
    hidden_edges = [index for index in range(len(EDGES)) if index not in visible_edges]
    visible_vertices = {index for face in visible_faces for index in face.vertices}
    if trace:
        print_calculations(matrix, facing)


def rotate_cube(turn: Matrix, *, trace: bool = True) -> None:
    """Apply one more turn about the fixed world axes."""
    global rotation
    rotation = multiply_matrices(turn, rotation)
    update_cube(trace=trace)
    GLUT.glutPostRedisplay()


def move_viewpoint(change_x: float, change_y: float) -> None:
    """Change Q*dx and Q*dy, keeping Q*dz. Q, dx, dy and dz all follow."""
    global q_offset
    qdx, qdy, qdz = q_offset
    q_offset = (min(QDX_LIMIT, max(-QDX_LIMIT, qdx + change_x)),
                min(QDY_LIMIT, max(-QDY_LIMIT, qdy + change_y)),
                qdz)
    update_cube(trace=False)  # The table is printed when the button is released.
    GLUT.glutPostRedisplay()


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
    """Draw the X and Y axes through the center of the projection plane."""
    x_end, y_end = WIDTH // 2 - AXIS_MARGIN, AXIS_TOP
    GL.glColor3f(*AXIS_COLOR)
    GL.glPointSize(1.0)
    draw_bresenham_line((-x_end, 0), (x_end, 0))
    draw_bresenham_line((0, -(HEIGHT // 2) + AXIS_MARGIN), (0, y_end))
    # Arrowheads mark the positive directions.
    draw_bresenham_line((x_end - 10, 5), (x_end, 0))
    draw_bresenham_line((x_end - 10, -5), (x_end, 0))
    draw_bresenham_line((-5, y_end - 10), (0, y_end))
    draw_bresenham_line((5, y_end - 10), (0, y_end))
    draw_text(x_end - 8, 10, "X", AXIS_COLOR)
    draw_text(10, y_end - 8, "Y", AXIS_COLOR)
    draw_text(6, 6, "PP center", AXIS_COLOR)


def draw_viewpoint_marker() -> None:
    """Mark (Q*dx, Q*dy), the point of the PP straight in front of the viewpoint."""
    x, y = round(q_offset[0]), round(q_offset[1])
    GL.glColor3f(*MARKER_COLOR)
    GL.glPointSize(2.0)
    draw_bresenham_line((x - MARKER_SIZE, y), (x + MARKER_SIZE, y))
    draw_bresenham_line((x, y - MARKER_SIZE), (x, y + MARKER_SIZE))
    draw_text(x + MARKER_SIZE + 2, y - LINE_HEIGHT, "Q", MARKER_COLOR)


def fade(color: Color) -> Color:
    """Blend a color toward the background so an edge reads as behind the cube."""
    r, g, b = (back + (value - back) * HIDDEN_FADE
               for value, back in zip(color, BACKGROUND_COLOR))
    return r, g, b


def draw_cube() -> None:
    """Label the visible vertices and draw the transparent wireframe."""
    # Labels come first: their background boxes hide the axes behind the text,
    # and the edges drawn afterwards are never cut by a box.
    for text, x, y in place_labels():
        GL.glColor3f(*BACKGROUND_COLOR)
        GL.glRectf(x - 2, y - 3, x + len(text) * CHAR_WIDTH + 2, y + LINE_HEIGHT - 3)
        draw_text(x, y, text, VERTEX_COLOR)

    GL.glPointSize(2.0)
    # Faded edges first, so bright visible edges stay on top where they cross.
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


def labels_overlap(first: tuple[str, float, float], second: tuple[str, float, float]) -> bool:
    """Check whether two (text, x, y) labels' bounding boxes intersect."""
    text1, x1, y1 = first
    text2, x2, y2 = second
    return (x1 < x2 + len(text2) * CHAR_WIDTH and x2 < x1 + len(text1) * CHAR_WIDTH
            and y1 < y2 + LINE_HEIGHT and y2 < y1 + LINE_HEIGHT)


def place_labels() -> list[tuple[str, float, float]]:
    """Return (text, x, y) for every visible vertex so that no labels overlap.

    Vertices are split into a top and a bottom row. In each row the leftmost
    label goes left of its vertex, the rightmost goes right, and a middle label
    is centered on its vertex. A label that would overlap one already placed
    moves one line further away from the cube until it is clear.
    """
    placed: list[tuple[str, float, float]] = []
    middle_y = sum(y for _, y in projected_2d) / len(projected_2d)
    for top_row in (True, False):
        row = sorted((index for index in visible_vertices
                      if (projected_2d[index][1] >= middle_y) == top_row),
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
    q, direction = projection_parameters(q_offset)
    qdx, qdy, qdz = (tidy(value, 1) for value in q_offset)
    left, top = -WIDTH / 2 + 20, HEIGHT / 2 - 25
    draw_text(left, top, "Left drag: Q.dx, Q.dy | Right drag: rotate | Arrows: X, Y | "
                         "A/D: Z | R: reset | Esc: quit")
    draw_text(left, top - 20, f"Viewpoint = {format_vector(viewpoint(), digits=1)} | "
                              f"Q.dx = {qdx:g}, Q.dy = {qdy:g}, Q.dz = {qdz:g} | "
                              f"PP center = (0, 0, {ZP:g})")
    draw_text(left, top - 40, f"Q = {q:.2f} | (dx, dy, dz) = {format_vector(direction, digits=3)}"
                              f" | Edge = {2 * S} | Visible: "
                              + ", ".join(face.name for face in visible_faces))
    x = left
    for label, color in (("Front plane A-D", FRONT_COLOR), ("Back plane E-H", BACK_COLOR),
                         ("Connecting edges", SIDE_COLOR),
                         ("Faded = behind", fade(TEXT_COLOR)),
                         ("+ (Q.dx, Q.dy)", MARKER_COLOR)):
        draw_text(x, top - 60, label, color)
        x += (len(label) + 4) * CHAR_WIDTH
    draw_axes()
    draw_cube()
    draw_viewpoint_marker()
    GLUT.glutSwapBuffers()


def reshape(width: int, height: int) -> None:
    global view_scale
    width, height = max(1, width), max(1, height)
    view_scale = min(width / WIDTH, height / HEIGHT)
    viewport_width = max(1, round(WIDTH * view_scale))
    viewport_height = max(1, round(HEIGHT * view_scale))
    GL.glViewport((width - viewport_width) // 2, (height - viewport_height) // 2,
                  viewport_width, viewport_height)
    GL.glMatrixMode(GL.GL_PROJECTION)
    GL.glLoadIdentity()
    # Only maps drawing units to the window; the cube is projected by hand.
    GL.glOrtho(-WIDTH / 2, WIDTH / 2, -HEIGHT / 2, HEIGHT / 2, -1, 1)
    GL.glMatrixMode(GL.GL_MODELVIEW)
    GL.glLoadIdentity()


def special_keys(key: int, _x: int, _y: int) -> None:
    if key == GLUT.GLUT_KEY_UP:
        rotate_cube(rotation_x_matrix(ANGLE_STEP))
    elif key == GLUT.GLUT_KEY_DOWN:
        rotate_cube(rotation_x_matrix(-ANGLE_STEP))
    elif key == GLUT.GLUT_KEY_RIGHT:
        rotate_cube(rotation_y_matrix(ANGLE_STEP))
    elif key == GLUT.GLUT_KEY_LEFT:
        rotate_cube(rotation_y_matrix(-ANGLE_STEP))


def keyboard(key: bytes, _x: int, _y: int) -> None:
    global rotation, q_offset, drag
    key = key.lower()
    if key == b"\x1b":
        GLUT.glutLeaveMainLoop()
    elif key == b"a":
        rotate_cube(rotation_z_matrix(-ANGLE_STEP))
    elif key == b"d":
        rotate_cube(rotation_z_matrix(ANGLE_STEP))
    elif key == b"r":
        rotation, q_offset, drag = IDENTITY, INITIAL_Q_OFFSET, None
        update_cube()
        GLUT.glutPostRedisplay()


def mouse_button(button: int, state: int, x: int, y: int) -> None:
    """Start or end a drag: left moves the viewpoint, right turns the cube."""
    global drag
    if button not in (GLUT.GLUT_LEFT_BUTTON, GLUT.GLUT_RIGHT_BUTTON):
        return
    if state == GLUT.GLUT_DOWN:
        if drag is None:
            drag = button, x, y
    elif drag is not None and drag[0] == button:
        mouse_motion(x, y)
        drag = None
        update_cube()  # Print the values the drag ended on.


def mouse_motion(x: int, y: int) -> None:
    global drag
    if drag is None:
        return
    button, last_x, last_y = drag
    if (x, y) == (last_x, last_y):
        return
    drag = button, x, y
    if button == GLUT.GLUT_LEFT_BUTTON:
        # GLUT's mouse y grows downward; the projection plane's y grows upward.
        move_viewpoint((x - last_x) / view_scale, (last_y - y) / view_scale)
    else:
        # The front face follows the mouse: sideways about Y, up/down about X.
        turn = multiply_matrices(rotation_y_matrix((x - last_x) * DRAG_DEGREES),
                                 rotation_x_matrix((y - last_y) * DRAG_DEGREES))
        rotate_cube(turn, trace=False)


def main() -> None:
    global cube_3d
    if not isinstance(S, int) or not 150 <= 2 * S <= 200:
        raise ValueError("S must be an integer giving an edge 2 * S from 150 to 200.")
    # No turn takes a vertex farther than s * sqrt(3) from the origin.
    if VIEWPOINT[2] <= S * math.sqrt(3.0):
        raise ValueError("The viewpoint must be in front of the cube.")
    if abs(VIEWPOINT[0]) > QDX_LIMIT or abs(VIEWPOINT[1]) > QDY_LIMIT:
        raise ValueError("The initial viewpoint is outside the drag limits.")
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
    GLUT.glutCreateWindow(b"Lab 11 - General-purpose projection")
    GLUT.glutSetOption(GLUT.GLUT_ACTION_ON_WINDOW_CLOSE,
                       GLUT.GLUT_ACTION_GLUTMAINLOOP_RETURNS)
    GL.glClearColor(*BACKGROUND_COLOR, 1.0)
    reshape(WIDTH, HEIGHT)
    GLUT.glutDisplayFunc(display)
    GLUT.glutReshapeFunc(reshape)
    GLUT.glutKeyboardFunc(keyboard)
    GLUT.glutSpecialFunc(special_keys)
    GLUT.glutMouseFunc(mouse_button)
    GLUT.glutMotionFunc(mouse_motion)
    update_cube()
    GLUT.glutMainLoop()


if __name__ == "__main__":
    main()
