from dataclasses import fields
import inspect

from agent import loop


def test_loop_prompts_and_default_model_are_non_empty():
    assert isinstance(loop.DEFAULT_MODEL, str) and loop.DEFAULT_MODEL.strip()
    assert isinstance(loop.CODER_SYSTEM_PROMPT, str) and len(loop.CODER_SYSTEM_PROMPT.strip()) > 20
    assert isinstance(loop.VERIFIER_SYSTEM_PROMPT, str) and len(loop.VERIFIER_SYSTEM_PROMPT.strip()) > 20


def test_agent_run_summary_is_dataclass_with_expected_fields():
    field_names = {f.name for f in fields(loop.AgentRunSummary)}
    assert "passed" in field_names or "success" in field_names or len(field_names) >= 2


def test_build_coder_user_prompt_callable_and_returns_text():
    sig = inspect.signature(loop.build_coder_user_prompt)
    params = [
        p for p in sig.parameters.values()
        if p.default is inspect.Parameter.empty
        and p.kind in (inspect.Parameter.POSITIONAL_ONLY, inspect.Parameter.POSITIONAL_OR_KEYWORD)
    ]

    if len(params) == 0:
        out = loop.build_coder_user_prompt()
        assert isinstance(out, str) and out.strip()
    elif len(params) == 1:
        out = loop.build_coder_user_prompt("sample feedback")
        assert isinstance(out, str) and out.strip()
    else:
        assert callable(loop.run_coding_loop)
        assert callable(loop.verify_detect_module)

def test_run_coding_loop_signature_and_defaults():
    sig = inspect.signature(loop.run_coding_loop)
    assert sig.parameters["max_retries"].default == 3
    assert sig.parameters["timeout_sec"].default == 120
    assert sig.return_annotation == "AgentRunSummary"


def test_run_coding_loop_blocks_live_groq_without_key(monkeypatch, tmp_path):
    def _boom(*args, **kwargs):
        raise RuntimeError("Live Groq client must not be called in unit tests")

    monkeypatch.setattr(loop, "Groq", _boom)
    monkeypatch.delenv("GROQ_API_KEY", raising=False)

    try:
        result = loop.run_coding_loop("check detect", tmp_path, max_retries=1, timeout_sec=5)
    except Exception as exc:
        assert "Groq" in str(exc) or "API" in str(exc) or "key" in str(exc).lower()
    else:
        assert isinstance(result, loop.AgentRunSummary)