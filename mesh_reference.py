import json
import sys

from compgeom.tesselation import Tesselation
from geometry.patch import Patch
from geometry.point import Point
from test_geometry import from_rings, segments
from mymodel import MyModel

fixtures = json.load(sys.stdin)
results = []
for entry in fixtures:
    rings, spacing = entry["rings"], entry["spacing"]
    if "holes" in entry:
        patch = Patch()
        patch.setBoundary(segments(rings[0]), [True] * len(rings[0]))
        holes = entry["holes"]
        patch.setHoles([segments(hole) for hole in holes], [[True] * len(hole) for hole in holes])

        class Region:
            def isEmpty(self):
                return False

            def getPatches(self):
                return [patch]

        geometry = Region()
    else:
        geometry = from_rings(rings)
    model = MyModel()
    model.calcMesh(geometry, spacing)
    results.append({
        "mesh": model.meshDocument(),
        "triangles": [Tesselation.tessellate([Point(*point) for point in ring]) for ring in rings],
    })
json.dump(results, sys.stdout)
