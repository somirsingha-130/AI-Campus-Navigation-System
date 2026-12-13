"""
algorithms.py
-------------
Independent implementations of the five required AI search algorithms plus
alternative route discovery for the AI-Based Campus Navigation System:

1. Breadth-First Search (BFS)        - Fewest edges (unweighted level-order)
2. Depth-First Search (DFS)          - Deep exploration before backtracking
3. Dijkstra's Algorithm              - Shortest path via distance relaxation
4. Uniform Cost Search (UCS)         - Lowest accumulated path cost expansion
5. A* Search                         - Optimal path guided by admissible h(n)

Every algorithm records step-by-step exploration frames so the Pygame UI
can animate the search process smoothly without blocking user input.
"""

from __future__ import annotations

import heapq
import time
from collections import deque
from dataclasses import dataclass
from typing import Dict, List, Optional, Set, Tuple

from campus_map import CampusGraph, straight_line_distance


@dataclass
class SearchResult:
    """Standardized output returned by every pathfinding algorithm."""

    algorithm: str
    found: bool
    path: List[str]
    total_distance: float
    edge_count: int
    explored_order: List[str]
    explored_edges: List[Tuple[str, str]]
    frontier_history: List[Set[str]]
    execution_time_ms: float
    error_message: str = ""


def _validate_endpoints(graph: CampusGraph, start: str, goal: str) -> Optional[str]:
    if start not in graph.adjacency:
        return f"Invalid start location: '{start}'"
    if goal not in graph.adjacency:
        return f"Invalid destination: '{goal}'"
    if start == goal:
        return "Start location and destination cannot be the same."
    return None


def _reconstruct_path(parent: Dict[str, Optional[str]], goal: str) -> List[str]:
    path: List[str] = []
    current: Optional[str] = goal
    while current is not None:
        path.append(current)
        current = parent.get(current)
    path.reverse()
    return path


# ---------------------------------------------------------------------------
# 1. Breadth-First Search (BFS)
# ---------------------------------------------------------------------------
def bfs_search(graph: CampusGraph, start: str, goal: str) -> SearchResult:
    """
    Explore the campus graph level by level using a FIFO queue (collections.deque).
    Guarantees the path with the fewest walking segments (edges).
    """
    error = _validate_endpoints(graph, start, goal)
    if error:
        return SearchResult("BFS", False, [], 0.0, 0, [], [], [], 0.0, error)

    t0 = time.perf_counter()

    queue: deque[str] = deque([start])
    visited: Set[str] = {start}
    parent: Dict[str, Optional[str]] = {start: None}

    explored_order: List[str] = []
    explored_edges: List[Tuple[str, str]] = []
    frontier_history: List[Set[str]] = []

    found = False

    while queue:
        # Pop the oldest discovered node (FIFO) to maintain level-order search
        current = queue.popleft()
        explored_order.append(current)

        if current == goal:
            found = True
            frontier_history.append(set(queue))
            break

        for neighbor, _ in graph.neighbors(current):
            if neighbor not in visited:
                visited.add(neighbor)
                parent[neighbor] = current
                queue.append(neighbor)
                explored_edges.append((current, neighbor))

        frontier_history.append(set(queue))

    elapsed_ms = (time.perf_counter() - t0) * 1000.0

    if not found:
        return SearchResult(
            "BFS",
            False,
            [],
            0.0,
            0,
            explored_order,
            explored_edges,
            frontier_history,
            elapsed_ms,
            f"No route found from '{start}' to '{goal}'.",
        )

    path = _reconstruct_path(parent, goal)
    total_distance = float(graph.path_distance(path))
    return SearchResult(
        algorithm="BFS",
        found=True,
        path=path,
        total_distance=total_distance,
        edge_count=max(0, len(path) - 1),
        explored_order=explored_order,
        explored_edges=explored_edges,
        frontier_history=frontier_history,
        execution_time_ms=elapsed_ms,
    )


# ---------------------------------------------------------------------------
# 2. Depth-First Search (DFS)
# ---------------------------------------------------------------------------
def dfs_search(graph: CampusGraph, start: str, goal: str) -> SearchResult:
    """
    Explore one branch deeply before backtracking using an explicit LIFO stack.
    Finds a valid route without guaranteeing shortest distance or fewest edges.
    """
    error = _validate_endpoints(graph, start, goal)
    if error:
        return SearchResult("DFS", False, [], 0.0, 0, [], [], [], 0.0, error)

    t0 = time.perf_counter()

    # Stack stores (node, came_from)
    stack: List[Tuple[str, Optional[str]]] = [(start, None)]
    visited: Set[str] = set()
    parent: Dict[str, Optional[str]] = {}

    explored_order: List[str] = []
    explored_edges: List[Tuple[str, str]] = []
    frontier_history: List[Set[str]] = []

    found = False

    while stack:
        current, came_from = stack.pop()
        if current in visited:
            continue

        visited.add(current)
        parent[current] = came_from
        explored_order.append(current)
        if came_from is not None:
            explored_edges.append((came_from, current))

        if current == goal:
            found = True
            frontier_history.append({item[0] for item in stack if item[0] not in visited})
            break

        # Push neighbors in reverse alphabetical order so alphabetical neighbor
        # is popped first from the LIFO stack.
        for neighbor, _ in reversed(graph.neighbors(current)):
            if neighbor not in visited:
                stack.append((neighbor, current))

        frontier_history.append({item[0] for item in stack if item[0] not in visited})

    elapsed_ms = (time.perf_counter() - t0) * 1000.0

    if not found:
        return SearchResult(
            "DFS",
            False,
            [],
            0.0,
            0,
            explored_order,
            explored_edges,
            frontier_history,
            elapsed_ms,
            f"No route found from '{start}' to '{goal}'.",
        )

    path = _reconstruct_path(parent, goal)
    total_distance = float(graph.path_distance(path))
    return SearchResult(
        algorithm="DFS",
        found=True,
        path=path,
        total_distance=total_distance,
        edge_count=max(0, len(path) - 1),
        explored_order=explored_order,
        explored_edges=explored_edges,
        frontier_history=frontier_history,
        execution_time_ms=elapsed_ms,
    )


# ---------------------------------------------------------------------------
# 3. Dijkstra's Algorithm
# ---------------------------------------------------------------------------
def dijkstra_search(graph: CampusGraph, start: str, goal: str) -> SearchResult:
    """
    Find the minimum-distance path using edge-weight relaxation and a min-heap
    priority queue keyed by known shortest distance from start.
    """
    error = _validate_endpoints(graph, start, goal)
    if error:
        return SearchResult("Dijkstra", False, [], 0.0, 0, [], [], [], 0.0, error)

    t0 = time.perf_counter()

    distances: Dict[str, float] = {node: float("inf") for node in graph.nodes}
    distances[start] = 0.0
    parent: Dict[str, Optional[str]] = {start: None}
    settled: Set[str] = set()

    # Heap entries: (accumulated_distance, tie_breaker_counter, node)
    counter = 0
    priority_queue: List[Tuple[float, int, str]] = [(0.0, counter, start)]

    explored_order: List[str] = []
    explored_edges: List[Tuple[str, str]] = []
    frontier_history: List[Set[str]] = []

    found = False

    while priority_queue:
        current_dist, _, current = heapq.heappop(priority_queue)

        # Skip stale heap entries if a shorter path was already settled
        if current in settled or current_dist > distances[current]:
            continue

        settled.add(current)
        explored_order.append(current)

        if current == goal:
            found = True
            frontier_history.append({entry[2] for entry in priority_queue if entry[2] not in settled})
            break

        for neighbor, weight in graph.neighbors(current):
            if neighbor in settled:
                continue
            candidate_dist = current_dist + weight
            if candidate_dist < distances[neighbor]:
                distances[neighbor] = candidate_dist
                parent[neighbor] = current
                counter += 1
                heapq.heappush(priority_queue, (candidate_dist, counter, neighbor))
                explored_edges.append((current, neighbor))

        frontier_history.append({entry[2] for entry in priority_queue if entry[2] not in settled})

    elapsed_ms = (time.perf_counter() - t0) * 1000.0

    if not found:
        return SearchResult(
            "Dijkstra",
            False,
            [],
            0.0,
            0,
            explored_order,
            explored_edges,
            frontier_history,
            elapsed_ms,
            f"No route found from '{start}' to '{goal}'.",
        )

    path = _reconstruct_path(parent, goal)
    return SearchResult(
        algorithm="Dijkstra",
        found=True,
        path=path,
        total_distance=float(distances[goal]),
        edge_count=max(0, len(path) - 1),
        explored_order=explored_order,
        explored_edges=explored_edges,
        frontier_history=frontier_history,
        execution_time_ms=elapsed_ms,
    )


# ---------------------------------------------------------------------------
# 4. Uniform Cost Search (UCS)
# ---------------------------------------------------------------------------
def uniform_cost_search(graph: CampusGraph, start: str, goal: str) -> SearchResult:
    """
    Best-first search expanding complete partial paths ordered strictly by
    lowest cumulative path cost g(n) using heapq.
    Equivalent optimal cost to Dijkstra for positive weights, implemented
    independently via frontier path-cost expansion.
    """
    error = _validate_endpoints(graph, start, goal)
    if error:
        return SearchResult("Uniform Cost Search", False, [], 0.0, 0, [], [], [], 0.0, error)

    t0 = time.perf_counter()

    # Priority queue holds (path_cost_g, tie_breaker, current_node, path_list)
    counter = 0
    frontier: List[Tuple[float, int, str, List[str]]] = [(0.0, counter, start, [start])]
    best_cost_seen: Dict[str, float] = {start: 0.0}
    closed_set: Set[str] = set()

    explored_order: List[str] = []
    explored_edges: List[Tuple[str, str]] = []
    frontier_history: List[Set[str]] = []

    winning_path: List[str] = []
    winning_cost = 0.0
    found = False

    while frontier:
        g_cost, _, current, current_path = heapq.heappop(frontier)

        if current in closed_set:
            continue

        closed_set.add(current)
        explored_order.append(current)

        if len(current_path) >= 2:
            explored_edges.append((current_path[-2], current_path[-1]))

        # Goal test is performed upon expansion (pop), ensuring optimality in UCS
        if current == goal:
            winning_path = current_path
            winning_cost = g_cost
            found = True
            frontier_history.append({item[2] for item in frontier if item[2] not in closed_set})
            break

        for neighbor, step_cost in graph.neighbors(current):
            if neighbor in closed_set:
                continue
            new_cost = g_cost + step_cost
            if new_cost < best_cost_seen.get(neighbor, float("inf")):
                best_cost_seen[neighbor] = new_cost
                counter += 1
                heapq.heappush(
                    frontier,
                    (new_cost, counter, neighbor, current_path + [neighbor]),
                )

        frontier_history.append({item[2] for item in frontier if item[2] not in closed_set})

    elapsed_ms = (time.perf_counter() - t0) * 1000.0

    if not found:
        return SearchResult(
            "Uniform Cost Search",
            False,
            [],
            0.0,
            0,
            explored_order,
            explored_edges,
            frontier_history,
            elapsed_ms,
            f"No route found from '{start}' to '{goal}'.",
        )

    return SearchResult(
        algorithm="Uniform Cost Search",
        found=True,
        path=winning_path,
        total_distance=float(winning_cost),
        edge_count=max(0, len(winning_path) - 1),
        explored_order=explored_order,
        explored_edges=explored_edges,
        frontier_history=frontier_history,
        execution_time_ms=elapsed_ms,
    )


# ---------------------------------------------------------------------------
# 5. A* Search Algorithm
# ---------------------------------------------------------------------------
def a_star_search(graph: CampusGraph, start: str, goal: str) -> SearchResult:
    """
    Informed optimal search minimizing f(n) = g(n) + h(n), where:
      - g(n) is the exact accumulated walking distance from start to n.
      - h(n) is the straight-line Euclidean distance from n to goal.
    Because every campus edge weight >= Euclidean distance, h(n) is strictly
    admissible (never overestimates) and consistent.
    """
    error = _validate_endpoints(graph, start, goal)
    if error:
        return SearchResult("A*", False, [], 0.0, 0, [], [], [], 0.0, error)

    t0 = time.perf_counter()

    g_score: Dict[str, float] = {node: float("inf") for node in graph.nodes}
    g_score[start] = 0.0

    h_start = straight_line_distance(start, goal)
    parent: Dict[str, Optional[str]] = {start: None}
    closed_set: Set[str] = set()

    # Heap holds (f_score, h_score_tie_break, counter, node)
    counter = 0
    open_heap: List[Tuple[float, float, int, str]] = [(h_start, h_start, counter, start)]

    explored_order: List[str] = []
    explored_edges: List[Tuple[str, str]] = []
    frontier_history: List[Set[str]] = []

    found = False

    while open_heap:
        _, _, _, current = heapq.heappop(open_heap)

        if current in closed_set:
            continue

        closed_set.add(current)
        explored_order.append(current)

        if current == goal:
            found = True
            frontier_history.append({entry[3] for entry in open_heap if entry[3] not in closed_set})
            break

        for neighbor, weight in graph.neighbors(current):
            if neighbor in closed_set:
                continue

            tentative_g = g_score[current] + weight
            if tentative_g < g_score[neighbor]:
                g_score[neighbor] = tentative_g
                parent[neighbor] = current
                h_n = straight_line_distance(neighbor, goal)
                f_n = tentative_g + h_n
                counter += 1
                heapq.heappush(open_heap, (f_n, h_n, counter, neighbor))
                explored_edges.append((current, neighbor))

        frontier_history.append({entry[3] for entry in open_heap if entry[3] not in closed_set})

    elapsed_ms = (time.perf_counter() - t0) * 1000.0

    if not found:
        return SearchResult(
            "A*",
            False,
            [],
            0.0,
            0,
            explored_order,
            explored_edges,
            frontier_history,
            elapsed_ms,
            f"No route found from '{start}' to '{goal}'.",
        )

    path = _reconstruct_path(parent, goal)
    return SearchResult(
        algorithm="A*",
        found=True,
        path=path,
        total_distance=float(g_score[goal]),
        edge_count=max(0, len(path) - 1),
        explored_order=explored_order,
        explored_edges=explored_edges,
        frontier_history=frontier_history,
        execution_time_ms=elapsed_ms,
    )


# Registry mapping dropdown labels to algorithm functions
ALGORITHM_DISPATCH = {
    "BFS": bfs_search,
    "DFS": dfs_search,
    "Dijkstra": dijkstra_search,
    "Uniform Cost Search": uniform_cost_search,
    "A*": a_star_search,
}

ALGORITHM_NAMES: List[str] = [
    "BFS",
    "DFS",
    "Dijkstra",
    "Uniform Cost Search",
    "A*",
]


def run_algorithm(
    graph: CampusGraph, algorithm_name: str, start: str, goal: str
) -> SearchResult:
    """Execute one of the five supported search algorithms by name."""
    fn = ALGORITHM_DISPATCH.get(algorithm_name)
    if fn is None:
        return SearchResult(
            algorithm_name,
            False,
            [],
            0.0,
            0,
            [],
            [],
            [],
            0.0,
            f"Unknown algorithm selected: '{algorithm_name}'",
        )
    return fn(graph, start, goal)


# ---------------------------------------------------------------------------
# Alternative Routes Discovery (Distinct Simple Paths Ordered by Cost)
# ---------------------------------------------------------------------------
def find_alternative_routes(
    graph: CampusGraph,
    start: str,
    goal: str,
    primary_path: Optional[List[str]] = None,
    max_alternatives: int = 4,
) -> List[Tuple[List[str], float]]:
    """
    Find distinct, loop-free alternative routes between start and goal sorted
    by increasing walking distance, excluding duplicates and the primary route.

    Uses a priority-queue best-first simple-path enumerator (k-shortest loopless
    paths approach) capped safely for interactive responsiveness.
    """
    if _validate_endpoints(graph, start, goal) is not None:
        return []

    seen_signatures: Set[Tuple[str, ...]] = set()
    if primary_path:
        seen_signatures.add(tuple(primary_path))

    alternatives: List[Tuple[List[str], float]] = []
    # Heap items: (total_cost, hop_count, counter, current_node, path)
    counter = 0
    pq: List[Tuple[float, int, int, str, List[str]]] = [(0.0, 0, counter, start, [start])]

    # Track how many times each node has been popped to bound search cleanly
    node_visit_budget: Dict[str, int] = {}
    max_pops_per_node = max_alternatives + 6

    while pq and len(alternatives) < max_alternatives:
        cost, hops, _, current, path = heapq.heappop(pq)

        if current == goal:
            sig = tuple(path)
            if sig not in seen_signatures:
                seen_signatures.add(sig)
                alternatives.append((path, cost))
            continue

        pops = node_visit_budget.get(current, 0)
        if pops >= max_pops_per_node:
            continue
        node_visit_budget[current] = pops + 1

        in_path = set(path)
        for neighbor, weight in graph.neighbors(current):
            if neighbor in in_path:
                continue  # Enforce simple (cycle-free) paths
            counter += 1
            heapq.heappush(
                pq,
                (cost + weight, hops + 1, counter, neighbor, path + [neighbor]),
            )

    return alternatives
