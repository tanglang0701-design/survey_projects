from __future__ import annotations

from deepagents import (
    FilesystemMiddleware,
    GeneralPurposeSubagentProfile,
    HarnessProfile,
    create_deep_agent,
    register_harness_profile,
)
from deepagents.backends import StateBackend
from langchain_deepseek import ChatDeepSeek

from app.agent.checkpointer import get_checkpointer
from app.agent.prompt import SYSTEM_PROMPT
from app.agent.tools import build_survey_tools
from app.api.deps import CurrentUser
from app.core.config import settings

_EXCLUDED_TOOLS = frozenset(
    {
        "ls",
        "read_file",
        "write_file",
        "edit_file",
        "delete",
        "glob",
        "grep",
        "execute",
        "task",
        "write_todos",
    }
)
_profile_registered = False


def _ensure_profile() -> None:
    global _profile_registered
    if _profile_registered:
        return
    profile = HarnessProfile(
        excluded_tools=_EXCLUDED_TOOLS,
        general_purpose_subagent=GeneralPurposeSubagentProfile(enabled=False),
    )
    for key in (
        "openai",
        f"openai:{settings.deepseek_model}",
        "deepseek",
        f"deepseek:{settings.deepseek_model}",
    ):
        try:
            register_harness_profile(key, profile)
        except Exception:
            pass
    _profile_registered = True


def build_agent(
    user: CurrentUser,
    conversation_id: int,
    *,
    search_help_fn=None,
    memory_context: str | None = None,
):
    _ensure_profile()
    tools = build_survey_tools(
        user,
        conversation_id,
        search_help_fn=search_help_fn,
    )
    model = ChatDeepSeek(
        model=settings.deepseek_model,
        api_key=settings.deepseek_api_key,
        base_url=settings.deepseek_base_url,
        max_tokens=settings.max_output_tokens,
        streaming=True,
    )
    backend = StateBackend()
    prompt = SYSTEM_PROMPT
    if memory_context:
        prompt = f"{SYSTEM_PROMPT}\n\n{memory_context}"
    return create_deep_agent(
        model=model,
        tools=tools,
        system_prompt=prompt,
        backend=backend,
        middleware=[FilesystemMiddleware(backend=backend, tools=["read_file"])],
        interrupt_on={
            "publish_survey": {"allowed_decisions": ["approve", "reject"]},
            "close_survey": {"allowed_decisions": ["approve", "reject"]},
            "update_live_survey": {"allowed_decisions": ["approve", "reject"]},
            "ask_user_questions": {"allowed_decisions": ["respond", "reject"]},
        },
        checkpointer=get_checkpointer(),
        name="surveystar-agent",
    )
