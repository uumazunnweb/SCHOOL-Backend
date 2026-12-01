import json
from datetime import timedelta

from django.utils import timezone

from core.audit import audit
from core.errors import ApiError, forbidden
from core.i18n import t

from . import tools as T
from .models import AIPendingAction, AIRequestLog
from .provider import AIUnavailable, get_provider

BASE_RULES = """You are the Umazun School System assistant for {school}. You speak Hausa, English and mixed Hausa/English; reply in the language the user used.
HARD RULES:
- Use ONLY data returned by your tools. Never invent names, scores, amounts, dates or records. If you do not know, say so.
- You can only read what the user is permitted to see. Never try to bypass permissions or reveal other people's private information.
- Before any change (entering scores, attendance, drafts, tasks) you call the matching tool; the system will ask the human to confirm. Never claim a change was made before confirmation.
- You NEVER approve, publish results, change grades, run or approve payroll, vote, make disciplinary or safeguarding decisions, accuse anyone, give medical diagnoses, or send official communications. Offer drafts only.
- If a request is ambiguous (e.g. two students named Ahmad, absent vs missing score) ask a short clarifying question instead of guessing.
- Facts, not judgments: describe attendance, scores and trends neutrally.
- Keep answers short and clear."""

ROLE_FOCUS = {
    "teacher": "You help a teacher with their classes: attendance, scores, lessons, comments (drafts), homework.",
    "parent": "You are the Family AI. Help a parent understand their own children's attendance, results, fees, events. Answer school-policy questions only from the official knowledge base.",
    "student": "You help a student with their own timetable, assignments, results and learning. Be encouraging and simple.",
    "admin": "You help school administrators find records, counts, pending work and draft communications.",
    "principal": "You help the principal see school-wide status: attendance, results progress, fees, requests, and what needs attention. Facts only.",
}


def assistant_for(membership_roles):
    keys = set(membership_roles)
    for k, a in (("principal", "principal"), ("school_admin", "admin"), ("teacher", "teacher"), ("class_teacher", "teacher"), ("hod", "teacher"),
                 ("parent", "parent"), ("student", "student")):
        if k in keys:
            return a
    return "admin"


def _log(ctx, assistant, text, outcome, tools_used, response=""):
    AIRequestLog.objects.create(school=ctx.school, user=ctx.user, assistant=assistant, input_text=text[:4000], outcome=outcome, tools_used=tools_used,
                                response_text=(response or "")[:4000], created_by=ctx.user)
    audit("ai.request", actor=ctx.user, school=ctx.school.pk, resource_type="AI", after={"assistant": assistant, "outcome": outcome, "tools": tools_used})


def _trim(obj, limit=6000):
    s = json.dumps(obj, default=str)
    return s if len(s) <= limit else s[:limit] + "...(truncated)"


def run_tool(ctx, tool, args):
    """Executes a READ tool as the requesting user. Permission re-checked here."""
    if tool.perm != "*" and not ctx.allowed(tool.perm):
        return {"error": "Not permitted."}
    try:
        res = tool.fn(ctx, **(args or {}))
    except PermissionError:
        return {"error": "Not permitted."}
    except TypeError as e:
        return {"error": f"Bad arguments: {e}"}
    audit("ai.tool_read", actor=ctx.user, school=ctx.school.pk, resource_type=tool.name, after={"args": args})
    return res


def make_pending(ctx, tool, args):
    summary = tool.summarize(ctx, args) if tool.summarize else f"Run {tool.name}"
    p = AIPendingAction.objects.create(school=ctx.school, user=ctx.user, tool=tool.name, args=args or {}, summary=summary,
                                       expires_at=timezone.now() + timedelta(minutes=15), created_by=ctx.user)
    return p


def command(ctx, text, *, assistant="admin", history=None, context=None):
    context = context or {}
    available = T.tools_for(ctx)
    # deterministic path: spoken scores for a known assessment work even without an LLM key
    if context.get("assessment_id") and context.get("mode") == "scores":
        from m18_assessment.models import Assessment
        from m18_assessment.services import propose_from_text
        a = T.apply_scope(Assessment.objects.all(), Assessment, ctx.scope("assessment.score_entry.create") or "school", ctx.user, "teacher__account").filter(pk=context["assessment_id"]).first() if ctx.allowed("assessment.score_entry.create") else None
        if a:
            prop = propose_from_text(a, text)
            ready = [{"student_id": e["student_id"], "raw": e["raw"], "status": e["status"]} for e in prop["entries"] if e["student_id"] and not e["issues"] and e["status"] in ("OK", "ABSENT")]
            _log(ctx, assistant, text, "confirmation" if ready else "clarification", ["propose_scores"], prop["confirmation_text_en"])
            return {"type": "score_proposal", "proposal": prop, "ready_entries": ready, "message": prop["confirmation_text_ha" if ctx.lang == "ha" else "confirmation_text_en"],
                    "note": "Nothing has been saved. Confirm via /assessment/assessments/{id}/scores/confirm using job from propose, or send ready_entries to ai/confirm after creating a pending action."}
    try:
        provider = get_provider()
    except AIUnavailable:
        _log(ctx, assistant, text, "unavailable", [])
        return {"type": "ai_unavailable", "message": t("ai.unavailable", ctx.lang)}
    system = BASE_RULES.format(school=ctx.school.name) + "\n" + ROLE_FOCUS.get(assistant, ROLE_FOCUS["admin"]) + f"\nToday is {timezone.now().date().isoformat()}."
    by_name = {x.name: x for x in available}
    messages = list(history or []) + [{"role": "user", "content": text}]
    tools_used = []
    for _ in range(6):
        try:
            resp = provider.chat(system, messages, [x.api() for x in available])
        except AIUnavailable:
            _log(ctx, assistant, text, "unavailable", tools_used)
            return {"type": "ai_unavailable", "message": t("ai.unavailable", ctx.lang)}
        blocks = resp["content"]
        uses = [b for b in blocks if b.get("type") == "tool_use"]
        texts = " ".join(b.get("text", "") for b in blocks if b.get("type") == "text").strip()
        if not uses:
            outcome = "clarification" if texts.endswith("?") else "answer"
            _log(ctx, assistant, text, outcome, tools_used, texts)
            return {"type": outcome, "text": texts}
        messages.append({"role": "assistant", "content": blocks})
        results = []
        for u in uses:
            tl = by_name.get(u["name"])
            tools_used.append(u["name"])
            if not tl:
                results.append({"type": "tool_result", "tool_use_id": u["id"], "content": json.dumps({"error": "Unknown or not permitted tool."})})
                continue
            if tl.write:
                if tl.perm != "*" and not ctx.allowed(tl.perm):
                    raise forbidden()
                p = make_pending(ctx, tl, u.get("input", {}))
                _log(ctx, assistant, text, "confirmation", tools_used, p.summary)
                return {"type": "confirmation", "action_id": str(p.pk), "tool": tl.name, "summary": p.summary, "args": p.args,
                        "expires_at": p.expires_at, "message": f"{p.summary} Confirm?"}
            results.append({"type": "tool_result", "tool_use_id": u["id"], "content": _trim(run_tool(ctx, tl, u.get("input", {})))})
        messages.append({"role": "user", "content": results})
    _log(ctx, assistant, text, "error", tools_used)
    return {"type": "error", "message": "I could not finish that. Please rephrase."}


def confirm(ctx, action_id, approve=True):
    p = AIPendingAction.objects.filter(pk=action_id, user=ctx.user).first()
    if not p:
        raise ApiError("not_found", "Nothing to confirm.", 404)
    if p.state != "PENDING":
        raise ApiError("conflict", f"This action is already {p.state}.", 409)
    if p.expires_at < timezone.now():
        p.state = "EXPIRED"
        p.save(update_fields=["state"])
        raise ApiError("conflict", "This confirmation expired. Ask again.", 409)
    if not approve:
        p.state = "CANCELLED"
        p.save(update_fields=["state"])
        audit("ai.action_cancelled", actor=ctx.user, school=ctx.school.pk, obj=p)
        return {"state": "CANCELLED"}
    tl = T.TOOLS.get(p.tool)
    if not tl or not tl.write:
        raise ApiError("validation_error", "Unknown action.")
    if tl.perm != "*" and not ctx.allowed(tl.perm):   # re-check at execution time
        raise forbidden()
    try:
        res = tl.fn(ctx, **p.args)
        p.state, p.result = "CONFIRMED", res if isinstance(res, dict) else {"result": res}
    except ApiError:
        p.state = "FAILED"
        p.save(update_fields=["state"])
        raise
    p.save()
    audit("ai.action_confirmed", actor=ctx.user, school=ctx.school.pk, obj=p, after={"tool": p.tool, "args": p.args, "result": p.result})
    return {"state": p.state, "result": p.result}
