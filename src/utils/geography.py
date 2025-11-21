"""
Geography utilities for site positioning and distance calculations.

Provides simple 2D schematic coordinate system for visualization.
Could be extended with actual lat/lon and great circle distances.
"""

import numpy as np
from typing import Tuple, List


def distance_2d(pos1: Tuple[float, float], pos2: Tuple[float, float]) -> float:
    """
    Calculate Euclidean distance between two 2D positions.

    Args:
        pos1: (x, y) coordinates of first position
        pos2: (x, y) coordinates of second position

    Returns:
        Distance in coordinate units
    """
    dx = pos2[0] - pos1[0]
    dy = pos2[1] - pos1[1]
    return np.sqrt(dx**2 + dy**2)


def normalize_coordinates(
    positions: List[Tuple[float, float]],
    width: float,
    height: float
) -> List[Tuple[float, float]]:
    """
    Normalize coordinates to fit within specified dimensions.

    Args:
        positions: List of (x, y) coordinates
        width: Target width
        height: Target height

    Returns:
        Normalized positions
    """
    if not positions:
        return []

    # Find bounds
    xs = [p[0] for p in positions]
    ys = [p[1] for p in positions]

    min_x, max_x = min(xs), max(xs)
    min_y, max_y = min(ys), max(ys)

    # Add margins (10%)
    margin_x = (max_x - min_x) * 0.1
    margin_y = (max_y - min_y) * 0.1

    min_x -= margin_x
    max_x += margin_x
    min_y -= margin_y
    max_y += margin_y

    # Normalize
    normalized = []
    for x, y in positions:
        norm_x = ((x - min_x) / (max_x - min_x)) * width
        norm_y = ((y - min_y) / (max_y - min_y)) * height
        normalized.append((norm_x, norm_y))

    return normalized


def interpolate_path(
    pos1: Tuple[float, float],
    pos2: Tuple[float, float],
    num_points: int = 50
) -> List[Tuple[float, float]]:
    """
    Generate points along a path between two positions.

    Useful for drawing curved links on the map.

    Args:
        pos1: Start position
        pos2: End position
        num_points: Number of interpolation points

    Returns:
        List of positions along the path
    """
    x1, y1 = pos1
    x2, y2 = pos2

    # Create a slight arc for visual appeal
    mid_x = (x1 + x2) / 2.0
    mid_y = (y1 + y2) / 2.0

    # Perpendicular offset for arc
    dx = x2 - x1
    dy = y2 - y1
    length = np.sqrt(dx**2 + dy**2)

    if length > 0:
        # Perpendicular direction
        perp_x = -dy / length
        perp_y = dx / length

        # Arc height proportional to distance
        arc_height = length * 0.1

        # Control point for quadratic curve
        ctrl_x = mid_x + perp_x * arc_height
        ctrl_y = mid_y + perp_y * arc_height
    else:
        ctrl_x, ctrl_y = mid_x, mid_y

    # Quadratic Bezier curve
    path = []
    for i in range(num_points):
        t = i / (num_points - 1)
        # B(t) = (1-t)^2 * P0 + 2(1-t)t * P1 + t^2 * P2
        x = (1-t)**2 * x1 + 2*(1-t)*t * ctrl_x + t**2 * x2
        y = (1-t)**2 * y1 + 2*(1-t)*t * ctrl_y + t**2 * y2
        path.append((x, y))

    return path


# Extension points:
# - Actual geographic coordinates (latitude, longitude)
# - Great circle distance calculations
# - Line-of-sight checks for microwave links
# - Satellite visibility calculations
# - Elevation and terrain modeling
