"""Lab 9: opposite wheel rotations using Class 10's 2D pivot matrices."""

import math
import sys
from dataclasses import dataclass

from OpenGL import GL, GLUT


WIDTH, HEIGHT = 1200, 800
INNER_RADIUS, OUTER_RADIUS = 38.0, 145.0
CIRCLE_SEGMENTS = 96
SPOKE_COUNT = 8
ANGLE_STEP = 1.0
STEP_INTERVAL_MS = 16

Point = tuple[float, float, float]  # PDF's homogeneous column vector (x, y, 1).
Matrix = tuple[tuple[float, ...], ...]
Color = tuple[float, float, float]
TEXT_COLOR = (0.85, 0.89, 0.95)
MARKER_COLOR = (1.0, 0.88, 0.24)


@dataclass(frozen=True)
class Wheel:
    name: str
    center: tuple[float, float]
    direction: int
    color: Color


@dataclass(frozen=True)
class WheelFrame:
    wheel: Wheel
    angle: float
    matrices: tuple[Matrix, Matrix, Matrix]
    combined: Matrix
    # Original -> translated to origin -> rotated -> translated back.
    stages: tuple[list[Point], list[Point], list[Point], list[Point]]


WHEELS = (
    Wheel("Clockwise", (WIDTH / 4, 3 * HEIGHT / 4), -1, (0.25, 0.80, 1.0)),
    Wheel("Counterclockwise", (3 * WIDTH / 4, 3 * HEIGHT / 4), 1, (1.0, 0.55, 0.30)),
)
frames: list[WheelFrame] = []
step_number = 0
paused = False


def translation_matrix(tx: float, ty: float) -> Matrix:
    """Class 10, slides 20 and 23. Translation occupies the last column."""
    return ((1.0, 0.0, tx), (0.0, 1.0, ty), (0.0, 0.0, 1.0))


def rotation_matrix(angle_degrees: float) -> Matrix:
    """Class 10, slides 7 and 21. Positive theta rotates counterclockwise."""
    angle = math.radians(angle_degrees)
    cosine, sine = math.cos(angle), math.sin(angle)
    return ((cosine, -sine, 0.0), (sine, cosine, 0.0), (0.0, 0.0, 1.0))


def multiply_matrices(left: Matrix, right: Matrix) -> Matrix:
    """For column vectors, the rightmost transformation is applied first."""
    return tuple(
        tuple(sum(left[row][k] * right[k][column] for k in range(3))
              for column in range(3))
        for row in range(3)
    )


def transform_point(matrix: Matrix, point: Point) -> Point:
    """Evaluate all three rows of M * (x, y, 1), including the final 1."""
    x, y, w = point
    return (
        matrix[0][0] * x + matrix[0][1] * y + matrix[0][2] * w,
        matrix[1][0] * x + matrix[1][1] * y + matrix[1][2] * w,
        matrix[2][0] * x + matrix[2][1] * y + matrix[2][2] * w,
    )


def wheel_vertices(wheel: Wheel) -> list[Point]:
    """Sample the outer and inner circles; spokes reuse these same vertices."""
    cx, cy = wheel.center
    vertices = []
    for radius in (OUTER_RADIUS, INNER_RADIUS):
        for index in range(CIRCLE_SEGMENTS):
            angle = 2.0 * math.pi * index / CIRCLE_SEGMENTS
            vertices.append((cx + radius * math.cos(angle),
                             cy + radius * math.sin(angle), 1.0))
    return vertices


def transform_wheel(wheel: Wheel, angle: float) -> WheelFrame:
    """Class 10, slides 32-34: Pnew = T(C) * R(theta) * T(-C) * P."""
    cx, cy = wheel.center
    to_origin = translation_matrix(-cx, -cy) # matrix to move the wheel's center to the origin
    rotate = rotation_matrix(angle) # matrix to rotate the wheel by the specified angle
    to_center = translation_matrix(cx, cy) # matrix to move the wheel's center back to its original position
    original = wheel_vertices(wheel) # list of points representing the wheel's vertices before any transformations
    centered = [transform_point(to_origin, point) for point in original] # list of points representing the wheel's vertices after being moved to the origin
    rotated = [transform_point(rotate, point) for point in centered] # list of points representing the wheel's vertices after being rotated around the origin
    transformed = [transform_point(to_center, point) for point in rotated] # list of points representing the wheel's vertices after being moved back to its original position
    combined = multiply_matrices(to_center, multiply_matrices(rotate, to_origin))
    return WheelFrame(wheel, angle, (to_origin, rotate, to_center), combined,
                      (original, centered, rotated, transformed))


def format_vertex(point: Point) -> str:
    """Format the PDF's 2D homogeneous coordinates (x, y, 1)."""
    x, y, w = point
    return f"({x:.4f}, {y:.4f}, {w:.0f})"


def matrix_rows(matrix: Matrix) -> list[str]:
    return ["[" + " ".join(f"{value:10.5f}" for value in row) + "]"
            for row in matrix]


def print_calculations(frame: WheelFrame, include_vertices: bool = False) -> None:
    """Trace each step's matrices and marked point; include all vertices on N."""
    wheel = frame.wheel
    output = [
        "\n" + "=" * 88,
        f"STEP {step_number:06d} | {wheel.name.upper()} | theta={frame.angle:+.1f} degrees",
        f"Center={wheel.center}; Pnew = T(C) * R(theta) * T(-C) * P0",
        "Matrices act on (x, y, 1). Vertex results below use (xnew, ynew, 1).",
    ]
    output.append("\nMATRICES (applied right to left in the composite)")
    output.append(f"{'T(-C)':<38} {'R(theta)':<38} {'T(C)':<38}")
    for rows in zip(*(matrix_rows(matrix) for matrix in frame.matrices)):
        output.append(" ".join(f"{row:<38}" for row in rows))
    output.append("Composite M = T(C) * R(theta) * T(-C)")
    output.extend(matrix_rows(frame.combined))

    # Show the row-by-column arithmetic for the marked outer spoke endpoint.
    output.append("\nMARKED OUTER VERTEX - ROW CALCULATIONS")
    for name, matrix, source, target in zip(
        ("T(-C)", "R(theta)", "T(C)"),
        frame.matrices, frame.stages[:-1], frame.stages[1:],
    ):
        point = source[0]
        output.append(f"{name} * {format_vertex(point)} = {format_vertex(target[0])}")
        for axis, row, result in zip(("x", "y", "w"), matrix, target[0]):
            terms = " + ".join(f"({coefficient:.5f} * {value:.4f})"
                               for coefficient, value in zip(row, point))
            output.append(f"  {axis}new = {terms} = {result:.4f}")

    if include_vertices:
        output.append("\nALL VERTICES - each entry is (x, y, 1)")
        headings = ("Vertex", "Original P0", "After T(-C)", "After R(theta)", "Final Pnew")
        output.append(f"{headings[0]:<10} " + " | ".join(f"{h:<32}" for h in headings[1:]))
        for index, stages in enumerate(zip(*frame.stages)):
            circle = "outer" if index < CIRCLE_SEGMENTS else "inner"
            vertex_index = index % CIRCLE_SEGMENTS
            coordinates = " | ".join(f"{format_vertex(point):<32}" for point in stages)
            output.append(f"{circle}[{vertex_index:02d}]  {coordinates}")
    print("\n".join(output), flush=True)


def draw_text(x: float, y: float, text: str, color: Color = TEXT_COLOR) -> None:
    GL.glColor3f(*color)
    GL.glRasterPos2f(x, y)
    for character in text:
        GLUT.glutBitmapCharacter(GLUT.GLUT_BITMAP_8_BY_13, ord(character))


def emit_vertex(point: Point) -> None:
    x, y, _w = point
    GL.glVertex2f(x, y)


def draw_bresenham_line(start: Point, end: Point) -> None:
    """Plot an endpoint-inclusive Bresenham line in any of the eight octants."""
    # Keep fractional transformation results until the rasterization step.
    x0, y0 = round(start[0]), round(start[1])
    x1, y1 = round(end[0]), round(end[1])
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


def draw_grid() -> None:
    """Divide the window into four cells using Bresenham grid lines."""
    GL.glColor3f(0.35, 0.40, 0.48)
    GL.glPointSize(1.0)
    draw_bresenham_line((WIDTH / 2, 0.0, 1.0), (WIDTH / 2, HEIGHT - 1, 1.0))
    draw_bresenham_line((0.0, HEIGHT / 2, 1.0), (WIDTH - 1, HEIGHT / 2, 1.0))


def draw_wheel(frame: WheelFrame) -> None:
    vertices = frame.stages[-1]
    GL.glColor3f(*frame.wheel.color)
    GL.glLineWidth(2.0)
    for offset in (0, CIRCLE_SEGMENTS):
        GL.glBegin(GL.GL_LINE_LOOP)
        for point in vertices[offset:offset + CIRCLE_SEGMENTS]:
            emit_vertex(point)
        GL.glEnd()

    GL.glPointSize(2.0)
    for spoke in range(SPOKE_COUNT):
        index = spoke * CIRCLE_SEGMENTS // SPOKE_COUNT
        draw_bresenham_line(vertices[CIRCLE_SEGMENTS + index], vertices[index])

    # Highlight one spoke so the rotation of the circular wheel is visible.
    GL.glColor3f(*MARKER_COLOR)
    GL.glPointSize(3.0)
    draw_bresenham_line(vertices[CIRCLE_SEGMENTS], vertices[0])
    GL.glPointSize(8.0)
    GL.glBegin(GL.GL_POINTS)
    emit_vertex(vertices[0])
    GL.glEnd()


def display() -> None:
    GL.glClear(GL.GL_COLOR_BUFFER_BIT)
    GL.glLoadIdentity()
    draw_grid()
    draw_text(20, HEIGHT - 22, "Space: pause/resume | N: step with full terminal trace | Esc: quit")
    for frame in frames:
        wheel = frame.wheel
        label = f"{wheel.name} | theta = {frame.angle:+.0f} degrees"
        draw_text(wheel.center[0] - len(label) * 4, HEIGHT - 45,
                  label, wheel.color)
        draw_wheel(frame)
    GLUT.glutSwapBuffers()


def reshape(width: int, height: int) -> None:
    width, height = max(1, width), max(1, height)
    scale = min(width / WIDTH, height / HEIGHT)
    viewport_width, viewport_height = max(1, round(WIDTH * scale)), max(1, round(HEIGHT * scale))
    GL.glViewport((width - viewport_width) // 2, (height - viewport_height) // 2,
                  viewport_width, viewport_height)
    GL.glMatrixMode(GL.GL_PROJECTION)
    GL.glLoadIdentity()
    GL.glOrtho(0, WIDTH, 0, HEIGHT, -1, 1)
    GL.glMatrixMode(GL.GL_MODELVIEW)
    GL.glLoadIdentity()


def update_wheels() -> None:
    global frames
    angle = (step_number * ANGLE_STEP) % 360.0
    # Recompute from original geometry to avoid accumulating rounding drift.
    frames = [transform_wheel(wheel, wheel.direction * angle) for wheel in WHEELS]
    for frame in frames:
        print_calculations(frame, include_vertices=paused)
    GLUT.glutPostRedisplay()


def animate(_value: int) -> None:
    global step_number
    if not paused:
        step_number += 1
        update_wheels()
    GLUT.glutTimerFunc(STEP_INTERVAL_MS, animate, 0)


def keyboard(key: bytes, _x: int, _y: int) -> None:
    global paused, step_number
    if key == b"\x1b":
        GLUT.glutLeaveMainLoop()
    elif key == b" ":
        paused = not paused
        GLUT.glutPostRedisplay()
    elif key.lower() == b"n":
        paused = True
        step_number += 1
        update_wheels()


def main() -> None:
    if not 0 < INNER_RADIUS < OUTER_RADIUS:
        raise ValueError("Radii must satisfy 0 < INNER_RADIUS < OUTER_RADIUS.")
    if SPOKE_COUNT < 1 or CIRCLE_SEGMENTS < 3 or CIRCLE_SEGMENTS % SPOKE_COUNT:
        raise ValueError("CIRCLE_SEGMENTS must be at least 3 and divisible by SPOKE_COUNT.")
    if STEP_INTERVAL_MS < 1 or not math.isfinite(ANGLE_STEP) or ANGLE_STEP <= 0:
        raise ValueError("The timer interval and angle step must be positive and finite.")
    GLUT.glutInit([sys.argv[0]])
    GLUT.glutInitDisplayMode(GLUT.GLUT_DOUBLE | GLUT.GLUT_RGB)
    GLUT.glutInitWindowSize(WIDTH, HEIGHT)
    GLUT.glutCreateWindow(b"Lab 9 - Opposite wheel rotations")
    GLUT.glutSetOption(GLUT.GLUT_ACTION_ON_WINDOW_CLOSE,
                       GLUT.GLUT_ACTION_GLUTMAINLOOP_RETURNS)
    GL.glClearColor(0.025, 0.035, 0.055, 1.0)
    reshape(WIDTH, HEIGHT)
    GLUT.glutDisplayFunc(display)
    GLUT.glutReshapeFunc(reshape)
    GLUT.glutKeyboardFunc(keyboard)
    update_wheels()
    GLUT.glutTimerFunc(STEP_INTERVAL_MS, animate, 0)
    GLUT.glutMainLoop()


if __name__ == "__main__":
    main()
