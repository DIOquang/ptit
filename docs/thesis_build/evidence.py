# -*- coding: utf-8 -*-
"""Liên kết bằng chứng: nhãn bảng/hình -> các đường dẫn trong kho bằng chứng."""
import os
# Kho bằng chứng trên GitHub (đặt biến môi trường EVIDENCE_URL hoặc sửa dòng dưới sau khi đẩy kho lên).
BASE = os.environ.get("EVIDENCE_URL", "https://github.com/DIOquang/ptit").rstrip("/")
TREE = BASE + "/blob/main/evidence/"
DIR = BASE + "/tree/main/evidence/"

R = "results/"
EVID = {
    "t_layout": ["results/layout_eval.json", "scripts/eval_layout.py", "images/layout_cases"],
    "layout_cases": ["images/layout_cases", "scripts/draw_layout.py"],
    "t_temporal": ["tests/test_temporal.py"],
    "t_sim_methods": ["results/exp_results.json", "results/exp_log.txt", "scripts/simulation/experiment.py"],
    "t_sim_dilation": ["results/mean_vs_median.json", "scripts/eval_mean_vs_median.py"],
    "t_real_meanmed": ["results/mean_vs_median.json", "scripts/eval_mean_vs_median.py"],
    "real_meanmed": ["images/real", "results/mean_vs_median.json"],
    "t_window_sim": ["results/exp_window.json", "scripts/simulation/experiment_window.py"],
    "real_src": ["results/real_results.json", "scripts/eval_videos_longref.py"],
    "real_videos": ["results/real_results.json", "scripts/eval_videos_longref.py"],
    "real_summary": ["results/real_results.json", "results/real_results_phase1.json", "scripts/eval_videos_longref.py"],
    "real_case": ["images/real"],
    "ai_boards": ["images/ai_cases", "results/ai_eval.json"],
    "ai_sum": ["results/ai_eval.json", "scripts/eval_ai.py"],
    "ai_ocr": ["results/ai_eval.json", "scripts/eval_ai.py"],
    "ai_formula": ["results/ai_eval.json", "scripts/eval_ai.py"],
    "ai_quiz_sum": ["results/quiz_eval.json", "scripts/eval_quiz.py"],
    "ai_quiz": ["results/ai_eval.json", "scripts/eval_ai.py"],
    "ai_quiz_versions": ["results/quiz_eval.json", "scripts/eval_quiz.py"],
    "ai_quiz_r2": ["results/quiz_eval.json", "scripts/eval_quiz.py"],
    "ocr_wb_sum": ["results/whiteboard_ocr/results.json", "results/whiteboard_ocr/gt.json", "scripts/eval_whiteboard_ocr.py"],
    "ocr_wb_ex": ["results/whiteboard_ocr/results.json", "scripts/eval_whiteboard_ocr.py"],
    "fc_sum": ["results/flashcard_review.json"],
    "fc_list": ["results/flashcard_review.json"],
    "t_func": ["results/func_tests.json", "tests/test_functional.py", "tests/test_security_api.py"],
    "t_grade": ["results/func_tests.json", "tests/test_grading.py"],
    "t_security": ["results/func_tests.json", "tests/test_security_api.py"],
    "t_agent": ["tests/test_agent_graph.py", "tests/test_agent_pure.py", "tests/fakes.py"],
    "t_obs_scores": ["tests/test_observability.py"],
    "t_eval_metrics": ["tests/test_evals.py"],
    "t_eval_off": ["results/agent_evals_offline.json", "tests/test_evals.py"],
    "t_eval_real": ["results/agent_evals_real5.json", "results/agent_evals_real3.json"],
    "t_eval_mini": ["results/agent_evals_mini58.json"],
    "t_untested": [],
}


def note_html(label):
    paths = EVID.get(label)
    if not paths:
        return None
    lines = []
    for p in paths:
        base = DIR if not os.path.splitext(p)[1] else TREE
        u = base + p
        lines.append('<a href="%s" color="#1a4fa0">%s</a>' % (u, u))
    return "<b>Nguồn bằng chứng:</b><br/>" + "<br/>".join(lines)
