"""
comparison.py
-------------
Runs all five search algorithms on the same (start, destination) pair,
computes structured comparison metrics, identifies shortest-distance vs
fewest-edges winners, and optionally renders a Matplotlib bar chart comparing
execution times and explored node counts.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

from algorithms import ALGORITHM_NAMES, SearchResult, run_algorithm
from campus_map import CampusGraph


@dataclass
class ComparisonSummary:
    """Aggregated benchmark across all five search algorithms."""

    start: str
    goal: str
    results: Dict[str, SearchResult]
    shortest_distance: Optional[float]
    shortest_distance_algorithms: List[str]
    fewest_edges: Optional[int]
    fewest_edges_algorithms: List[str]


def compare_all_algorithms(
    graph: CampusGraph, start: str, goal: str
) -> ComparisonSummary:
    """
    Execute BFS, DFS, Dijkstra, Uniform Cost Search, and A* for the same
    start and destination, and annotate shortest-distance vs fewest-edges results.
    """
    results: Dict[str, SearchResult] = {}
    for name in ALGORITHM_NAMES:
        results[name] = run_algorithm(graph, name, start, goal)

    successful = [res for res in results.values() if res.found]

    if not successful:
        return ComparisonSummary(
            start=start,
            goal=goal,
            results=results,
            shortest_distance=None,
            shortest_distance_algorithms=[],
            fewest_edges=None,
            fewest_edges_algorithms=[],
        )

    min_distance = min(res.total_distance for res in successful)
    min_edges = min(res.edge_count for res in successful)

    shortest_algs = [
        res.algorithm
        for res in successful
        if abs(res.total_distance - min_distance) < 1e-6
    ]
    fewest_edge_algs = [
        res.algorithm
        for res in successful
        if res.edge_count == min_edges
    ]

    return ComparisonSummary(
        start=start,
        goal=goal,
        results=results,
        shortest_distance=min_distance,
        shortest_distance_algorithms=shortest_algs,
        fewest_edges=min_edges,
        fewest_edges_algorithms=fewest_edge_algs,
    )


def show_matplotlib_chart(summary: ComparisonSummary) -> Tuple[bool, str]:
    """
    Display a side-by-side Matplotlib comparison chart for:
      1. Explored Nodes Count
      2. Execution Time (ms)
      3. Total Route Distance (m)

    Returns (success, status_message).
    """
    try:
        import matplotlib.pyplot as plt  # type: ignore
    except ImportError:
        return (
            False,
            "Matplotlib is not installed. Run 'pip install matplotlib' to view charts.",
        )

    labels = ["BFS", "DFS", "Dijkstra", "UCS", "A*"]
    keys = ["BFS", "DFS", "Dijkstra", "Uniform Cost Search", "A*"]

    distances = [
        summary.results[k].total_distance if summary.results[k].found else 0.0
        for k in keys
    ]
    explored_counts = [len(summary.results[k].explored_order) for k in keys]
    exec_times = [summary.results[k].execution_time_ms for k in keys]

    colors = ["#0284C7", "#64748B", "#059669", "#0D9488", "#2563EB"]

    fig, axes = plt.subplots(1, 3, figsize=(13.5, 4.6))
    fig.suptitle(
        f"AI Search Comparison: {summary.start}  ->  {summary.goal}",
        fontsize=13,
        fontweight="bold",
        y=0.98,
    )

    # Panel 1: Explored Nodes
    bars1 = axes[0].bar(labels, explored_counts, color=colors, width=0.58)
    axes[0].set_title("Explored Nodes (Count)", fontsize=10.5, fontweight="bold")
    axes[0].set_ylabel("Nodes Expanded")
    axes[0].grid(axis="y", linestyle="--", alpha=0.35)
    for bar, val in zip(bars1, explored_counts):
        axes[0].text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + 0.15,
            f"{val}",
            ha="center",
            va="bottom",
            fontsize=9,
        )

    # Panel 2: Execution Time
    bars2 = axes[1].bar(labels, exec_times, color=colors, width=0.58)
    axes[1].set_title("Execution Time (ms)", fontsize=10.5, fontweight="bold")
    axes[1].set_ylabel("Milliseconds")
    axes[1].grid(axis="y", linestyle="--", alpha=0.35)
    for bar, val in zip(bars2, exec_times):
        axes[1].text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + max(exec_times or [0.01]) * 0.02,
            f"{val:.3f}",
            ha="center",
            va="bottom",
            fontsize=8.5,
        )

    # Panel 3: Total Distance
    bars3 = axes[2].bar(labels, distances, color=colors, width=0.58)
    axes[2].set_title("Total Path Distance (m)", fontsize=10.5, fontweight="bold")
    axes[2].set_ylabel("Meters")
    axes[2].grid(axis="y", linestyle="--", alpha=0.35)
    for bar, val in zip(bars3, distances):
        axes[2].text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + max(distances or [1.0]) * 0.015,
            f"{int(round(val))}m",
            ha="center",
            va="bottom",
            fontsize=8.5,
        )

    plt.tight_layout(rect=[0, 0, 1, 0.93])
    plt.show(block=False)
    return True, "Matplotlib comparison chart opened."
