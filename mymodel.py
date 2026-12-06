import json
from math import ceil, isfinite
from geometry.point import Point

class MyPoint:
    def __init__(self):
        self.x = 0
        self.y = 0

    def __init__(self, x, y):
        self.x = x
        self.y = y

    def setX(self, x):
        self.x = x

    def setY(self, y):
        self.y = y

    def getX(self):
        return self.x
    def getY(self):
        return self.y

class MyCurve:
    def __init__(self, p1=None, p2=None):
        self.p1 = p1
        self.p2 = p2

    def setP1(self, p1):
        self.p1 = p1

    def setP2(self, p2):
        self. p2 = p2

    def getP1(self):
        return self.p1

    def getP2(self):
        return self.p2


class MyModel:
    def __init__(self):
        self.verts = []
        self.mesh = []
        self.connect = []
        self.conditions = []
        self.forces = []
        self.restrs = []

        self.fenceCurves = []

        self.curves = []

    def setVerts(self,x,y):
        self.verts.append(MyPoint(x,y))

    def getVerts(self):
        return self.verts
    
    def getMesh(self):
        return self.mesh
    
    def setCurve(self,x1,y1,x2,y2):
        self.curves.append(MyCurve(MyPoint(x1,y1),MyPoint(x2,y2)))

    def setFenceCurves(self, x1, y1, x2, y2):
        self.fenceCurves.append(MyCurve(MyPoint(x1,y1),MyPoint(x2,y2)))

    def getCurves(self):
        return self.curves

    def isEmpty(self):
        return len(self.verts) == 0

    def getBoundBox(self):
        if (len(self. verts) < 1) and (len(self. curves) < 1):
            return 0.0,10.0,0.0,10.0

        if len(self.verts) > 0:
            xmin = self.verts[0].getX()
            xmax = xmin
            ymin = self.verts[0].getY()
            ymax = ymin
            for i in range(1,len(self. verts)):
                if self.verts[i].getX() < xmin:
                    xmin = self. verts[i].getX()
                if self.verts[i].getX() > xmax:
                    xmax = self.verts[i].getX()
                if self.verts[i].getY() < ymin:
                    ymin = self.verts[i].getY()
                if self.verts[i].getY() > ymax:
                    ymax = self.verts[i].getY()

        if len(self.curves) > 0:
            if len(self.verts) == 0:
                xmin = min(self.curves[0].getP1().getX(),self.curves[0].getP2().getX())
                xmax = max(self.curves[0].getP1().getX(),self.curves[0].getP2().getX())
                ymin = min(self.curves[0].getP1().getY(),self.curves[0].getP2().getY())
                ymax = max(self.curves[0].getP1().getY(),self.curves[0].getP2().getY())

            for i in range(len(self.curves)):
                temp_xmin = min(self.curves[i].getP1().getX(),self.curves[i].getP2().getX())
                temp_xmax = max(self.curves[i].getP1().getX(),self.curves[i].getP2().getX())
                temp_ymin = min(self.curves[i].getP1().getY(),self.curves[i].getP2().getY())
                temp_ymax = max(self.curves[i].getP1().getY(),self.curves[i].getP2().getY())

                if temp_xmin < xmin:
                    xmin = temp_xmin
                if temp_xmax > xmax:
                    xmax = temp_xmax
                if temp_ymin < ymin:
                    ymin = temp_ymin
                if temp_ymax > ymax:
                    ymax = temp_ymax

        return xmin,xmax,ymin,ymax
    
    def clear_mesh(self):
        self.mesh, self.connect, self.forces, self.restrs = [], [], [], []

    def meshDocument(self):
        return {
            "connection_map": self.connect,
            "forces": self.forces,
            "restrs": self.restrs,
            "coords": [[p[0], p[1]] for p in self.mesh],
        }

    def saveMesh(self, N=None, mass=None, kspr=None, h=None, *, path="input.json"):
        if not self.mesh:
            raise ValueError("Generate a non-empty mesh before exporting.")
        with open(path, "w", encoding="utf-8") as file:
            json.dump(self.meshDocument(), file, indent=2, allow_nan=False)
            file.write("\n")

    def calcMesh(self, h_model, radius):
        if not isfinite(radius) or radius <= 0:
            raise ValueError("Mesh radius must be finite and greater than zero.")

        points, connections, ids = [], [], {}
        remaining = 100_000
        for patch in ([] if h_model.isEmpty() else h_model.getPatches()):
            boundary = patch.getPoints()
            if len(boundary) < 3:
                continue
            xs = [point.getX() for point in boundary]
            ys = [point.getY() for point in boundary]
            left, bottom = min(xs), min(ys)
            span_x, span_y = (max(xs) - left) / radius, (max(ys) - bottom) / radius
            if not isfinite(span_x) or not isfinite(span_y):
                raise ValueError("The spacing is too small for this boundary.")
            if max(span_x, span_y) > remaining:
                raise ValueError("Increase the spacing. The grid can test at most 100,000 positions.")
            width, height = ceil(span_x), ceil(span_y)
            remaining -= width * height
            if remaining < 0:
                raise ValueError("Increase the spacing. The grid can test at most 100,000 positions.")
            if (width > 1 and left + radius == left) or (height > 1 and bottom + radius == bottom):
                raise ValueError("The spacing is below coordinate precision.")

            cells = {}
            for i in range(width):
                for j in range(height):
                    point = (left + i * radius, bottom + j * radius)
                    if not patch.isPointInside(Point(*point)):
                        continue
                    node_id = ids.get(point)
                    if node_id is None:
                        node_id = len(points) + 1
                        ids[point] = node_id
                        points.append([*point, 0, 0])
                        connections.append({})
                    cells[i, j] = node_id
                    for previous, direction in (((i - 1, j), "west"), ((i, j - 1), "south")):
                        other = cells.get(previous)
                        if not other or other == node_id:
                            continue
                        reverse = "east" if direction == "west" else "north"
                        current_links, other_links = connections[node_id - 1], connections[other - 1]
                        if direction not in current_links and reverse not in other_links:
                            current_links[direction], other_links[reverse] = other, node_id

        self.radius = radius
        self.mesh = points
        self.connect = [[len(node), *sorted(node.values(), reverse=True), *([0] * (4 - len(node)))]
                        for node in connections]
        self.forces = [[0, 0] for _ in points]
        self.restrs = [[0.0, 0.0] for _ in points]

    def setForces(self, fence_model, x_force, y_force):
        patches = fence_model.getPatches() if not fence_model.isEmpty() else []
        for i, p in enumerate(self.mesh):
            self.forces[i] = [x_force, y_force] if self.isPointInsideAPat(Point(*p[:2]), patches) else [0, 0]
        fence_model.clearAll()

    def isPointInsideAPat(self, p, patches):
        return any(pat.isPointInside(p) for pat in patches)

    def setCondition(self, fence_model, dir_value, neu_value):
        if self.mesh != []:
            if not (fence_model.isEmpty()):
                patches = fence_model.getPatches()
                print(len(patches))
                for p in self.mesh:
                    if self.isPointInsideAPat(Point(p[0], p[1]), patches):
                        if dir_value != None:
                           p[2], p[3] = 1, dir_value
                        elif neu_value != None:
                            p[2], p[3] = 2, neu_value

        fence_model.clearAll()

    def setRestr(self, fence_model):
        patches = fence_model.getPatches() if not fence_model.isEmpty() else []
        for i, p in enumerate(self.mesh):
            locked = int(self.isPointInsideAPat(Point(*p[:2]), patches))
            self.restrs[i] = [locked, locked]
        fence_model.clearAll()
