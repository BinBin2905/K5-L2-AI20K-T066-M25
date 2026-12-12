"""pytest cho metrics.match_image + aggregates. Chạy: pytest tests/"""
import torch
from metrics import (
    LOC_IOU_MIN, match_image, aggregate_matches,
    detection_counts, confusion_matrix_block, per_class_block,
    image_level_block, threshold_sweep_block,
)


def _box(x1, y1, x2, y2): return [x1, y1, x2, y2]


def _mk(boxes, labels, scores=None):
    return {
        "boxes": torch.tensor(boxes, dtype=torch.float32) if boxes else torch.empty((0, 4)),
        "labels": torch.tensor(labels, dtype=torch.long) if labels else torch.empty(0, dtype=torch.long),
        "scores": torch.tensor(scores, dtype=torch.float32) if scores else torch.empty(0),
    }


def _check_identity(match, num_gt, num_pred):
    assert num_pred == (len(match["tp"]) + len(match["misclassified"])
                        + len(match["mislocalized"]) + len(match["fp"]))
    assert num_gt == (len(match["tp"]) + len(match["misclassified"])
                      + len(match["mislocalized"]) + len(match["fn"]))


def test_perfect():
    p = _mk([_box(0, 0, 10, 10)], [0], [0.9])
    g = _mk([_box(0, 0, 10, 10)], [0])
    m = match_image(p, g, 0.5)
    assert len(m["tp"]) == 1
    assert not m["misclassified"] and not m["mislocalized"]
    assert not m["fp"] and not m["fn"]
    _check_identity(m, 1, 1)


def test_wrong_class():
    p = _mk([_box(0, 0, 10, 10)], [1], [0.9])
    g = _mk([_box(0, 0, 10, 10)], [0])
    m = match_image(p, g, 0.5)
    assert len(m["misclassified"]) == 1
    _check_identity(m, 1, 1)


def test_mislocalized():
    p = _mk([_box(0, 0, 10, 10)], [0], [0.9])
    g = _mk([_box(4, 4, 14, 14)], [0])   # IoU ≈ 0.14
    m = match_image(p, g, 0.5)
    assert len(m["mislocalized"]) == 1
    _check_identity(m, 1, 1)


def test_fp_and_fn():
    p = _mk([_box(100, 100, 110, 110)], [0], [0.9])
    g = _mk([_box(0, 0, 10, 10)], [0])
    m = match_image(p, g, 0.5)
    assert len(m["fp"]) == 1 and len(m["fn"]) == 1
    _check_identity(m, 1, 1)


def test_empty_gt():
    p = _mk([_box(0, 0, 10, 10)], [0], [0.9])
    g = _mk([], [])
    m = match_image(p, g, 0.5)
    assert len(m["fp"]) == 1
    _check_identity(m, 0, 1)


def test_empty_pred():
    p = _mk([], [])
    g = _mk([_box(0, 0, 10, 10)], [0])
    m = match_image(p, g, 0.5)
    assert len(m["fn"]) == 1
    _check_identity(m, 1, 0)


def test_confusion_matrix_row_col_sums():
    # tp=1, misclass=1, misloc=1, fp=1, fn=1
    preds = [
        _mk([_box(0, 0, 10, 10)], [0], [0.9]),           # tp class 0
        _mk([_box(20, 20, 30, 30)], [1], [0.9]),         # misclass to class 1
        _mk([_box(40, 40, 50, 50)], [0], [0.9]),         # misloc class 0
        _mk([_box(80, 80, 90, 90)], [0], [0.9]),         # fp class 0
    ]
    gts = [
        _mk([_box(0, 0, 10, 10)], [0]),
        _mk([_box(20, 20, 30, 30)], [0]),
        _mk([_box(43, 43, 53, 53)], [0]),                # ~mislocalized
        _mk([_box(60, 60, 70, 70)], [0]),                # fn class 0
    ]
    matches = [match_image(p, g, 0.5) for p, g in zip(preds, gts)]
    cm = confusion_matrix_block(matches, preds, gts, class_ids_used=[0, 1])
    mat, bg = cm["matrix"], cm["bg_index"]
    for c in range(2):
        assert sum(mat[c]) == sum(len(g["boxes"]) for g in gts
                                  if any(int(l) == c for l in g["labels"]))
        assert sum(mat[i][c] for i in range(3)) == sum(
            len(p["boxes"]) for p in preds
            if any(int(l) == c for l in p["labels"]))


def test_per_image_aggregate_consistency():
    preds = [
        _mk([_box(0, 0, 10, 10)], [0], [0.9]),
        _mk([_box(20, 20, 30, 30)], [0], [0.8]),
        _mk([], []),
    ]
    gts = [
        _mk([_box(0, 0, 10, 10)], [0]),
        _mk([_box(20, 20, 30, 30), _box(100, 100, 110, 110)], [0, 0]),
        _mk([_box(50, 50, 60, 60)], [0]),
    ]
    matches = [match_image(p, g, 0.5) for p, g in zip(preds, gts)]
    agg = aggregate_matches(matches)
    d = detection_counts(agg, num_gt=4, num_pred=2)
    assert d["tp"] == 2 and d["fn"] == 2 and d["fp"] == 0


def test_image_level():
    preds = [_mk([_box(0, 0, 10, 10)], [0], [0.9]), _mk([], []),
             _mk([_box(0, 0, 5, 5)], [0], [0.9]), _mk([], [])]
    gts = [_mk([_box(0, 0, 10, 10)], [0]), _mk([_box(0, 0, 10, 10)], [0]),
           _mk([], []), _mk([], [])]
    ilvl = image_level_block(preds, gts)
    assert ilvl["tp"] == 1 and ilvl["fn"] == 1
    assert ilvl["fp"] == 1 and ilvl["tn"] == 1
