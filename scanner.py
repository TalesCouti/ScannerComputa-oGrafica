"""Document detection, perspective correction, and evaluation."""

from dataclasses import dataclass
from time import perf_counter

import cv2
import numpy as np


MAX_BYTES = 20 * 1024 * 1024
MAX_PIXELS = 24_000_000


@dataclass
class ScanResult:
    original: np.ndarray
    resized: np.ndarray
    gray: np.ndarray
    edges: np.ndarray
    mask: np.ndarray | None
    overlay: np.ndarray
    scanned: np.ndarray | None
    corners: np.ndarray | None  # Coordinates in the original image, TL, TR, BR, BL
    elapsed_ms: float


def decode_image(data: bytes) -> np.ndarray:
    if not data or len(data) > MAX_BYTES:
        raise ValueError("Envie uma imagem válida de até 20 MB.")
    raw = np.frombuffer(data, dtype=np.uint8)
    try:
        image = cv2.imdecode(raw, cv2.IMREAD_COLOR)
    except cv2.error as exc:
        raise ValueError("Não foi possível abrir a imagem. Use JPG, PNG ou WebP.") from exc
    if image is None or image.ndim != 3:
        raise ValueError("Não foi possível abrir a imagem. Use JPG, PNG ou WebP.")
    if image.shape[0] * image.shape[1] > MAX_PIXELS:
        raise ValueError("A imagem excede 24 megapixels.")
    return image


def order_corners(points: np.ndarray) -> np.ndarray:
    """Return four points clockwise, starting at the visual top-left."""
    pts = np.asarray(points, dtype=np.float32).reshape(4, 2)
    sums = pts.sum(axis=1)
    diffs = np.diff(pts, axis=1).ravel()
    indices = [int(np.argmin(sums)), int(np.argmin(diffs)),
               int(np.argmax(sums)), int(np.argmax(diffs))]
    if len(set(indices)) != 4:
        # The sum/difference shortcut can tie on a rotated square.
        center = pts.mean(axis=0)
        angles = np.arctan2(pts[:, 1] - center[1], pts[:, 0] - center[0])
        pts = pts[np.argsort(angles)]
        start = int(np.argmin(pts.sum(axis=1)))
        return np.roll(pts, -start, axis=0)
    return pts[indices]


def quadrilateral_from_contours(contours: list[np.ndarray], minimum: float,
                                image_area: int) -> np.ndarray | None:
    """Find a document-sized convex quadrilateral among the largest contours."""
    for contour in sorted(contours, key=cv2.contourArea, reverse=True):
        area = cv2.contourArea(contour)
        if area < minimum:
            break
        if area > image_area * 0.95:
            continue  # Usually the entire frame, not a document.
        perimeter = cv2.arcLength(contour, True)
        for fraction in (0.015, 0.025, 0.035, 0.05):
            polygon = cv2.approxPolyDP(contour, fraction * perimeter, True)
            if len(polygon) == 4 and cv2.isContourConvex(polygon):
                return order_corners(polygon)
    return None


def detect_document(image: np.ndarray, edge_low: int = 55,
                    min_area_percent: int = 15, max_side: int = 1200) -> ScanResult:
    if not 1 <= edge_low <= 200 or not 1 <= min_area_percent <= 80:
        raise ValueError("Parâmetros de detecção fora dos limites permitidos.")
    started = perf_counter()
    height, width = image.shape[:2]
    scale = min(1.0, max_side / max(height, width))
    size = (max(1, round(width * scale)), max(1, round(height * scale)))
    resized = cv2.resize(image, size, interpolation=cv2.INTER_AREA) if scale < 1 else image.copy()

    # Three documented preprocessing operations: grayscale, blur, morphology.
    gray = cv2.cvtColor(resized, cv2.COLOR_BGR2GRAY)
    blurred = cv2.GaussianBlur(gray, (5, 5), 0)
    edges = cv2.Canny(blurred, edge_low, min(255, edge_low * 3))
    kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (5, 5))
    edges = cv2.morphologyEx(edges, cv2.MORPH_CLOSE, kernel)

    image_area = resized.shape[0] * resized.shape[1]
    minimum = image_area * min_area_percent / 100
    contours, _ = cv2.findContours(edges, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)
    selected = quadrilateral_from_contours(contours, minimum, image_area)
    mask = None
    if selected is None:
        # White/gray paper often has weak, broken edges but much lower saturation
        # than a wood or colored desk. Try conservative saturation thresholds.
        hsv = cv2.cvtColor(resized, cv2.COLOR_BGR2HSV)
        for saturation_max in (15, 20, 30):
            candidate = cv2.inRange(hsv, (0, 0, 80), (179, saturation_max, 255))
            candidate = cv2.morphologyEx(candidate, cv2.MORPH_CLOSE,
                                         cv2.getStructuringElement(cv2.MORPH_RECT, (13, 13)))
            candidate = cv2.morphologyEx(candidate, cv2.MORPH_OPEN,
                                         cv2.getStructuringElement(cv2.MORPH_RECT, (5, 5)))
            contours, _ = cv2.findContours(candidate, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            selected = quadrilateral_from_contours(contours, minimum, image_area)
            if selected is not None:
                mask = candidate
                break

    overlay = resized.copy()
    scanned = corners = None
    if selected is not None:
        corners = selected / scale
        layer = overlay.copy()
        cv2.fillPoly(layer, [selected.astype(np.int32)], (45, 180, 75))
        overlay = cv2.addWeighted(layer, 0.20, overlay, 0.80, 0)
        cv2.polylines(overlay, [selected.astype(np.int32)], True, (30, 185, 60), 3)
        for index, point in enumerate(selected.astype(np.int32), start=1):
            x, y = map(int, point)
            cv2.circle(overlay, (x, y), 7, (0, 90, 255), -1)
            cv2.putText(overlay, str(index), (x + 9, y - 9),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 90, 255), 2)
        tl, tr, br, bl = corners
        out_width = round(max(np.linalg.norm(tr - tl), np.linalg.norm(br - bl)))
        out_height = round(max(np.linalg.norm(bl - tl), np.linalg.norm(br - tr)))
        if out_width >= 20 and out_height >= 20:
            # Clamp unusually large output from a malformed or extreme quadrilateral.
            output_scale = min(1.0, 2400 / max(out_width, out_height))
            out_width = max(20, round(out_width * output_scale))
            out_height = max(20, round(out_height * output_scale))
            target = np.float32([[0, 0], [out_width - 1, 0],
                                 [out_width - 1, out_height - 1], [0, out_height - 1]])
            transform = cv2.getPerspectiveTransform(corners.astype(np.float32), target)
            scanned = cv2.warpPerspective(image, transform, (out_width, out_height))

    elapsed_ms = (perf_counter() - started) * 1000
    return ScanResult(image, resized, gray, edges, mask, overlay, scanned, corners, elapsed_ms)


def evaluate_corners(predicted: np.ndarray, reference: np.ndarray,
                     image_shape: tuple[int, ...]) -> tuple[float, float]:
    """Return polygon IoU and mean corner error as percent of image diagonal."""
    height, width = image_shape[:2]
    actual = order_corners(reference)
    predicted = order_corners(predicted)
    if cv2.contourArea(actual) < 1 or cv2.contourArea(predicted) < 1:
        raise ValueError("Os quatro pontos precisam formar uma folha válida.")
    mask_a = np.zeros((height, width), np.uint8)
    mask_b = np.zeros((height, width), np.uint8)
    cv2.fillPoly(mask_a, [np.round(actual).astype(np.int32)], 1)
    cv2.fillPoly(mask_b, [np.round(predicted).astype(np.int32)], 1)
    intersection = np.count_nonzero(mask_a & mask_b)
    union = np.count_nonzero(mask_a | mask_b)
    iou = intersection / union if union else 0.0
    mean_error = np.linalg.norm(predicted - actual, axis=1).mean()
    return iou, float(100 * mean_error / np.hypot(width, height))


def encode_png(image: np.ndarray) -> bytes:
    ok, buffer = cv2.imencode(".png", image)
    if not ok:
        raise ValueError("Não foi possível gerar o arquivo PNG.")
    return buffer.tobytes()
