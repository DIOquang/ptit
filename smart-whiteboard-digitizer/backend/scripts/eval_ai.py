"""
Đánh giá nhận dạng chữ, công thức, sinh câu hỏi và chatbot qua API của hệ thống đang chạy.
(Gọi mô hình thật bằng khóa của server: có phát sinh chi phí.)

  export EVAL_EMAIL=... EVAL_PASSWORD=...      # tài khoản giáo viên
  python backend/scripts/eval_ai.py docs/thesis_build/assets/ai_cases/cases.json --base http://127.0.0.1:8000

cases.json (ảnh tính từ thư mục chứa file này):
  {"boards": [{"image": "video1_s1.jpg", "name": "Video 1",
               "items": [{"id": "t01", "kind": "ocr",     "bbox": [x0, y0, x1, y1], "expected": "Định luật II Newton"},
                         {"id": "f01", "kind": "formula", "bbox": [x0, y0, x1, y1], "expected": "I=\\frac{q}{t}"}]}],
   "chat":   [{"question": "...", "expected": "ý chính cần có"}]}

Với mỗi ảnh bảng, script gọi /api/mineru/analyze (bố cục + OCR + công thức, như người dùng
tải ảnh lên), ghép các vùng hệ thống phát hiện với từng mục chuẩn theo vị trí (tâm vùng
nằm trong khung bbox, tính bằng pixel) và chấm:
  * OCR: CER và WER sau khi chuẩn hóa (NFC, bỏ khác biệt hoa/thường, gộp khoảng trắng);
  * công thức: CER trên LaTeX đã chuẩn hóa (bỏ $, khoảng trắng, \\left, \\right ...).
Mục không có vùng nào được phát hiện tính là "không phát hiện" (CER = 1).

Sinh câu hỏi: từ cùng ảnh bảng, tạo flashcard rồi câu hỏi trắc nghiệm bằng đúng prompt và lược
đồ của frontend (src/lib/gemini.ts) qua proxy /api/openai, theo hai nguồn: (a) chữ do chính
hệ thống nhận dạng, (b) nội dung chuẩn gán nhãn tay. So sánh hai nguồn tách lỗi do OCR khỏi
lỗi do khâu sinh. Câu hỏi và chatbot do người chấm: điền "human_score" (1/0) và "note".
"""
import argparse
import base64
import json
import mimetypes
import os
import re
import time
import unicodedata

import httpx

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_OUT = os.path.join(HERE, "..", "..", "..", "docs", "thesis_build", "assets", "ai_eval.json")
MAX_FLASHCARDS = 5  # như src/lib/gemini.ts


def edit_distance(a, b) -> int:
    previous = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        current = [i]
        for j, y in enumerate(b, 1):
            current.append(min(previous[j] + 1, current[j - 1] + 1, previous[j - 1] + (x != y)))
        previous = current
    return previous[-1]


def normalize_text(s: str) -> str:
    return " ".join(unicodedata.normalize("NFC", s).casefold().split())


def normalize_latex(s: str) -> str:
    s = re.sub(r"\$|\\left|\\right|\\,|\\;|\\ |~|\s", "", s)
    s = s.replace("\\cdot", ".").replace("\\times", "x").replace("\\mathrm", "").replace("\\text", "")
    s = re.sub(r"\\(?:mathcal|mathbf|boldsymbol)", "", s)
    return s.replace("{", "").replace("}", "")


def cer(expected: str, predicted: str) -> float:
    return round(edit_distance(expected, predicted) / max(1, len(expected)), 4)


def wer(expected: str, predicted: str) -> float:
    e, p = expected.split(), predicted.split()
    return round(edit_distance(e, p) / max(1, len(e)), 4)


def request(client: httpx.Client, method: str, url: str, **kwargs) -> dict:
    for _ in range(5):
        r = client.request(method, url, **kwargs)
        if r.status_code != 429:
            r.raise_for_status()
            return r.json()
        time.sleep(int(r.headers.get("Retry-After", "60")))
    r.raise_for_status()
    return {}


def data_url(path: str) -> str:
    mime = mimetypes.guess_type(path)[0] or "image/jpeg"
    with open(path, "rb") as f:
        return f"data:{mime};base64,{base64.b64encode(f.read()).decode()}"


def image_size(path: str):
    from PIL import Image
    with Image.open(path) as im:
        return im.size


# ── Ghép vùng phát hiện với mục chuẩn ───────────────────────────────────────

def match_regions(regions: list, size: tuple, bbox: list, pad: int = 8) -> list:
    """Các vùng có tâm nằm trong khung bbox (pixel, nới pad), theo thứ tự đọc (trên xuống, trái sang)."""
    w, h = size
    x0, y0, x1, y1 = bbox[0] - pad, bbox[1] - pad, bbox[2] + pad, bbox[3] + pad
    found = []
    for r in regions:
        b = r["bbox"]
        cx, cy = (b["x"] + b["width"] / 2) * w, (b["y"] + b["height"] / 2) * h
        if x0 <= cx <= x1 and y0 <= cy <= y1:
            found.append(r)
    return sorted(found, key=lambda r: (round(r["bbox"]["y"] * h / 20), r["bbox"]["x"]))


def score_item(item: dict, regions: list, size: tuple, board: str) -> dict:
    matched = match_regions(regions, size, item["bbox"])
    kind = item["kind"]
    if kind == "formula":
        parts = [r.get("latex") or r.get("text") or "" for r in matched]
        norm = normalize_latex
    else:
        parts = [r.get("text") or r.get("latex") or "" for r in matched]
        norm = normalize_text
    predicted = " ".join(p for p in parts if p).strip()
    expected = item["expected"]
    ne, npred = norm(expected), norm(predicted)
    out = {
        "board": board, "id": item["id"], "kind": kind, "expected": expected, "predicted": predicted,
        "labels": [r.get("label", "") for r in matched], "detected": bool(matched),
        "cer": cer(ne, npred), "exact": ne == npred,
    }
    if kind == "ocr":
        out["wer"] = wer(ne, npred)
    return out


# ── Sinh flashcard và câu hỏi (cùng prompt/lược đồ với src/lib/gemini.ts) ───

def chat_json(client: httpx.Client, body: dict) -> dict:
    """Trả về JSON do mô hình sinh; nếu không phân tích được (mô hình từ chối, trả rỗng...)
    trả {"_error": ..., "_raw": nội dung} để ghi nhận như một lần sinh thất bại."""
    try:
        res = request(client, "POST", "/api/openai/v1/chat/completions", json=body)
    except httpx.HTTPStatusError as e:
        return {"_error": "HTTP %d" % e.response.status_code, "_raw": e.response.text[:300]}
    message = res.get("choices", [{}])[0].get("message", {})
    content = message.get("content") or ""
    try:
        return json.loads(content[content.find("{"): content.rfind("}") + 1])
    except ValueError:
        return {"_error": "không phải JSON", "_raw": (content or message.get("refusal") or "")[:300]}


def generate_flashcards(client: httpx.Client, text: str, math: list):
    prompt = f"""Create flashcards from the provided whiteboard content.
NOTE: The source text was OCR-extracted from HANDWRITTEN VIETNAMESE text on a whiteboard. Treat it accordingly — some words may be misspelled or lack diacritics; use context to interpret meaning correctly.

MANDATORY RULES:
1. Create a maximum of {MAX_FLASHCARDS} cards, each with a question and answer.
2. Questions should be concise and easy to learn.
3. Responses must be accurate, concise, and in VIETNAMESE (same language as the content).
4. Output MUST be valid JSON only.
5. Use both text and formulas (if available).
6. Use ONLY what is explicitly written in the content. Never add definitions, formulas, values or explanations from your own knowledge, even if they are true. A title or heading alone is not a fact: if the content has only titles and no facts, return fewer cards or an empty list.

OCR CONTENT (handwritten Vietnamese):
{text}

FORMULAS (if any):
{chr(10).join(math)}

Return valid JSON with this schema:
{{
  "cards": [
    {{ "question": "string", "answer": "string" }}
  ]
}}"""
    schema = {"type": "object", "properties": {"cards": {"type": "array", "items": {
        "type": "object", "properties": {"question": {"type": "string"}, "answer": {"type": "string"}},
        "required": ["question", "answer"], "additionalProperties": False}}},
        "required": ["cards"], "additionalProperties": False}
    out = chat_json(client, {"model": "gpt-4o-mini", "temperature": 0.2,
                             "messages": [{"role": "user", "content": prompt}],
                             "response_format": {"type": "json_schema", "json_schema": {
                                 "name": "flashcard_generation", "strict": True, "schema": schema}}})
    return out.get("cards", [])[:MAX_FLASHCARDS], out.get("_error")


def generate_quiz(client: httpx.Client, cards: list):
    cards_json = "\n".join(f"{i + 1}. Q: {c['question']}\n   A: {c['answer']}" for i, c in enumerate(cards))
    prompt = f"""From the flashcard list below, create a multiple-choice quiz.
1. Each question must have 4 options (a, b, c, d).
2. Specify the correctKey (a, b, c, or d).
3. Questions should be diverse and cover the main content.
4. If the content is too short, create at least 3-5 questions.
5. Return JSON format: [{{"id": "uuid", "question": "...", "options": [{{"key": "a", "text": "..."}}, ...], "correctKey": "a"}}].
6. Write all content in the SAME LANGUAGE as the provided flashcards.

Flashcards:
{cards_json}

Return valid JSON schema:
{{
  "questions": [
    {{
      "id": "q1",
      "question": "string",
      "options": [
        {{"key": "a", "text": "string"}},
        {{"key": "b", "text": "string"}},
        {{"key": "c", "text": "string"}},
        {{"key": "d", "text": "string"}}
      ],
      "correctKey": "a"
    }}
  ]
}}"""
    option = {"type": "object", "properties": {"key": {"type": "string"}, "text": {"type": "string"}},
              "required": ["key", "text"], "additionalProperties": False}
    schema = {"type": "object", "properties": {"questions": {"type": "array", "items": {
        "type": "object", "properties": {"id": {"type": "string"}, "question": {"type": "string"},
                                         "options": {"type": "array", "items": option},
                                         "correctKey": {"type": "string"}},
        "required": ["id", "question", "options", "correctKey"], "additionalProperties": False}}},
        "required": ["questions"], "additionalProperties": False}
    out = chat_json(client, {"model": "gpt-4o-mini", "temperature": 0.7,
                             "messages": [{"role": "user", "content": prompt}],
                             "response_format": {"type": "json_schema", "json_schema": {
                                 "name": "quiz_generation", "strict": True, "schema": schema}}})
    return out.get("questions", []), out.get("_error")


def quiz_rows(board: str, source: str, cards: list, questions: list) -> list:
    rows = []
    for q in questions:
        answer = next((o["text"] for o in q["options"] if o["key"] == q["correctKey"]), "")
        rows.append({"board": board, "source": source, "question": q["question"],
                     "options": [f"{o['key']}) {o['text']}" for o in q["options"]],
                     "marked_key": q["correctKey"], "marked_answer": answer, "human_score": None, "note": ""})
    return rows


def run(client: httpx.Client, cases: dict, folder: str) -> dict:
    result = {"ocr": [], "formula": [], "quiz": [], "flashcards": [], "boards": [], "chat": []}
    for board in cases.get("boards", []):
        path = os.path.join(folder, board["image"])
        size = image_size(path)
        start = time.time()
        res = request(client, "POST", "/api/mineru/analyze", json={"images": [data_url(path)], "step": "full"})
        seconds = round(time.time() - start, 1)
        regions = res.get("regions", [])
        name = board.get("name", board["image"])
        for item in board["items"]:
            row = score_item(item, regions, size, name)
            result["ocr" if item["kind"] == "ocr" else "formula"].append(row)
        result["boards"].append({
            "name": name, "image": board["image"], "size": list(size), "seconds": seconds,
            "regions": [{"label": r.get("label", ""), "bbox": r["bbox"], "text": r.get("text", ""),
                         "latex": r.get("latex", "")} for r in regions],
            "ocr_text": res.get("text", ""), "math": res.get("math", [])})
        # Sinh flashcard và câu hỏi: (a) từ chữ hệ thống nhận dạng, (b) từ nội dung chuẩn.
        clean_text = "\n".join(i["expected"] for i in board["items"] if i["kind"] == "ocr")
        clean_math = [i["expected"] for i in board["items"] if i["kind"] == "formula"]
        for source, text, math in (("hệ thống OCR", res.get("text", ""), res.get("math", [])),
                                   ("nội dung chuẩn", clean_text, clean_math)):
            cards, card_error = generate_flashcards(client, text, math)
            questions, quiz_error = generate_quiz(client, cards) if cards else ([], "không có flashcard")
            result["flashcards"].append({"board": name, "source": source, "input_text": text,
                                         "input_math": math, "cards": cards,
                                         "flashcard_error": card_error, "quiz_error": quiz_error})
            result["quiz"].extend(quiz_rows(name, source, cards, questions))
    for i, case in enumerate(cases.get("chat", [])):
        res = request(client, "POST", "/api/agent/chat",
                      json={"message": case["question"], "session_id": f"eval-{i}"})
        result["chat"].append({"question": case["question"], "expected": case.get("expected", ""),
                               "answer": res.get("response", ""), "human_score": None, "note": ""})
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("cases")
    parser.add_argument("--base", default="http://127.0.0.1:8000")
    parser.add_argument("--out", default=DEFAULT_OUT)
    args = parser.parse_args()
    with open(args.cases, encoding="utf-8") as f:
        cases = json.load(f)
    with httpx.Client(base_url=args.base, timeout=900) as client:
        login = request(client, "POST", "/api/auth/login", json={
            "email": os.environ["EVAL_EMAIL"], "password": os.environ["EVAL_PASSWORD"]})
        client.headers["Authorization"] = f"Bearer {login['token']}"
        result = run(client, cases, os.path.dirname(os.path.abspath(args.cases)))
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    print("Saved", args.out)


if __name__ == "__main__":
    main()
