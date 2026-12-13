import React, { useEffect, useMemo, useState } from "react";
import {
  ArrowLeftRight,
  BarChart3,
  Check,
  Copy,
  Download,
  FileCode2,
  Pause,
  Play,
  RotateCcw,
  Route,
  SkipForward,
  StepForward,
} from "lucide-react";
import {
  ALGORITHM_NAMES,
  AlgorithmName,
  AlternativeRoute,
  ComparisonSummary,
  SearchResult,
  compareAllAlgorithms,
  findAlternativeRoutes,
  runAlgorithm,
} from "./algorithms";
import {
  CAMPUS_COORDS,
  CAMPUS_EDGES,
  CAMPUS_LOCATIONS,
  CAMPUS_ZONES,
  CampusLocation,
  SHORT_LABELS,
} from "./campusData";
import { PYTHON_PROJECT_FILES } from "./pythonFiles";

type ViewSection = "simulator" | "charts" | "source" | "guide";

const ALGORITHM_DESCRIPTIONS: Array<{
  name: AlgorithmName;
  structure: string;
  optimality: string;
  summary: string;
}> = [
  {
    name: "BFS",
    structure: "FIFO Queue (collections.deque)",
    optimality: "Optimal for fewest edges (unweighted)",
    summary:
      "Explores neighboring campus buildings level by level outward from the start location. Because it ignores path distances in meters, it always discovers the path with the fewest walking segments rather than the shortest total distance.",
  },
  {
    name: "DFS",
    structure: "LIFO Stack",
    optimality: "Not optimal (finds a valid path)",
    summary:
      "Commits deeply down a single campus corridor before backtracking when it hits a dead end or already-visited building. Useful for demonstrating blind deep traversal and why uninformed depth exploration often yields longer detours.",
  },
  {
    name: "Dijkstra",
    structure: "Min-Heap Priority Queue (heapq)",
    optimality: "Optimal shortest distance",
    summary:
      "Maintains tentative shortest distances from the start building and relaxes outgoing walking paths in ascending order of accumulated meter cost. Guarantees the minimum-distance route across positive edge weights.",
  },
  {
    name: "Uniform Cost Search",
    structure: "Min-Heap Priority Queue (heapq)",
    optimality: "Optimal lowest path cost",
    summary:
      "Expands complete candidate paths ordered strictly by cumulative path cost g(n) and performs the goal test upon expansion. Produces the same optimal cost as Dijkstra while tracking frontier paths independently.",
  },
  {
    name: "A*",
    structure: "Min-Heap Priority Queue (heapq)",
    optimality: "Optimal & heuristic-guided",
    summary:
      "Evaluates f(n) = g(n) + h(n), combining actual walked distance g(n) with an admissible straight-line Euclidean distance heuristic h(n) to the destination. Reaches the optimal shortest route while expanding significantly fewer buildings.",
  },
];

export default function App() {
  const [activeView, setActiveView] = useState<ViewSection>("simulator");

  // Navigation inputs
  const [startLocation, setStartLocation] = useState<CampusLocation>("Main Gate");
  const [goalLocation, setGoalLocation] = useState<CampusLocation>(
    "Computer Science Department"
  );
  const [selectedAlgorithm, setSelectedAlgorithm] = useState<AlgorithmName>("A*");
  const [clickTargetMode, setClickTargetMode] = useState<"start" | "goal">("start");

  // Search & comparison results
  const [currentResult, setCurrentResult] = useState<SearchResult | null>(() =>
    runAlgorithm("A*", "Main Gate", "Computer Science Department")
  );
  const [alternatives, setAlternatives] = useState<AlternativeRoute[]>(() => {
    const initial = runAlgorithm("A*", "Main Gate", "Computer Science Department");
    return findAlternativeRoutes(
      "Main Gate",
      "Computer Science Department",
      initial.path,
      4
    );
  });
  const [selectedAltIndex, setSelectedAltIndex] = useState<number | null>(null);
  const [comparison, setComparison] = useState<ComparisonSummary | null>(() =>
    compareAllAlgorithms("Main Gate", "Computer Science Department")
  );

  // Status / validation banner
  const [statusMessage, setStatusMessage] = useState<string>(
    "Showing A* route from Main Gate to Computer Science Department. Click Find Route to replay."
  );
  const [statusKind, setStatusKind] = useState<"info" | "success" | "error">(
    "info"
  );

  // Non-blocking animation state
  const [stepIndex, setStepIndex] = useState<number>(() => {
    const initial = runAlgorithm("A*", "Main Gate", "Computer Science Department");
    return initial.exploredOrder.length;
  });
  const [isAnimating, setIsAnimating] = useState<boolean>(false);
  const [isPaused, setIsPaused] = useState<boolean>(false);
  const [speedMultiplier, setSpeedMultiplier] = useState<number>(1);
  const [hoveredNode, setHoveredNode] = useState<CampusLocation | null>(null);

  // Source viewer state
  const [selectedFile, setSelectedFile] = useState<string>(
    PYTHON_PROJECT_FILES[0].filename
  );
  const [copiedFile, setCopiedFile] = useState<string | null>(null);

  // Animation loop via interval (non-blocking, respects speed & pause)
  useEffect(() => {
    if (!isAnimating || isPaused || !currentResult || !currentResult.found) {
      return;
    }
    const maxSteps = currentResult.exploredOrder.length;
    if (stepIndex >= maxSteps) {
      setIsAnimating(false);
      return;
    }
    const intervalMs = Math.max(65, Math.round(420 / speedMultiplier));
    const timer = window.setInterval(() => {
      setStepIndex((prev) => {
        if (prev + 1 >= maxSteps) {
          setIsAnimating(false);
          return maxSteps;
        }
        return prev + 1;
      });
    }, intervalMs);

    return () => window.clearInterval(timer);
  }, [isAnimating, isPaused, currentResult, stepIndex, speedMultiplier]);

  function handleFindRoute(
    nextStart = startLocation,
    nextGoal = goalLocation,
    nextAlg = selectedAlgorithm
  ) {
    if (nextStart === nextGoal) {
      setStatusMessage(
        "Validation error: Start Location and Destination cannot be the same."
      );
      setStatusKind("error");
      return;
    }

    const result = runAlgorithm(nextAlg, nextStart, nextGoal);
    setCurrentResult(result);
    setSelectedAltIndex(null);

    if (!result.found) {
      setAlternatives([]);
      setIsAnimating(false);
      setStepIndex(0);
      setStatusMessage(result.errorMessage || "Destination unreachable.");
      setStatusKind("error");
      return;
    }

    const alts = findAlternativeRoutes(nextStart, nextGoal, result.path, 4);
    setAlternatives(alts);
    setStepIndex(1);
    setIsPaused(false);
    setIsAnimating(true);
    setStatusMessage(
      `${result.algorithm} found a ${Math.round(result.totalDistance)} m route (${result.edgeCount} edges, ${result.exploredOrder.length} explored).`
    );
    setStatusKind("success");
  }

  function handleCompareAll() {
    if (startLocation === goalLocation) {
      setStatusMessage(
        "Validation error: Select two different locations before comparing algorithms."
      );
      setStatusKind("error");
      return;
    }

    const summary = compareAllAlgorithms(startLocation, goalLocation);
    setComparison(summary);

    const active = summary.results[selectedAlgorithm];
    setCurrentResult(active);
    setSelectedAltIndex(null);
    if (active.found) {
      setAlternatives(
        findAlternativeRoutes(startLocation, goalLocation, active.path, 4)
      );
      setStepIndex(1);
      setIsPaused(false);
      setIsAnimating(true);
    }

    setStatusMessage(
      `Compared all 5 algorithms. Shortest distance: ${summary.shortestDistance} m (${summary.shortestDistanceAlgorithms.join(", ")}). Fewest edges: ${summary.fewestEdges} (${summary.fewestEdgesAlgorithms.join(", ")}).`
    );
    setStatusKind("info");
  }

  function handleReset() {
    const defStart: CampusLocation = "Main Gate";
    const defGoal: CampusLocation = "Computer Science Department";
    const defAlg: AlgorithmName = "A*";
    setStartLocation(defStart);
    setGoalLocation(defGoal);
    setSelectedAlgorithm(defAlg);
    setCurrentResult(null);
    setAlternatives([]);
    setSelectedAltIndex(null);
    setComparison(null);
    setIsAnimating(false);
    setIsPaused(false);
    setStepIndex(0);
    setStatusMessage("Reset complete. Select Start, Destination, and Algorithm.");
    setStatusKind("info");
  }

  function handleSwapLocations() {
    const prevStart = startLocation;
    const prevGoal = goalLocation;
    setStartLocation(prevGoal);
    setGoalLocation(prevStart);
    setStatusMessage(`Swapped endpoints: ${prevGoal} to ${prevStart}.`);
    setStatusKind("info");
  }

  function handleNodeClick(loc: CampusLocation) {
    if (clickTargetMode === "start") {
      if (loc === goalLocation) {
        setStatusMessage("Start Location cannot be the same as Destination.");
        setStatusKind("error");
        return;
      }
      setStartLocation(loc);
      setStatusMessage(`Start Location set to ${loc}.`);
      setStatusKind("info");
    } else {
      if (loc === startLocation) {
        setStatusMessage("Destination cannot be the same as Start Location.");
        setStatusKind("error");
        return;
      }
      setGoalLocation(loc);
      setStatusMessage(`Destination set to ${loc}.`);
      setStatusKind("info");
    }
  }

  // Derive visible explored/frontier/final sets for the SVG map
  const mapVisualState = useMemo(() => {
    const exploredSet = new Set<CampusLocation>();
    const frontierSet = new Set<CampusLocation>();
    const exploredEdgeKeys = new Set<string>();
    let finalPath: CampusLocation[] = [];
    const showingAlternative =
      selectedAltIndex !== null && alternatives[selectedAltIndex] !== undefined;

    if (showingAlternative) {
      finalPath = alternatives[selectedAltIndex!].path;
      if (currentResult) {
        currentResult.exploredOrder.forEach((n) => exploredSet.add(n));
      }
    } else if (currentResult && currentResult.found) {
      const clampedStep = Math.min(stepIndex, currentResult.exploredOrder.length);
      for (let i = 0; i < clampedStep; i++) {
        exploredSet.add(currentResult.exploredOrder[i]);
      }
      if (clampedStep > 0 && clampedStep <= currentResult.frontierHistory.length) {
        for (const fNode of currentResult.frontierHistory[clampedStep - 1]) {
          frontierSet.add(fNode);
        }
      }
      for (const [u, v] of currentResult.exploredEdges) {
        if (exploredSet.has(u)) {
          exploredEdgeKeys.add(`${u}--${v}`);
          exploredEdgeKeys.add(`${v}--${u}`);
        }
      }
      if (clampedStep >= currentResult.exploredOrder.length) {
        finalPath = currentResult.path;
      }
    }

    const finalEdgeKeys = new Set<string>();
    for (let i = 0; i < finalPath.length - 1; i++) {
      finalEdgeKeys.add(`${finalPath[i]}--${finalPath[i + 1]}`);
      finalEdgeKeys.add(`${finalPath[i + 1]}--${finalPath[i]}`);
    }
    const finalNodeSet = new Set<CampusLocation>(finalPath);

    return {
      exploredSet,
      frontierSet,
      exploredEdgeKeys,
      finalPath,
      finalEdgeKeys,
      finalNodeSet,
      showingAlternative,
    };
  }, [currentResult, stepIndex, selectedAltIndex, alternatives]);

  const activeRouteSummary = useMemo(() => {
    if (selectedAltIndex !== null && alternatives[selectedAltIndex]) {
      const alt = alternatives[selectedAltIndex];
      return {
        label: `Alternative #${selectedAltIndex + 1}`,
        distance: `${Math.round(alt.totalDistance)} m`,
        edges: `${Math.max(0, alt.path.length - 1)}`,
        explored: currentResult ? `${currentResult.exploredOrder.length} / 12` : "--",
        time: currentResult ? `${currentResult.executionTimeMs.toFixed(3)} ms` : "--",
        path: alt.path,
      };
    }
    if (currentResult && currentResult.found) {
      return {
        label: currentResult.algorithm,
        distance: `${Math.round(currentResult.totalDistance)} m`,
        edges: `${currentResult.edgeCount}`,
        explored: `${currentResult.exploredOrder.length} / 12`,
        time: `${currentResult.executionTimeMs.toFixed(3)} ms`,
        path: currentResult.path,
      };
    }
    return {
      label: selectedAlgorithm,
      distance: "--",
      edges: "--",
      explored: "--",
      time: "--",
      path: [] as CampusLocation[],
    };
  }, [selectedAltIndex, alternatives, currentResult, selectedAlgorithm]);

  const activePythonFile =
    PYTHON_PROJECT_FILES.find((f) => f.filename === selectedFile) ??
    PYTHON_PROJECT_FILES[0];

  function copyFileContent(filename: string, content: string) {
    navigator.clipboard.writeText(content).then(() => {
      setCopiedFile(filename);
      window.setTimeout(() => setCopiedFile(null), 1800);
    });
  }

  function downloadFile(filename: string, content: string) {
    const blob = new Blob([content], { type: "text/plain;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = filename;
    a.click();
    URL.revokeObjectURL(url);
  }

  return (
    <div className="min-h-screen bg-[#F8FAFC] text-[#0F172A] flex flex-col">
      {/* Strict 3-Zone Top Bar Contract */}
      <header className="bg-white border-b border-slate-200 px-6 h-16 flex items-center justify-between gap-8 shrink-0">
        <button
          type="button"
          onClick={() => setActiveView("simulator")}
          className="text-lg font-bold tracking-tight text-slate-900 whitespace-nowrap shrink-0 cursor-pointer"
        >
          Campus Navigation AI
        </button>

        <nav className="flex items-center gap-6 text-sm font-medium text-slate-600">
          {(
            [
              ["simulator", "Interactive Map"],
              ["charts", "Comparison Charts"],
              ["source", "Python Project"],
              ["guide", "Algorithm Guide"],
            ] as Array<[ViewSection, string]>
          ).map(([id, label]) => (
            <button
              key={id}
              type="button"
              onClick={() => setActiveView(id)}
              className={`py-1 transition-colors whitespace-nowrap shrink-0 cursor-pointer border-b-2 ${
                activeView === id
                  ? "text-sky-700 border-sky-600 font-semibold"
                  : "text-slate-600 border-transparent hover:text-slate-900"
              }`}
            >
              {label}
            </button>
          ))}
        </nav>

        <div className="shrink-0">
          <button
            type="button"
            onClick={() => {
              setActiveView("simulator");
              handleCompareAll();
            }}
            className="px-4 py-2 text-xs font-semibold text-white bg-sky-600 rounded-lg hover:bg-sky-700 transition-colors whitespace-nowrap shrink-0 cursor-pointer"
          >
            Compare All 5
          </button>
        </div>
      </header>

      {/* Main Content */}
      <main className="flex-1 max-w-[1440px] w-full mx-auto px-4 sm:px-6 py-5">
        {activeView === "simulator" && (
          <div className="grid grid-cols-1 xl:grid-cols-12 gap-5 items-start">
            {/* Left Zone: Interactive Campus Map Stage */}
            <section className="xl:col-span-7 bg-white border border-slate-200 rounded-xl p-4">
              <div className="flex flex-wrap items-center justify-between gap-3 pb-3 border-b border-slate-100">
                <div>
                  <h1 className="text-base font-bold text-slate-900">
                    Virtual University Campus Map
                  </h1>
                  <p className="text-xs text-slate-500 mt-0.5">
                    12 buildings · {CAMPUS_EDGES.length} walking paths · Admissible Euclidean meter coordinates
                  </p>
                </div>

                {/* Click-to-select map node mode */}
                <div className="flex items-center gap-1 p-1 bg-slate-100 rounded-lg">
                  <button
                    type="button"
                    onClick={() => setClickTargetMode("start")}
                    className={`px-3 py-1.5 text-xs font-medium rounded-md transition-colors whitespace-nowrap shrink-0 cursor-pointer ${
                      clickTargetMode === "start"
                        ? "bg-white text-emerald-700 shadow-sm"
                        : "text-slate-600 hover:text-slate-900"
                    }`}
                  >
                    Map Click: Set Start
                  </button>
                  <button
                    type="button"
                    onClick={() => setClickTargetMode("goal")}
                    className={`px-3 py-1.5 text-xs font-medium rounded-md transition-colors whitespace-nowrap shrink-0 cursor-pointer ${
                      clickTargetMode === "goal"
                        ? "bg-white text-red-700 shadow-sm"
                        : "text-slate-600 hover:text-slate-900"
                    }`}
                  >
                    Map Click: Set Destination
                  </button>
                </div>
              </div>

              {/* SVG Interactive Campus Graph */}
              <div className="mt-3 rounded-lg border border-slate-200 bg-[#F8FAFC] overflow-hidden">
                <svg
                  viewBox="0 0 880 620"
                  className="w-full h-auto block select-none"
                  role="img"
                  aria-label="Interactive university campus map graph"
                >
                  <defs>
                    <pattern
                      id="campusGrid"
                      width="40"
                      height="40"
                      patternUnits="userSpaceOnUse"
                    >
                      <path
                        d="M 40 0 L 0 0 0 40"
                        fill="none"
                        stroke="#E9EFF6"
                        strokeWidth="1"
                      />
                    </pattern>
                  </defs>

                  <rect width="880" height="620" fill="url(#campusGrid)" />

                  {/* Landscaped Campus Zones */}
                  {CAMPUS_ZONES.map((zone) => {
                    const fill =
                      zone.kind === "quad"
                        ? "#E8F4EC"
                        : zone.kind === "field"
                          ? "#E2F2E8"
                          : "#EEF2F7";
                    return (
                      <g key={zone.name}>
                        <rect
                          x={zone.x}
                          y={zone.y}
                          width={zone.w}
                          height={zone.h}
                          rx={14}
                          fill={fill}
                          stroke="#C9DEC9"
                          strokeWidth={1}
                        />
                        <text
                          x={zone.x + 12}
                          y={zone.y + 20}
                          fontSize="11"
                          fontWeight="500"
                          fill="#5F7E6B"
                        >
                          {zone.name}
                        </text>
                      </g>
                    );
                  })}

                  {/* Walking Paths (Edges) */}
                  {CAMPUS_EDGES.map(({ u, v, distance }) => {
                    const p1 = CAMPUS_COORDS[u];
                    const p2 = CAMPUS_COORDS[v];
                    const key = `${u}--${v}`;
                    const isFinal = mapVisualState.finalEdgeKeys.has(key);
                    const isExplored = mapVisualState.exploredEdgeKeys.has(key);

                    const strokeColor = isFinal
                      ? mapVisualState.showingAlternative
                        ? "#4F46E5"
                        : "#0284C7"
                      : isExplored
                        ? "#F59E0B"
                        : "#CBD5E1";

                    return (
                      <g key={key}>
                        {isFinal && (
                          <line
                            x1={p1.x}
                            y1={p1.y}
                            x2={p2.x}
                            y2={p2.y}
                            stroke={
                              mapVisualState.showingAlternative
                                ? "#C7D2FE"
                                : "#BAE6FD"
                            }
                            strokeWidth={12}
                            strokeLinecap="round"
                          />
                        )}
                        <line
                          x1={p1.x}
                          y1={p1.y}
                          x2={p2.x}
                          y2={p2.y}
                          stroke={strokeColor}
                          strokeWidth={isFinal ? 5 : isExplored ? 3 : 2}
                          strokeLinecap="round"
                        />
                      </g>
                    );
                  })}

                  {/* Directional Arrows along Final Path */}
                  {mapVisualState.finalPath.map((node, idx) => {
                    if (idx === mapVisualState.finalPath.length - 1) return null;
                    const p1 = CAMPUS_COORDS[node];
                    const p2 = CAMPUS_COORDS[mapVisualState.finalPath[idx + 1]];
                    const dx = p2.x - p1.x;
                    const dy = p2.y - p1.y;
                    const len = Math.hypot(dx, dy);
                    if (len < 30) return null;
                    const ux = dx / len;
                    const uy = dy / len;
                    const ax = p1.x + ux * (len * 0.72);
                    const ay = p1.y + uy * (len * 0.72);
                    const size = 8;
                    const tip = `${ax + ux * size},${ay + uy * size}`;
                    const left = `${ax - ux * size * 0.6 - uy * size * 0.6},${ay - uy * size * 0.6 + ux * size * 0.6}`;
                    const right = `${ax - ux * size * 0.6 + uy * size * 0.6},${ay - uy * size * 0.6 - ux * size * 0.6}`;
                    return (
                      <polygon
                        key={`arrow-${node}-${idx}`}
                        points={`${tip} ${left} ${right}`}
                        fill={
                          mapVisualState.showingAlternative ? "#4F46E5" : "#0284C7"
                        }
                      />
                    );
                  })}

                  {/* Edge Distance Labels */}
                  {CAMPUS_EDGES.map(({ u, v, distance }) => {
                    const p1 = CAMPUS_COORDS[u];
                    const p2 = CAMPUS_COORDS[v];
                    const mx = (p1.x + p2.x) / 2;
                    const my = (p1.y + p2.y) / 2;
                    const isFinal = mapVisualState.finalEdgeKeys.has(`${u}--${v}`);

                    return (
                      <g key={`lbl-${u}-${v}`}>
                        <rect
                          x={mx - 19}
                          y={my - 9}
                          width={38}
                          height={18}
                          rx={4}
                          fill={
                            isFinal
                              ? mapVisualState.showingAlternative
                                ? "#4F46E5"
                                : "#0284C7"
                              : "#FFFFFF"
                          }
                          stroke={isFinal ? "none" : "#CBD5E1"}
                          strokeWidth={1}
                        />
                        <text
                          x={mx}
                          y={my + 3.5}
                          textAnchor="middle"
                          fontSize="10"
                          fontWeight="600"
                          fontFamily="IBM Plex Mono, monospace"
                          fill={isFinal ? "#FFFFFF" : "#475569"}
                        >
                          {distance}m
                        </text>
                      </g>
                    );
                  })}

                  {/* Campus Building Nodes */}
                  {CAMPUS_LOCATIONS.map((name) => {
                    const pos = CAMPUS_COORDS[name];
                    const isStart = name === startLocation;
                    const isGoal = name === goalLocation;
                    const isFinal = mapVisualState.finalNodeSet.has(name);
                    const isExplored = mapVisualState.exploredSet.has(name);
                    const isFrontier = mapVisualState.frontierSet.has(name);
                    const isHovered = hoveredNode === name;

                    let fill = "#334155";
                    let radius = 13;
                    if (isStart) {
                      fill = "#059669";
                      radius = 16;
                    } else if (isGoal) {
                      fill = "#DC2626";
                      radius = 16;
                    } else if (isFinal) {
                      fill = mapVisualState.showingAlternative
                        ? "#4F46E5"
                        : "#0284C7";
                      radius = 15;
                    } else if (isExplored) {
                      fill = "#D97706";
                      radius = 14;
                    } else if (isFrontier) {
                      fill = "#0EA5E9";
                      radius = 14;
                    }

                    const innerTag = isStart
                      ? "S"
                      : isGoal
                        ? "D"
                        : isFinal
                          ? String(mapVisualState.finalPath.indexOf(name) + 1)
                          : "";

                    const labelAbove = pos.y > 170;
                    const labelY = labelAbove ? pos.y - radius - 14 : pos.y + radius + 16;
                    const approxWidth = Math.max(66, name.length * 6.4 + 14);
                    const clampedX = Math.max(
                      approxWidth / 2 + 8,
                      Math.min(880 - approxWidth / 2 - 8, pos.x)
                    );

                    return (
                      <g
                        key={name}
                        className="cursor-pointer"
                        onMouseEnter={() => setHoveredNode(name)}
                        onMouseLeave={() => setHoveredNode(null)}
                        onClick={() => handleNodeClick(name)}
                      >
                        {(isHovered || isStart || isGoal || isFinal) && (
                          <circle
                            cx={pos.x}
                            cy={pos.y}
                            r={radius + 6}
                            fill={isHovered ? "#BAE6FD" : "#E2E8F0"}
                            opacity={0.75}
                          />
                        )}
                        <circle
                          cx={pos.x}
                          cy={pos.y}
                          r={radius + 2}
                          fill="#FFFFFF"
                        />
                        <circle cx={pos.x} cy={pos.y} r={radius} fill={fill} />
                        {innerTag && (
                          <text
                            x={pos.x}
                            y={pos.y + 4}
                            textAnchor="middle"
                            fontSize="11"
                            fontWeight="700"
                            fill="#FFFFFF"
                          >
                            {innerTag}
                          </text>
                        )}
                        <rect
                          x={clampedX - approxWidth / 2}
                          y={labelY - 11}
                          width={approxWidth}
                          height={20}
                          rx={4}
                          fill="#FFFFFF"
                          stroke="#CBD5E1"
                          strokeWidth={1}
                        />
                        <text
                          x={clampedX}
                          y={labelY + 2.5}
                          textAnchor="middle"
                          fontSize="10.5"
                          fontWeight="600"
                          fill="#0F172A"
                        >
                          {name}
                        </text>
                      </g>
                    );
                  })}
                </svg>
              </div>

              {/* Color-Coded Legend */}
              <div className="mt-3 pt-3 border-t border-slate-100 flex flex-wrap items-center gap-x-5 gap-y-2 text-xs text-slate-600">
                <span className="font-semibold text-slate-900">Legend:</span>
                <span className="inline-flex items-center gap-1.5">
                  <span className="w-3 h-3 rounded-full bg-slate-700 inline-block" />
                  Normal Location
                </span>
                <span className="inline-flex items-center gap-1.5">
                  <span className="w-3 h-3 rounded-full bg-emerald-600 inline-block" />
                  Start Location
                </span>
                <span className="inline-flex items-center gap-1.5">
                  <span className="w-3 h-3 rounded-full bg-red-600 inline-block" />
                  Destination
                </span>
                <span className="inline-flex items-center gap-1.5">
                  <span className="w-3 h-3 rounded-full bg-sky-500 inline-block" />
                  Frontier
                </span>
                <span className="inline-flex items-center gap-1.5">
                  <span className="w-3 h-3 rounded-full bg-amber-600 inline-block" />
                  Explored Node
                </span>
                <span className="inline-flex items-center gap-1.5">
                  <span className="w-4 h-1 bg-sky-600 inline-block rounded" />
                  Final Route
                </span>
                <span className="inline-flex items-center gap-1.5">
                  <span className="w-4 h-1 bg-indigo-600 inline-block rounded" />
                  Alternative Route
                </span>
                <span className="inline-flex items-center gap-1.5">
                  <span className="w-4 h-1 bg-slate-300 inline-block rounded" />
                  Walking Path
                </span>
              </div>
            </section>

            {/* Right Zone: Control Deck, Route Info, Alternatives & Comparison */}
            <aside className="xl:col-span-5 flex flex-col gap-4">
              {/* 1. Location & Algorithm Controls */}
              <div className="bg-white border border-slate-200 rounded-xl p-4">
                <h2 className="text-sm font-bold text-slate-900 mb-3">
                  Route & Algorithm Selection
                </h2>

                <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                  <div>
                    <label
                      htmlFor="start-select"
                      className="block text-xs font-medium text-slate-600 mb-1"
                    >
                      Start Location
                    </label>
                    <select
                      id="start-select"
                      value={startLocation}
                      onChange={(e) => {
                        const val = e.target.value as CampusLocation;
                        if (val === goalLocation) {
                          setStatusMessage(
                            "Validation error: Start Location cannot match Destination."
                          );
                          setStatusKind("error");
                          return;
                        }
                        setStartLocation(val);
                        setStatusMessage(`Start Location changed to ${val}.`);
                        setStatusKind("info");
                      }}
                      className="w-full h-10 px-3 text-sm bg-white border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-sky-500"
                    >
                      {CAMPUS_LOCATIONS.map((loc) => (
                        <option key={loc} value={loc}>
                          {loc}
                        </option>
                      ))}
                    </select>
                  </div>

                  <div>
                    <label
                      htmlFor="goal-select"
                      className="block text-xs font-medium text-slate-600 mb-1"
                    >
                      Destination
                    </label>
                    <select
                      id="goal-select"
                      value={goalLocation}
                      onChange={(e) => {
                        const val = e.target.value as CampusLocation;
                        if (val === startLocation) {
                          setStatusMessage(
                            "Validation error: Destination cannot match Start Location."
                          );
                          setStatusKind("error");
                          return;
                        }
                        setGoalLocation(val);
                        setStatusMessage(`Destination changed to ${val}.`);
                        setStatusKind("info");
                      }}
                      className="w-full h-10 px-3 text-sm bg-white border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-sky-500"
                    >
                      {CAMPUS_LOCATIONS.map((loc) => (
                        <option key={loc} value={loc}>
                          {loc}
                        </option>
                      ))}
                    </select>
                  </div>
                </div>

                <div className="mt-3 flex items-end gap-2">
                  <div className="flex-1">
                    <label
                      htmlFor="alg-select"
                      className="block text-xs font-medium text-slate-600 mb-1"
                    >
                      AI Search Algorithm
                    </label>
                    <select
                      id="alg-select"
                      value={selectedAlgorithm}
                      onChange={(e) => {
                        const alg = e.target.value as AlgorithmName;
                        setSelectedAlgorithm(alg);
                        setStatusMessage(`Algorithm set to ${alg}.`);
                        setStatusKind("info");
                      }}
                      className="w-full h-10 px-3 text-sm bg-white border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-sky-500"
                    >
                      {ALGORITHM_NAMES.map((alg) => (
                        <option key={alg} value={alg}>
                          {alg}
                        </option>
                      ))}
                    </select>
                  </div>

                  <button
                    type="button"
                    onClick={handleSwapLocations}
                    title="Swap Start and Destination"
                    className="h-10 px-3 text-xs font-medium text-slate-700 bg-slate-50 border border-slate-300 rounded-lg hover:bg-slate-100 transition-colors inline-flex items-center gap-1.5 whitespace-nowrap shrink-0 cursor-pointer"
                  >
                    <ArrowLeftRight className="w-3.5 h-3.5" />
                    Swap
                  </button>
                </div>

                <div className="mt-3 flex flex-wrap items-center gap-2">
                  <button
                    type="button"
                    onClick={() => handleFindRoute()}
                    className="flex-1 h-10 px-4 text-sm font-semibold text-white bg-sky-600 rounded-lg hover:bg-sky-700 transition-colors inline-flex items-center justify-center gap-1.5 whitespace-nowrap shrink-0 cursor-pointer"
                  >
                    <Route className="w-4 h-4" />
                    Find Route
                  </button>
                  <button
                    type="button"
                    onClick={handleCompareAll}
                    className="h-10 px-4 text-sm font-medium text-slate-800 bg-white border border-slate-300 rounded-lg hover:bg-slate-50 transition-colors whitespace-nowrap shrink-0 cursor-pointer"
                  >
                    Compare All 5
                  </button>
                  <button
                    type="button"
                    onClick={handleReset}
                    className="h-10 px-3.5 text-sm font-medium text-slate-700 bg-slate-100 rounded-lg hover:bg-slate-200 transition-colors inline-flex items-center gap-1.5 whitespace-nowrap shrink-0 cursor-pointer"
                  >
                    <RotateCcw className="w-3.5 h-3.5" />
                    Reset
                  </button>
                </div>

                <div
                  role="status"
                  className={`mt-3 px-3 py-2 rounded-lg text-xs font-medium ${
                    statusKind === "error"
                      ? "bg-red-50 text-red-800 border border-red-200"
                      : statusKind === "success"
                        ? "bg-emerald-50 text-emerald-800 border border-emerald-200"
                        : "bg-sky-50 text-sky-800 border border-sky-200"
                  }`}
                >
                  {statusMessage}
                </div>
              </div>

              {/* 2. Animation Playback & Route Information */}
              <div className="bg-white border border-slate-200 rounded-xl p-4">
                <div className="flex flex-wrap items-center justify-between gap-2 pb-3 border-b border-slate-100">
                  <h2 className="text-sm font-bold text-slate-900">
                    Route Information
                  </h2>

                  {/* Speed & Playback Controls */}
                  <div className="flex items-center gap-1.5">
                    <span className="text-xs text-slate-500 mr-1">Speed:</span>
                    <div className="flex items-center gap-0.5 p-0.5 bg-slate-100 rounded-md">
                      {[0.5, 1, 2, 4].map((spd) => (
                        <button
                          key={spd}
                          type="button"
                          onClick={() => setSpeedMultiplier(spd)}
                          className={`px-2 py-1 text-xs font-medium rounded transition-colors tabular-nums cursor-pointer ${
                            speedMultiplier === spd
                              ? "bg-sky-600 text-white"
                              : "text-slate-600 hover:text-slate-900"
                          }`}
                        >
                          {spd}x
                        </button>
                      ))}
                    </div>

                    <button
                      type="button"
                      disabled={!currentResult?.found}
                      onClick={() => {
                        if (!currentResult?.found) return;
                        if (
                          !isAnimating &&
                          stepIndex >= currentResult.exploredOrder.length
                        ) {
                          setStepIndex(1);
                          setIsPaused(false);
                          setIsAnimating(true);
                        } else if (!isAnimating) {
                          setIsPaused(false);
                          setIsAnimating(true);
                        } else {
                          setIsPaused((p) => !p);
                        }
                      }}
                      title={isAnimating && !isPaused ? "Pause" : "Play"}
                      className="p-1.5 text-slate-700 bg-slate-100 rounded-md hover:bg-slate-200 disabled:opacity-40 cursor-pointer"
                    >
                      {isAnimating && !isPaused ? (
                        <Pause className="w-3.5 h-3.5" />
                      ) : (
                        <Play className="w-3.5 h-3.5" />
                      )}
                    </button>

                    <button
                      type="button"
                      disabled={
                        !currentResult?.found ||
                        stepIndex >= (currentResult?.exploredOrder.length ?? 0)
                      }
                      onClick={() => {
                        if (!currentResult) return;
                        setIsPaused(true);
                        setIsAnimating(true);
                        setStepIndex((s) =>
                          Math.min(currentResult.exploredOrder.length, s + 1)
                        );
                      }}
                      title="Step Forward"
                      className="p-1.5 text-slate-700 bg-slate-100 rounded-md hover:bg-slate-200 disabled:opacity-40 cursor-pointer"
                    >
                      <StepForward className="w-3.5 h-3.5" />
                    </button>

                    <button
                      type="button"
                      disabled={
                        !currentResult?.found ||
                        stepIndex >= (currentResult?.exploredOrder.length ?? 0)
                      }
                      onClick={() => {
                        if (!currentResult) return;
                        setStepIndex(currentResult.exploredOrder.length);
                        setIsAnimating(false);
                        setIsPaused(false);
                      }}
                      title="Skip to Final Route"
                      className="p-1.5 text-slate-700 bg-slate-100 rounded-md hover:bg-slate-200 disabled:opacity-40 cursor-pointer"
                    >
                      <SkipForward className="w-3.5 h-3.5" />
                    </button>
                  </div>
                </div>

                <div className="grid grid-cols-2 sm:grid-cols-4 gap-2.5 mt-3">
                  <div className="bg-slate-50 border border-slate-200 rounded-lg p-2.5">
                    <div className="text-[11px] text-slate-500">Algorithm</div>
                    <div className="text-xs font-semibold text-slate-900 mt-1 truncate">
                      {activeRouteSummary.label}
                    </div>
                  </div>
                  <div className="bg-slate-50 border border-slate-200 rounded-lg p-2.5">
                    <div className="text-[11px] text-slate-500">Total Distance</div>
                    <div className="text-sm font-semibold font-mono tabular-nums text-slate-900 mt-0.5">
                      {activeRouteSummary.distance}
                    </div>
                  </div>
                  <div className="bg-slate-50 border border-slate-200 rounded-lg p-2.5">
                    <div className="text-[11px] text-slate-500">Explored Nodes</div>
                    <div className="text-sm font-semibold font-mono tabular-nums text-slate-900 mt-0.5">
                      {activeRouteSummary.explored}
                    </div>
                  </div>
                  <div className="bg-slate-50 border border-slate-200 rounded-lg p-2.5">
                    <div className="text-[11px] text-slate-500">Execution Time</div>
                    <div className="text-sm font-semibold font-mono tabular-nums text-slate-900 mt-0.5">
                      {activeRouteSummary.time}
                    </div>
                  </div>
                </div>

                <div className="mt-3 text-xs text-slate-600">
                  <span className="font-semibold text-slate-800">
                    Path Sequence ({activeRouteSummary.edges} edges):{" "}
                  </span>
                  {activeRouteSummary.path.length > 0 ? (
                    <span className="text-slate-800">
                      {activeRouteSummary.path.join(" -> ")}
                    </span>
                  ) : (
                    <span className="text-slate-400">
                      Click Find Route to compute and animate the path.
                    </span>
                  )}
                </div>
              </div>

              {/* 3. Alternative Routes */}
              <div className="bg-white border border-slate-200 rounded-xl p-4">
                <div className="flex items-center justify-between gap-2 mb-2.5">
                  <h2 className="text-sm font-bold text-slate-900">
                    Alternative Routes
                  </h2>
                  {selectedAltIndex !== null && (
                    <button
                      type="button"
                      onClick={() => {
                        setSelectedAltIndex(null);
                        setStatusMessage("Switched back to primary algorithm route.");
                        setStatusKind("info");
                      }}
                      className="text-xs font-medium text-sky-700 hover:underline cursor-pointer"
                    >
                      Show Primary Route
                    </button>
                  )}
                </div>

                {alternatives.length === 0 ? (
                  <p className="text-xs text-slate-500">
                    Distinct non-duplicate alternative routes will appear here once a route is computed.
                  </p>
                ) : (
                  <div className="space-y-1.5">
                    {alternatives.map((alt, idx) => {
                      const isSelected = selectedAltIndex === idx;
                      return (
                        <button
                          key={alt.path.join("-")}
                          type="button"
                          onClick={() => {
                            setSelectedAltIndex(idx);
                            setStatusMessage(
                              `Highlighting Alternative Route #${idx + 1} (${Math.round(alt.totalDistance)} m).`
                            );
                            setStatusKind("info");
                          }}
                          className={`w-full text-left px-3 py-2 rounded-lg border text-xs transition-colors flex items-center justify-between gap-3 cursor-pointer ${
                            isSelected
                              ? "bg-indigo-50 border-indigo-400 text-indigo-950"
                              : "bg-slate-50 border-slate-200 text-slate-700 hover:bg-slate-100"
                          }`}
                        >
                          <span className="truncate">
                            <span className="font-semibold">Alt {idx + 1}: </span>
                            {alt.path.map((n) => SHORT_LABELS[n]).join(" -> ")}
                          </span>
                          <span className="font-mono tabular-nums font-semibold shrink-0">
                            {Math.round(alt.totalDistance)}m · {alt.path.length - 1} edges
                          </span>
                        </button>
                      );
                    })}
                  </div>
                )}
              </div>

              {/* 4. Performance Comparison Table */}
              <div className="bg-white border border-slate-200 rounded-xl p-4">
                <div className="flex items-center justify-between gap-2 mb-3">
                  <h2 className="text-sm font-bold text-slate-900">
                    Performance Comparison
                  </h2>
                  <button
                    type="button"
                    onClick={() => setActiveView("charts")}
                    className="text-xs font-medium text-sky-700 hover:underline inline-flex items-center gap-1 cursor-pointer"
                  >
                    <BarChart3 className="w-3.5 h-3.5" />
                    View Bar Charts
                  </button>
                </div>

                {!comparison ? (
                  <p className="text-xs text-slate-500">
                    Click Compare All 5 to benchmark BFS, DFS, Dijkstra, Uniform Cost Search, and A*.
                  </p>
                ) : (
                  <>
                    <div className="overflow-x-auto">
                      <table className="w-full text-xs text-left border-collapse">
                        <thead>
                          <tr className="border-b border-slate-200 text-slate-500">
                            <th className="py-2 pr-2 font-semibold">Algorithm</th>
                            <th className="py-2 px-2 font-semibold text-right">
                              Distance
                            </th>
                            <th className="py-2 px-2 font-semibold text-right">
                              Edges
                            </th>
                            <th className="py-2 px-2 font-semibold text-right">
                              Explored
                            </th>
                            <th className="py-2 px-2 font-semibold text-right">
                              Time
                            </th>
                            <th className="py-2 pl-2 font-semibold">Result</th>
                          </tr>
                        </thead>
                        <tbody className="divide-y divide-slate-100">
                          {ALGORITHM_NAMES.map((alg) => {
                            const res = comparison.results[alg];
                            const isShortest =
                              comparison.shortestDistanceAlgorithms.includes(alg);
                            const isFewest =
                              comparison.fewestEdgesAlgorithms.includes(alg);

                            const notes: string[] = [];
                            if (isShortest) notes.push("Shortest");
                            if (isFewest) notes.push("Fewest Edges");

                            return (
                              <tr key={alg} className="hover:bg-slate-50">
                                <td className="py-2 pr-2 font-semibold text-slate-900 whitespace-nowrap">
                                  {alg === "Uniform Cost Search" ? "UCS" : alg}
                                </td>
                                <td className="py-2 px-2 text-right font-mono tabular-nums text-slate-800">
                                  {res.found ? `${Math.round(res.totalDistance)}m` : "N/A"}
                                </td>
                                <td className="py-2 px-2 text-right font-mono tabular-nums text-slate-700">
                                  {res.found ? res.edgeCount : "-"}
                                </td>
                                <td className="py-2 px-2 text-right font-mono tabular-nums text-slate-800">
                                  {res.exploredOrder.length}
                                </td>
                                <td className="py-2 px-2 text-right font-mono tabular-nums text-slate-600">
                                  {res.executionTimeMs.toFixed(3)}ms
                                </td>
                                <td className="py-2 pl-2 whitespace-nowrap">
                                  {notes.length > 0 ? (
                                    <span
                                      className={`font-medium ${
                                        isShortest ? "text-emerald-700" : "text-sky-700"
                                      }`}
                                    >
                                      {notes.join(" / ")}
                                    </span>
                                  ) : (
                                    <span className="text-slate-400">--</span>
                                  )}
                                </td>
                              </tr>
                            );
                          })}
                        </tbody>
                      </table>
                    </div>
                    <div className="mt-2.5 pt-2.5 border-t border-slate-100 text-xs text-slate-600 flex flex-wrap gap-x-4 gap-y-1">
                      <span>
                        Shortest Distance:{" "}
                        <strong className="text-emerald-700 font-mono tabular-nums">
                          {comparison.shortestDistance}m
                        </strong>{" "}
                        ({comparison.shortestDistanceAlgorithms.join(", ")})
                      </span>
                      <span>
                        Fewest Edges:{" "}
                        <strong className="text-sky-700 font-mono tabular-nums">
                          {comparison.fewestEdges} edges
                        </strong>{" "}
                        ({comparison.fewestEdgesAlgorithms.join(", ")})
                      </span>
                    </div>
                  </>
                )}
              </div>
            </aside>
          </div>
        )}

        {/* Comparison Charts View (Web counterpart of Matplotlib comparison) */}
        {activeView === "charts" && (
          <section className="bg-white border border-slate-200 rounded-xl p-6">
            <div className="flex flex-wrap items-center justify-between gap-4 pb-4 border-b border-slate-200">
              <div>
                <h1 className="text-lg font-bold text-slate-900">
                  Algorithm Performance Comparison Charts
                </h1>
                <p className="text-sm text-slate-500 mt-0.5">
                  Comparing {startLocation} to {goalLocation} across all five AI search algorithms
                </p>
              </div>
              <button
                type="button"
                onClick={handleCompareAll}
                className="px-4 py-2 text-xs font-semibold text-white bg-sky-600 rounded-lg hover:bg-sky-700 transition-colors cursor-pointer"
              >
                Re-run Benchmark
              </button>
            </div>

            {comparison ? (
              <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 mt-6">
                <ComparisonBarPanel
                  title="Explored Nodes (Count)"
                  subtitle="Lower indicates stronger heuristic guidance"
                  unit="nodes"
                  rows={ALGORITHM_NAMES.map((alg) => ({
                    label: alg === "Uniform Cost Search" ? "UCS" : alg,
                    value: comparison.results[alg].exploredOrder.length,
                    color: alg === "A*" ? "#0284C7" : "#475569",
                  }))}
                  decimals={0}
                />
                <ComparisonBarPanel
                  title="Total Route Distance (Meters)"
                  subtitle="Shortest vs Fewest-Edges behavior"
                  unit="m"
                  rows={ALGORITHM_NAMES.map((alg) => ({
                    label: alg === "Uniform Cost Search" ? "UCS" : alg,
                    value: Math.round(comparison.results[alg].totalDistance),
                    color: comparison.shortestDistanceAlgorithms.includes(alg)
                      ? "#059669"
                      : "#D97706",
                  }))}
                  decimals={0}
                />
                <ComparisonBarPanel
                  title="Execution Time (Milliseconds)"
                  subtitle="Measured per-run traversal latency"
                  unit="ms"
                  rows={ALGORITHM_NAMES.map((alg) => ({
                    label: alg === "Uniform Cost Search" ? "UCS" : alg,
                    value: comparison.results[alg].executionTimeMs,
                    color: "#0EA5E9",
                  }))}
                  decimals={3}
                />
              </div>
            ) : (
              <p className="text-sm text-slate-500 py-10 text-center">
                No comparison data yet. Click Re-run Benchmark to generate charts.
              </p>
            )}
          </section>
        )}

        {/* Python Source Code Explorer */}
        {activeView === "source" && (
          <section className="bg-white border border-slate-200 rounded-xl overflow-hidden">
            <div className="px-6 py-4 border-b border-slate-200 flex flex-wrap items-center justify-between gap-4">
              <div>
                <h1 className="text-lg font-bold text-slate-900">
                  Python & Pygame Source Project
                </h1>
                <p className="text-xs text-slate-500 mt-0.5">
                  Complete modular source files ready to run locally in Windows / VS Code via{" "}
                  <code className="font-mono text-slate-800">python main.py</code>
                </p>
              </div>
              <div className="flex items-center gap-2">
                <button
                  type="button"
                  onClick={() =>
                    copyFileContent(
                      activePythonFile.filename,
                      activePythonFile.content
                    )
                  }
                  className="px-3.5 py-2 text-xs font-medium text-slate-700 bg-slate-100 rounded-lg hover:bg-slate-200 transition-colors inline-flex items-center gap-1.5 cursor-pointer"
                >
                  {copiedFile === activePythonFile.filename ? (
                    <>
                      <Check className="w-3.5 h-3.5 text-emerald-600" />
                      Copied
                    </>
                  ) : (
                    <>
                      <Copy className="w-3.5 h-3.5" />
                      Copy File
                    </>
                  )}
                </button>
                <button
                  type="button"
                  onClick={() =>
                    downloadFile(activePythonFile.filename, activePythonFile.content)
                  }
                  className="px-3.5 py-2 text-xs font-semibold text-white bg-sky-600 rounded-lg hover:bg-sky-700 transition-colors inline-flex items-center gap-1.5 cursor-pointer"
                >
                  <Download className="w-3.5 h-3.5" />
                  Download {activePythonFile.filename}
                </button>
              </div>
            </div>

            <div className="grid grid-cols-1 lg:grid-cols-12 min-h-[600px]">
              <div className="lg:col-span-3 border-r border-slate-200 bg-slate-50 p-3 space-y-1">
                {PYTHON_PROJECT_FILES.map((file) => {
                  const active = file.filename === activePythonFile.filename;
                  return (
                    <button
                      key={file.filename}
                      type="button"
                      onClick={() => setSelectedFile(file.filename)}
                      className={`w-full text-left px-3 py-2.5 rounded-lg transition-colors cursor-pointer ${
                        active
                          ? "bg-white border border-slate-200 text-sky-700 shadow-xs"
                          : "text-slate-700 hover:bg-slate-100"
                      }`}
                    >
                      <div className="flex items-center gap-2 text-xs font-semibold font-mono">
                        <FileCode2 className="w-3.5 h-3.5 shrink-0" />
                        {file.filename}
                      </div>
                      <div className="text-[11px] text-slate-500 mt-0.5 leading-snug">
                        {file.role}
                      </div>
                    </button>
                  );
                })}
              </div>

              <div className="lg:col-span-9 bg-[#0F172A] text-slate-100 p-4 overflow-auto max-h-[680px]">
                <div className="text-xs font-mono text-slate-400 pb-2 mb-3 border-b border-slate-800">
                  {activePythonFile.path}
                </div>
                <pre className="text-xs font-mono leading-relaxed whitespace-pre">
                  {activePythonFile.content}
                </pre>
              </div>
            </div>
          </section>
        )}

        {/* Algorithm Study Guide */}
        {activeView === "guide" && (
          <section className="space-y-4">
            <div className="bg-white border border-slate-200 rounded-xl p-6">
              <h1 className="text-lg font-bold text-slate-900">
                How Each AI Search Algorithm Works in This Project
              </h1>
              <p className="text-sm text-slate-600 mt-1 max-w-3xl">
                Every building in the campus network is stored in an adjacency list with real walking distances in meters. Coordinates are scaled in meters so straight-line Euclidean distance never exceeds true walking path cost, keeping A* strictly admissible.
              </p>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
              {ALGORITHM_DESCRIPTIONS.map((alg) => (
                <div
                  key={alg.name}
                  className="bg-white border border-slate-200 rounded-xl p-5 flex flex-col justify-between"
                >
                  <div>
                    <h2 className="text-base font-bold text-slate-900">
                      {alg.name}
                    </h2>
                    <div className="text-xs text-slate-500 mt-1">
                      {alg.structure} · {alg.optimality}
                    </div>
                    <p className="text-sm text-slate-600 mt-3 leading-relaxed">
                      {alg.summary}
                    </p>
                  </div>
                </div>
              ))}
            </div>
          </section>
        )}
      </main>
    </div>
  );
}

function ComparisonBarPanel({
  title,
  subtitle,
  unit,
  rows,
  decimals,
}: {
  title: string;
  subtitle: string;
  unit: string;
  rows: Array<{ label: string; value: number; color: string }>;
  decimals: number;
}) {
  const maxVal = Math.max(...rows.map((r) => r.value), 0.0001);

  return (
    <div className="border border-slate-200 rounded-xl p-4 bg-slate-50">
      <h3 className="text-sm font-bold text-slate-900">{title}</h3>
      <p className="text-xs text-slate-500 mt-0.5 mb-4">{subtitle}</p>
      <div className="space-y-3">
        {rows.map((row) => {
          const pct = Math.max(6, (row.value / maxVal) * 100);
          return (
            <div key={row.label}>
              <div className="flex items-center justify-between text-xs mb-1">
                <span className="font-semibold text-slate-800">{row.label}</span>
                <span className="font-mono tabular-nums text-slate-700">
                  {row.value.toFixed(decimals)} {unit}
                </span>
              </div>
              <div className="w-full h-3 bg-white border border-slate-200 rounded-full overflow-hidden">
                <div
                  className="h-full rounded-full transition-all duration-300"
                  style={{ width: `${pct}%`, backgroundColor: row.color }}
                />
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
