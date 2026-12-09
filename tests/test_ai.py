from m36_ai import provider
from tests.conftest import add_member, login


class Fake:
    def __init__(self, script):
        self.script, self.calls = list(script), []

    def chat(self, system, messages, tools):
        self.calls.append({"system": system, "tools": [t["name"] for t in tools]})
        return self.script.pop(0)


def test_unavailable_without_key(two_schools):
    provider.set_provider(None)
    c = login("pa@a.test")
    r = c.post(f"/api/v1/s/{two_schools['a'].pk}/ai/command", {"text": "hello"}, format="json")
    assert r.status_code == 200 and r.json()["type"] == "ai_unavailable"


def test_write_tool_needs_confirmation_and_ai_cannot_approve(two_schools):
    fake = Fake([{"content": [{"type": "tool_use", "id": "1", "name": "create_announcement_draft", "input": {"title": "Closed Friday", "body": "School closes Friday."}}]}])
    provider.set_provider(fake)
    c = login("pa@a.test")
    base = f"/api/v1/s/{two_schools['a'].pk}/ai"
    r = c.post(f"{base}/command", {"text": "announce closure"}, format="json").json()
    assert r["type"] == "confirmation"
    names = fake.calls[0]["tools"]
    assert not any(n in names for n in ("approve_results", "publish_results", "approve_payroll", "vote", "send_announcement"))
    done = c.post(f"{base}/confirm", {"action_id": r["action_id"]}, format="json").json()
    assert done["state"] == "CONFIRMED" and done["result"]["state"] == "DRAFT"     # a draft, never sent
    provider.set_provider(None)


def test_tools_filtered_by_permission(two_schools):
    add_member(two_schools["a"], two_schools["ra"], "student", "stu@a.test")
    fake = Fake([{"content": [{"type": "text", "text": "ok"}]}])
    provider.set_provider(fake)
    c = login("stu@a.test")
    c.post(f"/api/v1/s/{two_schools['a'].pk}/ai/command", {"text": "hi"}, format="json")
    assert "outstanding_fees" not in fake.calls[0]["tools"] and "enter_scores" not in fake.calls[0]["tools"]
    provider.set_provider(None)


def test_confirmation_is_user_bound(two_schools):
    fake = Fake([{"content": [{"type": "tool_use", "id": "1", "name": "create_task", "input": {"title": "t"}}]}])
    provider.set_provider(fake)
    c = login("pa@a.test")
    r = c.post(f"/api/v1/s/{two_schools['a'].pk}/ai/command", {"text": "task"}, format="json").json()
    add_member(two_schools["a"], two_schools["ra"], "class_teacher", "t@a.test")
    c2 = login("t@a.test")
    _x = c2.post(f"/api/v1/s/{two_schools['a'].pk}/ai/confirm", {"action_id": r["action_id"]}, format="json")
    assert _x.status_code == 404
    provider.set_provider(None)
