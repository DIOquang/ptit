"""Thống kê kết quả bài tập. Hàm thuần: mọi con số do code tính, LLM chỉ diễn giải."""
import statistics

BUCKETS = (("0-49", 0, 49), ("50-64", 50, 64), ("65-79", 65, 79), ("80-100", 80, 100))


def score_summary(scores: list[int]) -> dict:
    if not scores:
        return {"submitted": 0}
    return {
        "submitted": len(scores),
        "mean": round(statistics.fmean(scores), 1),
        "median": statistics.median(scores),
        "min": min(scores),
        "max": max(scores),
        "distribution": {
            label: sum(1 for s in scores if lo <= s <= hi) for label, lo, hi in BUCKETS
        },
    }


def assignment_overview(assigned_to: list[str], submissions: list[dict]) -> dict:
    """Số nộp/chưa nộp và thống kê điểm cho một bài tập."""
    submitted_ids = {s["student_id"] for s in submissions}
    summary = score_summary([int(s.get("score", 0)) for s in submissions])
    summary.update(
        assigned=len(assigned_to),
        not_submitted=len([s for s in assigned_to if s not in submitted_ids]),
    )
    return summary


def format_overview(title: str, overview: dict) -> str:
    lines = [
        f"Bài tập: {title}",
        f"Được giao: {overview['assigned']} | Đã nộp: {overview['submitted']} | "
        f"Chưa nộp: {overview['not_submitted']}",
    ]
    if overview["submitted"]:
        lines.append(
            f"Điểm: trung bình {overview['mean']}, trung vị {overview['median']}, "
            f"thấp nhất {overview['min']}, cao nhất {overview['max']}"
        )
        dist = ", ".join(f"{k}: {v}" for k, v in overview["distribution"].items())
        lines.append(f"Phân bố điểm (số học sinh): {dist}")
    else:
        lines.append("Chưa có bài nộp nào.")
    return "\n".join(lines)
