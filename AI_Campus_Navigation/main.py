"""
main.py
-------
Entry point for the AI-Based Campus Navigation System.
Initializes Pygame, connects the campus graph, AI search algorithms,
performance comparison engine, and interactive visualization loop.
"""

from __future__ import annotations

import sys

import pygame

from algorithms import find_alternative_routes, run_algorithm
from campus_map import CampusGraph
from comparison import compare_all_algorithms, show_matplotlib_chart
from visualization import AppState, CampusVisualizer


def execute_find_route(graph: CampusGraph, state: AppState) -> None:
    """Validate selections, run the selected algorithm, and start animation."""
    if state.start_location == state.goal_location:
        state.status_message = (
            "Validation error: Start Location and Destination cannot be the same."
        )
        state.status_kind = "error"
        return

    result = run_algorithm(
        graph, state.selected_algorithm, state.start_location, state.goal_location
    )
    state.current_result = result
    state.selected_alt_index = None

    if not result.found:
        state.alternative_routes = []
        state.animation.reset()
        state.status_message = result.error_message or "Destination is unreachable."
        state.status_kind = "error"
        return

    # Discover distinct alternative routes for the same endpoints
    state.alternative_routes = find_alternative_routes(
        graph,
        state.start_location,
        state.goal_location,
        primary_path=result.path,
        max_alternatives=4,
    )

    # Start non-blocking step-by-step search animation
    state.animation.active = True
    state.animation.paused = False
    state.animation.completed = False
    state.animation.step_index = 1
    state.animation.elapsed_accumulator = 0.0

    state.status_message = (
        f"{result.algorithm} found route: {int(round(result.total_distance))}m "
        f"({result.edge_count} edges, {len(result.explored_order)} explored)."
    )
    state.status_kind = "success"


def execute_compare_all(graph: CampusGraph, state: AppState) -> None:
    """Run all five AI search algorithms and populate the comparison table."""
    if state.start_location == state.goal_location:
        state.status_message = (
            "Validation error: Select two different locations before comparing."
        )
        state.status_kind = "error"
        return

    summary = compare_all_algorithms(
        graph, state.start_location, state.goal_location
    )
    state.comparison_summary = summary

    # Also show the currently selected algorithm's animated route if not already active
    active_res = summary.results.get(state.selected_algorithm)
    if active_res and active_res.found:
        state.current_result = active_res
        state.selected_alt_index = None
        state.alternative_routes = find_alternative_routes(
            graph,
            state.start_location,
            state.goal_location,
            primary_path=active_res.path,
            max_alternatives=4,
        )
        state.animation.active = True
        state.animation.paused = False
        state.animation.completed = False
        state.animation.step_index = 1
        state.animation.elapsed_accumulator = 0.0

    shortest_txt = (
        f"{int(round(summary.shortest_distance))}m"
        if summary.shortest_distance is not None
        else "N/A"
    )
    state.status_message = (
        f"Compared all 5 algorithms. Shortest: {shortest_txt} "
        f"({', '.join(summary.shortest_distance_algorithms)})."
    )
    state.status_kind = "info"


def reset_application(state: AppState, ui: CampusVisualizer) -> None:
    """Restore defaults and clear active route, animation, and comparison data."""
    state.start_location = "Main Gate"
    state.goal_location = "Computer Science Department"
    state.selected_algorithm = "A*"
    ui.dd_start.selected = state.start_location
    ui.dd_goal.selected = state.goal_location
    ui.dd_algorithm.selected = state.selected_algorithm

    state.current_result = None
    state.comparison_summary = None
    state.alternative_routes = []
    state.selected_alt_index = None
    state.animation.reset()
    state.status_message = "Reset complete. Choose Start, Destination, and Algorithm."
    state.status_kind = "info"


def main() -> None:
    pygame.init()
    pygame.display.set_caption("AI-Based Campus Navigation System")

    width, height = 1400, 860
    screen = pygame.display.set_mode((width, height))
    clock = pygame.time.Clock()

    graph = CampusGraph()
    if not graph.is_connected():
        raise RuntimeError("Campus graph must be connected.")

    ui = CampusVisualizer(width, height)
    state = AppState()

    running = True
    while running:
        dt = clock.tick(60) / 1000.0
        mouse_pos = pygame.mouse.get_pos()
        state.hovered_node = ui.hit_test_node(graph, mouse_pos)

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
                continue

            # Process open dropdowns first so clicks on an open menu don't pass through
            dropdowns = [ui.dd_start, ui.dd_goal, ui.dd_algorithm]
            consumed_by_open_menu = False
            for dd in dropdowns:
                if dd.is_open:
                    chosen = dd.handle_event(event)
                    if chosen is not None:
                        _sync_dropdown_selection(dd, chosen, ui, state)
                    consumed_by_open_menu = True
                    break

            if consumed_by_open_menu:
                continue

            # Otherwise check if user clicked a closed dropdown box
            opened_now = False
            for dd in dropdowns:
                prev_open = dd.is_open
                chosen = dd.handle_event(event)
                if dd.is_open != prev_open or chosen is not None:
                    for other in dropdowns:
                        if other is not dd:
                            other.is_open = False
                    opened_now = True
                    break
            if opened_now:
                continue

            # Primary Action Buttons
            if ui.btn_find.is_clicked(event):
                execute_find_route(graph, state)
            elif ui.btn_compare.is_clicked(event):
                execute_compare_all(graph, state)
            elif ui.btn_reset.is_clicked(event):
                reset_application(state, ui)
            elif ui.btn_swap.is_clicked(event):
                state.start_location, state.goal_location = (
                    state.goal_location,
                    state.start_location,
                )
                ui.dd_start.selected = state.start_location
                ui.dd_goal.selected = state.goal_location
                state.status_message = (
                    f"Swapped endpoints: {state.start_location} -> {state.goal_location}."
                )
                state.status_kind = "info"
            elif ui.btn_pause.is_clicked(event):
                state.animation.paused = not state.animation.paused
            elif ui.btn_skip.is_clicked(event):
                if state.current_result:
                    state.animation.step_index = len(state.current_result.explored_order)
                    state.animation.completed = True
                    state.animation.paused = False
            elif ui.btn_back_primary.is_clicked(event):
                state.selected_alt_index = None
                state.status_message = "Switched back to primary route."
                state.status_kind = "info"
            elif ui.btn_chart.is_clicked(event) and state.comparison_summary:
                ok, msg = show_matplotlib_chart(state.comparison_summary)
                state.status_message = msg
                state.status_kind = "info" if ok else "warn"

            # Speed multiplier buttons
            for spd, btn in ui.speed_buttons:
                if btn.is_clicked(event):
                    state.animation.speed_multiplier = spd

            # Alternative route selection
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                for idx, rect in ui.alt_row_rects:
                    if rect.collidepoint(event.pos):
                        state.selected_alt_index = idx
                        _, dist = state.alternative_routes[idx]
                        state.status_message = (
                            f"Highlighting Alternative Route #{idx + 1} ({int(round(dist))}m)."
                        )
                        state.status_kind = "info"
                        break

            # Direct map node clicks (Left click = Start, Right click = Destination)
            if event.type == pygame.MOUSEBUTTONDOWN and ui.map_rect.collidepoint(event.pos):
                clicked_node = ui.hit_test_node(graph, event.pos)
                if clicked_node:
                    if event.button == 1:
                        if clicked_node == state.goal_location:
                            state.status_message = (
                                "Start Location cannot match Destination."
                            )
                            state.status_kind = "warn"
                        else:
                            state.start_location = clicked_node
                            ui.dd_start.selected = clicked_node
                            state.status_message = f"Start set to '{clicked_node}'."
                            state.status_kind = "info"
                    elif event.button == 3:
                        if clicked_node == state.start_location:
                            state.status_message = (
                                "Destination cannot match Start Location."
                            )
                            state.status_kind = "warn"
                        else:
                            state.goal_location = clicked_node
                            ui.dd_goal.selected = clicked_node
                            state.status_message = f"Destination set to '{clicked_node}'."
                            state.status_kind = "info"

        # Non-blocking frame-timed animation update
        if (
            state.animation.active
            and not state.animation.paused
            and not state.animation.completed
            and state.current_result is not None
        ):
            step_interval = (
                state.animation.base_step_interval / state.animation.speed_multiplier
            )
            state.animation.elapsed_accumulator += dt
            while state.animation.elapsed_accumulator >= step_interval:
                state.animation.elapsed_accumulator -= step_interval
                state.animation.step_index += 1
                if state.animation.step_index >= len(state.current_result.explored_order):
                    state.animation.step_index = len(state.current_result.explored_order)
                    state.animation.completed = True
                    break

        ui.draw(screen, graph, state, mouse_pos)
        pygame.display.flip()

    pygame.quit()
    sys.exit(0)


def _sync_dropdown_selection(
    dd, chosen: str, ui: CampusVisualizer, state: AppState
) -> None:
    if dd is ui.dd_start:
        if chosen == state.goal_location:
            state.status_message = (
                "Start Location and Destination cannot be the same location."
            )
            state.status_kind = "error"
            dd.selected = state.start_location
        else:
            state.start_location = chosen
            state.status_message = f"Start Location updated to '{chosen}'."
            state.status_kind = "info"
    elif dd is ui.dd_goal:
        if chosen == state.start_location:
            state.status_message = (
                "Destination and Start Location cannot be the same location."
            )
            state.status_kind = "error"
            dd.selected = state.goal_location
        else:
            state.goal_location = chosen
            state.status_message = f"Destination updated to '{chosen}'."
            state.status_kind = "info"
    elif dd is ui.dd_algorithm:
        state.selected_algorithm = chosen
        state.status_message = f"Selected AI algorithm: {chosen}."
        state.status_kind = "info"


if __name__ == "__main__":
    main()
