"""Generates docs/DATA_MODEL.md, PERMISSIONS_MATRIX.md, WORKFLOWS.md from the spec + role templates."""
import os
import sys

ROOT = os.path.join(os.path.dirname(__file__), "..")
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.dirname(__file__))
from gen_modules import app_key, kebab_plural, snake  # noqa: E402
from spec_data import MODULES  # noqa: E402

from core.permission_codes import PermSet  # noqa: E402
from m02_memberships.templates import ROLE_TEMPLATES  # noqa: E402
from m19_results.models_workflow import SHEET_WORKFLOW  # noqa: E402

os.makedirs(os.path.join(ROOT, "docs"), exist_ok=True)
dm, wf, resources = ["# DATA MODEL (table-driven modules)\n", "Every school-owned table has `school_id`, `status` (ACTIVE/RESTRICTED/SUSPENDED/ARCHIVED), `version`, `created_by`, timestamps. Hand-written models (identity, memberships, schools, owner console, teachers center, results, assessment extras, notifications, outbox, AI) are described in DECISIONS.md and the code.\n"], ["# WORKFLOWS (status machines)\n"], []
for app, mod in MODULES.items():
    dm.append(f"\n## {app}\n")
    for m in mod["models"]:
        o = m.get("o", {})
        dm.append(f"- **{m['name']}** ({'platform' if o.get('plat') else 'school'}): `{m['fields']}`")
        if not o.get("plat"):
            resources.append(f"{app_key(app)}.{o.get('res') or snake(m['name'])}")
        if o.get("wf"):
            wf.append(f"\n### {app_key(app)}.{o.get('res') or snake(m['name'])}  (field `{o.get('wf_field', 'state')}`)\n")
            for k, v in o["wf"].items():
                wf.append(f"- {k} -> {', '.join(v) if v else '(end)'}")
wf.append("\n### results.result_sheet (hand-written)\n")
for k, v in SHEET_WORKFLOW.items():
    wf.append(f"- {k} -> {', '.join(v) if v else '(end)'}")
wf.append("\n### results.correction: REQUESTED -> APPROVED -> APPLIED | REJECTED (requester cannot approve own request)")
wf.append("### school_application: DRAFT -> PENDING -> NEEDS_INFO <-> PENDING -> APPROVED | REJECTED")
wf.append("### membership/portal access: ACTIVE -> RESTRICTED -> SUSPENDED -> ARCHIVED (restore returns to ACTIVE, history kept)")
open(os.path.join(ROOT, "docs/DATA_MODEL.md"), "w").write("\n".join(dm) + "\n")
open(os.path.join(ROOT, "docs/WORKFLOWS.md"), "w").write("\n".join(wf) + "\n")
roles = list(ROLE_TEMPLATES)
sets = {r: PermSet([ROLE_TEMPLATES[r]["permissions"]]) for r in roles}
pm = ["# PERMISSIONS MATRIX\n", "Cell = scope for view/create/update/archive/approve (s=school, c=assigned_classes, d=department, o=own, k=own_children, -=none).\n",
      "| resource | " + " | ".join(roles) + " |", "|---|" + "---|" * len(roles)]
ab = {"school": "s", "assigned_classes": "c", "department": "d", "own": "o", "own_children": "k", None: "-"}
for res in sorted(set(resources)):
    cells = []
    for r in roles:
        cells.append("/".join(ab[sets[r].scope(f"{res}.{a}")] for a in ("view", "create", "update", "archive", "approve")))
    pm.append(f"| {res} | " + " | ".join(cells) + " |")
open(os.path.join(ROOT, "docs/PERMISSIONS_MATRIX.md"), "w").write("\n".join(pm) + "\n")
print("docs generated:", len(set(resources)), "resources")
