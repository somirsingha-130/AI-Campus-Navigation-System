import {
  buildAdjacencyList,
  CampusLocation,
  straightLineDistance,
} from "./campusData";

export type AlgorithmName =
  | "BFS"
  | "DFS"
  | "Dijkstra"
  | "Uniform Cost Search"
  | "A*";

export const ALGORITHM_NAMES: AlgorithmName[] = [
  "BFS",
  "DFS",
  "Dijkstra",
  "Uniform Cost Search",
  "A*",
];

export interface SearchResult {
  algorithm: AlgorithmName;
  found: boolean;
  path: CampusLocation[];
  totalDistance: number;
  edgeCount: number;
  exploredOrder: CampusLocation[];
  exploredEdges: Array<[CampusLocation, CampusLocation]>;
  frontierHistory: CampusLocation[][];
  executionTimeMs: number;
  errorMessage?: string;
}

export interface AlternativeRoute {
  path: CampusLocation[];
  totalDistance: number;
}

export interface ComparisonSummary {
  start: CampusLocation;
  goal: CampusLocation;
  results: Record<AlgorithmName, SearchResult>;
  shortestDistance: number | null;
  shortestDistanceAlgorithms: AlgorithmName[];
  fewestEdges: number | null;
  fewestEdgesAlgorithms: AlgorithmName[];
}

const ADJACENCY = buildAdjacencyList();

function pathDistance(path: CampusLocation[]): number {
  let total = 0;
  for (let i = 0; i < path.length - 1; i++) {
    const edge = ADJACENCY[path[i]].find((n) => n.node === path[i + 1]);
    if (edge) total += edge.distance;
  }
  return total;
}

function reconstructPath(
  parent: Partial<Record<CampusLocation, CampusLocation | null>>,
  goal: CampusLocation
): CampusLocation[] {
  const path: CampusLocation[] = [];
  let cur: CampusLocation | null | undefined = goal;
  while (cur) {
    path.push(cur);
    cur = parent[cur];
  }
  path.reverse();
  return path;
}

export function runBFS(start: CampusLocation, goal: CampusLocation): SearchResult {
  if (start === goal) {
    return {
      algorithm: "BFS",
      found: false,
      path: [],
      totalDistance: 0,
      edgeCount: 0,
      exploredOrder: [],
      exploredEdges: [],
      frontierHistory: [],
      executionTimeMs: 0,
      errorMessage: "Start location and destination cannot be the same.",
    };
  }

  const t0 = performance.now();
  const queue: CampusLocation[] = [start];
  const visited = new Set<CampusLocation>([start]);
  const parent: Partial<Record<CampusLocation, CampusLocation | null>> = {
    [start]: null,
  };
  const exploredOrder: CampusLocation[] = [];
  const exploredEdges: Array<[CampusLocation, CampusLocation]> = [];
  const frontierHistory: CampusLocation[][] = [];
  let found = false;

  while (queue.length > 0) {
    const current = queue.shift()!;
    exploredOrder.push(current);

    if (current === goal) {
      found = true;
      frontierHistory.push([...queue]);
      break;
    }

    for (const { node: neighbor } of ADJACENCY[current]) {
      if (!visited.has(neighbor)) {
        visited.add(neighbor);
        parent[neighbor] = current;
        queue.push(neighbor);
        exploredEdges.push([current, neighbor]);
      }
    }
    frontierHistory.push([...queue]);
  }

  const elapsed = performance.now() - t0;
  if (!found) {
    return {
      algorithm: "BFS",
      found: false,
      path: [],
      totalDistance: 0,
      edgeCount: 0,
      exploredOrder,
      exploredEdges,
      frontierHistory,
      executionTimeMs: elapsed,
      errorMessage: "Destination unreachable.",
    };
  }

  const path = reconstructPath(parent, goal);
  return {
    algorithm: "BFS",
    found: true,
    path,
    totalDistance: pathDistance(path),
    edgeCount: Math.max(0, path.length - 1),
    exploredOrder,
    exploredEdges,
    frontierHistory,
    executionTimeMs: elapsed,
  };
}

export function runDFS(start: CampusLocation, goal: CampusLocation): SearchResult {
  if (start === goal) {
    return {
      algorithm: "DFS",
      found: false,
      path: [],
      totalDistance: 0,
      edgeCount: 0,
      exploredOrder: [],
      exploredEdges: [],
      frontierHistory: [],
      executionTimeMs: 0,
      errorMessage: "Start location and destination cannot be the same.",
    };
  }

  const t0 = performance.now();
  const stack: Array<{ node: CampusLocation; from: CampusLocation | null }> = [
    { node: start, from: null },
  ];
  const visited = new Set<CampusLocation>();
  const parent: Partial<Record<CampusLocation, CampusLocation | null>> = {};
  const exploredOrder: CampusLocation[] = [];
  const exploredEdges: Array<[CampusLocation, CampusLocation]> = [];
  const frontierHistory: CampusLocation[][] = [];
  let found = false;

  while (stack.length > 0) {
    const { node: current, from } = stack.pop()!;
    if (visited.has(current)) continue;

    visited.add(current);
    parent[current] = from;
    exploredOrder.push(current);
    if (from) exploredEdges.push([from, current]);

    if (current === goal) {
      found = true;
      frontierHistory.push(
        stack.filter((i) => !visited.has(i.node)).map((i) => i.node)
      );
      break;
    }

    const neighbors = [...ADJACENCY[current]].reverse();
    for (const { node: neighbor } of neighbors) {
      if (!visited.has(neighbor)) {
        stack.push({ node: neighbor, from: current });
      }
    }
    frontierHistory.push(
      stack.filter((i) => !visited.has(i.node)).map((i) => i.node)
    );
  }

  const elapsed = performance.now() - t0;
  if (!found) {
    return {
      algorithm: "DFS",
      found: false,
      path: [],
      totalDistance: 0,
      edgeCount: 0,
      exploredOrder,
      exploredEdges,
      frontierHistory,
      executionTimeMs: elapsed,
      errorMessage: "Destination unreachable.",
    };
  }

  const path = reconstructPath(parent, goal);
  return {
    algorithm: "DFS",
    found: true,
    path,
    totalDistance: pathDistance(path),
    edgeCount: Math.max(0, path.length - 1),
    exploredOrder,
    exploredEdges,
    frontierHistory,
    executionTimeMs: elapsed,
  };
}

export function runDijkstra(start: CampusLocation, goal: CampusLocation): SearchResult {
  if (start === goal) {
    return {
      algorithm: "Dijkstra",
      found: false,
      path: [],
      totalDistance: 0,
      edgeCount: 0,
      exploredOrder: [],
      exploredEdges: [],
      frontierHistory: [],
      executionTimeMs: 0,
      errorMessage: "Start location and destination cannot be the same.",
    };
  }

  const t0 = performance.now();
  const dist: Partial<Record<CampusLocation, number>> = { [start]: 0 };
  const parent: Partial<Record<CampusLocation, CampusLocation | null>> = {
    [start]: null,
  };
  const settled = new Set<CampusLocation>();
  const pq: Array<{ d: number; order: number; node: CampusLocation }> = [
    { d: 0, order: 0, node: start },
  ];
  let counter = 0;

  const exploredOrder: CampusLocation[] = [];
  const exploredEdges: Array<[CampusLocation, CampusLocation]> = [];
  const frontierHistory: CampusLocation[][] = [];
  let found = false;

  while (pq.length > 0) {
    pq.sort((a, b) => a.d - b.d || a.order - b.order);
    const { d, node: current } = pq.shift()!;
    if (settled.has(current) || d > (dist[current] ?? Infinity)) continue;

    settled.add(current);
    exploredOrder.push(current);

    if (current === goal) {
      found = true;
      frontierHistory.push(
        pq.filter((i) => !settled.has(i.node)).map((i) => i.node)
      );
      break;
    }

    for (const { node: neighbor, distance } of ADJACENCY[current]) {
      if (settled.has(neighbor)) continue;
      const cand = d + distance;
      if (cand < (dist[neighbor] ?? Infinity)) {
        dist[neighbor] = cand;
        parent[neighbor] = current;
        counter += 1;
        pq.push({ d: cand, order: counter, node: neighbor });
        exploredEdges.push([current, neighbor]);
      }
    }
    frontierHistory.push(
      pq.filter((i) => !settled.has(i.node)).map((i) => i.node)
    );
  }

  const elapsed = performance.now() - t0;
  if (!found) {
    return {
      algorithm: "Dijkstra",
      found: false,
      path: [],
      totalDistance: 0,
      edgeCount: 0,
      exploredOrder,
      exploredEdges,
      frontierHistory,
      executionTimeMs: elapsed,
      errorMessage: "Destination unreachable.",
    };
  }

  const path = reconstructPath(parent, goal);
  return {
    algorithm: "Dijkstra",
    found: true,
    path,
    totalDistance: dist[goal] ?? 0,
    edgeCount: Math.max(0, path.length - 1),
    exploredOrder,
    exploredEdges,
    frontierHistory,
    executionTimeMs: elapsed,
  };
}

export function runUCS(start: CampusLocation, goal: CampusLocation): SearchResult {
  if (start === goal) {
    return {
      algorithm: "Uniform Cost Search",
      found: false,
      path: [],
      totalDistance: 0,
      edgeCount: 0,
      exploredOrder: [],
      exploredEdges: [],
      frontierHistory: [],
      executionTimeMs: 0,
      errorMessage: "Start location and destination cannot be the same.",
    };
  }

  const t0 = performance.now();
  let counter = 0;
  const frontier: Array<{
    g: number;
    order: number;
    node: CampusLocation;
    path: CampusLocation[];
  }> = [{ g: 0, order: 0, node: start, path: [start] }];
  const bestSeen: Partial<Record<CampusLocation, number>> = { [start]: 0 };
  const closed = new Set<CampusLocation>();

  const exploredOrder: CampusLocation[] = [];
  const exploredEdges: Array<[CampusLocation, CampusLocation]> = [];
  const frontierHistory: CampusLocation[][] = [];
  let winningPath: CampusLocation[] = [];
  let winningCost = 0;
  let found = false;

  while (frontier.length > 0) {
    frontier.sort((a, b) => a.g - b.g || a.order - b.order);
    const { g, node: current, path } = frontier.shift()!;
    if (closed.has(current)) continue;

    closed.add(current);
    exploredOrder.push(current);
    if (path.length >= 2) {
      exploredEdges.push([path[path.length - 2], path[path.length - 1]]);
    }

    if (current === goal) {
      winningPath = path;
      winningCost = g;
      found = true;
      frontierHistory.push(
        frontier.filter((i) => !closed.has(i.node)).map((i) => i.node)
      );
      break;
    }

    for (const { node: neighbor, distance } of ADJACENCY[current]) {
      if (closed.has(neighbor)) continue;
      const nextG = g + distance;
      if (nextG < (bestSeen[neighbor] ?? Infinity)) {
        bestSeen[neighbor] = nextG;
        counter += 1;
        frontier.push({
          g: nextG,
          order: counter,
          node: neighbor,
          path: [...path, neighbor],
        });
      }
    }
    frontierHistory.push(
      frontier.filter((i) => !closed.has(i.node)).map((i) => i.node)
    );
  }

  const elapsed = performance.now() - t0;
  if (!found) {
    return {
      algorithm: "Uniform Cost Search",
      found: false,
      path: [],
      totalDistance: 0,
      edgeCount: 0,
      exploredOrder,
      exploredEdges,
      frontierHistory,
      executionTimeMs: elapsed,
      errorMessage: "Destination unreachable.",
    };
  }

  return {
    algorithm: "Uniform Cost Search",
    found: true,
    path: winningPath,
    totalDistance: winningCost,
    edgeCount: Math.max(0, winningPath.length - 1),
    exploredOrder,
    exploredEdges,
    frontierHistory,
    executionTimeMs: elapsed,
  };
}

export function runAStar(start: CampusLocation, goal: CampusLocation): SearchResult {
  if (start === goal) {
    return {
      algorithm: "A*",
      found: false,
      path: [],
      totalDistance: 0,
      edgeCount: 0,
      exploredOrder: [],
      exploredEdges: [],
      frontierHistory: [],
      executionTimeMs: 0,
      errorMessage: "Start location and destination cannot be the same.",
    };
  }

  const t0 = performance.now();
  const gScore: Partial<Record<CampusLocation, number>> = { [start]: 0 };
  const parent: Partial<Record<CampusLocation, CampusLocation | null>> = {
    [start]: null,
  };
  const closed = new Set<CampusLocation>();
  const hStart = straightLineDistance(start, goal);
  let counter = 0;
  const openHeap: Array<{
    f: number;
    h: number;
    order: number;
    node: CampusLocation;
  }> = [{ f: hStart, h: hStart, order: 0, node: start }];

  const exploredOrder: CampusLocation[] = [];
  const exploredEdges: Array<[CampusLocation, CampusLocation]> = [];
  const frontierHistory: CampusLocation[][] = [];
  let found = false;

  while (openHeap.length > 0) {
    openHeap.sort((a, b) => a.f - b.f || a.h - b.h || a.order - b.order);
    const { node: current } = openHeap.shift()!;
    if (closed.has(current)) continue;

    closed.add(current);
    exploredOrder.push(current);

    if (current === goal) {
      found = true;
      frontierHistory.push(
        openHeap.filter((i) => !closed.has(i.node)).map((i) => i.node)
      );
      break;
    }

    for (const { node: neighbor, distance } of ADJACENCY[current]) {
      if (closed.has(neighbor)) continue;
      const tentativeG = (gScore[current] ?? Infinity) + distance;
      if (tentativeG < (gScore[neighbor] ?? Infinity)) {
        gScore[neighbor] = tentativeG;
        parent[neighbor] = current;
        const hN = straightLineDistance(neighbor, goal);
        counter += 1;
        openHeap.push({
          f: tentativeG + hN,
          h: hN,
          order: counter,
          node: neighbor,
        });
        exploredEdges.push([current, neighbor]);
      }
    }
    frontierHistory.push(
      openHeap.filter((i) => !closed.has(i.node)).map((i) => i.node)
    );
  }

  const elapsed = performance.now() - t0;
  if (!found) {
    return {
      algorithm: "A*",
      found: false,
      path: [],
      totalDistance: 0,
      edgeCount: 0,
      exploredOrder,
      exploredEdges,
      frontierHistory,
      executionTimeMs: elapsed,
      errorMessage: "Destination unreachable.",
    };
  }

  const path = reconstructPath(parent, goal);
  return {
    algorithm: "A*",
    found: true,
    path,
    totalDistance: gScore[goal] ?? 0,
    edgeCount: Math.max(0, path.length - 1),
    exploredOrder,
    exploredEdges,
    frontierHistory,
    executionTimeMs: elapsed,
  };
}

export function runAlgorithm(
  algorithm: AlgorithmName,
  start: CampusLocation,
  goal: CampusLocation
): SearchResult {
  switch (algorithm) {
    case "BFS":
      return runBFS(start, goal);
    case "DFS":
      return runDFS(start, goal);
    case "Dijkstra":
      return runDijkstra(start, goal);
    case "Uniform Cost Search":
      return runUCS(start, goal);
    case "A*":
      return runAStar(start, goal);
  }
}

export function findAlternativeRoutes(
  start: CampusLocation,
  goal: CampusLocation,
  primaryPath: CampusLocation[] = [],
  maxAlternatives = 4
): AlternativeRoute[] {
  if (start === goal) return [];

  const seen = new Set<string>();
  if (primaryPath.length > 0) seen.add(primaryPath.join("->"));

  const alternatives: AlternativeRoute[] = [];
  let counter = 0;
  const pq: Array<{
    cost: number;
    hops: number;
    order: number;
    node: CampusLocation;
    path: CampusLocation[];
  }> = [{ cost: 0, hops: 0, order: 0, node: start, path: [start] }];

  const visitBudget: Partial<Record<CampusLocation, number>> = {};
  const maxPopsPerNode = maxAlternatives + 6;

  while (pq.length > 0 && alternatives.length < maxAlternatives) {
    pq.sort((a, b) => a.cost - b.cost || a.hops - b.hops || a.order - b.order);
    const { cost, hops, node: current, path } = pq.shift()!;

    if (current === goal) {
      const sig = path.join("->");
      if (!seen.has(sig)) {
        seen.add(sig);
        alternatives.push({ path, totalDistance: cost });
      }
      continue;
    }

    const pops = visitBudget[current] ?? 0;
    if (pops >= maxPopsPerNode) continue;
    visitBudget[current] = pops + 1;

    const inPath = new Set(path);
    for (const { node: neighbor, distance } of ADJACENCY[current]) {
      if (inPath.has(neighbor)) continue;
      counter += 1;
      pq.push({
        cost: cost + distance,
        hops: hops + 1,
        order: counter,
        node: neighbor,
        path: [...path, neighbor],
      });
    }
  }

  return alternatives;
}

export function compareAllAlgorithms(
  start: CampusLocation,
  goal: CampusLocation
): ComparisonSummary {
  const results = {} as Record<AlgorithmName, SearchResult>;
  for (const alg of ALGORITHM_NAMES) {
    results[alg] = runAlgorithm(alg, start, goal);
  }

  const successful = Object.values(results).filter((r) => r.found);
  if (successful.length === 0) {
    return {
      start,
      goal,
      results,
      shortestDistance: null,
      shortestDistanceAlgorithms: [],
      fewestEdges: null,
      fewestEdgesAlgorithms: [],
    };
  }

  const minDistance = Math.min(...successful.map((r) => r.totalDistance));
  const minEdges = Math.min(...successful.map((r) => r.edgeCount));

  return {
    start,
    goal,
    results,
    shortestDistance: minDistance,
    shortestDistanceAlgorithms: successful
      .filter((r) => Math.abs(r.totalDistance - minDistance) < 1e-6)
      .map((r) => r.algorithm),
    fewestEdges: minEdges,
    fewestEdgesAlgorithms: successful
      .filter((r) => r.edgeCount === minEdges)
      .map((r) => r.algorithm),
  };
}
