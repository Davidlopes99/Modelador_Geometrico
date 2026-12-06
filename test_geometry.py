import json
from pathlib import Path
import tempfile
import unittest

from compgeom.tesselation import Tesselation
from geometry.patch import Patch
from geometry.point import Point
from geometry.segments.line import Line
from he.hecontroller import HeController
from he.hemodel import HeModel
from mymodel import MyModel

PRESETS = json.loads((Path(__file__).parent / "docs" / "presets.json").read_text(encoding="utf-8"))


def segments(ring):
    return [Line(Point(*a), Point(*b)) for a, b in zip(ring, ring[1:] + ring[:1])]


def from_rings(rings):
    geometry = HeModel()
    controller = HeController(geometry)
    for ring in rings:
        for edge in segments(ring):
            controller.insertSegment(edge, .0001)
    return geometry


class MeshProperties(unittest.TestCase):
    def check_connectivity(self, model, step):
        self.assertEqual(len(model.mesh), len(model.connect))
        self.assertEqual(len(model.mesh), len({tuple(p[:2]) for p in model.mesh}))
        for node_id, (degree, *row) in enumerate(model.connect, start=1):
            neighbors = row[:degree]
            self.assertEqual(len(row), 4)
            self.assertEqual(row[degree:], [0] * (4 - degree))
            self.assertEqual(len(set(neighbors)), degree)
            for neighbor in neighbors:
                self.assertTrue(1 <= neighbor <= len(model.mesh))
                self.assertNotEqual(neighbor, node_id)
                self.assertIn(node_id, model.connect[neighbor - 1][1:])
                a, b = model.mesh[node_id - 1], model.mesh[neighbor - 1]
                self.assertAlmostEqual(abs(a[0] - b[0]) + abs(a[1] - b[1]), step)
                self.assertTrue(a[0] == b[0] or a[1] == b[1])

    def test_decimal_spacing_preserves_neighbors(self):
        region = from_rings([[[0,0],[1,0],[1,1],[0,1]]])
        model = MyModel()
        model.calcMesh(region, .1)
        self.assertEqual(len(model.mesh), 100)
        self.assertEqual(sum(row[0] for row in model.connect) // 2, 180)
        self.check_connectivity(model, .1)

    def test_multiple_faces_keep_one_row_per_vertex(self):
        model = MyModel()
        region = from_rings(PRESETS["split"]["rings"])
        self.assertEqual(len(region.getPatches()), 2)
        model.calcMesh(region, .5)
        self.assertEqual(len(model.mesh), 240)
        self.check_connectivity(model, .5)

    def test_concave_polygon_triangulation_preserves_area(self):
        ring = PRESETS["concave"]["rings"][0]
        pts = [Point(*p) for p in ring]
        triangles = Tesselation.tessellate(pts)
        self.assertEqual(len(triangles), len(ring) - 2)
        self.assertAlmostEqual(sum(Tesselation.signed_triangle_area(*(pts[i] for i in triangle))
                                   for triangle in triangles), 55.0)

    def test_patch_excludes_hole(self):
        main = PRESETS["rectangle"]["rings"][0]
        hole = [[2, 2], [4, 2], [4, 4], [2, 4]]
        patch = Patch()
        patch.setBoundary(segments(main), [True] * 4)
        patch.setHoles([segments(hole)], [[True] * 4])
        self.assertTrue(patch.isPointInside(Point(1, 1)))
        self.assertFalse(patch.isPointInside(Point(3, 3)))

    def test_cap_keeps_previous_mesh_and_export_matches_schema(self):
        region = from_rings(PRESETS["triangle"]["rings"])
        model = MyModel()
        model.calcMesh(region, .5)
        before = model.meshDocument()
        with self.assertRaisesRegex(ValueError, "100,000"):
            model.calcMesh(region, .0001)
        self.assertEqual(before, model.meshDocument())
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder) / "mesh.json"
            model.saveMesh(path=output)
            self.assertEqual(json.loads(output.read_text(encoding="utf-8")), before)
        self.assertEqual(len(before["forces"]), len(before["coords"]))
        self.assertEqual(len(before["restrs"]), len(before["coords"]))

    def test_empty_export_fails_without_creating_file(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "empty.json"
            with self.assertRaisesRegex(ValueError, "non-empty"):
                MyModel().saveMesh(path=path)
            self.assertFalse(path.exists())
