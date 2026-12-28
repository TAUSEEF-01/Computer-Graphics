"""Check the general-purpose projection matrix and the Lab 11 input controls."""

import itertools
import math
import unittest
from unittest.mock import patch

import Lab11.code as lab


def reset_state() -> dict[str, object]:
    """Module values for a freshly started program."""
    return {
        "cube_3d": lab.cube_vertices(lab.S),
        "rotation": lab.IDENTITY,
        "q_offset": lab.INITIAL_Q_OFFSET,
        "view_scale": 1.0,
        "drag": None,
        # update_cube replaces these; listing them restores them after each test.
        "rotated_3d": [], "projected_3d": [], "projected_2d": [], "w_values": [],
        "visible_faces": [], "visible_edges": [], "hidden_edges": [],
        "visible_vertices": set(),
    }


class LabTestCase(unittest.TestCase):
    def setUp(self) -> None:
        self.enterContext(patch.multiple(lab, **reset_state()))
        self.enterContext(patch.object(lab.GLUT, "glutPostRedisplay"))
        self.printed = self.enterContext(patch.object(lab, "print_calculations"))

    def assert_close(self, actual: tuple[float, ...], expected: tuple[float, ...]) -> None:
        for value, target in zip(actual, expected, strict=True):
            self.assertAlmostEqual(value, target)


class ProjectionTests(LabTestCase):
    def test_initial_cube_projects_to_expected_points(self) -> None:
        lab.update_cube()
        self.assert_close(lab.projected_3d[0][:3], (250 / 3, 130 / 3, 200))
        self.assert_close(lab.projected_3d[4][:3], (70, -2, 200))
        self.assertAlmostEqual(lab.w_values[0], 1.5)
        self.assertEqual(lab.projected_2d[0], (83, 43))
        self.assertEqual([face.name for face in lab.visible_faces], ["Front"])

    def test_matrix_matches_the_line_to_plane_intersection(self) -> None:
        points = [(100, -100, 100, 1), (0, 0, 0, 1), (-30, 70, -170, 1), (5, 9, 200, 1)]
        for zp, eye in itertools.product((0.0, 200.0, -50.0),
                                         ((50, -70, 400), (-300, 250, 500))):
            offset = (eye[0], eye[1], eye[2] - zp)
            q, direction = lab.projection_parameters(offset)
            self.assertAlmostEqual(math.hypot(*direction), 1)
            self.assert_close(tuple(q * d for d in direction), offset)
            matrix = lab.general_projection_matrix(zp, q, direction)
            for point in points:
                # Walk from the viewpoint toward the point until z reaches zp.
                t = (zp - eye[2]) / (point[2] - eye[2])
                expected = tuple(e + t * (p - e) for e, p in zip(eye, point))
                projected, _ = lab.project_point(matrix, point)
                self.assert_close(projected[:3], expected)

    def test_degenerate_inputs_raise(self) -> None:
        with self.assertRaisesRegex(ValueError, "PP center"):
            lab.projection_parameters((0, 0, 0))
        with self.assertRaisesRegex(ValueError, "projection plane"):
            lab.general_projection_matrix(lab.ZP, 5.0, (1.0, 0.0, 0.0))
        matrix = lab.general_projection_matrix(
            lab.ZP, *lab.projection_parameters(lab.INITIAL_Q_OFFSET))
        with self.assertRaisesRegex(ValueError, "level with the viewpoint"):
            lab.project_point(matrix, (1, 2, 400, 1))

    def test_composed_rotations_preserve_the_cube(self) -> None:
        for turn in (lab.rotation_x_matrix(90), lab.rotation_y_matrix(90),
                     lab.rotation_z_matrix(90)):
            lab.rotate_cube(turn)
        self.assert_close(lab.transform_point(lab.rotation, (2, 3, 5, 1))[:3], (5, 3, -2))
        for start, end in lab.EDGES:
            self.assertAlmostEqual(
                math.dist(lab.rotated_3d[start][:3], lab.rotated_3d[end][:3]), 2 * lab.S)

    def test_cube_and_labels_stay_inside_the_window_at_the_drag_limits(self) -> None:
        turns = (lab.rotation_x_matrix, lab.rotation_y_matrix, lab.rotation_z_matrix)
        header_bottom = lab.HEIGHT / 2 - 25 - 60 - 3
        for qdx, qdy in itertools.product((-lab.QDX_LIMIT, lab.QDX_LIMIT),
                                          (-lab.QDY_LIMIT, lab.QDY_LIMIT)):
            for angles in itertools.product(range(0, 360, 45), repeat=3):
                rotation = lab.IDENTITY
                for make_turn, angle in zip(turns, angles):
                    rotation = lab.multiply_matrices(make_turn(angle), rotation)
                with patch.multiple(lab, rotation=rotation,
                                    q_offset=(qdx, qdy, lab.INITIAL_Q_OFFSET[2])):
                    lab.update_cube(trace=False)
                    for text, x, y in lab.place_labels():
                        self.assertGreaterEqual(x, -lab.WIDTH / 2)
                        self.assertLessEqual(x + len(text) * lab.CHAR_WIDTH, lab.WIDTH / 2)
                        self.assertGreaterEqual(y, -lab.HEIGHT / 2)
                        self.assertLessEqual(y + lab.LINE_HEIGHT - 3, header_bottom)


class ControlsTests(LabTestCase):
    def test_left_drag_changes_only_q_dx_and_q_dy(self) -> None:
        lab.view_scale = 0.5
        lab.update_cube()
        before = lab.projected_2d
        self.printed.reset_mock()

        lab.mouse_button(lab.GLUT.GLUT_LEFT_BUTTON, lab.GLUT.GLUT_DOWN, 100, 100)
        lab.mouse_motion(125, 80)
        self.assertEqual(lab.q_offset, (100, -30, 200))
        self.assertEqual(lab.viewpoint(), (100, -30, 400))
        self.assertNotEqual(lab.projected_2d, before)
        self.printed.assert_not_called()
        lab.mouse_button(lab.GLUT.GLUT_LEFT_BUTTON, lab.GLUT.GLUT_UP, 130, 85)
        self.assertEqual(lab.q_offset, (110, -40, 200))
        self.assertEqual([face.name for face in lab.visible_faces], ["Front", "Right"])
        self.printed.assert_called_once()
        lab.mouse_motion(150, 50)
        self.assertEqual(lab.q_offset, (110, -40, 200))
        self.assertEqual(lab.rotation, lab.IDENTITY)

    def test_drag_stops_at_the_limits(self) -> None:
        lab.mouse_button(lab.GLUT.GLUT_LEFT_BUTTON, lab.GLUT.GLUT_DOWN, 0, 0)
        lab.mouse_motion(5000, -5000)
        self.assertEqual(lab.q_offset, (lab.QDX_LIMIT, lab.QDY_LIMIT, 200))
        lab.mouse_motion(-5000, 5000)
        self.assertEqual(lab.q_offset, (-lab.QDX_LIMIT, -lab.QDY_LIMIT, 200))

    def test_right_drag_rotates_and_leaves_q_alone(self) -> None:
        right = lab.GLUT.GLUT_RIGHT_BUTTON
        lab.mouse_button(right, lab.GLUT.GLUT_DOWN, 100, 100)
        lab.mouse_motion(120, 100)
        self.assertEqual(lab.rotation, lab.rotation_y_matrix(20 * lab.DRAG_DEGREES))
        # The other button cannot take over or end a drag in progress.
        lab.mouse_button(lab.GLUT.GLUT_LEFT_BUTTON, lab.GLUT.GLUT_DOWN, 0, 0)
        lab.mouse_button(lab.GLUT.GLUT_LEFT_BUTTON, lab.GLUT.GLUT_UP, 0, 0)
        self.assertEqual(lab.drag, (right, 120, 100))
        lab.mouse_button(right, lab.GLUT.GLUT_UP, 120, 100)
        self.assertIsNone(lab.drag)
        self.assertEqual(lab.q_offset, lab.INITIAL_Q_OFFSET)

    def test_rotation_keys_compose_and_reset(self) -> None:
        lab.special_keys(lab.GLUT.GLUT_KEY_UP, 0, 0)
        self.assertEqual(lab.rotation, lab.rotation_x_matrix(lab.ANGLE_STEP))
        lab.special_keys(lab.GLUT.GLUT_KEY_RIGHT, 0, 0)
        lab.keyboard(b"D", 0, 0)
        expected = lab.cube_3d[0]
        for make_turn in (lab.rotation_x_matrix, lab.rotation_y_matrix, lab.rotation_z_matrix):
            expected = lab.transform_point(make_turn(lab.ANGLE_STEP), expected)
        self.assert_close(lab.rotated_3d[0], expected)
        lab.move_viewpoint(25, 25)
        lab.keyboard(b"r", 0, 0)
        self.assertEqual(lab.q_offset, lab.INITIAL_Q_OFFSET)
        self.assertEqual(lab.rotation, lab.IDENTITY)
        self.assertIsNone(lab.drag)


if __name__ == "__main__":
    unittest.main()
