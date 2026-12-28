"""Check the projection geometry and the Lab 11 input controls."""

import math
import unittest
from unittest.mock import patch

import Lab11.code as lab


class ProjectionTests(unittest.TestCase):
    def assert_point_close(self, actual: lab.Point3D, expected: lab.Point3D) -> None:
        for coordinate, target in zip(actual, expected):
            self.assertAlmostEqual(coordinate, target)

    def test_initial_cube_projects_to_expected_points(self) -> None:
        frame = lab.calculate_frame(lab.IDENTITY, lab.INITIAL_Q)
        self.assert_point_close(frame.projected[0], (250 / 3, 130 / 3, 200))
        self.assert_point_close(frame.projected[4], (70, -2, 200))
        self.assert_point_close(lab.project_point(frame.projection, (0, 0, 0, 1)), (25, -35, 200))
        for _, _, z in frame.projected:
            self.assertAlmostEqual(z, lab.PP_CENTER[2])
        self.assertEqual([face.name for face in frame.visible_faces], ["Front"])

    def test_general_matrix_intersects_a_tilted_plane(self) -> None:
        eye = (4, 2, 8)
        matrix = lab.projection_matrix((0, 0, 2), (2, 0, 2), eye)
        point = (2, 5, -4, 1)
        projected = lab.project_point(matrix, point)
        self.assert_point_close(projected, (18 / 7, 29 / 7, -4 / 7))
        self.assertAlmostEqual(projected[0] + projected[2], 2)
        self.assert_point_close(lab.project_point(matrix, (1, 9, 1, 1)), (1, 9, 1))

    def test_degenerate_perspective_inputs_raise(self) -> None:
        with self.assertRaisesRegex(ValueError, "nonzero normal"):
            lab.projection_matrix(lab.PP_CENTER, (0, 0, 0), lab.INITIAL_Q)
        with self.assertRaisesRegex(ValueError, "lie off"):
            lab.projection_matrix(lab.PP_CENTER, lab.PP_NORMAL, lab.PP_CENTER)
        projection = lab.projection_matrix(lab.PP_CENTER, lab.PP_NORMAL, lab.INITIAL_Q)
        with self.assertRaisesRegex(ValueError, "finite intersection"):
            lab.project_point(projection, (1, 2, 400, 1))

    def test_composed_rotations_preserve_the_cube(self) -> None:
        x_then_y = lab.multiply_matrices(lab.rotation_matrix("Y", 90), lab.rotation_matrix("X", 90))
        rotation = lab.multiply_matrices(lab.rotation_matrix("Z", 90), x_then_y)
        self.assert_point_close(lab.transform_point(rotation, (2, 3, 5, 1))[:3], (5, 3, -2))
        frame = lab.calculate_frame(rotation, lab.INITIAL_Q)
        for start, end in lab.EDGES:
            self.assertAlmostEqual(math.dist(frame.rotated[start], frame.rotated[end]), 2 * lab.S)
        for axis in range(3):
            self.assertAlmostEqual(sum(point[axis] for point in frame.rotated), 0)


class ControlsTests(unittest.TestCase):
    def setUp(self) -> None:
        self.enterContext(patch.multiple(lab, eye=lab.INITIAL_Q, rotation=lab.IDENTITY,
                                         frame=lab.calculate_frame(lab.IDENTITY, lab.INITIAL_Q),
                                         view_scale=0.5, drag_position=None))
        self.enterContext(patch.object(lab.GLUT, "glutPostRedisplay"))
        self.enterContext(patch.object(lab, "print_calculations"))

    def test_drag_updates_q_and_visibility(self) -> None:
        lab.mouse_button(lab.GLUT.GLUT_RIGHT_BUTTON, lab.GLUT.GLUT_DOWN, 100, 100)
        lab.mouse_motion(125, 80)
        self.assertEqual(lab.eye, lab.INITIAL_Q)

        lab.mouse_button(lab.GLUT.GLUT_LEFT_BUTTON, lab.GLUT.GLUT_DOWN, 100, 100)
        lab.mouse_motion(125, 80)
        self.assertEqual(lab.eye, (100, -30, 400))
        self.assertNotEqual(lab.frame.projected, lab.calculate_frame(lab.IDENTITY, lab.INITIAL_Q).projected)
        lab.mouse_button(lab.GLUT.GLUT_LEFT_BUTTON, lab.GLUT.GLUT_UP, 130, 85)
        self.assertEqual(lab.eye, (110, -40, 400))
        self.assertEqual([face.name for face in lab.frame.visible_faces], ["Front", "Right"])
        lab.mouse_motion(150, 50)
        self.assertEqual(lab.eye, (110, -40, 400))
        self.assertEqual(lab.rotation, lab.IDENTITY)

    def test_rotation_keys_compose_and_reset(self) -> None:
        lab.special_keys(lab.GLUT.GLUT_KEY_UP, 0, 0)
        self.assertEqual(lab.rotation, lab.rotation_matrix("X", lab.ANGLE_STEP))
        lab.special_keys(lab.GLUT.GLUT_KEY_RIGHT, 0, 0)
        lab.keyboard(b"D", 0, 0)
        expected = lab.CUBE_3D[0]
        for axis in ("X", "Y", "Z"):
            expected = lab.transform_point(lab.rotation_matrix(axis, lab.ANGLE_STEP), expected)
        for actual, target in zip(lab.frame.rotated[0], expected):
            self.assertAlmostEqual(actual, target)
        lab.mouse_button(lab.GLUT.GLUT_LEFT_BUTTON, lab.GLUT.GLUT_DOWN, 0, 0)
        lab.mouse_motion(25, 25)
        self.assertNotEqual(lab.eye, lab.INITIAL_Q)
        lab.keyboard(b"r", 0, 0)
        self.assertEqual(lab.eye, lab.INITIAL_Q)
        self.assertEqual(lab.rotation, lab.IDENTITY)
        self.assertIsNone(lab.drag_position)


if __name__ == "__main__":
    unittest.main()
