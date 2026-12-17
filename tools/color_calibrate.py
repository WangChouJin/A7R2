#!/usr/bin/env python3
"""Photograph-based colour calibration for a camera LCD or exported frames.

The tool measures known colour patches from a photo of the LCD (or from a
recorded frame) and fits a regularised linear-RGB 3x3 or affine correction.
It is an approximate target-matching workflow, not a colorimeter-grade
calibration, and it never modifies camera firmware.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

DEFAULT_WIDTH = 1600
DEFAULT_HEIGHT = 1200
PATCH_ROWS = 4
PATCH_COLS = 6
FRAME_MARGIN = 0.04
GRID_MARGIN = 0.075
SAMPLE_HALF_FRACTION = 0.25
DEFAULT_AUTO_THRESHOLD = 0.45

# Public approximate sRGB ColorChecker-style patch values. The generated
# target uses these exact values as its ground truth.
PALETTE: list[tuple[str, tuple[int, int, int]]] = [
    ("dark_skin", (115, 82, 68)),
    ("light_skin", (194, 150, 130)),
    ("blue_sky", (98, 122, 157)),
    ("foliage", (87, 108, 67)),
    ("blue_flower", (133, 128, 177)),
    ("bluish_green", (103, 189, 170)),
    ("orange", (214, 126, 44)),
    ("purplish_blue", (80, 91, 166)),
    ("moderate_red", (193, 90, 99)),
    ("purple", (94, 60, 108)),
    ("yellow_green", (157, 188, 64)),
    ("orange_yellow", (224, 163, 46)),
    ("blue", (56, 61, 150)),
    ("green", (70, 148, 73)),
    ("red", (175, 54, 60)),
    ("yellow", (231, 199, 31)),
    ("magenta", (187, 86, 149)),
    ("cyan", (8, 133, 161)),
    ("white", (243, 243, 242)),
    ("neutral_8", (200, 200, 200)),
    ("neutral_6_5", (160, 160, 160)),
    ("neutral_5", (122, 122, 121)),
    ("neutral_3_5", (85, 85, 85)),
    ("black", (52, 52, 52)),
]

SRGB_TO_XYZ = np.array(
    [
        [0.4124564, 0.3575761, 0.1804375],
        [0.2126729, 0.7151522, 0.0721750],
        [0.0193339, 0.1191920, 0.9503041],
    ],
    dtype=np.float64,
)
D65_WHITE = np.array([0.95047, 1.0, 1.08883], dtype=np.float64)


def srgb_to_linear(rgb: np.ndarray) -> np.ndarray:
    rgb = np.asarray(rgb, dtype=np.float64)
    return np.where(rgb <= 0.04045, rgb / 12.92, ((rgb + 0.055) / 1.055) ** 2.4)


def linear_to_srgb(linear: np.ndarray) -> np.ndarray:
    linear = np.asarray(linear, dtype=np.float64)
    clipped = np.clip(linear, 0.0, 1.0)
    return np.where(
        clipped <= 0.0031308,
        clipped * 12.92,
        1.055 * np.power(clipped, 1.0 / 2.4) - 0.055,
    )


def srgb_to_lab(rgb: np.ndarray) -> np.ndarray:
    linear = srgb_to_linear(np.clip(np.asarray(rgb, dtype=np.float64), 0.0, 1.0))
    xyz = (linear @ SRGB_TO_XYZ.T) / D65_WHITE
    epsilon = 216.0 / 24389.0
    kappa = 24389.0 / 27.0
    f = np.where(xyz > epsilon, np.cbrt(xyz), (kappa * xyz + 16.0) / 116.0)
    lightness = 116.0 * f[..., 1] - 16.0
    a = 500.0 * (f[..., 0] - f[..., 1])
    b = 200.0 * (f[..., 1] - f[..., 2])
    return np.stack([lightness, a, b], axis=-1)


def delta_e_ciede2000(lab1: np.ndarray, lab2: np.ndarray) -> np.ndarray:
    first = np.asarray(lab1, dtype=np.float64)
    second = np.asarray(lab2, dtype=np.float64)
    l1, a1, b1 = np.moveaxis(first, -1, 0)
    l2, a2, b2 = np.moveaxis(second, -1, 0)

    c1 = np.hypot(a1, b1)
    c2 = np.hypot(a2, b2)
    c_bar = (c1 + c2) / 2.0
    c_bar7 = np.power(c_bar, 7)
    g = 0.5 * (1.0 - np.sqrt(c_bar7 / (c_bar7 + 25.0**7)))

    a1p = (1.0 + g) * a1
    a2p = (1.0 + g) * a2
    c1p = np.hypot(a1p, b1)
    c2p = np.hypot(a2p, b2)
    h1p = np.degrees(np.arctan2(b1, a1p)) % 360.0
    h2p = np.degrees(np.arctan2(b2, a2p)) % 360.0
    h1p = np.where(c1p == 0.0, 0.0, h1p)
    h2p = np.where(c2p == 0.0, 0.0, h2p)

    delta_lp = l2 - l1
    delta_cp = c2p - c1p
    delta_hp = h2p - h1p
    delta_hp = np.where(
        c1p * c2p == 0.0,
        0.0,
        np.where(
            np.abs(delta_hp) <= 180.0,
            delta_hp,
            np.where(delta_hp > 180.0, delta_hp - 360.0, delta_hp + 360.0),
        ),
    )
    delta_big_hp = 2.0 * np.sqrt(c1p * c2p) * np.sin(np.radians(delta_hp / 2.0))

    l_bar = (l1 + l2) / 2.0
    c_bar_p = (c1p + c2p) / 2.0
    h_sum = h1p + h2p
    h_bar_p = np.where(
        c1p * c2p == 0.0,
        h_sum,
        np.where(
            np.abs(h1p - h2p) <= 180.0,
            h_sum / 2.0,
            np.where(h_sum < 360.0, (h_sum + 360.0) / 2.0, (h_sum - 360.0) / 2.0),
        ),
    )

    t = (
        1.0
        - 0.17 * np.cos(np.radians(h_bar_p - 30.0))
        + 0.24 * np.cos(np.radians(2.0 * h_bar_p))
        + 0.32 * np.cos(np.radians(3.0 * h_bar_p + 6.0))
        - 0.20 * np.cos(np.radians(4.0 * h_bar_p - 63.0))
    )
    delta_theta = 30.0 * np.exp(-np.power((h_bar_p - 275.0) / 25.0, 2))
    c_bar_p7 = np.power(c_bar_p, 7)
    r_c = 2.0 * np.sqrt(c_bar_p7 / (c_bar_p7 + 25.0**7))
    s_l = 1.0 + (0.015 * np.power(l_bar - 50.0, 2)) / np.sqrt(
        20.0 + np.power(l_bar - 50.0, 2)
    )
    s_c = 1.0 + 0.045 * c_bar_p
    s_h = 1.0 + 0.015 * c_bar_p * t
    r_t = -np.sin(np.radians(2.0 * delta_theta)) * r_c

    term_l = delta_lp / s_l
    term_c = delta_cp / s_c
    term_h = delta_big_hp / s_h
    return np.sqrt(
        term_l**2 + term_c**2 + term_h**2 + r_t * term_c * term_h
    )


def palette_srgb() -> np.ndarray:
    return np.asarray([color for _, color in PALETTE], dtype=np.float64) / 255.0


def frame_corners_normalized() -> np.ndarray:
    margin = FRAME_MARGIN
    return np.asarray(
        [
            [margin, margin],
            [1.0 - margin, margin],
            [1.0 - margin, 1.0 - margin],
            [margin, 1.0 - margin],
        ],
        dtype=np.float64,
    )


def patch_centers_normalized() -> tuple[np.ndarray, np.ndarray]:
    span = 1.0 - 2.0 * GRID_MARGIN
    us = GRID_MARGIN + (np.arange(PATCH_COLS) + 0.5) * (span / PATCH_COLS)
    vs = GRID_MARGIN + (np.arange(PATCH_ROWS) + 0.5) * (span / PATCH_ROWS)
    return us, vs


def patch_half_extents_normalized() -> tuple[float, float]:
    span = 1.0 - 2.0 * GRID_MARGIN
    du = (span / PATCH_COLS) * SAMPLE_HALF_FRACTION
    dv = (span / PATCH_ROWS) * SAMPLE_HALF_FRACTION
    return du, dv


def make_target_image(width: int = DEFAULT_WIDTH, height: int = DEFAULT_HEIGHT) -> Image.Image:
    if width < 320 or height < 240:
        raise ValueError("target size must be at least 320x240")
    image = Image.new("RGB", (width, height), (0, 0, 0))
    draw = ImageDraw.Draw(image)
    corners = frame_corners_normalized()
    x0 = int(round(corners[0, 0] * width))
    y0 = int(round(corners[0, 1] * height))
    x1 = int(round(corners[2, 0] * width)) - 1
    y1 = int(round(corners[2, 1] * height)) - 1
    thickness = max(6, int(round(0.02 * min(width, height))))
    draw.rectangle([x0, y0, x1, y1], fill=(255, 255, 255))
    draw.rectangle(
        [x0 + thickness, y0 + thickness, x1 - thickness, y1 - thickness],
        fill=(0, 0, 0),
    )

    span = 1.0 - 2.0 * GRID_MARGIN
    cell_w = span * width / PATCH_COLS
    cell_h = span * height / PATCH_ROWS
    patch_size = max(4, int(round(0.70 * min(cell_w, cell_h))))
    us, vs = patch_centers_normalized()
    for row in range(PATCH_ROWS):
        for col in range(PATCH_COLS):
            name, color = PALETTE[row * PATCH_COLS + col]
            del name
            cx = us[col] * width
            cy = vs[row] * height
            half = patch_size / 2.0
            box = [
                int(round(cx - half)),
                int(round(cy - half)),
                int(round(cx + half)),
                int(round(cy + half)),
            ]
            draw.rectangle(box, fill=color)
    return image


def target_metadata(width: int = DEFAULT_WIDTH, height: int = DEFAULT_HEIGHT) -> dict[str, Any]:
    corners = frame_corners_normalized()
    return {
        "width": width,
        "height": height,
        "rows": PATCH_ROWS,
        "cols": PATCH_COLS,
        "frame_margin": FRAME_MARGIN,
        "grid_margin": GRID_MARGIN,
        "frame_corners_pixels": [
            [corner[0] * width, corner[1] * height] for corner in corners
        ],
        "corners_order": "top_left, top_right, bottom_right, bottom_left",
        "patches": [
            {"name": name, "srgb": list(color)}
            for name, color in PALETTE
        ],
    }


def load_rgb(path: Path) -> np.ndarray:
    with Image.open(path) as image:
        rgb = image.convert("RGB")
        return np.asarray(rgb, dtype=np.float64) / 255.0


def save_rgb(path: Path, rgb: np.ndarray) -> None:
    array = (np.clip(rgb, 0.0, 1.0) * 255.0 + 0.5).astype(np.uint8)
    Image.fromarray(array, mode="RGB").save(path)


def find_homography(source: np.ndarray, destination: np.ndarray) -> np.ndarray:
    src = np.asarray(source, dtype=np.float64).reshape(-1, 2)
    dst = np.asarray(destination, dtype=np.float64).reshape(-1, 2)
    if len(src) != len(dst) or len(src) < 4:
        raise ValueError("homography needs at least four point pairs")
    rows = []
    for (x, y), (u, v) in zip(src, dst):
        rows.append([-x, -y, -1.0, 0.0, 0.0, 0.0, u * x, u * y, u])
        rows.append([0.0, 0.0, 0.0, -x, -y, -1.0, v * x, v * y, v])
    matrix = np.asarray(rows, dtype=np.float64)
    _, _, vt = np.linalg.svd(matrix)
    homography = vt[-1].reshape(3, 3)
    if abs(homography[2, 2]) < 1e-12:
        raise ValueError("degenerate homography")
    return homography / homography[2, 2]


def apply_homography(homography: np.ndarray, points: np.ndarray) -> np.ndarray:
    pts = np.asarray(points, dtype=np.float64).reshape(-1, 2)
    ones = np.ones((len(pts), 1), dtype=np.float64)
    projected = (homography @ np.hstack([pts, ones]).T).T
    w = projected[:, 2:3]
    if np.any(np.abs(w) < 1e-12):
        raise ValueError("point maps to infinity under homography")
    return projected[:, :2] / w


def _polygon_area(points: np.ndarray) -> float:
    x = points[:, 0]
    y = points[:, 1]
    return float(0.5 * abs(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1))))


def detect_frame_corners(
    rgb: np.ndarray, threshold: float = DEFAULT_AUTO_THRESHOLD
) -> list[tuple[float, float]]:
    image = Image.fromarray(
        (np.clip(rgb, 0.0, 1.0) * 255.0 + 0.5).astype(np.uint8), mode="RGB"
    )
    image = image.filter(ImageFilter.MedianFilter(5))
    smoothed = np.asarray(image, dtype=np.float64) / 255.0
    luminance = smoothed @ np.array([0.2126, 0.7152, 0.0722], dtype=np.float64)
    mask_image = Image.fromarray(
        (luminance > threshold).astype(np.uint8) * 255, mode="L"
    ).filter(ImageFilter.MinFilter(7))
    mask = np.asarray(mask_image) > 127
    count = int(mask.sum())
    if count < 500:
        raise ValueError(
            "could not auto-detect the white target frame; pass explicit corners"
        )
    ys, xs = np.nonzero(mask)
    points = np.stack([xs.astype(np.float64), ys.astype(np.float64)], axis=1)
    sums = points[:, 0] + points[:, 1]
    diffs = points[:, 0] - points[:, 1]
    corners = np.asarray(
        [
            points[int(np.argmin(sums))],
            points[int(np.argmax(diffs))],
            points[int(np.argmax(sums))],
            points[int(np.argmin(diffs))],
        ],
        dtype=np.float64,
    )
    height, width = rgb.shape[:2]
    area = _polygon_area(corners)
    if area < 0.01 * width * height:
        raise ValueError("auto-detected target area is too small; check framing")
    if area <= 0.0:
        raise ValueError("auto-detected target quad is degenerate")
    return [(float(x), float(y)) for x, y in corners]


def parse_corners(text: str) -> list[tuple[float, float]]:
    values = [float(item) for item in text.replace(",", " ").split()]
    if len(values) != 8:
        raise ValueError(
            "corners must contain 8 numbers: TLx TLy TRx TRy BRx BRy BLx BLy"
        )
    return [(values[index], values[index + 1]) for index in range(0, 8, 2)]


def sample_patches(
    rgb: np.ndarray,
    corners: list[tuple[float, float]] | np.ndarray | None = None,
    threshold: float = DEFAULT_AUTO_THRESHOLD,
) -> dict[str, Any]:
    if rgb.ndim != 3 or rgb.shape[2] != 3:
        raise ValueError("expected an HxWx3 RGB image array")
    height, width = rgb.shape[:2]
    resolved_corners = (
        np.asarray(corners, dtype=np.float64)
        if corners is not None
        else np.asarray(detect_frame_corners(rgb, threshold), dtype=np.float64)
    )
    source = frame_corners_normalized()
    homography = find_homography(source, resolved_corners)
    inverse = np.linalg.inv(homography)
    us, vs = patch_centers_normalized()
    du, dv = patch_half_extents_normalized()

    samples: list[dict[str, Any]] = []
    for row in range(PATCH_ROWS):
        for col in range(PATCH_COLS):
            center_u = float(us[col])
            center_v = float(vs[row])
            box = np.asarray(
                [
                    [center_u - du, center_v - dv],
                    [center_u + du, center_v - dv],
                    [center_u + du, center_v + dv],
                    [center_u - du, center_v + dv],
                ],
                dtype=np.float64,
            )
            mapped = apply_homography(homography, box)
            x0 = max(0, int(np.floor(mapped[:, 0].min())))
            x1 = min(width, int(np.ceil(mapped[:, 0].max())) + 1)
            y0 = max(0, int(np.floor(mapped[:, 1].min())))
            y1 = min(height, int(np.ceil(mapped[:, 1].max())) + 1)
            if x1 <= x0 or y1 <= y0:
                raise ValueError(f"patch {row},{col} falls outside the image")
            gx, gy = np.meshgrid(np.arange(x0, x1), np.arange(y0, y1))
            grid = np.stack([gx.ravel(), gy.ravel()], axis=1)
            normalized = apply_homography(inverse, grid)
            inside = (
                (np.abs(normalized[:, 0] - center_u) <= du)
                & (np.abs(normalized[:, 1] - center_v) <= dv)
            )
            pixels = rgb[gy.ravel()[inside], gx.ravel()[inside]]
            if len(pixels) == 0:
                raise ValueError(f"patch {row},{col} has no sampled pixels")
            median = np.median(pixels, axis=0)
            samples.append(
                {
                    "name": PALETTE[row * PATCH_COLS + col][0],
                    "rgb": [float(value) for value in median],
                    "rgb_std": [float(value) for value in pixels.std(axis=0)],
                    "pixel_count": int(len(pixels)),
                }
            )
    return {
        "samples": samples,
        "corners_pixels": resolved_corners.tolist(),
        "homography": homography.tolist(),
        "image_size": [width, height],
    }


def fit_linear_map(
    observed: np.ndarray,
    target: np.ndarray,
    model: str = "affine",
    regularization: float = 0.01,
    robust: bool = True,
    iterations: int = 6,
    clip_margin: float = 2.0 / 255.0,
) -> dict[str, Any]:
    if model not in {"affine", "3x3"}:
        raise ValueError("model must be 'affine' or '3x3'")
    observed_rgb = np.asarray(observed, dtype=np.float64).reshape(-1, 3)
    target_rgb = np.asarray(target, dtype=np.float64).reshape(-1, 3)
    if len(observed_rgb) != len(target_rgb):
        raise ValueError("observed and target must have the same patch count")
    if len(observed_rgb) < 4:
        raise ValueError("at least four patches are required")

    x_linear = srgb_to_linear(np.clip(observed_rgb, 0.0, 1.0))
    y_linear = srgb_to_linear(np.clip(target_rgb, 0.0, 1.0))
    sample_count = len(x_linear)
    use_offset = model == "affine"
    features = np.hstack([x_linear, np.ones((sample_count, 1))]) if use_offset else x_linear.copy()

    clipped = (
        (observed_rgb <= clip_margin) | (observed_rgb >= 1.0 - clip_margin)
    ).any(axis=1)
    base_weights = np.where(clipped, 0.25, 1.0)

    prior = np.zeros((3, features.shape[1]), dtype=np.float64)
    prior[:, :3] = np.eye(3)
    lam = max(0.0, float(regularization)) * sample_count
    weights = base_weights.copy()

    coefficients = np.zeros((features.shape[1], 3), dtype=np.float64)
    for iteration in range(max(1, iterations if robust else 1)):
        weighted_features = features.T * weights
        normal = weighted_features @ features + lam * np.eye(features.shape[1])
        right = weighted_features @ y_linear + lam * prior.T
        coefficients = np.linalg.solve(normal, right)
        if not robust or iteration == max(1, iterations) - 1:
            break
        residuals = np.linalg.norm(features @ coefficients - y_linear, axis=1)
        median = float(np.median(residuals))
        scale = max(median / 0.6745, 1e-4)
        cutoff = 2.5 * scale
        robust_weights = np.where(
            residuals <= cutoff, 1.0, cutoff / np.maximum(residuals, 1e-12)
        )
        weights = base_weights * robust_weights

    matrix = coefficients[:3, :].T
    offset = coefficients[3, :] if use_offset else np.zeros(3, dtype=np.float64)
    return {
        "model": model,
        "matrix": matrix,
        "offset": offset,
        "coefficients": coefficients,
        "weights": weights,
        "clipped_patch_count": int(clipped.sum()),
        "regularization": float(regularization),
        "robust": bool(robust),
    }


def apply_linear_map(
    rgb: np.ndarray, matrix: np.ndarray, offset: np.ndarray | None = None
) -> np.ndarray:
    linear = srgb_to_linear(np.clip(np.asarray(rgb, dtype=np.float64), 0.0, 1.0))
    mapped = linear @ np.asarray(matrix, dtype=np.float64).T
    if offset is not None:
        mapped = mapped + np.asarray(offset, dtype=np.float64)
    return linear_to_srgb(mapped)


def _stats(values: np.ndarray) -> dict[str, float]:
    return {
        "mean": float(np.mean(values)),
        "median": float(np.median(values)),
        "p95": float(np.percentile(values, 95)),
        "max": float(np.max(values)),
    }


def evaluate_fit(
    observed: np.ndarray,
    target: np.ndarray,
    matrix: np.ndarray,
    offset: np.ndarray,
    names: list[str] | None = None,
) -> dict[str, Any]:
    observed_rgb = np.asarray(observed, dtype=np.float64).reshape(-1, 3)
    target_rgb = np.asarray(target, dtype=np.float64).reshape(-1, 3)
    predicted = apply_linear_map(observed_rgb, matrix, offset)
    target_lab = srgb_to_lab(target_rgb)
    before = delta_e_ciede2000(srgb_to_lab(observed_rgb), target_lab)
    after = delta_e_ciede2000(srgb_to_lab(predicted), target_lab)
    label_list = names if names is not None else [f"patch_{index}" for index in range(len(observed_rgb))]
    patches = []
    for index in range(len(observed_rgb)):
        patches.append(
            {
                "name": label_list[index],
                "observed_srgb": [float(value) for value in observed_rgb[index]],
                "target_srgb": [float(value) for value in target_rgb[index]],
                "predicted_srgb": [float(value) for value in predicted[index]],
                "delta_e_before": float(before[index]),
                "delta_e_after": float(after[index]),
            }
        )
    return {
        "delta_e_before": _stats(before),
        "delta_e_after": _stats(after),
        "patches": patches,
    }


def build_lut(
    matrix: np.ndarray, offset: np.ndarray, size: int = 33
) -> np.ndarray:
    if size < 2:
        raise ValueError("LUT size must be at least 2")
    axis = np.linspace(0.0, 1.0, size)
    blue, green, red = np.meshgrid(axis, axis, axis, indexing="ij")
    grid = np.stack([red, green, blue], axis=-1)
    return apply_linear_map(grid, matrix, offset)


def write_cube(path: Path, lut: np.ndarray, title: str = "color_calibration") -> None:
    if lut.ndim != 4 or lut.shape[0] != lut.shape[1] or lut.shape[0] != lut.shape[2]:
        raise ValueError("LUT must have shape (N,N,N,3)")
    size = lut.shape[0]
    lines = [
        f"# {title}",
        f"TITLE \"{title}\"",
        f"LUT_3D_SIZE {size}",
        "DOMAIN_MIN 0.0 0.0 0.0",
        "DOMAIN_MAX 1.0 1.0 1.0",
    ]
    for blue_index in range(size):
        for green_index in range(size):
            for red_index in range(size):
                r, g, b = lut[blue_index, green_index, red_index]
                lines.append(f"{r:.6f} {g:.6f} {b:.6f}")
    path.write_text("\n".join(lines) + "\n", encoding="ascii")


def make_preview(
    rgb: np.ndarray,
    matrix: np.ndarray,
    offset: np.ndarray,
    max_size: int = 1600,
) -> np.ndarray:
    height, width = rgb.shape[:2]
    longest = max(height, width)
    if max_size > 0 and longest > max_size:
        scale = max_size / longest
        preview = Image.fromarray(
            (np.clip(rgb, 0.0, 1.0) * 255.0 + 0.5).astype(np.uint8), mode="RGB"
        ).resize((max(1, int(width * scale)), max(1, int(height * scale))))
        work = np.asarray(preview, dtype=np.float64) / 255.0
    else:
        work = rgb
    return apply_linear_map(work, matrix, offset)


def _warnings_for_fit(fit: dict[str, Any], evaluation: dict[str, Any], target_is_nominal: bool) -> list[str]:
    warnings: list[str] = []
    matrix = fit["matrix"]
    if np.linalg.cond(matrix) > 10.0:
        warnings.append(
            "fitted 3x3 matrix is ill-conditioned; check patch sampling and chart orientation"
        )
    if np.max(np.abs(matrix)) > 3.0 or np.min(np.diag(matrix)) < 0.2:
        warnings.append(
            "fitted matrix has an extreme coefficient; verify corners, direction and lighting"
        )
    before = evaluation["delta_e_before"]["mean"]
    after = evaluation["delta_e_after"]["mean"]
    if after >= before:
        warnings.append(
            "fit does not reduce mean DeltaE; verify input/target are the same chart and not inverted"
        )
    if target_is_nominal:
        warnings.append(
            "target reference is the nominal sRGB palette, not a measured exported frame"
        )
    warnings.append(
        "photograph-based approximation: capture-device white balance/colour response, "
        "LCD viewing angle, backlight and ambient reflections are included in the fit; "
        "not a colorimeter-certified calibration"
    )
    return warnings


def run_make_target(args: argparse.Namespace) -> int:
    image = make_target_image(args.width, args.height)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    image.save(args.output)
    if args.metadata:
        args.metadata.parent.mkdir(parents=True, exist_ok=True)
        args.metadata.write_text(
            json.dumps(target_metadata(args.width, args.height), indent=2, ensure_ascii=False)
            + "\n",
            encoding="utf-8",
        )
    summary = {
        "output": str(args.output),
        "width": args.width,
        "height": args.height,
        "patches": len(PALETTE),
    }
    print(json.dumps(summary, indent=2, ensure_ascii=False))
    return 0


def run_fit(args: argparse.Namespace) -> int:
    observed_rgb = load_rgb(args.input)
    observed_corners = parse_corners(args.input_corners) if args.input_corners else None
    observed_sampled = sample_patches(
        observed_rgb, observed_corners, threshold=args.auto_threshold
    )

    if args.target:
        target_rgb_image = load_rgb(args.target)
        target_corners = parse_corners(args.target_corners) if args.target_corners else None
        target_sampled = sample_patches(
            target_rgb_image, target_corners, threshold=args.auto_threshold
        )
        target_patch_rgb = np.asarray(
            [sample["rgb"] for sample in target_sampled["samples"]], dtype=np.float64
        )
        target_patch_names = [sample["name"] for sample in observed_sampled["samples"]]
        target_info: dict[str, Any] = {
            "source": str(args.target),
            "corners_pixels": target_sampled["corners_pixels"],
            "homography": target_sampled["homography"],
        }
        target_is_nominal = False
    else:
        target_patch_rgb = palette_srgb()
        target_patch_names = [name for name, _ in PALETTE]
        target_info = {"source": "nominal_palette", "srgb": target_patch_rgb.tolist()}
        target_is_nominal = True

    observed_patch_rgb = np.asarray(
        [sample["rgb"] for sample in observed_sampled["samples"]], dtype=np.float64
    )
    fit = fit_linear_map(
        observed_patch_rgb,
        target_patch_rgb,
        model=args.model,
        regularization=args.regularization,
        robust=not args.no_robust,
    )
    evaluation = evaluate_fit(
        observed_patch_rgb,
        target_patch_rgb,
        fit["matrix"],
        fit["offset"],
        names=target_patch_names,
    )
    warnings = _warnings_for_fit(fit, evaluation, target_is_nominal)

    report: dict[str, Any] = {
        "tool": "tools/color_calibrate.py",
        "input": str(args.input),
        "input_corners_pixels": observed_sampled["corners_pixels"],
        "input_homography": observed_sampled["homography"],
        "target": target_info,
        "model": fit["model"],
        "regularization": fit["regularization"],
        "robust": fit["robust"],
        "clipped_patch_count": fit["clipped_patch_count"],
        "matrix_linear_rgb": fit["matrix"].tolist(),
        "offset_linear_rgb": fit["offset"].tolist(),
        "patch_samples": [
            {
                "name": sample["name"],
                "rgb": sample["rgb"],
                "rgb_std": sample["rgb_std"],
                "pixel_count": sample["pixel_count"],
            }
            for sample in observed_sampled["samples"]
        ],
        "metrics": {
            "delta_e_before": evaluation["delta_e_before"],
            "delta_e_after": evaluation["delta_e_after"],
        },
        "patches": evaluation["patches"],
        "warnings": warnings,
        "notes": [
            "matrix maps linear-light sRGB input to linear-light sRGB output: out = A @ in + offset",
            "3x3 model sets offset to zero and is suitable as a candidate CCM; in-camera use still requires A7R II specific VPH/LCD register analysis",
            "for video LUT application, feed the generated .cube to ffmpeg lut3d or another 3D LUT capable tool",
        ],
    }

    if args.out_dir:
        out_dir = args.out_dir
        out_dir.mkdir(parents=True, exist_ok=True)
        report_path = out_dir / "color-calibration-report.json"
        lut = build_lut(fit["matrix"], fit["offset"], size=args.lut_size)
        lut_path = out_dir / "color-calibration.cube"
        write_cube(lut_path, lut)
        report["outputs"] = {
            "report": str(report_path),
            "lut_cube": str(lut_path),
        }
        if not args.no_preview:
            preview = make_preview(
                observed_rgb, fit["matrix"], fit["offset"], max_size=args.max_preview
            )
            preview_path = out_dir / "preview-corrected.png"
            save_rgb(preview_path, preview)
            report["outputs"]["preview"] = str(preview_path)
        report_path.write_text(
            json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
        )
        print(
            json.dumps(
                {
                    "report": str(report_path),
                    "lut_cube": str(lut_path),
                    "delta_e_before_mean": evaluation["delta_e_before"]["mean"],
                    "delta_e_after_mean": evaluation["delta_e_after"]["mean"],
                    "warnings": warnings,
                },
                indent=2,
                ensure_ascii=False,
            )
        )
    else:
        print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0


def run_apply(args: argparse.Namespace) -> int:
    report = json.loads(args.report.read_text(encoding="utf-8"))
    matrix = np.asarray(report["matrix_linear_rgb"], dtype=np.float64)
    offset = np.asarray(report["offset_linear_rgb"], dtype=np.float64)
    rgb = load_rgb(args.input)
    if args.max_size > 0:
        height, width = rgb.shape[:2]
        longest = max(height, width)
        if longest > args.max_size:
            scale = args.max_size / longest
            resized = Image.fromarray(
                (np.clip(rgb, 0.0, 1.0) * 255.0 + 0.5).astype(np.uint8), mode="RGB"
            ).resize((max(1, int(width * scale)), max(1, int(height * scale))))
            rgb = np.asarray(resized, dtype=np.float64) / 255.0
    corrected = apply_linear_map(rgb, matrix, offset)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    save_rgb(args.output, corrected)
    print(json.dumps({"output": str(args.output), "input": str(args.input)}, indent=2))
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)

    target_parser = subparsers.add_parser(
        "make-target", help="generate a 24-patch sRGB calibration target PNG"
    )
    target_parser.add_argument("--output", type=Path, required=True)
    target_parser.add_argument("--width", type=int, default=DEFAULT_WIDTH)
    target_parser.add_argument("--height", type=int, default=DEFAULT_HEIGHT)
    target_parser.add_argument("--metadata", type=Path)
    target_parser.set_defaults(func=run_make_target)

    fit_parser = subparsers.add_parser(
        "fit", help="fit a linear-RGB correction from a photographed target"
    )
    fit_parser.add_argument("--input", type=Path, required=True)
    fit_parser.add_argument(
        "--target",
        type=Path,
        help="reference image containing the same chart; omit to use nominal palette",
    )
    fit_parser.add_argument(
        "--input-corners",
        help="TLx TLy TRx TRy BRx BRy BLx BLy of the white target frame in the input image",
    )
    fit_parser.add_argument(
        "--target-corners",
        help="same corner format for the reference image; omit for auto-detection",
    )
    fit_parser.add_argument(
        "--auto-threshold", type=float, default=DEFAULT_AUTO_THRESHOLD
    )
    fit_parser.add_argument(
        "--model", choices=["affine", "3x3"], default="affine"
    )
    fit_parser.add_argument("--regularization", type=float, default=0.01)
    fit_parser.add_argument("--no-robust", action="store_true")
    fit_parser.add_argument("--out-dir", type=Path)
    fit_parser.add_argument("--lut-size", type=int, default=33)
    fit_parser.add_argument("--no-preview", action="store_true")
    fit_parser.add_argument("--max-preview", type=int, default=1600)
    fit_parser.set_defaults(func=run_fit)

    apply_parser = subparsers.add_parser(
        "apply", help="apply a saved calibration report to an image"
    )
    apply_parser.add_argument("--input", type=Path, required=True)
    apply_parser.add_argument("--report", type=Path, required=True)
    apply_parser.add_argument("--output", type=Path, required=True)
    apply_parser.add_argument("--max-size", type=int, default=0)
    apply_parser.set_defaults(func=run_apply)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
