import os
from typing import Any
from dotenv import load_dotenv

load_dotenv()


def is_gemini_configured() -> bool:
    """Return True if a non-empty GOOGLE_API_KEY is available."""
    key = os.getenv("GOOGLE_API_KEY", "").strip()
    return bool(key)


def is_tavily_configured() -> bool:
    """Return True if a non-empty TAVILY_API_KEY is available."""
    key = os.getenv("TAVILY_API_KEY", "").strip()
    return bool(key)


def _get_llm(temperature: float = 0.1):
    """Instantiate ChatGoogleGenerativeAI if key and package are available."""
    api_key = os.getenv("GOOGLE_API_KEY", "").strip()
    if not api_key:
        return None, "GOOGLE_API_KEY is not configured."
    try:
        from langchain_google_genai import ChatGoogleGenerativeAI

        model = os.getenv("GEMINI_MODEL", "gemini-2.5-flash").strip() or "gemini-2.5-flash"
        llm = ChatGoogleGenerativeAI(
            model=model,
            google_api_key=api_key,
            temperature=temperature,
        )
        return llm, None
    except Exception as exc:
        return None, f"Gemini initialization failed: {exc}"


def generate_explanation(
    inputs: dict[str, Any],
    scenarios: list[dict[str, Any]],
    findings: list[str],
    fallback: str,
) -> str:
    """Optional Gemini narrative; never performs or changes the calculations."""
    llm, err = _get_llm(temperature=0.1)
    if llm is None:
        return f"{fallback}\n\n*Demo Mode active ({err}): showing deterministic screening narrative.*"

    prompt = f"""
Explain this preliminary decision-screening result for a project team.
Rules:
1. Do NOT invent data, citations, legal requirements, ecological facts, or forecasts.
2. Do NOT change or recalculate any numbers from the scenario outputs.
3. Clearly label all calculations as screening estimates and distinguish them from validated model outputs.
4. Explain scenario differences, key uncertainties, evidence gaps, and practical next steps.
5. Do NOT present this as engineering advice or environmental approval.

Project inputs: {inputs}
Scenario outputs: {scenarios}
Key findings: {findings}
Existing cautious summary: {fallback}
"""
    try:
        response = llm.invoke(prompt)
        content = response.content
        if isinstance(content, str) and content.strip():
            return content.strip()
        if isinstance(content, list):
            parts = [str(p.get("text", p)) if isinstance(p, dict) else str(p) for p in content]
            joined = "\n".join(parts).strip()
            if joined:
                return joined
        return str(content)
    except Exception as exc:
        return (
            f"{fallback}\n\n*Gemini explanation unavailable ({type(exc).__name__}); "
            "showing deterministic screening narrative.*"
        )


def generate_assistant_narrative(
    question: str,
    context_summary: str,
    deterministic_answer: str,
) -> tuple[str, bool]:
    """
    Optionally refine an AI Decision Assistant response with Gemini.
    Returns (text, used_llm). Never alters deterministic numbers.
    """
    llm, err = _get_llm(temperature=0.15)
    if llm is None:
        return deterministic_answer, False

    prompt = f"""
You are the TIME MACHINE AI Decision Assistant.
Answer the user's question clearly and concisely using ONLY the verified project context and
deterministic screening calculations provided below.

STRICT RULES:
- NEVER invent, modify, or extrapolate numerical simulation results.
- Clearly distinguish between observed data, illustrative screening estimates, and simulated scenarios.
- Highlight key assumptions, trade-offs, uncertainties, and recommended mitigation/next steps.

User question: {question}

Project context:
{context_summary}

Deterministic simulation & agent findings:
{deterministic_answer}
"""
    try:
        response = llm.invoke(prompt)
        content = response.content
        text = content if isinstance(content, str) else str(content)
        if text.strip():
            return text.strip(), True
        return deterministic_answer, False
    except Exception:
        return deterministic_answer, False
