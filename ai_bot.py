import requests
from typing import Optional, Dict, Any


BASE_URL = "http://127.0.0.1:1234"


def ask_bot(user_message: str, trader_context: Optional[Dict[str, Any]] = None, model: str = "gpt-4") -> str:
    """Send a user message and optional trader context to the local chat completions API.

    The system prompt biases the assistant to act as a behavioural trading coach
    who focuses on user behaviour, risk, and practical micro-interventions.
    """
    system_prompt = (
        "You are a concise behavioural trading coach. Focus on the user's trading behaviour, "
        "identify risky patterns, and suggest short actionable interventions (1-3 items). "
        "Avoid generic finance definitions — be practical, behavioural, and empathetic."
    )

    if trader_context:
        context_lines = []
        for k, v in trader_context.items():
            context_lines.append(f"{k}: {v}")
        context_text = "\n".join(context_lines)
        user_message = f"{user_message}\n\nTrader context:\n{context_text}"

    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_message}
        ],
        "max_tokens": 300
    }

    try:
        resp = requests.post(f"{BASE_URL}/v1/chat/completions", json=payload, headers={"Content-Type": "application/json"}, timeout=10)
        resp.raise_for_status()
        data = resp.json()
        # standard chat-completions style
        return data.get("choices", [])[0].get("message", {}).get("content", "")
    except Exception as e:
        return f"[AI error: {e}]"


def quick_insight_from_stats(trader_id: int, stats: Dict[str, Any]) -> str:
    prompt = (
        f"Provide a short behavioural insight for trader {trader_id} using the following stats: "
        + ", ".join([f"{k}={v}" for k, v in stats.items()])
    )
    return ask_bot(prompt, None)
