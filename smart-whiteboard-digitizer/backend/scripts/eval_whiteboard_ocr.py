"""Đo CER/WER của khâu OCR trên bộ dữ liệu WhiteBoard (Roboflow) với đáp án chuẩn gán tay.

Đáp án chuẩn: docs/thesis_build/assets/whiteboard_ocr/gt.json (tách từ tập valid, 28 ảnh; mỗi mục có
bbox pixel của hộp chuẩn, lớp Text hoặc Math và chuỗi chuẩn). Mục không đọc được chắc chắn đã bị loại
khỏi tập (không đưa chuỗi đoán vào).

Cách chạy (CÓ gọi API trả phí: gpt-4o-mini cho vùng chữ; công thức chạy cục bộ bằng UniMERNet):
  cd smart-whiteboard-digitizer/backend && .venv/bin/python scripts/eval_whiteboard_ocr.py \
      ../datasets/whiteboard --out ../../docs/thesis_build/assets/whiteboard_ocr/results.json

Giống luồng của hệ thống sau khi giáo viên chỉnh vùng: hộp chuẩn được đưa vào analyze_image(step="full",
existing_regions=...) nên phép đo chỉ phản ánh nhận dạng nội dung, tách khỏi lỗi của bước bố cục.
"""
import argparse, json, sys, time, unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE.parent))
from dotenv import load_dotenv
load_dotenv(HERE.parent / ".env")
from PIL import Image
from eval_ai import edit_distance, normalize_text, normalize_latex

DEFAULT_GT = HERE.parent.parent.parent / "docs" / "thesis_build" / "assets" / "whiteboard_ocr" / "gt.json"
LABEL = {"Text": "text", "Math": "display_formula"}


def norm_math(s):
    """normalize_latex của eval_ai + bỏ khác biệt vô hại: dấu thập phân ',' và '.', \\cdots/\\ldots và '...'."""
    s = s.replace("\\cdots", "...").replace("\\ldots", "...").replace("\\dots", "...").replace("\\cdot", ".")
    return normalize_latex(s).replace(",", ".").replace("\\mathrm", "").replace("\\mathbf", "")


def score(kind, expected, predicted):
    norm = norm_math if kind == "Math" else normalize_text
    e, p = norm(expected), norm(predicted)
    d = edit_distance(e, p)
    out = {"dist": d, "len": len(e), "cer": round(d / max(1, len(e)), 4), "exact": e == p}
    if kind == "Text":
        ew, pw = e.split(), p.split()
        out["wdist"], out["wlen"] = edit_distance(ew, pw), len(ew)
        out["wer"] = round(out["wdist"] / max(1, len(ew)), 4)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("root"); ap.add_argument("--out", required=True)
    ap.add_argument("--gt", default=str(DEFAULT_GT)); ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--rescore", help="chấm lại từ results.json cũ, không gọi OCR/API")
    a = ap.parse_args()
    if a.rescore:
        rows = [{**r, **score(r["cls"], r["expected"], r["predicted"])} for r in json.loads(Path(a.rescore).read_text())["rows"]]
        return finish(rows, a.out)
    import mineru_service as ms
    items = json.loads(Path(a.gt).read_text())
    by_img = {}
    for it in items:
        by_img.setdefault(it["img"], []).append(it)
    names = sorted(by_img)[: a.limit or None]
    rows, t0 = [], time.time()
    for n, name in enumerate(names, 1):
        im = Image.open(Path(a.root) / "images" / "valid" / f"{name}.jpg").convert("RGB")
        w, h = im.size
        its = by_img[name]
        regs = [{"label": LABEL[i["cls"]], "bbox": {"x": i["bbox"][0] / w, "y": i["bbox"][1] / h,
                 "width": (i["bbox"][2] - i["bbox"][0]) / w, "height": (i["bbox"][3] - i["bbox"][1]) / h}} for i in its]
        res = ms.analyze_image(im, step="full", existing_regions=regs).to_dict()
        out = res["regions"]
        ok = len(out) == len(its)
        for k, it in enumerate(its):
            r = out[k] if ok else {}
            pred = (r.get("latex") or r.get("text") or "") if it["cls"] == "Math" else (r.get("text") or r.get("latex") or "")
            rows.append({"id": it["id"], "img": name, "cls": it["cls"], "expected": it["expected"], "predicted": pred,
                         "aligned": ok, **score(it["cls"], it["expected"], pred)})
        print(f"[{n}/{len(names)}] {name}: {len(its)} vùng, {time.time()-t0:.0f}s", flush=True)
    finish(rows, a.out)


def finish(rows, out_path):
    def agg(sel):
        if not sel:
            return {}
        s = {"n": len(sel), "cer_micro": sum(r["dist"] for r in sel) / max(1, sum(r["len"] for r in sel)),
             "cer_mean": sum(r["cer"] for r in sel) / len(sel), "exact": sum(r["exact"] for r in sel) / len(sel),
             "cer_le_20": sum(r["cer"] <= 0.2 for r in sel) / len(sel), "empty": sum(not r["predicted"].strip() for r in sel),
             "refusal": sum(r["predicted"].startswith(("Xin lỗi", "Không thể", "Tôi không", "Mình có thể", "I'm sorry", "I can't", "Sorry")) for r in sel),
             "wrong_nonempty": sum(r["cer"] > 0.5 and bool(r["predicted"].strip()) for r in sel)}
        cs = sorted(r["cer"] for r in sel); s["cer_median"] = cs[len(cs) // 2]
        if "wdist" in sel[0]:
            s["wer_micro"] = sum(r["wdist"] for r in sel) / max(1, sum(r["wlen"] for r in sel))
            s["wer_mean"] = sum(r["wer"] for r in sel) / len(sel)
        return s
    summary = {c: agg([r for r in rows if r["cls"] == c]) for c in ("Text", "Math")}
    summary["misaligned_images"] = sorted({r["img"] for r in rows if not r["aligned"]})
    Path(out_path).write_text(json.dumps({"summary": summary, "rows": rows}, ensure_ascii=False, indent=1))
    print(json.dumps(summary, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
