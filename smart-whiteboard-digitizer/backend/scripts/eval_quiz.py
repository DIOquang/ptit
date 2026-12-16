"""
Đánh giá riêng khâu sinh câu hỏi trắc nghiệm với đầu vào là nội dung đã rà soát lý tưởng.

Dùng cùng quy trình với src/lib/gemini.ts: flashcard (gpt-4o-mini) rồi câu hỏi theo kiểu
"sinh dư rồi kiểm" (gpt-4.1-mini). Prompt được sao từ gemini.ts; sửa một nơi phải sửa nơi kia.
Gọi mô hình qua proxy /api/openai của server đang chạy (có phát sinh chi phí).

  export EVAL_EMAIL=... EVAL_PASSWORD=...
  python -m scripts.eval_quiz docs/thesis_build/assets/ai_cases/cases.json --out quiz_run.json --runs 3 [--no-review]

--no-review chạy lại cách cũ (một lượt sinh với prompt cũ, không kiểm) để đối chứng.
Kết quả chỉ chứa câu hỏi; việc chấm Đạt/Không đạt do người chấm thực hiện.
"""
import argparse
import json
import os
import random

import httpx

from scripts.eval_ai import generate_flashcards, request, generate_quiz as generate_quiz_old

QUIZ_MODEL = "gpt-4.1-mini"
MAX_Q, CANDIDATES = 5, 9


def prompt_quiz(cards_json, source_block, count):
    return f"""You write multiple-choice questions for students from the CONTENT OF ONE WHITEBOARD.

HARD RULES (a question that breaks any rule is useless):
1. Use ONLY facts, definitions and formulas that are explicitly written in the BOARD CONTENT. A title or heading alone is not a fact. Never add outside knowledge, even if it is true. If the board has too few explicit facts, write fewer questions (an empty list is allowed) instead of inventing content.
2. Exactly ONE option is correct. Each wrong option must be clearly false according to the board (a wrong value, a swapped quantity, a different formula that does NOT compute the asked quantity). Never use "all of the above" or "none of the above".
3. If the board gives two or more valid ways to get the same quantity (for example two formulas that both give the current), do not ask for "the" formula; instead ask for one specific fact that has a single answer, or state the condition in the question.
4. Quote units, symbols and numbers exactly as on the board. Do not rename quantities (do not call an electromotive force a "voltage").
5. Each question must be self-contained and testable without seeing the board. Do not ask about a title, a heading or an unreadable word.
6. Write 4 options with keys a, b, c, d and set correctKey to the key of the correct one. Options must be similar in length and style.
7. Write everything in the SAME LANGUAGE as the board content (Vietnamese).
8. Do not write negative questions ("which is NOT correct", "không đúng", "không phải"); ask for the one correct fact instead.
9. Every option must be clean, readable text or LaTeX; no garbled symbols.
10. Create up to {count} different questions that cover different parts of the board.

BOARD CONTENT:
{source_block}

FLASHCARDS (derived from the board):
{cards_json}

Return valid JSON: {{"questions":[{{"id":"q1","question":"...","options":[{{"key":"a","text":"..."}},{{"key":"b","text":"..."}},{{"key":"c","text":"..."}},{{"key":"d","text":"..."}}],"correctKey":"a"}}]}}"""


def prompt_verify(questions_json, source_block):
    return f"""You are a strict examiner checking multiple-choice questions against ONE WHITEBOARD.
Judge each question ONLY from the BOARD CONTENT, never from outside knowledge.

For each question return:
- grounded: true only if the question AND its marked correct answer are explicitly stated on the board or follow from it by one direct step. A title or heading alone does not support a fact. An answer that is true only from general knowledge is NOT grounded.
- exactlyOneCorrect: true only if exactly one of the four options is correct according to the board. If another option is also true or defensible (for example a second formula that also gives the same quantity), answer false.
- keyCorrect: true only if correctKey points to the option that is correct according to the board.
- reason: one short sentence.
Be strict: when in doubt, answer false.

BOARD CONTENT:
{source_block}

QUESTIONS:
{questions_json}"""


OPTION = {"type": "object", "properties": {"key": {"type": "string"}, "text": {"type": "string"}},
          "required": ["key", "text"], "additionalProperties": False}
Q_SCHEMA = {"type": "object", "properties": {"questions": {"type": "array", "items": {
    "type": "object", "properties": {"id": {"type": "string"}, "question": {"type": "string"},
                                     "options": {"type": "array", "items": OPTION}, "correctKey": {"type": "string"}},
    "required": ["id", "question", "options", "correctKey"], "additionalProperties": False}}},
    "required": ["questions"], "additionalProperties": False}
V_SCHEMA = {"type": "object", "properties": {"verdicts": {"type": "array", "items": {
    "type": "object", "properties": {"id": {"type": "string"}, "grounded": {"type": "boolean"},
                                     "exactlyOneCorrect": {"type": "boolean"}, "keyCorrect": {"type": "boolean"},
                                     "reason": {"type": "string"}},
    "required": ["id", "grounded", "exactlyOneCorrect", "keyCorrect", "reason"], "additionalProperties": False}}},
    "required": ["verdicts"], "additionalProperties": False}


def chat(client, prompt, name, schema, temperature):
    body = {"model": QUIZ_MODEL, "temperature": temperature, "messages": [{"role": "user", "content": prompt}],
            "response_format": {"type": "json_schema", "json_schema": {"name": name, "strict": True, "schema": schema}}}
    res = request(client, "POST", "/api/openai/v1/chat/completions", json=body)
    content = res["choices"][0]["message"].get("content") or "{}"
    return json.loads(content[content.find("{"): content.rfind("}") + 1])


def well_formed(q):
    keys = "".join(sorted(o["key"] for o in q["options"]))
    texts = {o["text"].strip().lower() for o in q["options"]}
    return bool(q["question"].strip()) and keys == "abcd" and len(texts) == 4 and q["correctKey"] in "abcd"


def new_pipeline(client, cards, source_block, review=True):
    cards_json = "\n".join(f"{i + 1}. Q: {c['question']}\n   A: {c['answer']}" for i, c in enumerate(cards))
    cand = [q for q in chat(client, prompt_quiz(cards_json, source_block, CANDIDATES), "quiz_generation", Q_SCHEMA, 0.3)["questions"]
            if well_formed(q)]
    for i, q in enumerate(cand):
        q["id"] = f"q{i + 1}"
    verdicts = {}
    kept = cand
    if review and cand:
        v = chat(client, prompt_verify(json.dumps(cand, ensure_ascii=False), source_block), "quiz_review", V_SCHEMA, 0)["verdicts"]
        verdicts = {x["id"]: x for x in v}
        kept = [q for q in cand if (x := verdicts.get(q["id"])) and x["grounded"] and x["exactlyOneCorrect"] and x["keyCorrect"]]
    out = []
    for q in kept[:MAX_Q]:
        correct = next(o["text"] for o in q["options"] if o["key"] == q["correctKey"])
        opts = q["options"][:]
        random.shuffle(opts)
        opts = [{"key": "abcd"[i], "text": o["text"]} for i, o in enumerate(opts)]
        out.append({"question": q["question"], "options": opts,
                    "correctKey": next(o["key"] for o in opts if o["text"] == correct)})
    return out, {"candidates": len(cand), "kept": len(kept), "verdicts": list(verdicts.values())}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cases")
    ap.add_argument("--base", default="http://127.0.0.1:8000")
    ap.add_argument("--out", required=True)
    ap.add_argument("--runs", type=int, default=3)
    ap.add_argument("--no-review", action="store_true")
    a = ap.parse_args()
    cases = json.load(open(a.cases, encoding="utf-8"))
    result = {"mode": "old" if a.no_review else "new", "runs": []}
    with httpx.Client(base_url=a.base, timeout=600) as client:
        login = request(client, "POST", "/api/auth/login", json={
            "email": os.environ["EVAL_EMAIL"], "password": os.environ["EVAL_PASSWORD"]})
        client.headers["Authorization"] = f"Bearer {login['token']}"
        for run in range(a.runs):
            rows = []
            for board in cases["boards"]:
                text = "\n".join(i["expected"] for i in board["items"] if i["kind"] == "ocr")
                math = [i["expected"] for i in board["items"] if i["kind"] == "formula"]
                cards, _ = generate_flashcards(client, text, math)
                source_block = text + ("\nFormulas:\n" + "\n".join(math) if math else "")
                if a.no_review:
                    qs, _ = generate_quiz_old(client, cards)
                    meta = {}
                else:
                    qs, meta = new_pipeline(client, cards, source_block)
                rows.append({"board": board["name"], "cards": cards, "questions": qs, "meta": meta})
                print(run + 1, board["name"], len(cards), "cards", len(qs), "questions", meta and (meta["candidates"], meta["kept"]), flush=True)
            result["runs"].append(rows)
    json.dump(result, open(a.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("Saved", a.out)


if __name__ == "__main__":
    main()
