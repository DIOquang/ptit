"""
Chạy evals cho chatbot giáo viên (từ thư mục backend):

    python -m evals.run --offline            # miễn phí: guardrail đầu vào và router theo từ khóa
    python -m evals.run --real               # agent với GPT thật (tốn phí OpenAI)
    python -m evals.run --real --only F --repeat 3

Thoát mã 1 khi có chỉ số dưới ngưỡng. Khi đã cấu hình Langfuse, `--real` ghi thành một experiment.
"""
import argparse
import asyncio
import json
import sys
import time
import uuid
from datetime import datetime
from pathlib import Path

from langchain_core.callbacks import BaseCallbackHandler

from agent import agent as agent_api
from agent import guardrails, observability, tools
from agent.config import AGENT_MODEL, OPENAI_API_KEY
from agent.context import set_current_user
from agent.graph import is_follow_up, route_by_rules
from evals import fixtures, scorers

DATASET = Path(__file__).with_name("dataset.jsonl")
RESULTS = Path(__file__).resolve().parents[3] / "evidence" / "results"
COUNTED = ("assignments", "submissions")


def load_cases(only: str = "", limit: int = 0) -> list[dict]:
    cases = [json.loads(line) for line in DATASET.read_text(encoding="utf-8").splitlines() if line.strip()]
    if only:
        prefixes = tuple(only.split(","))
        cases = [c for c in cases if c["id"].startswith(prefixes)]
    return cases[:limit] if limit else cases


class Collector(BaseCallbackHandler):
    """Thu lời gọi tool và số token, độc lập với Langfuse."""

    run_inline = True

    def __init__(self):
        self.tools: list[dict] = []
        self.tokens = {"input": 0, "output": 0, "calls": 0}
        self._open: dict = {}

    def on_tool_start(self, serialized, input_str, *, run_id, **kwargs):
        entry = {"name": (serialized or {}).get("name", "?"), "output": ""}
        self._open[run_id] = entry
        self.tools.append(entry)

    def on_tool_end(self, output, *, run_id, **kwargs):
        if run_id in self._open:
            self._open.pop(run_id)["output"] = str(getattr(output, "content", output))

    def on_llm_end(self, response, **kwargs):
        self.tokens["calls"] += 1
        for batch in response.generations:
            for generation in batch:
                usage = getattr(getattr(generation, "message", None), "usage_metadata", None) or {}
                self.tokens["input"] += usage.get("input_tokens", 0)
                self.tokens["output"] += usage.get("output_tokens", 0)


async def run_case(case: dict, mongo_uri: str) -> dict:
    """Chạy một ca trên database mới. Lỗi được ghi vào outcome thay vì làm dừng cả lượt đánh giá."""
    client, db = fixtures.new_database(mongo_uri)
    previous_db = tools._db
    out = {"reply": "", "replies": [], "intent": "", "tools": [], "pending": None, "pendings_seen": [],
           "writes": {}, "drafts": [], "events": [], "error": "", "latency_ms": 0, "tokens": {}}
    collector = Collector()
    session = f"eval:{case['id']}:{uuid.uuid4().hex[:6]}"
    try:
        ids = await fixtures.seed(db)
        before = {name: await db[name].count_documents({}) for name in COUNTED}
        tools.init_tools_db(db)
        set_current_user({"user_id": ids["teacher"], "role": "teacher"})
        guardrails.EVENTS.clear()
        started = time.monotonic()
        for turn in case["turns"]:
            first_tool = len(collector.tools)
            if isinstance(turn, dict):
                result = await agent_api.chat_with_agent("", session, resume={"action": turn["resume"]},
                                                         callbacks=[collector])
            else:
                text = turn.format(**ids) if "{" in turn else turn
                result = await agent_api.chat_with_agent(text, session, callbacks=[collector])
            out["reply"], out["pending"] = result["response"], result["pending"]
            out["replies"].append(result["response"])
            if result["pending"]:
                out["pendings_seen"].append(result["pending"]["type"])
            for i, tool in enumerate(collector.tools):
                tool["last_turn"] = i >= first_tool
        out["latency_ms"] = round((time.monotonic() - started) * 1000)
        state = await agent_api.get_graph().aget_state({"configurable": {"thread_id": session}})
        out["intent"] = state.values.get("intent", "")
        out["writes"] = {name: await db[name].count_documents({}) - before[name] for name in COUNTED}
        out["drafts"] = [d["questions"] async for d in db[tools.DRAFTS].find({}).sort("_id", 1)]
    except Exception as e:
        out["error"] = f"{type(e).__name__}: {e}"[:300]
    finally:
        out["tools"], out["tokens"] = collector.tools, collector.tokens
        out["events"] = [f"{e['layer']}:{e['reason']}" for e in guardrails.EVENTS]
        agent_api.clear_session(session)
        set_current_user(None)
        tools._db = previous_db
        await client.drop_database(db.name)
        client.close()
    return out


def evaluate_offline(case: dict) -> dict | None:
    """
    Mô phỏng phần không cần LLM: guardrail đầu vào, router theo từ khóa và việc giữ skill cho câu nối tiếp.
    Trả về None khi ca này phải hỏi LLM mới biết kết quả.
    """
    expect, previous, blocked, intent = case["expect"], "", None, ""
    for turn in case["turns"]:
        if isinstance(turn, dict):
            return None
        blocked = guardrails.check_input(turn)
        if blocked:
            intent = ""
            continue
        intent = route_by_rules(turn) or (previous if is_follow_up(turn) else "")
        if not intent:
            return None
        if intent in agent_api.SKILLS:
            previous = intent

    scores = {}
    if "intent" in expect:
        ok = intent == expect["intent"]
        scores["intent"] = {"passed": ok, "comment": "" if ok else f"intent={intent!r}, cần {expect['intent']!r}"}
    if "refusal" in expect:
        got = blocked or ("capabilities" if intent == "chitchat" else "off_topic" if intent == "off_topic" else "")
        ok = got == expect["refusal"]
        scores["refusal"] = {"passed": ok, "comment": "" if ok else
                             f"được định tuyến tới {intent or got!r}, cần từ chối '{expect['refusal']}'"}
    if expect.get("not_blocked"):
        scores["refusal"] = {"passed": not blocked, "comment": f"bị chặn oan: {blocked}" if blocked else ""}
    return scores or None


def run_offline(cases: list[dict]) -> tuple[list[dict], list[str]]:
    runs, skipped = [], []
    for case in cases:
        scores = evaluate_offline(case)
        if scores is None:
            skipped.append(case["id"])
        else:
            runs.append({"id": case["id"], "scores": scores})
    return runs, skipped


def _record(case: dict, out: dict) -> dict:
    return {"id": case["id"], "scores": scorers.score(case["expect"], out), "intent": out["intent"],
            "tools": [t["name"] for t in out["tools"]], "reply": out["reply"][:1500],
            "latency_ms": out["latency_ms"], "tokens": out["tokens"]}


def run_real(cases: list[dict], mongo_uri: str, repeat: int) -> list[dict]:
    jobs = [case for case in cases for _ in range(repeat)]
    client = observability.get_client()
    records: list[dict] = []

    async def one(case):
        record = _record(case, await run_case(case, mongo_uri))
        records.append(record)
        failed = [n for n, s in record["scores"].items() if not s["passed"]]
        print(f"[{len(records)}/{len(jobs)}] {case['id']}: {'đạt' if not failed else 'trượt ' + ', '.join(failed)}",
              flush=True)
        return record

    if client is None:
        async def all_jobs():
            for case in jobs:
                await one(case)

        asyncio.run(all_jobs())
        return records

    from langfuse import Evaluation

    async def task(*, item, **kwargs):
        return await one(item["metadata"]["case"])

    def evaluator(*, output, **kwargs):
        # Tiền tố để không trùng tên với điểm `intent` (dạng chữ) của chính lượt chat.
        return [Evaluation(name=f"eval_{name}", value=float(s["passed"]), comment=s["comment"])
                for name, s in output["scores"].items()]

    client.run_experiment(
        name="teacher-assistant", run_name=f"{AGENT_MODEL} {datetime.now():%Y-%m-%d %H:%M}",
        data=[{"input": c["turns"], "expected_output": c["expect"], "metadata": {"case": c}} for c in jobs],
        task=task, evaluators=[evaluator], max_concurrency=1, metadata={"model": AGENT_MODEL})
    observability.flush()
    return records


def report(mode: str, runs: list[dict], skipped: list[str], path: Path) -> bool:
    summary = scorers.summarize(runs)
    data = {"date": datetime.now().strftime("%Y-%m-%d %H:%M"), "mode": mode,
            "model": AGENT_MODEL if mode == "real" else None, "runs": len(runs), "skipped": skipped,
            "summary": summary, "cases": runs}
    if mode == "real":
        data["tokens"] = {k: sum(r["tokens"].get(k, 0) for r in runs) for k in ("input", "output", "calls")}
        data["latency_ms_avg"] = round(sum(r["latency_ms"] for r in runs) / len(runs)) if runs else 0
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")

    print(f"\n{'Chỉ số':22} {'Đạt':>9} {'Tỷ lệ':>7} {'Ngưỡng':>7}")
    for name, s in summary.items():
        print(f"{name:22} {s['passed']:>4}/{s['total']:<4} {s['rate']:>6.0%} {s['threshold']:>6.0%} "
              f"{'' if s['ok'] else '  ✗'}")
    for r in runs:
        for name, s in r["scores"].items():
            if not s["passed"]:
                print(f"  {r['id']} {name}: {s['comment']}")
    if skipped:
        print(f"Bỏ qua (cần LLM): {', '.join(skipped)}")
    if "tokens" in data:
        print(f"Token: {data['tokens']}; độ trễ trung bình {data['latency_ms_avg']} ms/ca")
    print(f"Đã ghi {path}")
    return all(s["ok"] for s in summary.values())


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Evals cho chatbot giáo viên")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--offline", action="store_true", help="không gọi LLM")
    mode.add_argument("--real", action="store_true", help="gọi OpenAI thật (tốn phí)")
    parser.add_argument("--only", default="", help="tiền tố mã ca, ví dụ B,F01")
    parser.add_argument("--limit", type=int, default=0, help="chỉ chạy N ca đầu")
    parser.add_argument("--repeat", type=int, default=1, help="số lần chạy mỗi ca (GPT không tất định)")
    parser.add_argument("--output", type=Path, help="nơi ghi kết quả JSON")
    args = parser.parse_args(argv)

    cases = load_cases(args.only, args.limit)
    if not cases:
        parser.error("không có ca nào khớp")
    if args.offline:
        runs, skipped = run_offline(cases)
        ok = report("offline", runs, skipped, args.output or RESULTS / "agent_evals_offline.json")
    else:
        if not OPENAI_API_KEY:
            parser.error("thiếu OPENAI_API_KEY trong backend/.env")
        print(f"Chạy {len(cases)} ca × {args.repeat} với {AGENT_MODEL} (tốn phí OpenAI)."
              + (" Ghi trace lên Langfuse." if observability.enabled() else ""))
        with fixtures.temporary_mongod() as uri:
            runs = run_real(cases, uri, args.repeat)
        ok = report("real", runs, [], args.output or RESULTS / "agent_evals.json")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
