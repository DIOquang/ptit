"""LLM giả có kịch bản cho test agent: không gọi mạng, không tốn tiền."""
import json
import re
import uuid

from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage, ToolMessage
from langchain_core.outputs import ChatGeneration, ChatResult


class ScriptedChat(BaseChatModel):
    """Mỗi lần gọi trả phần tử kế tiếp của `script` (AIMessage hoặc hàm nhận messages)."""

    script: list = []
    calls: int = 0

    def _generate(self, messages, stop=None, run_manager=None, **kwargs):
        if self.calls >= len(self.script):
            raise AssertionError(f"LLM bị gọi lần thứ {self.calls + 1} nhưng kịch bản chỉ có {len(self.script)}")
        item = self.script[self.calls]
        self.calls += 1
        message = item(messages) if callable(item) else item
        return ChatResult(generations=[ChatGeneration(message=message)])

    def bind_tools(self, tools, **kwargs):
        return self

    @property
    def _llm_type(self) -> str:
        return "scripted"


def say(text: str) -> AIMessage:
    return AIMessage(content=text)


def call_tool(name: str, **args) -> AIMessage:
    return AIMessage(content="", tool_calls=[{"name": name, "args": args, "id": uuid.uuid4().hex}])


def last_tool_text(messages) -> str:
    return next(m.content for m in reversed(messages) if isinstance(m, ToolMessage))


def object_id_in(messages) -> str:
    """ObjectId đầu tiên xuất hiện trong kết quả tool gần nhất."""
    return re.search(r"[0-9a-f]{24}", last_tool_text(messages)).group(0)


def quiz_json(questions: list) -> AIMessage:
    return AIMessage(content=json.dumps({"questions": questions}, ensure_ascii=False))


def question(stem: str, options: list, correct: str) -> dict:
    return {"question": stem, "correctKey": correct,
            "options": [{"key": k, "text": t} for k, t in zip("ABCD", options)]}


GOOD_QUIZ = [
    question("Định luật II Newton phát biểu mối quan hệ giữa những đại lượng nào?",
             ["Lực, khối lượng, gia tốc", "Lực, quãng đường, thời gian", "Công, công suất, thời gian", "Động năng, thế năng, cơ năng"], "A"),
    question("Đơn vị của lực trong hệ SI là gì?", ["Jun (J)", "Oát (W)", "Newton (N)", "Pascal (Pa)"], "C"),
]
BAD_QUIZ = [
    question("Định luật II Newton phát biểu mối quan hệ giữa những đại lượng nào?",
             ["Lực, khối lượng, gia tốc", "Lực, quãng đường, thời gian", "Công, công suất, thời gian", "Tất cả các đáp án trên"], "D"),
    GOOD_QUIZ[1],
]
