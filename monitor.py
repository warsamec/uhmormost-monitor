import cv2
import numpy as np
import requests, time, json, yaml, os
from datetime import datetime, timezone

CONFIG_PATH = "config.yaml"
DOCS_DIR = "docs"
LATEST_PATH = os.path.join(DOCS_DIR, "latest.jpg")
ANNOTATED_PATH = os.path.join(DOCS_DIR, "annotated.jpg")
STATUS_PATH = os.path.join(DOCS_DIR, "status.json")

def load_config():
    with open(CONFIG_PATH, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)

def fetch_image(url, timeout=20):
    r = requests.get(url, timeout=timeout, headers={"User-Agent": "lane-monitor/1.0"})
    r.raise_for_status()
    return np.frombuffer(r.content, np.uint8)

def edge_density_score(gray_roi, edge_thresh_lower=80):
    edges = cv2.Canny(gray_roi, edge_thresh_lower, edge_thresh_lower * 2)
    score = edges.mean() / 255.0  # 0..1 (průměrná "hranovitost")
    return score, edges

def annotate(image, lane_results):
    annotated = image.copy()
    for lane in lane_results:
        x, y, w, h = lane["roi"]
        color = (0, 200, 0) if lane["active"] else (0, 0, 200)
        cv2.rectangle(annotated, (x, y), (x+w, y+h), color, 2)
        label = f'{lane["name"]}: {"OPEN" if lane["active"] else "CLOSED"} ({lane["score"]:.3f})'
        cv2.putText(annotated, label, (x, y-8), cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2, cv2.LINE_AA)
    return annotated

def main():
    os.makedirs(DOCS_DIR, exist_ok=True)
    cfg = load_config()
    url = cfg["source_url"]
    lanes = cfg["lanes"]
    edge_thr = cfg.get("edge_threshold", 80)
    lane_thr = cfg.get("lane_score_threshold", 0.015)
    contrast_min_std = cfg.get("contrast_min_std", 15)

    # Fetch & decode
    data = fetch_image(url)
    img = cv2.imdecode(data, cv2.IMREAD_COLOR)
    if img is None:
        raise RuntimeError("Cannot decode image")

    # Save raw latest
    cv2.imwrite(LATEST_PATH, img)

    # Prepare grayscale once
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

    lane_results = []
    open_count = 0
    for lane in lanes:
        x, y, w, h = lane["roi"]
        roi = gray[y:y+h, x:x+w]
        if roi.size == 0:
            lane_results.append({**lane, "active": False, "score": 0.0})
            continue
        score, edges = edge_density_score(roi, edge_thr)
        contrast = float(roi.std())

        # Heuristika: Nestačí jen hrany, nutná i minimální "živost" (kontrast), jinak jde často o kužely/stavbu
        active = (score >= lane_thr) and (contrast >= contrast_min_std)

        lane_results.append({
            "name": lane["name"],
            "roi": lane["roi"],
            "score": float(score),
            "contrast": float(contrast),
            "active": bool(active),
        })
        if active:
            open_count += 1

    annotated = annotate(img, lane_results)
    cv2.imwrite(ANNOTATED_PATH, annotated)

    status = {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "source_url": url,
        "lanes_total": len(lanes),
        "lanes_open": open_count,
        "all_open": (open_count == len(lanes)),
        "lanes": lane_results,
        "images": {
            "latest": "latest.jpg",
            "annotated": "annotated.jpg"
        }
    }
    with open(STATUS_PATH, "w", encoding="utf-8") as f:
        json.dump(status, f, ensure_ascii=False, indent=2)

    print(json.dumps({
        "summary": f"{open_count}/{len(lanes)} lanes considered ACTIVE",
        "all_open": (open_count == len(lanes))
    }))

if __name__ == "__main__":
    main()
