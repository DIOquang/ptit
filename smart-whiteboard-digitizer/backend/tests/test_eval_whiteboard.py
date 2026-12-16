"""Kiểm tra phần chấm điểm của scripts/eval_whiteboard_ocr.py và eval_iou_nested.py (không gọi mô hình)."""
import json

from scripts.eval_whiteboard_ocr import norm_math, score


def test_math_normalisation_ignores_harmless_differences():
    assert norm_math("a = 0,3 mm") == norm_math("a = 0 . 3 m m")
    assert norm_math("U_1 + ... + U_n") == norm_math("U _ { 1 } + \\cdots + U _ { n }")


def test_score_text_and_math():
    s = score("Text", "Tìm số cực đại", "tìm số  cực đại")
    assert s["exact"] and s["cer"] == 0 and s["wer"] == 0
    s = score("Text", "a b c d", "a x c d")
    assert s["wer"] == 0.25
    s = score("Math", "x_M = 1,5 mm", "")
    assert s["cer"] == 1.0 and not s["exact"]


def test_iou_nested_counts_contained_box_as_kept(tmp_path):
    from scripts.eval_iou_nested import main
    import sys
    labels = tmp_path / "labels" / "valid"; labels.mkdir(parents=True)
    # Graph lớn chứa Text nhỏ (IoU = 0,04): được giữ; hai Text gần trùng khít (IoU > 0,8): bị loại.
    (labels / "a.txt").write_text("2 0.5 0.5 0.8 0.8\n1 0.5 0.5 0.1 0.2\n1 0.1 0.1 0.1 0.1\n1 0.1 0.1 0.1 0.095\n")
    out = tmp_path / "o.json"
    sys.argv = ["x", str(tmp_path), "--out", str(out)]
    main()
    r = json.loads(out.read_text())
    assert r["pairs_removed_iou_gt_08"] == 1 and r["pairs_nested_kept"] == 1
