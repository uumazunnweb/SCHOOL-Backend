"""Provider-agnostic LLM interface. Default: Anthropic Claude via ANTHROPIC_API_KEY. No key => unavailable."""
import requests
from django.conf import settings


class AIUnavailable(Exception):
    pass


class AnthropicProvider:
    url = "https://api.anthropic.com/v1/messages"

    def __init__(self, key, model):
        self.key, self.model = key, model

    def chat(self, system, messages, tools):
        body = {"model": self.model, "max_tokens": 1200, "system": system, "messages": messages}
        if tools:
            body["tools"] = tools
        try:
            r = requests.post(self.url, json=body, timeout=45, headers={
                "x-api-key": self.key, "anthropic-version": "2023-06-01", "content-type": "application/json"})
        except requests.RequestException as e:
            raise AIUnavailable(str(e))
        if r.status_code >= 400:
            raise AIUnavailable(f"provider error {r.status_code}")
        data = r.json()
        return {"content": data.get("content", []), "stop_reason": data.get("stop_reason")}


_override = None


def set_provider(p):  # tests
    global _override
    _override = p


def get_provider():
    if _override is not None:
        return _override
    if not settings.ANTHROPIC_API_KEY:
        raise AIUnavailable("ANTHROPIC_API_KEY not configured")
    return AnthropicProvider(settings.ANTHROPIC_API_KEY, settings.ANTHROPIC_MODEL)
