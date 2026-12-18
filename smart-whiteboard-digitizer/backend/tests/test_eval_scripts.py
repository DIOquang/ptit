"""Kiểm tra script đánh giá bằng máy chủ giả (không gọi mô hình thật)."""
import json

import httpx
from PIL import Image

from scripts.eval_ai import cer, normalize_latex, normalize_text, run, wer


def test_cer_and_latex_normalisation():
    assert cer("abcd", "abed") == 0.25
    assert normalize_latex("$F = m \\cdot a$") == normalize_latex("F=m.a")
    # khoảng trắng, dấu ngoặc nhóm và định dạng chữ không làm đổi kết quả chuẩn hóa
    assert normalize_latex("R _ { 1 2 }") == normalize_latex("R_{12}") == normalize_latex("R_12")
    assert normalize_text("  DÒNG  điện ") == normalize_text("dòng điện")
    assert wer("a b c d", "a x c d") == 0.25


def _handler(refuse_flashcards=False):
    def handler(request):
        path = request.url.path
        if path == "/api/mineru/analyze":
            # Ảnh 200x100: một dòng chữ ở nửa trên, một công thức ở nửa dưới.
            return httpx.Response(200, json={"text": "Newton", "math": ["F = m \\cdot a"], "regions": [
                {"label": "text", "text": "Newton", "latex": "", "bbox": {"x": 0.1, "y": 0.1, "width": 0.5, "height": 0.2}},
                {"label": "display_formula", "text": "", "latex": "F = m \\cdot a",
                 "bbox": {"x": 0.1, "y": 0.6, "width": 0.5, "height": 0.2}}]})
        if path == "/api/openai/v1/chat/completions":
            body = json.loads(request.content)
            name = body["response_format"]["json_schema"]["name"]
            if name == "flashcard_generation":
                content = "Xin lỗi, tôi không thể giúp." if refuse_flashcards else json.dumps(
                    {"cards": [{"question": "F?", "answer": "m.a"}]})
            else:
                content = json.dumps({"questions": [{"id": "q1", "question": "F?", "correctKey": "a", "options": [
                    {"key": "a", "text": "m.a"}, {"key": "b", "text": "m/a"}]}]})
            return httpx.Response(200, json={"choices": [{"message": {"content": content}}]})
        if path == "/api/agent/chat":
            return httpx.Response(200, json={"response": "ok", "session_id": "s"})
        return httpx.Response(404)
    return handler


def _cases(tmp_path):
    Image.new("RGB", (200, 100), "white").save(tmp_path / "b.png")
    return {"boards": [{"image": "b.png", "name": "Bảng 1", "items": [
        {"id": "t1", "kind": "ocr", "bbox": [10, 5, 120, 35], "expected": "Newton"},
        {"id": "f1", "kind": "formula", "bbox": [10, 55, 120, 85], "expected": "F=m.a"},
        {"id": "f2", "kind": "formula", "bbox": [150, 5, 195, 20], "expected": "x=1"},   # không có vùng nào
    ]}], "chat": [{"question": "?"}]}


def test_eval_ai_matches_regions_and_scores(tmp_path):
    with httpx.Client(base_url="http://t", transport=httpx.MockTransport(_handler())) as client:
        out = run(client, _cases(tmp_path), str(tmp_path))
    assert out["ocr"][0]["cer"] == 0 and out["ocr"][0]["exact"] and out["ocr"][0]["wer"] == 0
    assert out["formula"][0]["exact"] and out["formula"][0]["labels"] == ["display_formula"]
    missing = out["formula"][1]
    assert not missing["detected"] and missing["cer"] == 1.0 and missing["predicted"] == ""
    # hai nguồn đầu vào (OCR của hệ thống và nội dung chuẩn) đều sinh được câu hỏi
    assert [f["source"] for f in out["flashcards"]] == ["hệ thống OCR", "nội dung chuẩn"]
    assert len(out["quiz"]) == 2 and out["quiz"][0]["marked_answer"] == "m.a" and out["quiz"][0]["human_score"] is None
    assert out["chat"][0]["human_score"] is None
    json.dumps(out)


def test_eval_ai_records_generation_failure_instead_of_crashing(tmp_path):
    with httpx.Client(base_url="http://t", transport=httpx.MockTransport(_handler(refuse_flashcards=True))) as client:
        out = run(client, _cases(tmp_path), str(tmp_path))
    assert out["quiz"] == []
    assert all(f["flashcard_error"] == "không phải JSON" and f["cards"] == [] for f in out["flashcards"])
