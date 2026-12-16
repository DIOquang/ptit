"""Tải dataset WhiteBoard (Roboflow Universe) về định dạng YOLO.

Project chưa có version nào được generate nên không dùng được export chuẩn;
script này lấy ảnh gốc + box qua REST API rồi tự ghi nhãn YOLO.
Cần biến môi trường ROBOFLOW_API_KEY. Chạy: python scripts_download_roboflow.py
"""
import json, os, random, urllib.request, urllib.parse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

WS, PROJ = "b22dcvt415phms-workspace", "whiteboard-cjjba"
CLASSES = ["WhiteBoard", "Text", "Graph", "Math"]
OUT = Path(__file__).parent / "datasets" / "whiteboard"
KEY = os.environ["ROBOFLOW_API_KEY"]
API = f"https://api.roboflow.com/{WS}/{PROJ}"

def get(url, data=None):
    req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json", "User-Agent": "dataset-fetch"})
    return urllib.request.urlopen(req, timeout=60).read()

def list_ids():
    ids, off = [], 0
    while True:
        body = json.dumps({"offset": off, "limit": 100, "fields": ["id", "name"]}).encode()
        r = json.loads(get(f"{API}/search?api_key={KEY}", body))["results"]
        if not r: return ids
        ids += [(x["id"], x["name"]) for x in r]; off += len(r)

def fetch(item):
    iid, name = item
    img = json.loads(get(f"{API}/images/{iid}?api_key={KEY}"))["image"]
    a = img["annotation"]; W, H = a["width"], a["height"]
    lines = []
    for b in a["boxes"]:
        x, y, w, h = (float(b[k]) for k in "x y width height".split())
        lines.append(f'{CLASSES.index(b["label"])} {x/W:.6f} {y/H:.6f} {w/W:.6f} {h/H:.6f}')
    return iid, Path(name).stem, get(img["urls"]["original"]), "\n".join(lines)

def main():
    items = list_ids(); print(len(items), "ảnh")
    random.Random(42).shuffle(items)
    n_val = round(len(items) * 0.2)
    split = {i[0]: ("valid" if k < n_val else "train") for k, i in enumerate(items)}
    for s in ("train", "valid"):
        (OUT / "images" / s).mkdir(parents=True, exist_ok=True); (OUT / "labels" / s).mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(8) as ex:
        for iid, stem, jpg, lbl in ex.map(fetch, items):
            s = split[iid]
            (OUT / "images" / s / f"{stem}.jpg").write_bytes(jpg)
            (OUT / "labels" / s / f"{stem}.txt").write_text(lbl)
    names = "\n".join(f"  {i}: {c}" for i, c in enumerate(CLASSES))
    (OUT / "data.yaml").write_text(f"path: {OUT.resolve()}\ntrain: images/train\nval: images/valid\nnames:\n{names}\n")

main()
