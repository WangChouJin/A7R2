from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from tools.color_calibrate import (
    apply_linear_map,
    build_lut,
    delta_e_ciede2000,
    detect_frame_corners,
    evaluate_fit,
    find_homography,
    apply_homography,
    fit_linear_map,
    frame_corners_normalized,
    linear_to_srgb,
    main,
    make_target_image,
    palette_srgb,
    sample_patches,
    save_rgb,
    srgb_to_linear,
    write_cube,
)


def test_ciede2000_matches_reference_pairs() -> None:
    pairs = [
        ((50.0000, 2.6772, -79.7751), (50.0000, 0.0000, -82.7485), 2.0425),
        ((50.0000, 3.1571, -77.2803), (50.0000, 0.0000, -82.7485), 2.8615),
        ((50.0000, 2.8361, -74.0200), (50.0000, 0.0000, -82.7485), 3.4412),
        ((50.0000, -1.3802, -84.2814), (50.0000, 0.0000, -82.7485), 1.0000),
        ((50.0000, 0.0000, 0.0000), (50.0000, -1.0000, 2.0000), 2.3669),
        ((50.0000, 2.4900, -0.0010), (50.0000, -2.4900, 0.0009), 7.1792),
        ((50.0000, 2.5000, 0.0000), (50.0000, 0.0000, -2.5000), 4.3065),
        ((50.0000, 2.5000, 0.0000), (73.0000, 25.0000, -18.0000), 27.1492),
        ((50.0000, 2.5000, 0.0000), (61.0000, -5.0000, 29.0000), 22.8977),
        ((50.0000, 2.5000, 0.0000), (56.0000, -27.0000, -3.0000), 31.9030),
        ((50.0000, 2.5000, 0.0000), (58.0000, 24.0000, 15.0000), 19.4535),
        ((50.0000, 2.5000, 0.0000), (50.0000, 3.1736, 0.5854), 1.0000),
        ((60.2574, -34.0099, 36.2677), (60.4626, -34.1751, 39.4387), 1.2644),
        ((35.0831, -44.1164, 3.7933), (35.0232, -40.0716, 1.5901), 1.8645),
        ((90.8027, -2.0831, 1.4410), (91.1528, -1.6435, 0.0447), 1.4441),
        ((6.7747, -0.2908, -2.4247), (5.8714, -0.0985, -2.2286), 0.6377),
    ]
    first = np.asarray([pair[0] for pair in pairs], dtype=np.float64)
    second = np.asarray([pair[1] for pair in pairs], dtype=np.float64)
    expected = np.asarray([pair[2] for pair in pairs], dtype=np.float64)
    actual = delta_e_ciede2000(first, second)
    assert np.allclose(actual, expected, atol=1e-3)


def test_srgb_roundtrip_and_homography() -> None:
    values = np.linspace(0.0, 1.0, 11)
    rgb = np.stack([values, values[::-1], values], axis=-1)
    assert np.allclose(linear_to_srgb(srgb_to_linear(rgb)), rgb, atol=1e-9)

    source = frame_corners_normalized()
    destination = np.asarray(
        [[40.0, 30.0], [760.0, 60.0], [730.0, 570.0], [70.0, 540.0]],
        dtype=np.float64,
    )
    homography = find_homography(source, destination)
    mapped = apply_homography(homography, source)
    assert np.allclose(mapped, destination, atol=1e-6)


def test_generated_target_samples_back_to_palette() -> None:
    width, height = 800, 600
    image = make_target_image(width, height)
    rgb = np.asarray(image, dtype=np.float64) / 255.0
    corners = frame_corners_normalized() * np.asarray([width, height], dtype=np.float64)
    sampled = sample_patches(rgb, corners)
    patch_rgb = np.asarray([sample["rgb"] for sample in sampled["samples"]], dtype=np.float64)
    assert np.allclose(patch_rgb, palette_srgb(), atol=1.5 / 255.0)
    assert all(sample["pixel_count"] > 0 for sample in sampled["samples"])


def test_auto_detect_frame_corners_on_generated_target() -> None:
    width, height = 800, 600
    image = make_target_image(width, height)
    rgb = np.asarray(image, dtype=np.float64) / 255.0
    expected = frame_corners_normalized() * np.asarray([width, height], dtype=np.float64)
    detected = np.asarray(detect_frame_corners(rgb), dtype=np.float64)
    distances = np.linalg.norm(detected - expected, axis=1)
    assert float(distances.max()) < 15.0


def _simulated_cast() -> tuple[np.ndarray, np.ndarray]:
    matrix = np.asarray(
        [[0.82, 0.05, 0.02], [0.03, 0.94, 0.02], [0.05, 0.03, 0.76]],
        dtype=np.float64,
    )
    offset = np.asarray([0.012, 0.006, 0.018], dtype=np.float64)
    return matrix, offset


def test_fit_recovers_affine_cast_and_reduces_delta_e() -> None:
    target = palette_srgb()
    cast_matrix, cast_offset = _simulated_cast()
    observed_linear = srgb_to_linear(target) @ cast_matrix.T + cast_offset
    observed = linear_to_srgb(observed_linear)

    fit = fit_linear_map(
        observed,
        target,
        model="affine",
        regularization=1e-9,
        robust=False,
    )
    expected_matrix = np.linalg.inv(cast_matrix)
    expected_offset = -expected_matrix @ cast_offset
    assert np.allclose(fit["matrix"], expected_matrix, atol=2e-3)
    assert np.allclose(fit["offset"], expected_offset, atol=2e-3)

    evaluation = evaluate_fit(observed, target, fit["matrix"], fit["offset"])
    assert evaluation["delta_e_after"]["mean"] < evaluation["delta_e_before"]["mean"] * 0.1


def test_fit_3x3_model_has_zero_offset() -> None:
    target = palette_srgb()
    cast_matrix, _ = _simulated_cast()
    observed = linear_to_srgb(srgb_to_linear(target) @ cast_matrix.T)
    fit = fit_linear_map(observed, target, model="3x3", regularization=1e-6)
    assert np.allclose(fit["offset"], 0.0)
    assert fit["matrix"].shape == (3, 3)


def test_build_and_write_identity_lut(tmp_path: Path) -> None:
    size = 5
    lut = build_lut(np.eye(3), np.zeros(3), size=size)
    assert lut.shape == (size, size, size, 3)
    red_index, green_index, blue_index = 3, 1, 2
    expected = np.asarray(
        [red_index / 4.0, green_index / 4.0, blue_index / 4.0], dtype=np.float64
    )
    assert np.allclose(lut[blue_index, green_index, red_index], expected, atol=1e-5)

    path = tmp_path / "identity.cube"
    write_cube(path, lut, title="identity test")
    lines = path.read_text(encoding="ascii").splitlines()
    data_start = 5
    assert len(lines) == data_start + size**3
    assert lines[2] == f"LUT_3D_SIZE {size}"
    second_data = np.asarray([float(value) for value in lines[data_start + 1].split()])
    assert np.allclose(second_data, lut[0, 0, 1], atol=1e-5)


def test_fit_cli_end_to_end_with_simulated_lcd_photo(tmp_path: Path) -> None:
    width, height = 800, 600
    target_image = make_target_image(width, height)
    target_rgb = np.asarray(target_image, dtype=np.float64) / 255.0
    cast_matrix, cast_offset = _simulated_cast()
    photo_rgb = apply_linear_map(target_rgb, cast_matrix, cast_offset)
    photo_path = tmp_path / "simulated_lcd_photo.png"
    save_rgb(photo_path, photo_rgb)

    corners = frame_corners_normalized() * np.asarray([width, height], dtype=np.float64)
    corner_text = " ".join(f"{value:.2f}" for value in corners.reshape(-1))

    out_dir = tmp_path / "fit"
    exit_code = main(
        [
            "fit",
            "--input",
            str(photo_path),
            "--input-corners",
            corner_text,
            "--model",
            "affine",
            "--regularization",
            "1e-5",
            "--out-dir",
            str(out_dir),
            "--max-preview",
            "400",
        ]
    )
    assert exit_code == 0
    report_path = out_dir / "color-calibration-report.json"
    lut_path = out_dir / "color-calibration.cube"
    preview_path = out_dir / "preview-corrected.png"
    assert report_path.exists()
    assert lut_path.exists()
    assert preview_path.exists()

    report = json.loads(report_path.read_text(encoding="utf-8"))
    metrics = report["metrics"]
    assert metrics["delta_e_after"]["mean"] < metrics["delta_e_before"]["mean"] * 0.1
    matrix = np.asarray(report["matrix_linear_rgb"], dtype=np.float64)
    assert np.allclose(matrix, np.linalg.inv(cast_matrix), atol=2e-2)

    applied_path = tmp_path / "applied.png"
    apply_code = main(
        [
            "apply",
            "--input",
            str(photo_path),
            "--report",
            str(report_path),
            "--output",
            str(applied_path),
        ]
    )
    assert apply_code == 0
    assert applied_path.exists()
