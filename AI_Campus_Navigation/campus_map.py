"""
campus_map.py
-------------
Defines the virtual university campus graph, building coordinates,
walking paths (weighted undirected edges), and helper utilities for the
AI-Based Campus Navigation System.

Data Structure:
    Adjacency List (dict[str, list[tuple[str, int]]]) mapping each campus
    building name to a list of (neighbor_name, distance_in_meters) tuples.
"""

from __future__ import annotations

import math
from typing import Dict, List, Tuple


# All 12 required campus locations
CAMPUS_LOCATIONS: List[str] = [
    "Main Gate",
    "Administrative Building",
    "Academic Building A",
    "Academic Building B",
    "Computer Science Department",
    "Library",
    "Science Laboratory",
    "Cafeteria",
    "Auditorium",
    "Student Dormitory",
    "Playground",
    "Parking Area",
]

# Short labels for compact map pins / chart axes when needed
SHORT_LABELS: Dict[str, str] = {
    "Main Gate": "Gate",
    "Administrative Building": "Admin",
    "Academic Building A": "Acad A",
    "Academic Building B": "Acad B",
    "Computer Science Department": "CS Dept",
    "Library": "Library",
    "Science Laboratory": "Sci Lab",
    "Cafeteria": "Cafeteria",
    "Auditorium": "Auditorium",
    "Student Dormitory": "Dormitory",
    "Playground": "Playground",
    "Parking Area": "Parking",
}

# Logical campus coordinates in meters (x, y) within an 880m x 620m campus grid.
# Using consistent meter coordinates ensures straight-line Euclidean distance
# is always <= actual path distance (guaranteed admissible heuristic for A*).
CAMPUS_COORDS: Dict[str, Tuple[int, int]] = {
    "Main Gate": (105, 515),
    "Parking Area": (110, 325),
    "Administrative Building": (270, 470),
    "Auditorium": (265, 255),
    "Playground": (435, 545),
    "Library": (445, 360),
    "Academic Building A": (445, 165),
    "Cafeteria": (625, 445),
    "Academic Building B": (635, 225),
    "Computer Science Department": (765, 115),
    "Science Laboratory": (775, 315),
    "Student Dormitory": (770, 515),
}

# Undirected walking paths: (building_a, building_b, distance_in_meters)
# Every edge weight is >= Euclidean distance between endpoints to preserve
# A* heuristic admissibility and triangle-inequality consistency.
CAMPUS_EDGES: List[Tuple[str, str, int]] = [
    ("Main Gate", "Parking Area", 215),
    ("Main Gate", "Administrative Building", 190),
    ("Main Gate", "Playground", 370),
    ("Parking Area", "Auditorium", 185),
    ("Parking Area", "Administrative Building", 235),
    ("Administrative Building", "Auditorium", 230),
    ("Administrative Building", "Library", 225),
    ("Administrative Building", "Playground", 200),
    ("Auditorium", "Academic Building A", 215),
    ("Auditorium", "Library", 225),
    ("Academic Building A", "Library", 210),
    ("Academic Building A", "Academic Building B", 215),
    ("Academic Building A", "Computer Science Department", 360),
    ("Library", "Academic Building B", 250),
    ("Library", "Cafeteria", 215),
    ("Library", "Playground", 205),
    ("Academic Building B", "Computer Science Department", 185),
    ("Academic Building B", "Science Laboratory", 180),
    ("Academic Building B", "Cafeteria", 240),
    ("Computer Science Department", "Science Laboratory", 215),
    ("Science Laboratory", "Cafeteria", 220),
    ("Science Laboratory", "Student Dormitory", 220),
    ("Cafeteria", "Playground", 235),
    ("Cafeteria", "Student Dormitory", 180),
    ("Playground", "Student Dormitory", 375),
]

# Decorative campus green quads & plaza areas (logical meter rectangles)
CAMPUS_ZONES: List[Dict[str, object]] = [
    {"name": "Central Academic Quad", "rect": (350, 220, 220, 170), "kind": "quad"},
    {"name": "Athletic Grounds", "rect": (340, 495, 190, 95), "kind": "field"},
    {"name": "North Tech Lawn", "rect": (540, 95, 255, 110), "kind": "quad"},
    {"name": "West Visitor Plaza", "rect": (70, 390, 145, 155), "kind": "plaza"},
]


def straight_line_distance(node_a: str, node_b: str) -> float:
    """Return Euclidean straight-line distance in meters between two nodes."""
    x1, y1 = CAMPUS_COORDS[node_a]
    x2, y2 = CAMPUS_COORDS[node_b]
    return math.hypot(x2 - x1, y2 - y1)


class CampusGraph:
    """
    Adjacency-list representation of the university campus walking network.
    """

    def __init__(self) -> None:
        self.nodes: List[str] = list(CAMPUS_LOCATIONS)
        self.coords: Dict[str, Tuple[int, int]] = dict(CAMPUS_COORDS)
        self.adjacency: Dict[str, List[Tuple[str, int]]] = {
            node: [] for node in self.nodes
        }
        self.edges: List[Tuple[str, str, int]] = []
        self._build_graph()

    def _build_graph(self) -> None:
        for u, v, distance in CAMPUS_EDGES:
            if u not in self.adjacency or v not in self.adjacency:
                raise ValueError(f"Unknown campus location in edge ({u}, {v})")
            straight = straight_line_distance(u, v)
            if distance < straight:
                raise ValueError(
                    f"Edge ({u}, {v}) distance {distance}m is shorter than "
                    f"Euclidean distance {straight:.2f}m, breaking A* admissibility."
                )
            self.adjacency[u].append((v, distance))
            self.adjacency[v].append((u, distance))
            self.edges.append((u, v, distance))

        # Sort neighbor lists alphabetically for deterministic traversal in BFS/DFS
        for node in self.adjacency:
            self.adjacency[node].sort(key=lambda item: item[0])

    def neighbors(self, node: str) -> List[Tuple[str, int]]:
        """Return sorted list of (neighbor, distance_m) pairs for a location."""
        return self.adjacency.get(node, [])

    def edge_distance(self, u: str, v: str) -> int:
        """Return direct path distance between u and v, or raise KeyError."""
        for nbr, dist in self.adjacency[u]:
            if nbr == v:
                return dist
        raise KeyError(f"No direct path between '{u}' and '{v}'")

    def path_distance(self, path: List[str]) -> int:
        """Compute total walking distance in meters along a node sequence."""
        if len(path) < 2:
            return 0
        return sum(self.edge_distance(path[i], path[i + 1]) for i in range(len(path) - 1))

    def is_connected(self) -> bool:
        """Verify all campus buildings are mutually reachable."""
        if not self.nodes:
            return True
        visited = set()
        stack = [self.nodes[0]]
        while stack:
            current = stack.pop()
            if current in visited:
                continue
            visited.add(current)
            for nbr, _ in self.adjacency[current]:
                if nbr not in visited:
                    stack.append(nbr)
        return len(visited) == len(self.nodes)
