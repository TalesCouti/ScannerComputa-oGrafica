"""Generate authorized demo images and evaluate the scanner on fixed scenes."""

import json
from pathlib import Path
import sys

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scanner import detect_document, encode_png, evaluate_corners  # noqa: E402


def scene(index: int) -> tuple[np.ndarray, np.ndarray, str]:
    """Create a synthetic desk, sheet, shadow, and known document corners."""
    rng = np.random.default_rng(2026 + index)
    category = "clara" if index < 5 else "sombra" if index < 8 else "baixo_contraste"
    background = (85, 120, 155) if category != "baixo_contraste" else (160, 160, 160)
    paper = (235, 237, 239) if category != "baixo_contraste" else (190, 190, 190)
    image = np.full((700, 900, 3), background, dtype=np.uint8)
    if category != "baixo_contraste":
        for y in range(0, 700, 19):
            cv2.line(image, (0, y), (899, y), (78, 110, 141), 1)
    drift_x = int(rng.integers(-25, 26))
    drift_y = int(rng.integers(-14, 15))
    corners = np.array([
        [225 + drift_x, 65 + drift_y],
        [625 + drift_x, 82 + drift_y],
        [662 + drift_x, 625 + drift_y],
        [189 + drift_x, 638 + drift_y],
    ], dtype=np.int32)
    cv2.fillConvexPoly(image, corners, paper)
    cv2.putText(image, "DOCUMENTO FICTICIO", (255 + drift_x, 180 + drift_y),
                cv2.FONT_HERSHEY_SIMPLEX, 0.8, (50, 50, 50), 2)
    for line in range(5):
        y = 250 + line * 65 + drift_y
        cv2.line(image, (260 + drift_x, y), (590 + drift_x, y), (100, 100, 100), 2)
    if category == "sombra":
        gradient = np.linspace(1.0, 0.62, 700, dtype=np.float32)[:, None, None]
        image = np.clip(image.astype(np.float32) * gradient, 0, 255).astype(np.uint8)
    if index in (4, 7, 9):
        image = cv2.GaussianBlur(image, (5, 5), 1.2)
    return image, corners, category


def main() -> None:
    rows = []
    example_dir = ROOT / "examples"
    result_dir = ROOT / "results"
    example_dir.mkdir(exist_ok=True)
    result_dir.mkdir(exist_ok=True)
    for index in range(10):
        image, reference, category = scene(index)
        result = detect_document(image)
        row = {"case": index + 1, "category": category,
               "detected": result.corners is not None,
               "latency_ms": round(result.elapsed_ms, 2)}
        if result.corners is not None:
            iou, error = evaluate_corners(result.corners, reference, image.shape)
            row.update(iou=round(iou, 4), corner_error_pct_diagonal=round(error, 3))
        rows.append(row)
        if index == 0:
            (example_dir / "entrada_sintetica.png").write_bytes(encode_png(image))
            (example_dir / "resultado_sintetico.png").write_bytes(encode_png(result.scanned))
            (example_dir / "referencia.json").write_text(
                json.dumps({"corners_tl_tr_br_bl": reference.tolist()}, indent=2),
                encoding="utf-8")
        if index == 8:
            (example_dir / "falha_baixo_contraste.png").write_bytes(encode_png(image))

    detected = [row for row in rows if row["detected"]]
    summary = {
        "sample_size": len(rows),
        "detected": len(detected),
        "detection_rate": round(len(detected) / len(rows), 3),
        "mean_iou_detected": round(float(np.mean([r["iou"] for r in detected])), 4) if detected else None,
        "mean_corner_error_pct_diagonal_detected": round(float(np.mean(
            [r["corner_error_pct_diagonal"] for r in detected])), 3) if detected else None,
        "mean_latency_ms": round(float(np.mean([r["latency_ms"] for r in rows])), 2),
    }
    payload = {"method": "10 synthetic scenes, fixed seeds 2026-2035; local CPU",
               "summary": summary, "cases": rows}
    (result_dir / "metrics.json").write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(summary, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
