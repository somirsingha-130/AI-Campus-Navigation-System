"""
visualization.py
----------------
Pygame GUI, interactive widgets (dropdowns, buttons, speed selector),
animated search visualizer, campus map renderer, route information panel,
alternative routes selector, and performance comparison table.

All animations advance via frame-delta timing inside the main Pygame loop so
the UI remains 100% responsive to clicks, dropdowns, speed changes, and reset
at every moment.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional, Set, Tuple

import pygame

from algorithms import ALGORITHM_NAMES, SearchResult
from campus_map import CAMPUS_LOCATIONS, CAMPUS_ZONES, CampusGraph, SHORT_LABELS
from comparison import ComparisonSummary


# ---------------------------------------------------------------------------
# Color Palette (Clean Academic Navigation Theme)
# ---------------------------------------------------------------------------
COLORS = {
    "bg": (244, 246, 250),
    "surface": (255, 255, 255),
    "surface_alt": (248, 250, 252),
    "border": (218, 224, 234),
    "border_strong": (180, 190, 206),
    "text": (15, 23, 42),
    "text_muted": (71, 85, 105),
    "text_subtle": (100, 116, 139),
    # Campus map ground & zones
    "map_bg": (249, 251, 253),
    "map_grid": (236, 241, 247),
    "zone_quad": (232, 244, 236),
    "zone_quad_border": (196, 226, 206),
    "zone_field": (226, 242, 232),
    "zone_plaza": (238, 242, 248),
    # Graph edges & nodes
    "edge_default": (198, 208, 222),
    "edge_explored": (245, 158, 11),
    "edge_final": (2, 132, 199),
    "edge_alt": (99, 102, 241),
    "node_normal": (51, 65, 85),
    "node_start": (5, 150, 105),
    "node_goal": (220, 38, 38),
    "node_explored": (217, 119, 6),
    "node_frontier": (14, 165, 233),
    "node_final": (2, 132, 199),
    "node_alt": (99, 102, 241),
    # UI accents
    "primary": (2, 132, 199),
    "primary_hover": (3, 105, 161),
    "secondary": (15, 23, 42),
    "success_bg": (236, 253, 245),
    "success_text": (4, 120, 87),
    "warn_bg": (255, 251, 235),
    "warn_text": (180, 83, 9),
    "error_bg": (254, 242, 242),
    "error_text": (185, 28, 28),
    "info_bg": (240, 249, 255),
    "info_text": (3, 105, 161),
}


@dataclass
class AnimationState:
    """Tracks non-blocking step-by-step visualization of a SearchResult."""

    active: bool = False
    paused: bool = False
    completed: bool = False
    step_index: int = 0
    elapsed_accumulator: float = 0.0
    speed_multiplier: float = 1.0  # 0.5x, 1x, 2x, 4x
    base_step_interval: float = 0.36  # seconds per exploration step at 1.0x

    def reset(self) -> None:
        self.active = False
        self.paused = False
        self.completed = False
        self.step_index = 0
        self.elapsed_accumulator = 0.0


@dataclass
class AppState:
    """Central UI and navigation state."""

    start_location: str = "Main Gate"
    goal_location: str = "Computer Science Department"
    selected_algorithm: str = "A*"
    current_result: Optional[SearchResult] = None
    comparison_summary: Optional[ComparisonSummary] = None
    alternative_routes: List[Tuple[List[str], float]] = field(default_factory=list)
    selected_alt_index: Optional[int] = None
    status_message: str = "Select locations and an AI algorithm, then click Find Route."
    status_kind: str = "info"  # info | success | error | warn
    animation: AnimationState = field(default_factory=AnimationState)
    hovered_node: Optional[str] = None


# ---------------------------------------------------------------------------
# Reusable Pygame UI Components
# ---------------------------------------------------------------------------
class UIButton:
    """Crisp bordered or solid button with hover state."""

    def __init__(
        self,
        rect: pygame.Rect,
        label: str,
        variant: str = "secondary",
        font: Optional[pygame.font.Font] = None,
    ) -> None:
        self.rect = rect
        self.label = label
        self.variant = variant  # primary | secondary | subtle | active_chip
        self.font = font
        self.enabled = True

    def draw(
        self,
        surface: pygame.Surface,
        mouse_pos: Tuple[int, int],
        fallback_font: pygame.font.Font,
    ) -> None:
        font = self.font or fallback_font
        hovered = self.enabled and self.rect.collidepoint(mouse_pos)

        if self.variant == "primary":
            bg = COLORS["primary_hover"] if hovered else COLORS["primary"]
            fg = (255, 255, 255)
            border = bg
        elif self.variant == "active_chip":
            bg = COLORS["primary"]
            fg = (255, 255, 255)
            border = COLORS["primary"]
        elif self.variant == "subtle":
            bg = (232, 238, 246) if hovered else COLORS["surface_alt"]
            fg = COLORS["text"]
            border = COLORS["border"]
        else:  # secondary
            bg = (241, 245, 249) if hovered else COLORS["surface"]
            fg = COLORS["text"]
            border = COLORS["border_strong"] if hovered else COLORS["border"]

        if not self.enabled:
            bg = (241, 245, 249)
            fg = (148, 163, 184)
            border = COLORS["border"]

        pygame.draw.rect(surface, bg, self.rect, border_radius=7)
        pygame.draw.rect(surface, border, self.rect, width=1, border_radius=7)

        text_surf = font.render(self.label, True, fg)
        text_rect = text_surf.get_rect(center=self.rect.center)
        surface.blit(text_surf, text_rect)

    def is_clicked(self, event: pygame.event.Event) -> bool:
        return (
            self.enabled
            and event.type == pygame.MOUSEBUTTONDOWN
            and event.button == 1
            and self.rect.collidepoint(event.pos)
        )


class UIDropdown:
    """
    Interactive dropdown menu with scrolling support for longer lists and
    z-ordered menu rendering so open menus always appear above sibling widgets.
    """

    def __init__(
        self,
        rect: pygame.Rect,
        options: List[str],
        selected: str,
        label: str,
        max_visible: int = 7,
    ) -> None:
        self.rect = rect
        self.options = options
        self.selected = selected
        self.label = label
        self.max_visible = max_visible
        self.is_open = False
        self.scroll_offset = 0
        self.item_height = 28

    def _menu_rect(self) -> pygame.Rect:
        visible_count = min(len(self.options), self.max_visible)
        return pygame.Rect(
            self.rect.x,
            self.rect.bottom + 3,
            self.rect.width,
            visible_count * self.item_height + 6,
        )

    def handle_event(self, event: pygame.event.Event) -> Optional[str]:
        """
        Process mouse events. Returns the newly selected option string if changed,
        or None otherwise.
        """
        if event.type == pygame.MOUSEWHEEL and self.is_open:
            mouse_pos = pygame.mouse.get_pos()
            if self._menu_rect().collidepoint(mouse_pos):
                max_scroll = max(0, len(self.options) - self.max_visible)
                self.scroll_offset = max(0, min(max_scroll, self.scroll_offset - event.y))
                return None

        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.rect.collidepoint(event.pos):
                self.is_open = not self.is_open
                return None

            if self.is_open:
                menu_rect = self._menu_rect()
                if menu_rect.collidepoint(event.pos):
                    rel_y = event.pos[1] - (menu_rect.y + 3)
                    idx = self.scroll_offset + int(rel_y // self.item_height)
                    if 0 <= idx < len(self.options):
                        chosen = self.options[idx]
                        self.selected = chosen
                        self.is_open = False
                        return chosen
                else:
                    self.is_open = False
        return None

    def draw_box(
        self,
        surface: pygame.Surface,
        mouse_pos: Tuple[int, int],
        label_font: pygame.font.Font,
        value_font: pygame.font.Font,
    ) -> None:
        # Label above box
        lbl = label_font.render(self.label, True, COLORS["text_muted"])
        surface.blit(lbl, (self.rect.x, self.rect.y - 17))

        hovered = self.rect.collidepoint(mouse_pos)
        border_col = COLORS["primary"] if self.is_open else (
            COLORS["border_strong"] if hovered else COLORS["border"]
        )
        pygame.draw.rect(surface, COLORS["surface"], self.rect, border_radius=7)
        pygame.draw.rect(surface, border_col, self.rect, width=1, border_radius=7)

        # Truncate displayed text if needed
        display_text = self.selected
        max_w = self.rect.width - 30
        while value_font.size(display_text)[0] > max_w and len(display_text) > 4:
            display_text = display_text[:-4] + "..."

        val_surf = value_font.render(display_text, True, COLORS["text"])
        surface.blit(
            val_surf,
            (self.rect.x + 10, self.rect.centery - val_surf.get_height() // 2),
        )

        # Chevron arrow
        cx = self.rect.right - 14
        cy = self.rect.centery
        if self.is_open:
            pts = [(cx - 4, cy + 2), (cx + 4, cy + 2), (cx, cy - 3)]
        else:
            pts = [(cx - 4, cy - 2), (cx + 4, cy - 2), (cx, cy + 3)]
        pygame.draw.polygon(surface, COLORS["text_muted"], pts)

    def draw_menu(
        self,
        surface: pygame.Surface,
        mouse_pos: Tuple[int, int],
        value_font: pygame.font.Font,
    ) -> None:
        if not self.is_open:
            return
        menu_rect = self._menu_rect()

        # Subtle drop shadow
        shadow_rect = menu_rect.move(0, 3)
        shadow_surf = pygame.Surface(shadow_rect.size, pygame.SRCALPHA)
        pygame.draw.rect(
            shadow_surf, (15, 23, 42, 28), shadow_surf.get_rect(), border_radius=8
        )
        surface.blit(shadow_surf, shadow_rect.topleft)

        pygame.draw.rect(surface, COLORS["surface"], menu_rect, border_radius=8)
        pygame.draw.rect(surface, COLORS["border_strong"], menu_rect, width=1, border_radius=8)

        visible = self.options[self.scroll_offset : self.scroll_offset + self.max_visible]
        for i, option in enumerate(visible):
            item_rect = pygame.Rect(
                menu_rect.x + 3,
                menu_rect.y + 3 + i * self.item_height,
                menu_rect.width - 6,
                self.item_height,
            )
            is_selected = option == self.selected
            is_hovered = item_rect.collidepoint(mouse_pos)
            if is_selected:
                pygame.draw.rect(surface, COLORS["info_bg"], item_rect, border_radius=5)
            elif is_hovered:
                pygame.draw.rect(surface, COLORS["surface_alt"], item_rect, border_radius=5)

            txt_color = COLORS["primary"] if is_selected else COLORS["text"]
            txt = option
            while value_font.size(txt)[0] > item_rect.width - 16 and len(txt) > 4:
                txt = txt[:-4] + "..."
            surf = value_font.render(txt, True, txt_color)
            surface.blit(
                surf,
                (item_rect.x + 8, item_rect.centery - surf.get_height() // 2),
            )

        # Scroll indicator bar if scrollable
        if len(self.options) > self.max_visible:
            total = len(self.options)
            track_h = menu_rect.height - 10
            thumb_h = max(18, int(track_h * (self.max_visible / total)))
            max_scroll = total - self.max_visible
            thumb_y = menu_rect.y + 5 + int(
                (track_h - thumb_h) * (self.scroll_offset / max_scroll)
            )
            pygame.draw.rect(
                surface,
                (185, 195, 210),
                pygame.Rect(menu_rect.right - 6, thumb_y, 3, thumb_h),
                border_radius=2,
            )


# ---------------------------------------------------------------------------
# Main Dashboard Renderer & Controller
# ---------------------------------------------------------------------------
class CampusVisualizer:
    """Handles layout geometry, drawing, and interactive user input."""

    def __init__(self, width: int = 1400, height: int = 860) -> None:
        self.width = width
        self.height = height

        # Fonts (cross-platform fallback chains prioritizing Segoe UI & Consolas on Windows)
        sans_family = "segoeui,arial,helvetica,dejavusans"
        mono_family = "consolas,menlo,dejavusansmono,monospace"
        self.font_title = pygame.font.SysFont(sans_family, 20, bold=True)
        self.font_subtitle = pygame.font.SysFont(sans_family, 12)
        self.font_section = pygame.font.SysFont(sans_family, 14, bold=True)
        self.font_body = pygame.font.SysFont(sans_family, 13)
        self.font_small = pygame.font.SysFont(sans_family, 11)
        self.font_node = pygame.font.SysFont(sans_family, 11, bold=True)
        self.font_mono = pygame.font.SysFont(mono_family, 12)
        self.font_mono_bold = pygame.font.SysFont(mono_family, 13, bold=True)

        # Layout regions
        self.header_rect = pygame.Rect(0, 0, width, 54)
        self.map_rect = pygame.Rect(16, 66, 824, 706)
        self.legend_rect = pygame.Rect(16, 780, 824, 64)
        self.side_x = 854
        self.side_w = width - self.side_x - 16  # 530px

        self.card_controls = pygame.Rect(self.side_x, 66, self.side_w, 224)
        self.card_route_info = pygame.Rect(self.side_x, 300, self.side_w, 182)
        self.card_alts = pygame.Rect(self.side_x, 492, self.side_w, 134)
        self.card_compare = pygame.Rect(self.side_x, 636, self.side_w, 208)

        # Controls inside Card 1 (Location & Algorithm Selection)
        inner_x = self.card_controls.x + 14
        half_w = (self.card_controls.width - 38) // 2

        self.dd_start = UIDropdown(
            pygame.Rect(inner_x, self.card_controls.y + 52, half_w, 32),
            CAMPUS_LOCATIONS,
            "Main Gate",
            "Start Location",
        )
        self.dd_goal = UIDropdown(
            pygame.Rect(inner_x + half_w + 10, self.card_controls.y + 52, half_w, 32),
            CAMPUS_LOCATIONS,
            "Computer Science Department",
            "Destination",
        )
        self.dd_algorithm = UIDropdown(
            pygame.Rect(inner_x, self.card_controls.y + 108, self.card_controls.width - 108, 32),
            ALGORITHM_NAMES,
            "A*",
            "AI Search Algorithm",
            max_visible=5,
        )
        self.btn_swap = UIButton(
            pygame.Rect(
                self.card_controls.right - 90,
                self.card_controls.y + 108,
                76,
                32,
            ),
            "Swap",
            variant="secondary",
            font=self.font_small,
        )

        btn_y = self.card_controls.y + 152
        btn_w3 = (self.card_controls.width - 44) // 3
        self.btn_find = UIButton(
            pygame.Rect(inner_x, btn_y, btn_w3 + 18, 34),
            "Find Route",
            variant="primary",
            font=self.font_body,
        )
        self.btn_compare = UIButton(
            pygame.Rect(inner_x + btn_w3 + 26, btn_y, btn_w3 + 8, 34),
            "Compare All 5",
            variant="secondary",
            font=self.font_body,
        )
        self.btn_reset = UIButton(
            pygame.Rect(inner_x + 2 * btn_w3 + 42, btn_y, btn_w3 - 26, 34),
            "Reset",
            variant="subtle",
            font=self.font_body,
        )

        # Animation Controls inside Card 2 (Route Information & Playback)
        anim_y = self.card_route_info.y + 10
        self.speed_buttons: List[Tuple[float, UIButton]] = []
        speed_options = [(0.5, "0.5x"), (1.0, "1x"), (2.0, "2x"), (4.0, "4x")]
        sx = self.card_route_info.right - 278
        for idx, (spd, lbl) in enumerate(speed_options):
            self.speed_buttons.append(
                (
                    spd,
                    UIButton(
                        pygame.Rect(sx + idx * 42, anim_y, 38, 24),
                        lbl,
                        variant="active_chip" if spd == 1.0 else "subtle",
                        font=self.font_small,
                    ),
                )
            )
        self.btn_pause = UIButton(
            pygame.Rect(self.card_route_info.right - 106, anim_y, 52, 24),
            "Pause",
            variant="secondary",
            font=self.font_small,
        )
        self.btn_skip = UIButton(
            pygame.Rect(self.card_route_info.right - 50, anim_y, 38, 24),
            "End",
            variant="secondary",
            font=self.font_small,
        )

        # Alternative routes hitboxes (updated dynamically on draw)
        self.alt_row_rects: List[Tuple[int, pygame.Rect]] = []
        self.btn_back_primary = UIButton(
            pygame.Rect(self.card_alts.right - 110, self.card_alts.y + 8, 96, 22),
            "Show Primary",
            variant="subtle",
            font=self.font_small,
        )

        # Matplotlib chart button in Comparison Card
        self.btn_chart = UIButton(
            pygame.Rect(self.card_compare.right - 134, self.card_compare.y + 8, 120, 24),
            "Matplotlib Chart",
            variant="secondary",
            font=self.font_small,
        )

    # -----------------------------------------------------------------------
    # Coordinate Mapping: Campus Meters -> Map Canvas Pixels
    # -----------------------------------------------------------------------
    def map_to_screen(self, coord: Tuple[int, int]) -> Tuple[int, int]:
        """Convert logical campus meter coordinates (880x620) to screen pixels."""
        pad_x = 46
        pad_y = 44
        usable_w = self.map_rect.width - 2 * pad_x
        usable_h = self.map_rect.height - 2 * pad_y
        x_norm = coord[0] / 880.0
        y_norm = coord[1] / 620.0
        sx = int(self.map_rect.x + pad_x + x_norm * usable_w)
        sy = int(self.map_rect.y + pad_y + y_norm * usable_h)
        return (sx, sy)

    def screen_rect_from_campus(self, rect_tuple: Tuple[int, int, int, int]) -> pygame.Rect:
        x, y, w, h = rect_tuple
        p1 = self.map_to_screen((x, y))
        p2 = self.map_to_screen((x + w, y + h))
        return pygame.Rect(p1[0], p1[1], max(1, p2[0] - p1[0]), max(1, p2[1] - p1[1]))

    def hit_test_node(
        self, graph: CampusGraph, pos: Tuple[int, int], radius: int = 20
    ) -> Optional[str]:
        for name, coord in graph.coords.items():
            sx, sy = self.map_to_screen(coord)
            if math.hypot(pos[0] - sx, pos[1] - sy) <= radius:
                return name
        return None

    # -----------------------------------------------------------------------
    # Master Render Entry Point
    # -----------------------------------------------------------------------
    def draw(
        self,
        surface: pygame.Surface,
        graph: CampusGraph,
        state: AppState,
        mouse_pos: Tuple[int, int],
    ) -> None:
        surface.fill(COLORS["bg"])

        self._draw_header(surface)
        self._draw_campus_map(surface, graph, state, mouse_pos)
        self._draw_legend(surface)
        self._draw_controls_card(surface, state, mouse_pos)
        self._draw_route_info_card(surface, state, mouse_pos)
        self._draw_alternatives_card(surface, state, mouse_pos)
        self._draw_comparison_card(surface, state, mouse_pos)

        # Render open dropdown menus last so they float above every panel
        for dd in (self.dd_start, self.dd_goal, self.dd_algorithm):
            dd.draw_menu(surface, mouse_pos, self.font_body)

    def _draw_card(self, surface: pygame.Surface, rect: pygame.Rect) -> None:
        pygame.draw.rect(surface, COLORS["surface"], rect, border_radius=10)
        pygame.draw.rect(surface, COLORS["border"], rect, width=1, border_radius=10)

    def _draw_header(self, surface: pygame.Surface) -> None:
        pygame.draw.rect(surface, COLORS["surface"], self.header_rect)
        pygame.draw.line(
            surface,
            COLORS["border"],
            (0, self.header_rect.bottom - 1),
            (self.width, self.header_rect.bottom - 1),
            1,
        )
        title = self.font_title.render(
            "AI-Based Campus Navigation System", True, COLORS["text"]
        )
        surface.blit(title, (20, 14))

        hint = self.font_subtitle.render(
            "Interactive Pathfinding Visualizer  |  Left-click map node: Set Start   Right-click map node: Set Destination",
            True,
            COLORS["text_subtle"],
        )
        surface.blit(hint, (self.width - hint.get_width() - 20, 19))

    # -----------------------------------------------------------------------
    # Campus Map Rendering with Animated Search Overlay
    # -----------------------------------------------------------------------
    def _draw_campus_map(
        self,
        surface: pygame.Surface,
        graph: CampusGraph,
        state: AppState,
        mouse_pos: Tuple[int, int],
    ) -> None:
        self._draw_card(surface, self.map_rect)

        # Inner clipped map canvas
        canvas = self.map_rect.inflate(-10, -10)
        pygame.draw.rect(surface, COLORS["map_bg"], canvas, border_radius=8)

        # Subtle campus coordinate grid
        for gx in range(canvas.x + 40, canvas.right, 60):
            pygame.draw.line(surface, COLORS["map_grid"], (gx, canvas.y), (gx, canvas.bottom), 1)
        for gy in range(canvas.y + 40, canvas.bottom, 60):
            pygame.draw.line(surface, COLORS["map_grid"], (canvas.x, gy), (canvas.right, gy), 1)

        # Landscaped campus zones
        for zone in CAMPUS_ZONES:
            zrect = self.screen_rect_from_campus(zone["rect"])  # type: ignore[arg-type]
            kind = zone["kind"]
            fill = COLORS["zone_quad"] if kind == "quad" else (
                COLORS["zone_field"] if kind == "field" else COLORS["zone_plaza"]
            )
            pygame.draw.rect(surface, fill, zrect, border_radius=12)
            pygame.draw.rect(surface, COLORS["zone_quad_border"], zrect, width=1, border_radius=12)
            z_lbl = self.font_small.render(str(zone["name"]), True, (110, 138, 122))
            surface.blit(z_lbl, (zrect.x + 10, zrect.y + 8))

        # Determine currently animated explored/frontier/final sets
        explored_nodes: Set[str] = set()
        frontier_nodes: Set[str] = set()
        explored_edge_set: Set[Tuple[str, str]] = set()
        final_path: List[str] = []
        showing_alternative = False

        if state.selected_alt_index is not None and state.alternative_routes:
            final_path = state.alternative_routes[state.selected_alt_index][0]
            showing_alternative = True
            if state.current_result:
                explored_nodes = set(state.current_result.explored_order)
        elif state.current_result and state.current_result.found:
            res = state.current_result
            if state.animation.completed or not state.animation.active:
                step_count = len(res.explored_order)
                final_path = res.path
            else:
                step_count = min(state.animation.step_index, len(res.explored_order))
                if step_count >= len(res.explored_order):
                    final_path = res.path
            explored_nodes = set(res.explored_order[:step_count])
            if 0 < step_count <= len(res.frontier_history):
                frontier_nodes = set(res.frontier_history[step_count - 1])
            for u, v in res.explored_edges:
                if u in explored_nodes:
                    explored_edge_set.add((u, v))
                    explored_edge_set.add((v, u))

        final_edge_set: Set[Tuple[str, str]] = set()
        for i in range(len(final_path) - 1):
            final_edge_set.add((final_path[i], final_path[i + 1]))
            final_edge_set.add((final_path[i + 1], final_path[i]))
        final_node_set = set(final_path)

        # 1. Draw base walking paths
        for u, v, dist in graph.edges:
            p1 = self.map_to_screen(graph.coords[u])
            p2 = self.map_to_screen(graph.coords[v])
            is_final = (u, v) in final_edge_set
            is_explored = (u, v) in explored_edge_set

            if is_final:
                color = COLORS["edge_alt"] if showing_alternative else COLORS["edge_final"]
                width = 6
            elif is_explored:
                color = COLORS["edge_explored"]
                width = 3
            else:
                color = COLORS["edge_default"]
                width = 2

            # Subtle outer halo for final route
            if is_final:
                halo_col = (199, 210, 254) if showing_alternative else (186, 230, 253)
                pygame.draw.line(surface, halo_col, p1, p2, 11)

            pygame.draw.line(surface, color, p1, p2, width)

        # Directional arrows on the final route
        if len(final_path) >= 2:
            arrow_col = COLORS["edge_alt"] if showing_alternative else COLORS["edge_final"]
            for i in range(len(final_path) - 1):
                p1 = self.map_to_screen(graph.coords[final_path[i]])
                p2 = self.map_to_screen(graph.coords[final_path[i + 1]])
                self._draw_direction_arrow(surface, p1, p2, arrow_col)

        # 2. Draw distance labels at edge midpoints
        for u, v, dist in graph.edges:
            p1 = self.map_to_screen(graph.coords[u])
            p2 = self.map_to_screen(graph.coords[v])
            mx = (p1[0] + p2[0]) // 2
            my = (p1[1] + p2[1]) // 2
            is_final = (u, v) in final_edge_set
            txt = f"{dist}m"
            lbl = self.font_small.render(
                txt,
                True,
                (255, 255, 255) if is_final else COLORS["text_muted"],
            )
            badge = pygame.Rect(0, 0, lbl.get_width() + 8, lbl.get_height() + 4)
            badge.center = (mx, my)
            bg = (
                (COLORS["edge_alt"] if showing_alternative else COLORS["edge_final"])
                if is_final
                else (255, 255, 255)
            )
            pygame.draw.rect(surface, bg, badge, border_radius=4)
            if not is_final:
                pygame.draw.rect(surface, COLORS["border"], badge, width=1, border_radius=4)
            surface.blit(lbl, (badge.x + 4, badge.y + 2))

        # 3. Draw campus building nodes & names
        for name in graph.nodes:
            sx, sy = self.map_to_screen(graph.coords[name])
            is_start = name == state.start_location
            is_goal = name == state.goal_location
            is_final = name in final_node_set
            is_explored = name in explored_nodes
            is_frontier = name in frontier_nodes
            is_hovered = name == state.hovered_node

            if is_start:
                fill = COLORS["node_start"]
                radius = 15
            elif is_goal:
                fill = COLORS["node_goal"]
                radius = 15
            elif is_final:
                fill = COLORS["node_alt"] if showing_alternative else COLORS["node_final"]
                radius = 14
            elif is_explored:
                fill = COLORS["node_explored"]
                radius = 13
            elif is_frontier:
                fill = COLORS["node_frontier"]
                radius = 13
            else:
                fill = COLORS["node_normal"]
                radius = 12

            if is_hovered:
                pygame.draw.circle(surface, (186, 230, 253), (sx, sy), radius + 6)
            elif is_start or is_goal or is_final:
                pygame.draw.circle(surface, (226, 232, 240), (sx, sy), radius + 4)

            pygame.draw.circle(surface, (255, 255, 255), (sx, sy), radius + 2)
            pygame.draw.circle(surface, fill, (sx, sy), radius)

            # Inner tag letter (S for Start, D for Destination, or step index)
            tag = ""
            if is_start:
                tag = "S"
            elif is_goal:
                tag = "D"
            elif is_final:
                tag = str(final_path.index(name) + 1)
            if tag:
                t_surf = self.font_node.render(tag, True, (255, 255, 255))
                surface.blit(t_surf, t_surf.get_rect(center=(sx, sy)))

            # Building label positioned cleanly above or below node
            label_y = sy - radius - 18 if graph.coords[name][1] > 170 else sy + radius + 6
            lbl_surf = self.font_node.render(name, True, COLORS["text"])
            lbl_bg = pygame.Rect(0, 0, lbl_surf.get_width() + 10, lbl_surf.get_height() + 4)
            lbl_bg.centerx = sx
            lbl_bg.y = label_y
            # Clamp horizontally inside map canvas
            if lbl_bg.left < canvas.left + 4:
                lbl_bg.left = canvas.left + 4
            if lbl_bg.right > canvas.right - 4:
                lbl_bg.right = canvas.right - 4

            pygame.draw.rect(surface, (255, 255, 255), lbl_bg, border_radius=4)
            pygame.draw.rect(surface, COLORS["border"], lbl_bg, width=1, border_radius=4)
            surface.blit(lbl_surf, (lbl_bg.x + 5, lbl_bg.y + 2))

        # Top-left map caption overlay
        map_cap = self.font_small.render(
            f"Virtual Campus Map  |  12 Locations  |  {len(graph.edges)} Walking Paths",
            True,
            COLORS["text_muted"],
        )
        surface.blit(map_cap, (canvas.x + 12, canvas.y + 8))

    def _draw_direction_arrow(
        self,
        surface: pygame.Surface,
        p1: Tuple[int, int],
        p2: Tuple[int, int],
        color: Tuple[int, int, int],
    ) -> None:
        dx = p2[0] - p1[0]
        dy = p2[1] - p1[1]
        length = math.hypot(dx, dy)
        if length < 35:
            return
        ux, uy = dx / length, dy / length
        # Place arrow at 72% along the segment so it clears midpoint distance badge
        ax = p1[0] + ux * (length * 0.72)
        ay = p1[1] + uy * (length * 0.72)
        size = 8
        tip = (ax + ux * size, ay + uy * size)
        left = (ax - ux * size * 0.6 - uy * size * 0.6, ay - uy * size * 0.6 + ux * size * 0.6)
        right = (ax - ux * size * 0.6 + uy * size * 0.6, ay - uy * size * 0.6 - ux * size * 0.6)
        pygame.draw.polygon(surface, color, [tip, left, right])

    # -----------------------------------------------------------------------
    # Legend Bar
    # -----------------------------------------------------------------------
    def _draw_legend(self, surface: pygame.Surface) -> None:
        self._draw_card(surface, self.legend_rect)
        title = self.font_section.render("Legend", True, COLORS["text"])
        surface.blit(title, (self.legend_rect.x + 14, self.legend_rect.y + 8))

        items = [
            ("Normal Location", COLORS["node_normal"], "circle"),
            ("Start Location", COLORS["node_start"], "circle"),
            ("Destination", COLORS["node_goal"], "circle"),
            ("Frontier (Open)", COLORS["node_frontier"], "circle"),
            ("Explored Node", COLORS["node_explored"], "circle"),
            ("Final Route", COLORS["edge_final"], "line"),
            ("Alternative Route", COLORS["edge_alt"], "line"),
            ("Walking Path", COLORS["edge_default"], "line"),
        ]

        x = self.legend_rect.x + 16
        y = self.legend_rect.y + 38
        for label, col, shape in items:
            if shape == "circle":
                pygame.draw.circle(surface, col, (x + 6, y + 6), 6)
            else:
                pygame.draw.line(surface, col, (x, y + 6), (x + 14, y + 6), 4)
            txt = self.font_small.render(label, True, COLORS["text_muted"])
            surface.blit(txt, (x + 20, y - 1))
            x += txt.get_width() + 34

    # -----------------------------------------------------------------------
    # Right Column Cards
    # -----------------------------------------------------------------------
    def _draw_controls_card(
        self, surface: pygame.Surface, state: AppState, mouse_pos: Tuple[int, int]
    ) -> None:
        self._draw_card(surface, self.card_controls)
        hdr = self.font_section.render("Route & Algorithm Controls", True, COLORS["text"])
        surface.blit(hdr, (self.card_controls.x + 14, self.card_controls.y + 10))

        self.dd_start.draw_box(surface, mouse_pos, self.font_small, self.font_body)
        self.dd_goal.draw_box(surface, mouse_pos, self.font_small, self.font_body)
        self.dd_algorithm.draw_box(surface, mouse_pos, self.font_small, self.font_body)
        self.btn_swap.draw(surface, mouse_pos, self.font_small)

        self.btn_find.draw(surface, mouse_pos, self.font_body)
        self.btn_compare.draw(surface, mouse_pos, self.font_body)
        self.btn_reset.draw(surface, mouse_pos, self.font_body)

        # Validation / status banner
        banner = pygame.Rect(
            self.card_controls.x + 14,
            self.card_controls.bottom - 30,
            self.card_controls.width - 28,
            22,
        )
        if state.status_kind == "error":
            bg, fg = COLORS["error_bg"], COLORS["error_text"]
        elif state.status_kind == "success":
            bg, fg = COLORS["success_bg"], COLORS["success_text"]
        elif state.status_kind == "warn":
            bg, fg = COLORS["warn_bg"], COLORS["warn_text"]
        else:
            bg, fg = COLORS["info_bg"], COLORS["info_text"]

        pygame.draw.rect(surface, bg, banner, border_radius=5)
        msg = state.status_message
        while self.font_small.size(msg)[0] > banner.width - 14 and len(msg) > 10:
            msg = msg[:-4] + "..."
        msg_surf = self.font_small.render(msg, True, fg)
        surface.blit(msg_surf, (banner.x + 8, banner.y + 4))

    def _draw_route_info_card(
        self, surface: pygame.Surface, state: AppState, mouse_pos: Tuple[int, int]
    ) -> None:
        self._draw_card(surface, self.card_route_info)
        hdr = self.font_section.render("Route Information", True, COLORS["text"])
        surface.blit(hdr, (self.card_route_info.x + 14, self.card_route_info.y + 11))

        # Animation speed & playback controls
        spd_lbl = self.font_small.render("Speed:", True, COLORS["text_subtle"])
        surface.blit(spd_lbl, (self.card_route_info.right - 318, self.card_route_info.y + 15))

        for spd, btn in self.speed_buttons:
            btn.variant = (
                "active_chip"
                if abs(state.animation.speed_multiplier - spd) < 0.01
                else "subtle"
            )
            btn.draw(surface, mouse_pos, self.font_small)

        self.btn_pause.label = "Play" if state.animation.paused else "Pause"
        self.btn_pause.enabled = state.animation.active
        self.btn_skip.enabled = state.animation.active and not state.animation.completed
        self.btn_pause.draw(surface, mouse_pos, self.font_small)
        self.btn_skip.draw(surface, mouse_pos, self.font_small)

        # Metrics row
        res = state.current_result
        if state.selected_alt_index is not None and state.alternative_routes:
            alt_path, alt_dist = state.alternative_routes[state.selected_alt_index]
            alg_label = f"Alternative #{state.selected_alt_index + 1}"
            dist_val = f"{int(round(alt_dist))} m"
            edge_val = f"{max(0, len(alt_path) - 1)}"
            exp_val = str(len(res.explored_order)) if res else "--"
            time_val = f"{res.execution_time_ms:.3f} ms" if res else "--"
            path_nodes = alt_path
        elif res and res.found:
            alg_label = res.algorithm
            dist_val = f"{int(round(res.total_distance))} m"
            edge_val = f"{res.edge_count}"
            exp_val = f"{len(res.explored_order)} / 12"
            time_val = f"{res.execution_time_ms:.3f} ms"
            path_nodes = res.path
        else:
            alg_label = state.selected_algorithm
            dist_val = "--"
            edge_val = "--"
            exp_val = "--"
            time_val = "--"
            path_nodes = []

        metrics = [
            ("Algorithm", alg_label),
            ("Total Distance", dist_val),
            ("Explored Nodes", exp_val),
            ("Execution Time", time_val),
        ]
        box_y = self.card_route_info.y + 44
        box_w = (self.card_route_info.width - 44) // 4
        for i, (m_lbl, m_val) in enumerate(metrics):
            bx = self.card_route_info.x + 14 + i * (box_w + 5)
            brect = pygame.Rect(bx, box_y, box_w, 46)
            pygame.draw.rect(surface, COLORS["surface_alt"], brect, border_radius=6)
            pygame.draw.rect(surface, COLORS["border"], brect, width=1, border_radius=6)
            l_surf = self.font_small.render(m_lbl, True, COLORS["text_subtle"])
            surface.blit(l_surf, (bx + 8, box_y + 5))

            disp = m_val
            while self.font_mono_bold.size(disp)[0] > box_w - 12 and len(disp) > 4:
                disp = disp[:-4] + ".."
            v_surf = self.font_mono_bold.render(disp, True, COLORS["text"])
            surface.blit(v_surf, (bx + 8, box_y + 23))

        # Path sequence wrapped neatly
        path_title = self.font_small.render(
            f"Path Sequence ({edge_val} edges):", True, COLORS["text_muted"]
        )
        surface.blit(path_title, (self.card_route_info.x + 14, box_y + 56))

        if path_nodes:
            route_str = "  ->  ".join(path_nodes)
            lines = self._wrap_text(
                route_str, self.font_small, self.card_route_info.width - 28
            )
            for idx, line in enumerate(lines[:3]):
                lsurf = self.font_small.render(line, True, COLORS["text"])
                surface.blit(lsurf, (self.card_route_info.x + 14, box_y + 74 + idx * 17))
        else:
            empty = self.font_small.render(
                "Run Find Route to compute and animate the path.",
                True,
                COLORS["text_subtle"],
            )
            surface.blit(empty, (self.card_route_info.x + 14, box_y + 76))

    def _draw_alternatives_card(
        self, surface: pygame.Surface, state: AppState, mouse_pos: Tuple[int, int]
    ) -> None:
        self._draw_card(surface, self.card_alts)
        hdr = self.font_section.render("Alternative Routes", True, COLORS["text"])
        surface.blit(hdr, (self.card_alts.x + 14, self.card_alts.y + 10))

        if state.selected_alt_index is not None:
            self.btn_back_primary.enabled = True
            self.btn_back_primary.draw(surface, mouse_pos, self.font_small)
        else:
            self.btn_back_primary.enabled = False

        self.alt_row_rects = []
        if not state.alternative_routes:
            empty = self.font_small.render(
                "Alternative distinct routes appear here after finding a route.",
                True,
                COLORS["text_subtle"],
            )
            surface.blit(empty, (self.card_alts.x + 14, self.card_alts.y + 44))
            return

        row_y = self.card_alts.y + 36
        for idx, (path, dist) in enumerate(state.alternative_routes[:3]):
            rrect = pygame.Rect(
                self.card_alts.x + 14,
                row_y + idx * 30,
                self.card_alts.width - 28,
                26,
            )
            self.alt_row_rects.append((idx, rrect))
            selected = state.selected_alt_index == idx
            hovered = rrect.collidepoint(mouse_pos)
            bg = (238, 242, 255) if selected else (
                COLORS["surface_alt"] if hovered else COLORS["surface"]
            )
            border = COLORS["edge_alt"] if selected else COLORS["border"]
            pygame.draw.rect(surface, bg, rrect, border_radius=5)
            pygame.draw.rect(surface, border, rrect, width=1, border_radius=5)

            short_route = " -> ".join(SHORT_LABELS.get(n, n) for n in path)
            prefix = f"Alt {idx + 1}: "
            right_txt = f"{int(round(dist))}m ({len(path) - 1} edges)"
            max_mid_w = rrect.width - self.font_mono.size(right_txt)[0] - 24
            full_left = prefix + short_route
            while self.font_small.size(full_left)[0] > max_mid_w and len(full_left) > 12:
                full_left = full_left[:-4] + "..."

            l_surf = self.font_small.render(
                full_left, True, COLORS["edge_alt"] if selected else COLORS["text"]
            )
            r_surf = self.font_mono.render(right_txt, True, COLORS["text_muted"])
            surface.blit(l_surf, (rrect.x + 8, rrect.y + 6))
            surface.blit(r_surf, (rrect.right - r_surf.get_width() - 8, rrect.y + 6))

    def _draw_comparison_card(
        self, surface: pygame.Surface, state: AppState, mouse_pos: Tuple[int, int]
    ) -> None:
        self._draw_card(surface, self.card_compare)
        hdr = self.font_section.render("Performance Comparison", True, COLORS["text"])
        surface.blit(hdr, (self.card_compare.x + 14, self.card_compare.y + 10))

        self.btn_chart.enabled = state.comparison_summary is not None
        self.btn_chart.draw(surface, mouse_pos, self.font_small)

        summary = state.comparison_summary
        if summary is None:
            empty = self.font_small.render(
                "Click 'Compare All 5' to benchmark BFS, DFS, Dijkstra, UCS, and A*.",
                True,
                COLORS["text_subtle"],
            )
            surface.blit(empty, (self.card_compare.x + 14, self.card_compare.y + 46))
            return

        # Table Header
        tx = self.card_compare.x + 14
        ty = self.card_compare.y + 38
        tw = self.card_compare.width - 28
        col_x = [tx + 8, tx + 150, tx + 225, tx + 290, tx + 372, tx + 440]

        pygame.draw.rect(
            surface, COLORS["surface_alt"], pygame.Rect(tx, ty, tw, 22), border_radius=4
        )
        headers = ["Algorithm", "Distance", "Edges", "Explored", "Time", "Result Note"]
        for hx, htxt in zip(col_x, headers):
            hsurf = self.font_small.render(htxt, True, COLORS["text_muted"])
            surface.blit(hsurf, (hx, ty + 3))

        display_rows = [
            ("BFS", "BFS"),
            ("DFS", "DFS"),
            ("Dijkstra", "Dijkstra"),
            ("UCS", "Uniform Cost Search"),
            ("A*", "A*"),
        ]
        for idx, (short_name, key) in enumerate(display_rows):
            ry = ty + 25 + idx * 24
            if idx % 2 == 1:
                pygame.draw.rect(
                    surface,
                    (250, 251, 253),
                    pygame.Rect(tx, ry, tw, 23),
                )
            res = summary.results[key]
            is_shortest = key in summary.shortest_distance_algorithms
            is_fewest = key in summary.fewest_edges_algorithms

            note_parts: List[str] = []
            if is_shortest:
                note_parts.append("Shortest")
            if is_fewest:
                note_parts.append("Fewest Edges")
            note = " / ".join(note_parts) if note_parts else "--"

            vals = [
                short_name,
                f"{int(round(res.total_distance))}m" if res.found else "N/A",
                f"{res.edge_count}" if res.found else "-",
                f"{len(res.explored_order)}",
                f"{res.execution_time_ms:.3f}ms",
                note,
            ]
            for c_i, (cx, val) in enumerate(zip(col_x, vals)):
                if c_i == 5 and is_shortest:
                    col = COLORS["success_text"]
                elif c_i == 5 and is_fewest:
                    col = COLORS["primary"]
                else:
                    col = COLORS["text"]
                font = self.font_small if c_i in (0, 5) else self.font_mono
                vsurf = font.render(val, True, col)
                surface.blit(vsurf, (cx, ry + 4))

        # Distinction footnote at bottom of comparison card
        if summary.shortest_distance is not None and summary.fewest_edges is not None:
            foot = (
                f"Shortest Distance: {int(round(summary.shortest_distance))}m  |  "
                f"Fewest Edges: {summary.fewest_edges} edges"
            )
            fsurf = self.font_small.render(foot, True, COLORS["text_muted"])
            surface.blit(fsurf, (tx + 4, self.card_compare.bottom - 22))

    @staticmethod
    def _wrap_text(text: str, font: pygame.font.Font, max_width: int) -> List[str]:
        words = text.split(" ")
        lines: List[str] = []
        current = ""
        for word in words:
            candidate = f"{current} {word}".strip()
            if font.size(candidate)[0] <= max_width:
                current = candidate
            else:
                if current:
                    lines.append(current)
                current = word
        if current:
            lines.append(current)
        return lines
