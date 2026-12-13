# AI-Based Campus Navigation System

An interactive Python & Pygame application demonstrating and visualizing five classical Artificial Intelligence search algorithms on a virtual 12-building university campus graph.

## Implemented Algorithms
- **Breadth-First Search (BFS)** (`collections.deque`): Explores level-by-level to find the route with the fewest walking segments (edges).
- **Depth-First Search (DFS)**: Explores deeply along one branch before backtracking to find a valid path.
- **Dijkstra's Algorithm** (`heapq`): Relaxes edge weights to guarantee the minimum-distance path.
- **Uniform Cost Search (UCS)** (`heapq`): Expands partial paths ordered strictly by lowest cumulative path cost `g(n)`.
- **A* Search** (`heapq`): Minimizes `f(n) = g(n) + h(n)` using an admissible straight-line Euclidean distance heuristic.

## Installation & Setup (Windows / VS Code)

1. Open the `AI_Campus_Navigation` folder in VS Code.
2. Create and activate a virtual environment (recommended):
   ```bash
   python -m venv .venv
   .venv\Scripts\activate
   ```
3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
4. Run the application:
   ```bash
   python main.py
   ```
