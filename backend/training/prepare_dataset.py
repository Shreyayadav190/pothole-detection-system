"""Prepare a pothole dataset for YOLO training.

Two input layouts are supported:
  --source yolo     A folder (any structure) containing images and same-named YOLO .txt label files.
                    All class ids are mapped to class 0 ("pothole") unless --pothole-class-id is given.
  --source rdd2022  The RDD2022 folder(s) with PASCAL-VOC XML annotations (e.g. India/train/images and
                    India/train/annotations/xmls). Only class D40 (pothole) boxes are kept.
                    Images with no pothole are kept as background images (up to --negative-ratio).
  --source voc      A folder containing images and same-named PASCAL-VOC XML files, recursively.
                    Only objects matching --class-name are kept.

Pipeline: collect pairs -> validate -> remove exact duplicates -> group near-duplicates/related frames
          -> reproducible group-wise 70/20/10 split (no leakage) -> write YOLO folders + data.yaml
          -> class/quality report -> optional preview images.

Run from the backend/ folder, e.g.:
  python training/prepare_dataset.py --source rdd2022 --input datasets/raw/RDD2022/India/train --preview 12
"""
import argparse
import hashlib
import json
import random
import re
import shutil
import xml.etree.ElementTree as ET
from collections import defaultdict
from pathlib import Path

import cv2

IMG_EXT = {".jpg", ".jpeg", ".png"}
BACKEND = Path(__file__).resolve().parents[1]


def find_images(root: Path):
    return sorted(p for p in root.rglob("*") if p.suffix.lower() in IMG_EXT)


def read_yolo_label(path: Path, pothole_id):
    boxes = []
    for line in path.read_text().splitlines():
        parts = line.split()
        if not parts:
            continue
        if len(parts) != 5:
            return None
        cls, *vals = parts
        try:
            cls = int(float(cls))
            x, y, w, h = map(float, vals)
        except ValueError:
            return None
        if not (0 <= x <= 1 and 0 <= y <= 1 and 0 < w <= 1 and 0 < h <= 1):
            return None
        if pothole_id is None or cls == pothole_id:
            boxes.append((0, x, y, w, h))
    return boxes


def read_voc_label(xml_path: Path, img_w, img_h, keep="D40"):
    boxes = []
    root = ET.parse(xml_path).getroot()
    for obj in root.findall("object"):
        name = (obj.findtext("name") or "").strip()
        if keep is not None and name.casefold() != keep.casefold():
            continue
        bb = obj.find("bndbox")
        x1, y1, x2, y2 = (float(bb.findtext(k)) for k in ("xmin", "ymin", "xmax", "ymax"))
        x1, x2 = max(0, min(x1, x2)), min(img_w, max(x1, x2))
        y1, y2 = max(0, min(y1, y2)), min(img_h, max(y1, y2))
        if x2 - x1 < 2 or y2 - y1 < 2:
            continue
        boxes.append((0, (x1 + x2) / 2 / img_w, (y1 + y2) / 2 / img_h, (x2 - x1) / img_w, (y2 - y1) / img_h))
    return boxes


def dhash(img, size=8):
    g = cv2.cvtColor(cv2.resize(img, (size + 1, size)), cv2.COLOR_BGR2GRAY)
    return int("".join("1" if v else "0" for v in (g[:, 1:] > g[:, :-1]).flatten()), 2)


def group_key(stem: str, frame_grouping: bool):
    stem = stem.split(".rf.")[0]  # Roboflow augmentation suffix
    if frame_grouping:
        stem = re.sub(r"[-_]?\d+$", "", stem)  # video frames: clip_0001, clip_0002 -> clip
    return stem


class DSU:
    def __init__(self):
        self.p = {}

    def find(self, a):
        self.p.setdefault(a, a)
        while self.p[a] != a:
            self.p[a] = self.p[self.p[a]]
            a = self.p[a]
        return a

    def union(self, a, b):
        self.p[self.find(a)] = self.find(b)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--source", choices=["yolo", "rdd2022", "voc"], required=True)
    ap.add_argument("--input", type=Path, required=True)
    ap.add_argument("--output", type=Path, default=BACKEND / "datasets" / "pothole")
    ap.add_argument("--pothole-class-id", type=int, default=None, help="(yolo) keep only this class id")
    ap.add_argument("--class-name", default="pothole", help="(voc) object name to keep (case-insensitive)")
    ap.add_argument("--negative-ratio", type=float, default=0.2, help="(rdd2022) background images per positive image")
    ap.add_argument("--train", type=float, default=0.7)
    ap.add_argument("--val", type=float, default=0.2)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--group-frames", action="store_true", help="group files whose names differ only by trailing numbers (video-frame datasets). Do NOT use with RDD2022: all files share one country prefix, so each country would collapse into a single group")
    ap.add_argument("--preview", type=int, default=0, help="save N preview images with boxes")
    a = ap.parse_args()

    images = find_images(a.input)
    if not images:
        raise SystemExit(f"No images found under {a.input}")
    xml_index = {p.stem: p for p in a.input.rglob("*.xml")} if a.source in {"rdd2022", "voc"} else {}
    txt_index = {p.stem: p for p in a.input.rglob("*.txt")} if a.source == "yolo" else {}

    stats = defaultdict(int)
    samples, seen_md5 = [], {}
    for img_path in images:
        img = cv2.imread(str(img_path))
        if img is None:
            stats["unreadable_image"] += 1
            continue
        h, w = img.shape[:2]
        if a.source == "yolo":
            lab = txt_index.get(img_path.stem)
            if lab is None:
                stats["missing_label"] += 1
                continue
            boxes = read_yolo_label(lab, a.pothole_class_id)
            if boxes is None:
                stats["invalid_label"] += 1
                continue
        else:
            xml = xml_index.get(img_path.stem)
            if xml is None:
                stats["missing_annotation"] += 1  # RDD2022 test split has no public labels
                continue
            try:
                keep = "D40" if a.source == "rdd2022" else a.class_name
                boxes = read_voc_label(xml, w, h, keep=keep)
            except (ET.ParseError, TypeError, ValueError):
                stats["invalid_label"] += 1
                continue
        md5 = hashlib.md5(img_path.read_bytes()).hexdigest()
        if md5 in seen_md5:
            stats["exact_duplicate"] += 1
            continue
        seen_md5[md5] = img_path
        samples.append({"path": img_path, "boxes": boxes, "hash": dhash(img), "key": group_key(img_path.stem, a.group_frames)})

    positives = [s for s in samples if s["boxes"]]
    negatives = [s for s in samples if not s["boxes"]]
    rng = random.Random(a.seed)
    if a.source == "rdd2022":
        rng.shuffle(negatives)
        negatives = negatives[: int(len(positives) * a.negative_ratio)]
        samples = positives + negatives
    else:
        samples = positives + negatives  # yolo: keep labelled negatives (empty txt files) too
    if not positives:
        raise SystemExit("No pothole boxes found. Check --source, --input and class ids.")

    # group near-duplicates (same dhash) and related frames/augmentations (same key) -> same split
    dsu = DSU()
    for i, s in enumerate(samples):
        dsu.union(f"i{i}", f"k:{s['key']}")
        dsu.union(f"i{i}", f"h:{s['hash']}")
    groups = defaultdict(list)
    for i, s in enumerate(samples):
        groups[dsu.find(f"i{i}")].append(s)
    glist = sorted(groups.values(), key=lambda g: g[0]["path"].name)
    rng.shuffle(glist)

    total = len(samples)
    targets = {"train": a.train * total, "val": a.val * total, "test": (1 - a.train - a.val) * total}
    split = {k: [] for k in targets}
    for g in glist:  # greedy: put each group in the split with the largest remaining deficit
        name = max(targets, key=lambda k: targets[k] - len(split[k]))
        split[name].extend(g)

    if a.output.exists():
        shutil.rmtree(a.output)
    cls_count = {k: 0 for k in split}
    for name, items in split.items():
        (a.output / "images" / name).mkdir(parents=True)
        (a.output / "labels" / name).mkdir(parents=True)
        for s in items:
            stem = hashlib.md5(str(s["path"]).encode()).hexdigest()[:10] + "_" + s["path"].stem[:40]
            shutil.copy2(s["path"], a.output / "images" / name / f"{stem}{s['path'].suffix.lower()}")
            lines = [f"{c} {x:.6f} {y:.6f} {bw:.6f} {bh:.6f}" for c, x, y, bw, bh in s["boxes"]]
            (a.output / "labels" / name / f"{stem}.txt").write_text("\n".join(lines))
            cls_count[name] += len(s["boxes"])

    (a.output / "data.yaml").write_text(
        f"path: {a.output.resolve().as_posix()}\ntrain: images/train\nval: images/val\ntest: images/test\n"
        "names:\n  0: pothole\n")
    report = {"source": a.source, "input": str(a.input), "seed": a.seed, "issues": dict(stats),
              "images": {k: len(v) for k, v in split.items()}, "pothole_boxes": cls_count,
              "background_images": {k: sum(1 for s in v if not s["boxes"]) for k, v in split.items()}}
    (a.output / "dataset_report.json").write_text(json.dumps(report, indent=2))
    print(json.dumps(report, indent=2))

    if a.preview:
        pdir = a.output / "preview"
        pdir.mkdir()
        for s in rng.sample(positives, min(a.preview, len(positives))):
            img = cv2.imread(str(s["path"]))
            h, w = img.shape[:2]
            for _, x, y, bw, bh in s["boxes"]:
                cv2.rectangle(img, (int((x - bw / 2) * w), int((y - bh / 2) * h)),
                              (int((x + bw / 2) * w), int((y + bh / 2) * h)), (0, 200, 255), 3)
            cv2.imwrite(str(pdir / s["path"].name), img)
        print(f"Preview images saved to {pdir}")


if __name__ == "__main__":
    main()
