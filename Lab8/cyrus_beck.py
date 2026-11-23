"""Lab 8: Cyrus-Beck line clipping with mouse-selected endpoints."""

import sys
from dataclasses import dataclass

from OpenGL import GL, GLUT


WIDTH = 1000
HEIGHT = 800
X_MIN, X_MAX = -250, 249
Y_MIN, Y_MAX = -200, 199
VIEW_LEFT, VIEW_RIGHT = -WIDTH // 2, WIDTH // 2
VIEW_BOTTOM, VIEW_TOP = -HEIGHT // 2, HEIGHT // 2
EPSILON = 1e-9

Point = tuple[float, float]

# The polygon is counter-clockwise. Each edge stores a point on that edge and
# its outward normal, matching the rectangle normals in the lecture notes.
CLIP_EDGES: tuple[tuple[Point, Point], ...] = (
    ((X_MIN, Y_MIN), (0.0, -1.0)),  # Bottom
    ((X_MAX, Y_MIN), (1.0, 0.0)),   # Right
    ((X_MAX, Y_MAX), (0.0, 1.0)),   # Top
    ((X_MIN, Y_MAX), (-1.0, 0.0)),  # Left
)


@dataclass(frozen=True)
class ClipResult:
    t_enter: float
    t_leave: float
    accepted: bool
    clipped_start: Point | None = None
    clipped_end: Point | None = None


points: list[Point] = []  # Keep every endpoint so all selected lines remain visible.
lines: list[tuple[Point, Point, ClipResult]] = []
window_width = WIDTH
window_height = HEIGHT
viewport = (0, 0, WIDTH, HEIGHT)  # x, y from bottom, width, height


def dot(first: Point, second: Point) -> float:
    return first[0] * second[0] + first[1] * second[1]


def add_scaled(point: Point, direction: Point, amount: float) -> Point:
    return point[0] + direction[0] * amount, point[1] + direction[1] * amount


def cyrus_beck_clip(start: Point, end: Point) -> ClipResult:
    """Clip a segment against the convex rectangular window."""
    direction = end[0] - start[0], end[1] - start[1]
    t_enter = 0.0
    t_leave = 1.0
    parallel_outside = False

    for edge_point, normal in CLIP_EDGES:
        denominator = dot(normal, direction)
        signed_distance = dot(
            normal, (start[0] - edge_point[0], start[1] - edge_point[1])
        )

        if abs(denominator) <= EPSILON:
            # A parallel segment outside any one half-plane cannot be clipped
            # into the polygon. Parallel segments on/inside an edge are fine.
            if signed_distance > EPSILON:
                parallel_outside = True
            continue

        t = -signed_distance / denominator
        if denominator > 0:
            t_leave = min(t_leave, t)  # Potentially leaving intersection.
        else:
            t_enter = max(t_enter, t)  # Potentially entering intersection.

    accepted = not parallel_outside and t_enter <= t_leave + EPSILON
    if not accepted:
        return ClipResult(t_enter, t_leave, False)

    # Collapse tiny floating point gaps to a single tangent point.
    if t_enter > t_leave:
        t_enter = t_leave = (t_enter + t_leave) / 2.0

    return ClipResult(
        t_enter,
        t_leave,
        True,
        add_scaled(start, direction, t_enter),
        add_scaled(start, direction, t_leave),
    )


def draw_line(start: Point, end: Point, width: float, color: tuple[float, float, float]) -> None:
    GL.glColor3f(*color)
    GL.glLineWidth(width)
    GL.glBegin(GL.GL_LINES)
    GL.glVertex2f(*start)
    GL.glVertex2f(*end)
    GL.glEnd()


def draw_points(items: list[Point], size: float, color: tuple[float, float, float]) -> None:
    GL.glColor3f(*color)
    GL.glPointSize(size)
    GL.glBegin(GL.GL_POINTS)
    for point in items:
        GL.glVertex2f(*point)
    GL.glEnd()


def draw_text(x: float, y: float, text: str, color: tuple[float, float, float]) -> None:
    GL.glColor3f(*color)
    GL.glRasterPos2f(x, y)
    for character in text:
        GLUT.glutBitmapCharacter(GLUT.GLUT_BITMAP_9_BY_15, ord(character))


def format_coordinate(value: float) -> str:
    if abs(value - round(value)) <= EPSILON:
        return str(round(value))
    return f"{value:.2f}"


def draw_nine_region_grid() -> None:
    grid_color = (0.24, 0.31, 0.40)
    for x in (X_MIN, X_MAX):
        draw_line((x, VIEW_BOTTOM), (x, VIEW_TOP), 1.0, grid_color)
    for y in (Y_MIN, Y_MAX):
        draw_line((VIEW_LEFT, y), (VIEW_RIGHT, y), 1.0, grid_color)

    frame_color = (0.20, 0.65, 1.0)
    corners = (
        (X_MIN, Y_MIN),
        (X_MAX, Y_MIN),
        (X_MAX, Y_MAX),
        (X_MIN, Y_MAX),
    )
    for index, start in enumerate(corners):
        draw_line(start, corners[(index + 1) % len(corners)], 1.5, frame_color)

    columns = (
        (VIEW_LEFT + X_MIN) / 2,
        (X_MIN + X_MAX) / 2,
        (X_MAX + VIEW_RIGHT) / 2,
    )
    rows = (
        (Y_MAX + VIEW_TOP) / 2,
        (Y_MIN + Y_MAX) / 2,
        (VIEW_BOTTOM + Y_MIN) / 2,
    )
    region_names = (
        ("NW", "N", "NE"),
        ("W", "CLIP WINDOW", "E"),
        ("SW", "S", "SE"),
    )
    region_color = (0.42, 0.49, 0.59)
    for row, y in zip(region_names, rows):
        for label, x in zip(row, columns):
            draw_text(x - len(label) * 4, y, label, region_color)

    draw_text(X_MIN, Y_MIN - 20, f"({X_MIN}, {Y_MIN})", frame_color)
    draw_text(X_MAX - 60, Y_MIN - 20, f"({X_MAX}, {Y_MIN})", frame_color)
    draw_text(X_MIN, Y_MAX + 10, f"({X_MIN}, {Y_MAX})", frame_color)
    draw_text(X_MAX - 60, Y_MAX + 10, f"({X_MAX}, {Y_MAX})", frame_color)


def draw_point_labels() -> None:
    for index, (x, y) in enumerate(points):
        line_number = index // 2 + 1
        endpoint = "P0" if index % 2 == 0 else "P1"
        text = f"L{line_number} {endpoint}=({format_coordinate(x)}, {format_coordinate(y)})"
        label_x = x + 12
        label_y = y + 14
        if label_x > VIEW_RIGHT - 205:
            label_x = x - 205
        if label_y > VIEW_TOP - 18:
            label_y = y - 22
        color = (1.0, 0.48, 0.40) if index % 2 == 0 else (0.45, 0.85, 1.0)
        draw_text(label_x, label_y, text, color)


def display() -> None:
    GL.glClear(GL.GL_COLOR_BUFFER_BIT)
    GL.glLoadIdentity()
    draw_nine_region_grid()

    for start, end, result in lines:
        draw_line(start, end, 1.0, (0.60, 0.63, 0.69))
        if result.accepted and result.clipped_start and result.clipped_end:
            draw_line(result.clipped_start, result.clipped_end, 2.5, (0.10, 1.0, 0.35))

    draw_points(points[::2], 9.0, (1.0, 0.35, 0.30))
    draw_points(points[1::2], 9.0, (0.35, 0.78, 1.0))
    draw_point_labels()

    draw_text(VIEW_LEFT + 14, VIEW_TOP - 24,
              "Left click two endpoints per line | Lines stay visible | Esc: quit",
              (0.88, 0.91, 0.96))
    draw_text(VIEW_LEFT + 14, VIEW_TOP - 46,
              f"Clipping window: x=[{X_MIN}, {X_MAX}], y=[{Y_MIN}, {Y_MAX}]",
              (0.62, 0.72, 0.84))
    if len(points) % 2 == 1:
        draw_text(VIEW_LEFT + 14, VIEW_TOP - 68,
                  f"Line {len(lines) + 1}: select P1 with another left click.",
                  (0.96, 0.83, 0.42))
    elif lines:
        result = lines[-1][2]
        outcome = "accepted" if result.accepted else "rejected"
        draw_text(VIEW_LEFT + 14, VIEW_TOP - 68,
                  f"Lines: {len(lines)} | Last: tEmax={result.t_enter:.4f}  "
                  f"tLmin={result.t_leave:.4f}  {outcome}",
                  (0.43, 1.0, 0.58) if result.accepted else (1.0, 0.55, 0.48))
    else:
        draw_text(VIEW_LEFT + 14, VIEW_TOP - 68, "Select P0 to start line 1.",
                  (0.96, 0.83, 0.42))

    GLUT.glutSwapBuffers()


def reshape(width: int, height: int) -> None:
    global window_width, window_height, viewport
    window_width, window_height = max(1, width), max(1, height)
    scale = min(window_width / WIDTH, window_height / HEIGHT)
    viewport_width = max(1, round(WIDTH * scale))
    viewport_height = max(1, round(HEIGHT * scale))
    viewport = (
        (window_width - viewport_width) // 2,
        (window_height - viewport_height) // 2,
        viewport_width,
        viewport_height,
    )
    GL.glViewport(*viewport)
    GL.glMatrixMode(GL.GL_PROJECTION)
    GL.glLoadIdentity()
    GL.glOrtho(VIEW_LEFT, VIEW_RIGHT, VIEW_BOTTOM, VIEW_TOP, -1, 1)
    GL.glMatrixMode(GL.GL_MODELVIEW)
    GL.glLoadIdentity()


def mouse(button: int, state: int, mouse_x: int, mouse_y: int) -> None:
    if button != GLUT.GLUT_LEFT_BUTTON or state != GLUT.GLUT_DOWN:
        return

    viewport_x, viewport_y, viewport_width, viewport_height = viewport
    viewport_top = window_height - (viewport_y + viewport_height)
    if not (viewport_x <= mouse_x < viewport_x + viewport_width):
        return
    if not (viewport_top <= mouse_y < viewport_top + viewport_height):
        return

    x = VIEW_LEFT + (mouse_x - viewport_x) * (VIEW_RIGHT - VIEW_LEFT) / viewport_width
    y = VIEW_TOP - (mouse_y - viewport_top) * (VIEW_TOP - VIEW_BOTTOM) / viewport_height
    points.append((x, y))
    endpoint_index = (len(points) - 1) % 2
    endpoint = "P0" if endpoint_index == 0 else "P1"
    line_number = (len(points) - 1) // 2 + 1
    print(
        f"Line {line_number} {endpoint}=({format_coordinate(x)}, {format_coordinate(y)})",
        flush=True,
    )

    if endpoint_index == 1:
        start, end = points[-2], points[-1]
        result = cyrus_beck_clip(start, end)
        lines.append((start, end, result))
        print(f"tEmax={result.t_enter:.6f}, tLmin={result.t_leave:.6f}", flush=True)
        outcome = "accepted" if result.accepted else "rejected"
        print(f"Line {outcome} by the clipping window.", flush=True)
    GLUT.glutPostRedisplay()


def keyboard(key: bytes, _x: int, _y: int) -> None:
    if key == b"\x1b":
        GLUT.glutLeaveMainLoop()


def main() -> None:
    if X_MIN >= X_MAX or Y_MIN >= Y_MAX:
        raise ValueError("Each minimum clipping boundary must be smaller than its maximum.")

    GLUT.glutInit([sys.argv[0]])
    GLUT.glutInitDisplayMode(GLUT.GLUT_DOUBLE | GLUT.GLUT_RGB)
    GLUT.glutInitWindowSize(WIDTH, HEIGHT)
    GLUT.glutCreateWindow(b"Lab 8 - Cyrus-Beck | Click line endpoints | Esc: quit")
    GLUT.glutSetOption(GLUT.GLUT_ACTION_ON_WINDOW_CLOSE,
                       GLUT.GLUT_ACTION_GLUTMAINLOOP_RETURNS)
    GL.glClearColor(0.025, 0.035, 0.055, 1.0)
    GL.glDisable(GL.GL_DITHER)
    GL.glDisable(GL.GL_LINE_SMOOTH)
    GL.glDisable(GL.GL_POINT_SMOOTH)
    reshape(WIDTH, HEIGHT)
    GLUT.glutDisplayFunc(display)
    GLUT.glutReshapeFunc(reshape)
    GLUT.glutMouseFunc(mouse)
    GLUT.glutKeyboardFunc(keyboard)
    GLUT.glutMainLoop()


if __name__ == "__main__":
    main()
