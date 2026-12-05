import unittest

from mymodel import MyModel


class EmptyGeometry:
    def isEmpty(self):
        return True


class MeshRadiusTests(unittest.TestCase):
    def test_invalid_radius_leaves_existing_mesh_intact(self):
        model = MyModel()
        model.mesh = [[0, 0, 0, 0]]
        for radius in (0.0, -1.0, float("nan"), float("inf")):
            with self.subTest(radius=radius):
                with self.assertRaisesRegex(ValueError, "Mesh radius"):
                    model.calcMesh(EmptyGeometry(), radius)
                self.assertEqual(model.mesh, [[0, 0, 0, 0]])

    def test_positive_radius_rebuilds_empty_mesh(self):
        model = MyModel()
        model.mesh = [[0, 0, 0, 0]]
        model.calcMesh(EmptyGeometry(), 1.0)
        self.assertEqual(model.mesh, [])


if __name__ == "__main__":
    unittest.main()
