"""
NEXUS AI — Intelligent Requirement Interpreter (backend/services/requirement_interpreter.py)
==========================================================================================
Translates natural-language user requests into validated, structured discovery criteria.
Uses Google's Gemini REST API when a server-side GEMINI_API_KEY is configured, and falls
back deterministically to a rule-based NLP interpreter when Gemini is unavailable,
rate-limited, timed out, or unconfigured.

IMPORTANT:
- Only interprets user intent/constraints — NEVER selects models or fabricates model facts.
- Always preserves explicit assumptions so users can review & edit before searching.
"""
import json
import re
import time
from typing import Any, Dict, List, Literal, Optional

import requests
from pydantic import BaseModel, Field, field_validator

from backend.currencies import CURRENCIES
from config import settings


USE_CASE_LABELS: Dict[str, str] = {
    "Software Engineering & Coding": "Coding & Software Development",
    "Creative Writing & Scriptwriting": "Writing & Content Creation",
    "Academic Research & Literature Review": "Research & Studying",
    "Financial Data Extraction & Analysis": "Mathematics & Data Analysis",
    "Customer Support Agent": "Customer Support",
    "Image Generation & Visual Creation": "Image Generation",
    "Autonomous Task Execution": "Automation & Multi-Step Tasks",
}

VALID_USE_CASES = list(USE_CASE_LABELS.keys())
VALID_CAPABILITIES = ["Tool Calling", "Reasoning", "Vision", "Image Gen", "Free Only"]
VALID_PRIORITIES = [
    "balanced",
    "lowest_cost",
    "best_quality",
    "coding_performance",
    "reasoning",
    "long_context",
]

# Simple in-process rate guard for external Gemini calls
_LAST_GEMINI_CALL_TS = 0.0
_MIN_GEMINI_INTERVAL_SEC = 1.0


class InterpretedRequirements(BaseModel):
    """Validated structured requirements extracted from a user's natural-language prompt."""

    raw_prompt: str = Field(..., min_length=1, max_length=2000)
    is_model_request: bool = True
    rejection_reason: str = ""
    intended_task: str = "Software Engineering & Coding"
    task_label: str = "Coding & Software Development"
    monthly_budget: Optional[float] = Field(default=None, ge=0.0)
    budget_currency: str = "USD ($)"
    budget_assumed: bool = True
    max_price_per_1m: Optional[float] = Field(default=None, ge=0.0)
    expected_daily_requests: int = Field(default=100, ge=1, le=10_000_000)
    avg_input_tokens: int = Field(default=1500, ge=50, le=200_000)
    avg_output_tokens: int = Field(default=500, ge=50, le=50_000)
    usage_assumed: bool = True
    min_context_tokens: int = Field(default=0, ge=0)
    required_capabilities: List[str] = Field(default_factory=list)
    reasoning_required: bool = False
    priority: Literal[
        "balanced",
        "lowest_cost",
        "best_quality",
        "coding_performance",
        "reasoning",
        "long_context",
    ] = "balanced"
    search_keywords: List[str] = Field(default_factory=list)
    suggested_model_names: List[str] = Field(default_factory=list)
    unsupported_note: str = ""
    notes: str = ""
    interpreter_source: Literal["gemini", "local_parser"] = "local_parser"
    status_message: str = ""

    @field_validator("intended_task")
    @classmethod
    def _validate_use_case(cls, v: str) -> str:
        if v in VALID_USE_CASES:
            return v
        v_low = v.lower()
        for uc in VALID_USE_CASES:
            if any(tok in uc.lower() for tok in v_low.split() if len(tok) > 3):
                return uc
        return "Software Engineering & Coding"

    @field_validator("required_capabilities")
    @classmethod
    def _validate_caps(cls, v: List[str]) -> List[str]:
        cleaned: List[str] = []
        for item in v:
            if item in VALID_CAPABILITIES and item not in cleaned:
                cleaned.append(item)
        return cleaned


def _detect_currency(text: str, fallback_currency: str) -> str:
    """Detect explicit currency mention in user text or fall back to UI currency."""
    low = text.lower()
    if "pkr" in low or re.search(r"\brs\.?\s*\d", low):
        return "PKR (Rs)"
    if "eur" in low or "€" in text:
        return "EUR (€)"
    if "gbp" in low or "£" in text:
        return "GBP (£)"
    if "inr" in low or "₹" in text:
        return "INR (₹)"
    if "usd" in low or "$" in text:
        return "USD ($)"
    return fallback_currency if fallback_currency in CURRENCIES else "USD ($)"


def _has_ai_model_intent(low: str) -> bool:
    """Return True if the prompt mentions an AI model, task, budget, capability, or workload."""
    intent_terms = (
        "ai", "llm", "model", "models", "gpt", "claude", "gemini", "deepseek", "llama", "mistral",
        "qwen", "grok", "cohere", "openai", "anthropic", "chatbot", "assistant", "agent", "bot",
        "code", "coding", "python", "javascript", "typescript", "sql", "debug", "program", "software", "developer",
        "write", "writing", "blog", "article", "email", "story", "script", "copy", "content", "summarize", "summary",
        "research", "paper", "thesis", "pdf", "document", "literature", "study", "analyze", "analysis",
        "math", "calculus", "equation", "financial", "accounting", "statistics", "excel",
        "support", "customer", "ticket", "helpdesk", "faq",
        "image", "vision", "screenshot", "chart", "diagram", "art", "illustration", "poster", "picture",
        "automate", "automation", "workflow", "tool", "function call", "reasoning", "reason",
        "budget", "cheap", "free", "cost", "price", "token", "tokens", "context", "128k", "200k", "1m",
        "compare", "recommend", "best", "fast", "requests", "prompt", "api", "video", "audio", "voice", "3d",
    )
    if any(re.search(rf"\b{re.escape(t)}\b", low) if " " not in t else (t in low) for t in intent_terms):
        return True
    if re.search(r"[\$€£₹]\s*\d|\b(usd|pkr|eur|gbp|inr)\b", low):
        return True
    return False


def _rule_based_interpret(prompt_text: str, active_currency: str = "USD ($)") -> InterpretedRequirements:
    """Deterministic local NLP parser for requirement extraction without external API calls."""
    text = (prompt_text or "").strip()
    low = text.lower()

    if not _has_ai_model_intent(low):
        return InterpretedRequirements(
            raw_prompt=text,
            is_model_request=False,
            rejection_reason=(
                "This finder only answers AI model discovery and comparison requests. "
                "Please describe an AI task, capability, or budget (e.g. 'Python coding under $10/month' or 'Long PDF research')."
            ),
            intended_task="Software Engineering & Coding",
            task_label=USE_CASE_LABELS["Software Engineering & Coding"],
            budget_currency=_detect_currency(text, active_currency),
            interpreter_source="local_parser",
            status_message="Off-topic request detected — please describe what you need an AI model for.",
        )

    # 1. Task / Use Case detection
    intended_task = "Software Engineering & Coding"
    priority = "balanced"
    if any(k in low for k in ("image gen", "generate image", "art", "illustration", "poster", "visual", "picture")):
        intended_task = "Image Generation & Visual Creation"
    elif any(k in low for k in ("python", "code", "coding", "program", "debug", "software", "developer", "repo", "typescript", "javascript", "sql", "bug")):
        intended_task = "Software Engineering & Coding"
        priority = "coding_performance"
    elif any(k in low for k in ("math", "calculus", "equation", "theorem", "financial", "accounting", "excel", "statistics", "proof")):
        intended_task = "Financial Data Extraction & Analysis"
        priority = "reasoning"
    elif any(k in low for k in ("research", "paper", "study", "thesis", "literature", "analyze", "summarize", "document", "pdf")):
        intended_task = "Academic Research & Literature Review"
    elif any(k in low for k in ("write", "writing", "blog", "article", "copy", "story", "content", "script", "marketing", "email")):
        intended_task = "Creative Writing & Scriptwriting"
    elif any(k in low for k in ("support", "customer", "chatbot", "ticket", "helpdesk", "faq", "service")):
        intended_task = "Customer Support Agent"
    elif any(k in low for k in ("agent", "workflow", "automate", "automation", "autonomous", "multi-step", "scrape")):
        intended_task = "Autonomous Task Execution"

    # 2. Budget & currency detection
    budget_currency = _detect_currency(text, active_currency)
    monthly_budget: Optional[float] = None
    budget_assumed = True
    caps: List[str] = []

    if re.search(r"\b(free|zero cost|no cost|without paying|\$0)\b", low):
        monthly_budget = 0.0
        budget_assumed = False
        caps.append("Free Only")
        priority = "lowest_cost"
    else:
        m_cur = re.search(
            r"(?:\$|€|£|₹|usd|pkr|rs\.?|eur|gbp|inr)\s*([0-9]+(?:\.[0-9]+)?)|"
            r"([0-9]+(?:\.[0-9]+)?)\s*(?:\$|usd|pkr|rs|eur|gbp|inr|dollars?|rupees?)\b",
            low,
        )
        if m_cur:
            num_str = m_cur.group(1) or m_cur.group(2)
            try:
                monthly_budget = round(float(num_str), 2)
                budget_assumed = False
            except ValueError:
                pass
        elif re.search(r"budget\s*(?:of|is|:)?\s*([0-9]+(?:\.[0-9]+)?)", low):
            m_b = re.search(r"budget\s*(?:of|is|:)?\s*([0-9]+(?:\.[0-9]+)?)", low)
            if m_b:
                monthly_budget = round(float(m_b.group(1)), 2)
                budget_assumed = False

    # 3. Context window requirements
    min_ctx = 0
    if re.search(r"\b(1m|1,000,000|million tokens|entire book|huge codebase)\b", low):
        min_ctx = 1_000_000
        if priority == "balanced":
            priority = "long_context"
    elif re.search(r"\b(200k|200,000)\b", low):
        min_ctx = 200_000
        if priority == "balanced":
            priority = "long_context"
    elif any(k in low for k in ("128k", "long document", "long context", "large codebase", "long file", "pdf", "thesis", "repository")):
        min_ctx = 128_000
        if priority == "balanced":
            priority = "long_context"
    elif any(k in low for k in ("32k", "medium document")):
        min_ctx = 32_000

    # 4. Capabilities & reasoning
    reasoning_required = False
    if any(k in low for k in ("reason", "complex logic", "step-by-step", "step by step", "hard math", "cot", "deep thinking", "problem solving")):
        reasoning_required = True
        caps.append("Reasoning")
        if priority == "balanced":
            priority = "reasoning"
    if any(k in low for k in ("tool", "function call", "web search", "browse", "api call", "agentic")):
        caps.append("Tool Calling")
    if any(k in low for k in ("vision", "screenshot", "read image", "analyze image", "photo", "multimodal", "chart")):
        caps.append("Vision")
    if intended_task == "Image Generation & Visual Creation" and "Image Gen" not in caps:
        caps.append("Image Gen")

    # 5. Priority refinements
    if any(k in low for k in ("cheap", "affordable", "low cost", "inexpensive", "budget-friendly", "save money")):
        priority = "lowest_cost"
    elif any(k in low for k in ("best", "highest quality", "most accurate", "flagship", "smartest")):
        if priority == "balanced":
            priority = "best_quality"

    # 6. Workload / request estimate
    usage_assumed = True
    daily_reqs = 100
    avg_in = 1500
    avg_out = 500
    m_req_day = re.search(r"([0-9][0-9,]*)\s*(?:requests?|msgs?|messages?|prompts?|queries?)\s*(?:per|a|/)\s*day", low)
    m_req_mo = re.search(r"([0-9][0-9,]*)\s*(?:requests?|msgs?|messages?|prompts?|queries?)\s*(?:per|a|/)\s*month", low)
    if m_req_day:
        daily_reqs = max(1, min(10_000_000, int(m_req_day.group(1).replace(",", ""))))
        usage_assumed = False
    elif m_req_mo:
        daily_reqs = max(1, min(10_000_000, round(int(m_req_mo.group(1).replace(",", "")) / 30)))
        usage_assumed = False
    elif any(k in low for k in ("heavy", "production", "high volume", "team", "enterprise")):
        daily_reqs = 500
        avg_in = 2500
        avg_out = 800
    elif any(k in low for k in ("light", "occasional", "personal", "student")):
        daily_reqs = 40
        avg_in = 1000
        avg_out = 400

    # Derive explicit default per-1M price ceiling cleanly from monthly budget & usage
    rate = float((CURRENCIES.get(budget_currency) or CURRENCIES["USD ($)"]).get("rate", 1.0))
    monthly_in_m = (daily_reqs * 30 * avg_in) / 1_000_000.0
    monthly_out_m = (daily_reqs * 30 * avg_out) / 1_000_000.0
    effective_token_weight = max(monthly_in_m + (2.5 * monthly_out_m), 0.5)

    max_price_per_1m: Optional[float] = None
    if monthly_budget is not None:
        if monthly_budget <= 0:
            max_price_per_1m = 0.0
        else:
            # Convert budget cap proportionally into a ceiling per 1M input tokens
            max_price_per_1m = round(min(max(monthly_budget / effective_token_weight, 0.2), 50.0 * rate), 2)

    notes_parts = []
    if budget_assumed:
        notes_parts.append("No monthly budget specified — showing all price tiers so you can set a cap if desired.")
    if usage_assumed:
        notes_parts.append(f"Using an adjustable assumption of {daily_reqs} requests/day ({avg_in} input + {avg_out} output tokens each).")

    # Detect out-of-catalog modalities/requests honestly while keeping closest DB matches
    unsupported_parts = []
    if re.search(r"\b(video|sora|runway|kling|animate|movie)\b", low):
        unsupported_parts.append("native video generation is not in our current 209-model text/vision/image registry")
    if re.search(r"\b(voice|audio|speech|tts|stt|whisper|music|song|podcast)\b", low):
        unsupported_parts.append("dedicated voice cloning / audio generation models are not in our current registry")
    if re.search(r"\b(3d|cad|blender|mesh)\b", low):
        unsupported_parts.append("native 3D model generation is not in our current registry")

    unsupported_note = ""
    if unsupported_parts:
        unsupported_note = (
            "Heads up: " + "; ".join(unsupported_parts).capitalize()
            + ". Showing the closest real models available in our database instead."
        )

    _stop = {
        "need", "want", "looking", "find", "model", "models", "help", "with", "under", "about",
        "free", "cheap", "best", "good", "please", "tell", "give", "using", "used", "that", "this",
        "from", "have", "into", "month", "monthly", "daily", "budget", "cost", "price",
    }
    kw_tokens = [
        tok for tok in re.findall(r"[a-z0-9][a-z0-9\-\.]{2,}", low)
        if tok not in _stop and not tok.isdigit()
    ]
    search_keywords = list(dict.fromkeys(kw_tokens))[:8]

    return InterpretedRequirements(
        raw_prompt=text,
        intended_task=intended_task,
        task_label=USE_CASE_LABELS.get(intended_task, intended_task),
        monthly_budget=monthly_budget,
        budget_currency=budget_currency,
        budget_assumed=budget_assumed,
        max_price_per_1m=max_price_per_1m,
        expected_daily_requests=daily_reqs,
        avg_input_tokens=avg_in,
        avg_output_tokens=avg_out,
        usage_assumed=usage_assumed,
        min_context_tokens=min_ctx,
        required_capabilities=caps,
        reasoning_required=reasoning_required,
        priority=priority,
        search_keywords=search_keywords,
        unsupported_note=unsupported_note,
        notes=" ".join(notes_parts) or "All criteria extracted directly from your request.",
        interpreter_source="local_parser",
        status_message="Parsed locally using structured rules (review and edit any detail below).",
    )


def _call_gemini_interpreter(prompt_text: str, active_currency: str) -> Optional[InterpretedRequirements]:
    """
    Attempt structured requirement extraction via Gemini REST API.
    Returns None on any missing key, rate limit, timeout, or schema validation failure
    so the caller seamlessly uses the deterministic local parser fallback.
    """
    global _LAST_GEMINI_CALL_TS
    api_key = (settings.GEMINI_API_KEY or "").strip()
    if not api_key:
        return None

    now = time.time()
    if (now - _LAST_GEMINI_CALL_TS) < _MIN_GEMINI_INTERVAL_SEC:
        return None
    _LAST_GEMINI_CALL_TS = now

    system_instruction = (
        "You are a requirement parser and model-matching assistant for an AI model catalog containing 209 "
        "text, coding, reasoning, vision (image reading), tool-calling, and image-generation models. "
        "First decide is_model_request: set is_model_request=true ONLY if the user is asking to find, recommend, "
        "compare, or estimate costs for an AI model/LLM/assistant, or describing a task, capability, or budget for choosing an AI tool. "
        "If the user enters an off-topic query, greeting, general knowledge question, or unrelated phrase (e.g. 'weather today', "
        "'who won the match', 'tell me a joke', 'hello', 'pasta recipe'), set is_model_request=false, leave suggested_model_names as [], "
        "and write a polite 1-sentence explanation in rejection_reason asking them to describe an AI task, capability, or budget. "
        "When is_model_request=true: extract the user's structured requirements into JSON. NEVER invent prices or benchmark scores. "
        "Map intended_task strictly to the closest option in: "
        + ", ".join(VALID_USE_CASES)
        + ". Map priority strictly to one of: "
        + ", ".join(VALID_PRIORITIES)
        + ". Only include capabilities from: "
        + ", ".join(VALID_CAPABILITIES)
        + ". Extract up to 8 short search_keywords from the prompt (e.g. 'python', 'medical', 'pdf', 'urdu'). "
        "In suggested_model_names, list up to 5 real AI model names (e.g. 'Claude Sonnet 4', 'Gemini 2.5 Flash', 'GPT-4o', 'DeepSeek R1') "
        "that best fit the user's request — our backend will check which of those exist in our 209-model database and show ONLY verified database records. "
        "If the user asks for something NOT supported by text/vision/image-gen models (such as native video generation, "
        "voice cloning, 3D modeling, or a model outside the catalog), explain that gap honestly in unsupported_note "
        "while still mapping to the closest supported task and keywords. "
        "If the user did not specify monthly_budget, return null and budget_assumed=true. "
        "If the user did not specify request volume, set usage_assumed=true."
    )

    payload = {
        "systemInstruction": {"parts": [{"text": system_instruction}]},
        "contents": [{"role": "user", "parts": [{"text": f"Active UI currency: {active_currency}\nUser request: {prompt_text}"}]}],
        "generationConfig": {
            "temperature": 0.1,
            "responseMimeType": "application/json",
            "responseSchema": {
                "type": "OBJECT",
                "properties": {
                    "is_model_request": {"type": "BOOLEAN"},
                    "rejection_reason": {"type": "STRING"},
                    "intended_task": {"type": "STRING", "enum": VALID_USE_CASES},
                    "monthly_budget": {"type": "NUMBER", "nullable": True},
                    "budget_currency": {"type": "STRING"},
                    "budget_assumed": {"type": "BOOLEAN"},
                    "expected_daily_requests": {"type": "INTEGER"},
                    "avg_input_tokens": {"type": "INTEGER"},
                    "avg_output_tokens": {"type": "INTEGER"},
                    "usage_assumed": {"type": "BOOLEAN"},
                    "min_context_tokens": {"type": "INTEGER"},
                    "required_capabilities": {"type": "ARRAY", "items": {"type": "STRING"}},
                    "reasoning_required": {"type": "BOOLEAN"},
                    "priority": {"type": "STRING", "enum": VALID_PRIORITIES},
                    "search_keywords": {"type": "ARRAY", "items": {"type": "STRING"}},
                    "suggested_model_names": {"type": "ARRAY", "items": {"type": "STRING"}},
                    "unsupported_note": {"type": "STRING"},
                    "notes": {"type": "STRING"},
                },
                "required": [
                    "is_model_request",
                    "intended_task",
                    "budget_assumed",
                    "expected_daily_requests",
                    "usage_assumed",
                    "min_context_tokens",
                    "required_capabilities",
                    "reasoning_required",
                    "priority",
                ],
            },
        },
    }

    model_name = settings.GEMINI_MODEL or "gemini-3.5-flash-lite"
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent?key={api_key}"

    try:
        resp = None
        for attempt in range(2):
            resp = requests.post(url, json=payload, timeout=10)
            if resp.status_code == 200:
                break
            if resp.status_code in (429, 500, 502, 503, 504) and attempt == 0:
                time.sleep(0.6)
                continue
            return None
        if resp is None or resp.status_code != 200:
            return None
        body = resp.json()
        raw_text = body["candidates"][0]["content"]["parts"][0]["text"]
        parsed = json.loads(raw_text)

        budget_cur = parsed.get("budget_currency") or active_currency
        if budget_cur not in CURRENCIES:
            budget_cur = active_currency if active_currency in CURRENCIES else "USD ($)"

        daily_reqs = max(1, min(10_000_000, int(parsed.get("expected_daily_requests") or 100)))
        avg_in = max(50, min(200_000, int(parsed.get("avg_input_tokens") or 1500)))
        avg_out = max(50, min(50_000, int(parsed.get("avg_output_tokens") or 500)))
        m_budget = parsed.get("monthly_budget")
        rate = float((CURRENCIES.get(budget_cur) or CURRENCIES["USD ($)"]).get("rate", 1.0))

        max_price_per_1m: Optional[float] = None
        if m_budget is not None:
            m_budget = max(0.0, float(m_budget))
            if m_budget == 0:
                max_price_per_1m = 0.0
            else:
                eff_w = max(((daily_reqs * 30 * avg_in) + 2.5 * (daily_reqs * 30 * avg_out)) / 1_000_000.0, 0.5)
                max_price_per_1m = round(min(max(m_budget / eff_w, 0.2), 50.0 * rate), 2)

        intended = parsed["intended_task"]
        is_req = bool(parsed.get("is_model_request", True))
        rej_reason = str(parsed.get("rejection_reason") or "").strip()
        if not is_req and not rej_reason:
            rej_reason = (
                "This finder only handles AI model discovery and comparison requests. "
                "Please describe an AI task, capability, or budget."
            )
        return InterpretedRequirements(
            raw_prompt=prompt_text,
            is_model_request=is_req,
            rejection_reason=rej_reason,
            intended_task=intended,
            task_label=USE_CASE_LABELS.get(intended, intended),
            monthly_budget=m_budget,
            budget_currency=budget_cur,
            budget_assumed=bool(parsed.get("budget_assumed", m_budget is None)),
            max_price_per_1m=max_price_per_1m,
            expected_daily_requests=daily_reqs,
            avg_input_tokens=avg_in,
            avg_output_tokens=avg_out,
            usage_assumed=bool(parsed.get("usage_assumed", True)),
            min_context_tokens=max(0, int(parsed.get("min_context_tokens") or 0)),
            required_capabilities=parsed.get("required_capabilities") or [],
            reasoning_required=bool(parsed.get("reasoning_required", False)),
            priority=parsed.get("priority") or "balanced",
            search_keywords=[str(k).strip().lower() for k in (parsed.get("search_keywords") or []) if str(k).strip()][:8],
            suggested_model_names=[str(m).strip() for m in (parsed.get("suggested_model_names") or []) if str(m).strip()][:6],
            unsupported_note=str(parsed.get("unsupported_note") or "").strip(),
            notes=str(parsed.get("notes") or ""),
            interpreter_source="gemini",
            status_message="Requirements interpreted via Gemini AI and validated on backend.",
        )
    except Exception:
        return None


def interpret_natural_language(prompt_text: str, active_currency: str = "USD ($)") -> InterpretedRequirements:
    """
    Interpret a user's natural-language request into validated structured requirements.
    Uses Gemini when configured & healthy, otherwise falls back cleanly to local NLP rules.
    """
    cleaned = (prompt_text or "").strip()
    if len(cleaned) < 3:
        raise ValueError("Please describe what you need the AI model for (at least 3 characters).")

    gemini_res = _call_gemini_interpreter(cleaned, active_currency)
    if gemini_res is not None:
        return gemini_res

    fallback = _rule_based_interpret(cleaned, active_currency)
    if settings.GEMINI_API_KEY:
        fallback.status_message = (
            "Gemini API was temporarily unavailable or rate-limited; interpreted locally using rule-based parsing."
        )
    else:
        fallback.status_message = (
            "Interpreted using local requirement parsing (configure server-side GEMINI_API_KEY to enable Gemini parsing)."
        )
    return fallback
