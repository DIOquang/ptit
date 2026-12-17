"""
LangGraph orchestrator của chatbot giáo viên.

    guard_in → route → <skill> → guard_out → END
         └──────→ refuse ──────────↗

Mỗi skill là một agent con (ReAct) chỉ có prompt và tool của riêng nó.
Tool ghi dữ liệu dừng bằng interrupt() để giáo viên xác nhận.
"""
import logging
import re
from datetime import datetime
from typing import Annotated, Optional, TypedDict

from langchain.agents import create_agent
from langchain_core.messages import (
    AIMessage, AnyMessage, HumanMessage, RemoveMessage, SystemMessage, ToolMessage,
)
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages
from langgraph.types import interrupt

from agent import guardrails
from agent.llm import get_llm
from agent.prompts import BASE_PROMPT, CAPABILITIES, SKILL_PROMPTS, SKILL_TOOLS
from agent.textutil import normalize
from agent.tools import ALL_TOOLS, load_draft, public_draft_questions, save_draft_to_board

logger = logging.getLogger(__name__)

HISTORY_MESSAGES = 12
MAX_RETRIES = 1
SKILLS = tuple(SKILL_PROMPTS)
NUMERIC_SKILLS = {"class_stats", "students"}  # skill mà con số phải khớp kết quả tool


class AgentState(TypedDict, total=False):
    messages: Annotated[list[AnyMessage], add_messages]
    intent: str
    last_intent: str
    route_by: str          # rule | sticky | llm: router quyết định bằng cách nào
    blocked: str
    retries: int
    retry: bool
    feedback: str
    tool_texts: list[str]
    flags: list[str]
    draft_id: str          # bản nháp đề gần nhất của phiên
    offer_save: bool       # lượt này vừa soạn đề, cần hỏi có lưu vào bảng không


# ── Router ──────────────────────────────────────────────────────────────────

_RULES = (
    ("compare_boards", ("so sanh",)),
    ("quiz_advisor", ("tu van", "gop y", "chat luong", "cau hoi hay", "danh gia de", "danh gia cau",
                      "cach ra de", "cach ra cau", "cach viet cau", "phuong an nhieu", "cau hoi tot")),
    ("create_assignment", ("giao bai", "tao bai tap", "giao cho", "giao de", "ra bai tap", "tao bai kiem tra")),
    ("students", ("bao nhieu hoc sinh", "hoc sinh dang quan ly", "danh sach hoc sinh", "thong tin hoc sinh",
                  "thong tin cua hoc sinh", "thong tin cua em", "hoc sinh lop", "si so", "ho so", "quan ly hoc sinh",
                  "so luong hoc sinh", "thong ke so hoc sinh", "thong ke hoc sinh")),
    ("class_stats", ("thong ke", "diem trung binh", "chua nop", "da nop", "ket qua", "ty le dung",
                     "pho diem", "bao cao", "danh sach bai tap", "bai tap cua toi", "bai tap nao",
                     "cau nao sai", "ai nop")),
    ("compose_quiz", ("soan de", "sinh de", "tao de", "tao cau hoi", "soan cau hoi", "ra de",
                      "cau trac nghiem", "de trac nghiem", "cau hoi trac nghiem")),
    ("library", ("tim bang", "bang nao", "danh sach bang", "bang giang", "bai giang", "xem bang", "noi dung bang")),
)
_GREETING = re.compile(r"^(xin chao|chao|hello|hi|hey)\b|ban (la ai|lam duoc gi|giup duoc gi)|giup gi")
# "soạn 3 câu", "tạo thêm vài câu": số lượng chen giữa nên so chuỗi cố định ở trên không bắt được.
_COMPOSE = re.compile(r"\b(soan|tao|sinh|ra)( them)?( (\d+|mot|hai|ba|bon|nam|sau|bay|tam|chin|muoi|vai|may))? cau\b")
# Dấu hiệu câu nối tiếp lượt trước. Danh từ đứng trước "đó/này/..." để "hôm nay" không khớp.
_FOLLOW_UP = re.compile(
    r"\b(bang|bai|de|cau|lop|em|ban|hoc sinh) (do|nay|ay|kia|tren)\b"
    r"|\bvua (roi|tao|soan|xem)\b|\bthi sao\b|^(con|the con|them|tiep|doi|sua|bo|thay)\b|\bcau (so )?\d"
    r"|^(co|khong|ok|dong y|duoc|duoc roi|tiep tuc)$")
_LABELS = SKILLS + ("chitchat", "off_topic")


def route_by_rules(text: str) -> Optional[str]:
    norm = normalize(text)
    for intent, keywords in _RULES:
        # "học sinh lớp A chưa nộp" là câu hỏi về bài tập, không phải quản lý học sinh.
        if intent == "students" and "nop" in norm:
            continue
        if any(k in norm for k in keywords) or (intent == "compose_quiz" and _COMPOSE.search(norm)):
            return intent
    if _GREETING.search(norm):
        return "chitchat"
    return None


def is_follow_up(text: str) -> bool:
    return bool(_FOLLOW_UP.search(normalize(text).strip(" .?!")))


async def classify_with_llm(text: str, previous: str = "") -> str:
    context = (f"Lượt trước giáo viên đang dùng nhãn {previous}; chỉ chọn lại nhãn đó nếu yêu cầu mới "
               "nối tiếp cùng công việc. " if previous else "")
    prompt = (
        "Phân loại yêu cầu của giáo viên vào đúng MỘT nhãn: "
        + ", ".join(_LABELS)
        + ". library=tìm/xem bảng giảng; compose_quiz=soạn đề; create_assignment=giao bài; "
        "class_stats=thống kê kết quả bài tập; students=quản lý, đếm, xem thông tin học sinh; compare_boards=so sánh hai bảng; quiz_advisor=tư vấn cách ra câu hỏi; "
        "off_topic=không liên quan dạy học. Chỉ trả về nhãn. " + context + "\n\nYêu cầu: " + text[:1000]
    )
    try:
        reply = await get_llm().ainvoke(prompt)
        label = normalize(str(reply.content)).strip(" .\n")
        return label if label in _LABELS else "off_topic"
    except Exception:
        logger.exception("intent classification failed")
        return previous or "off_topic"


# ── Tiện ích ────────────────────────────────────────────────────────────────


def _text(message) -> str:
    content = message.content
    if isinstance(content, list):
        return "".join(p.get("text", "") if isinstance(p, dict) else str(p) for p in content)
    return str(content or "")


def _history(messages: list, feedback: str = "") -> list:
    """Chỉ giữ lời thoại người/AI gần nhất, bỏ kết quả tool cũ để tiết kiệm token."""
    kept = [m for m in messages
            if isinstance(m, (HumanMessage, AIMessage)) and _text(m) and not getattr(m, "tool_calls", None)]
    kept = kept[-HISTORY_MESSAGES:]
    while kept and not isinstance(kept[0], HumanMessage):
        kept.pop(0)
    if feedback:
        kept.append(HumanMessage(content=feedback))
    return kept


# ── Node ────────────────────────────────────────────────────────────────────

_agents: dict = {}


def _skill_agent(name: str):
    if name not in _agents:
        by_name = {t.name: t for t in ALL_TOOLS}
        _agents[name] = create_agent(
            get_llm(),
            [by_name[t] for t in SKILL_TOOLS[name]],
            system_prompt=BASE_PROMPT + SKILL_PROMPTS[name],
            name=name,
        )
    return _agents[name]


def reset_agents() -> None:
    """Xóa cache agent con (test đổi LLM giả)."""
    _agents.clear()


async def guard_in(state: AgentState) -> dict:
    reason = guardrails.check_input(_text(state["messages"][-1]))
    if reason:
        guardrails.record_event("input", reason)
    return {"blocked": reason or "", "retries": 0, "retry": False, "feedback": "",
            "tool_texts": [], "flags": [], "intent": "", "route_by": "",
            "offer_save": False}


async def route(state: AgentState) -> dict:
    text = _text(state["messages"][-1])
    intent, route_by = route_by_rules(text), "rule"
    previous = state.get("last_intent") or ""
    if not intent and previous and is_follow_up(text):
        intent, route_by = previous, "sticky"
    if not intent:
        intent, route_by = await classify_with_llm(text, previous), "llm"
    return {"intent": intent, "route_by": route_by}


async def refuse(state: AgentState) -> dict:
    if state.get("blocked"):
        text = guardrails.REFUSALS[state["blocked"]]
    elif state.get("intent") == "chitchat":
        text = CAPABILITIES
    else:
        guardrails.record_event("input", "off_topic")
        text = guardrails.REFUSALS["off_topic"]
    return {"messages": [AIMessage(content=text)]}


_DRAFT_ID = re.compile(r"Đã tạo bản nháp đề \(ID: ([0-9a-f]{24})\)")


def _draft_hint(state: AgentState) -> str:
    """Kết quả tool cũ không nằm trong lịch sử, nên nhắc lại mã bản nháp để giao đúng đề đã xem."""
    draft_id = state.get("draft_id")
    if not draft_id:
        return ""
    return (f" Bản nháp đề gần nhất của cuộc trò chuyện có draft_id {draft_id}; giáo viên muốn giao "
            "'đề vừa tạo' thì dùng bản nháp này, không soạn đề mới.")


async def offer_save(state: AgentState) -> dict:
    """Hỏi giáo viên có lưu đề vừa soạn vào Quiz/Flashcard của bảng không (không giao cho ai)."""
    draft = await load_draft(state["draft_id"])
    decision = interrupt({
        "type": "confirm_save_quiz",
        "draft_id": state["draft_id"],
        "board_id": draft["board_id"],
        "board_title": draft["board_title"],
        "title": f"Đề trắc nghiệm {draft['board_title']}",
        "num_questions": len(draft["questions"]),
        "questions": public_draft_questions(draft["questions"]),
    })
    if not isinstance(decision, dict) or decision.get("action") != "approve":
        text = "Mình chưa lưu đề vào bảng. Bạn có thể nhắn góp ý để mình soạn lại."
    else:
        added = await save_draft_to_board(draft)
        text = (f"Đã lưu {added} câu mới vào Quiz và Flashcard của bảng {draft['board_title']}."
                if added else "Các câu này đã có sẵn trong Quiz của bảng.")
    return {"messages": [AIMessage(content=text)], "offer_save": False}


def make_skill_node(name: str):
    async def node(state: AgentState, config) -> dict:
        history = _history(state["messages"], state.get("feedback", ""))
        # Agent con được cache nên ngày hiện tại phải truyền theo từng lượt ("hạn 7 ngày nữa").
        now = datetime.now().astimezone().isoformat(timespec="minutes")
        messages = [SystemMessage(content=f"Thời điểm hiện tại: {now}. Tự đổi mốc thời gian tương đối "
                                          "sang định dạng ISO 8601 kèm múi giờ." + _draft_hint(state)), *history]
        result = await _skill_agent(name).ainvoke({"messages": messages}, config)
        new = result["messages"][len(messages):]
        tool_texts = [_text(m) for m in new if isinstance(m, ToolMessage)]
        final = _text(result["messages"][-1]) or "Mình chưa thể trả lời yêu cầu này."
        update = {
            "messages": [AIMessage(content=final)],
            "tool_texts": list(state.get("tool_texts", [])) + tool_texts,
            "last_intent": name,
        }
        drafts = [m.group(1) for t in tool_texts for m in _DRAFT_ID.finditer(t)]
        if drafts:
            update["draft_id"] = drafts[-1]
            update["offer_save"] = name == "compose_quiz"
        return update

    node.__name__ = name
    return node


async def guard_out(state: AgentState) -> dict:
    last = state["messages"][-1]
    if not isinstance(last, AIMessage) or state.get("intent") not in SKILLS:
        return {"retry": False}
    reply = _text(last)
    flags = guardrails.check_output(reply, state.get("tool_texts", []), state["intent"] in NUMERIC_SKILLS)
    if not flags:
        return {"retry": False}
    for f in flags:
        guardrails.record_event("output", f.split(":")[0], f)

    if "prompt_leak" in flags:
        return {"messages": [AIMessage(content=guardrails.REFUSALS["prompt_injection"], id=last.id)],
                "flags": flags, "retry": False}
    if state.get("retries", 0) < MAX_RETRIES:
        bad = next(f.split(":", 1)[1] for f in flags if f.startswith("ungrounded_numbers"))
        return {
            "messages": [RemoveMessage(id=last.id)],
            "retries": state.get("retries", 0) + 1,
            "retry": True,
            "feedback": f"[Hệ thống] Câu trả lời trước có số không có trong kết quả công cụ ({bad}). "
                        "Hãy trả lời lại, chỉ dùng số xuất hiện trong kết quả công cụ.",
            "flags": flags,
        }
    warning = "\n\n⚠ Một số con số trong câu trả lời chưa được đối chiếu với dữ liệu hệ thống; hãy kiểm tra lại với số liệu gốc."
    return {"messages": [AIMessage(content=reply + warning, id=last.id)], "flags": flags, "retry": False}


# ── Đồ thị ──────────────────────────────────────────────────────────────────


def build_graph(checkpointer):
    g = StateGraph(AgentState)
    g.add_node("guard_in", guard_in)
    g.add_node("route", route)
    g.add_node("refuse", refuse)
    g.add_node("guard_out", guard_out)
    g.add_node("offer_save", offer_save)
    g.add_edge("offer_save", END)
    for skill in SKILLS:
        g.add_node(skill, make_skill_node(skill))

    g.add_edge(START, "guard_in")
    g.add_conditional_edges("guard_in", lambda s: "refuse" if s.get("blocked") else "route", ["refuse", "route"])
    g.add_conditional_edges("route", lambda s: s["intent"] if s["intent"] in SKILLS else "refuse",
                            [*SKILLS, "refuse"])
    for skill in SKILLS:
        g.add_edge(skill, "guard_out")
    g.add_edge("refuse", END)
    g.add_conditional_edges(
        "guard_out",
        lambda s: s["intent"] if s.get("retry") else "offer_save" if s.get("offer_save") else END,
        [*SKILLS, "offer_save", END])
    return g.compile(checkpointer=checkpointer)
