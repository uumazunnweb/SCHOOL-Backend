"""Permission matching. Codenames are module.resource.action. Values are scopes.
Wildcards: '*', 'module.*', 'module.resource.*'. A key prefixed with '!' is a deny rule."""
SCOPE_ORDER = ["own", "own_children", "assigned_classes", "department", "school"]
ACTIONS = ["view", "create", "update", "archive", "approve", "export", "assign"]


def _matches(pattern: str, code: str) -> bool:
    """'*' = everything; 'a.*' = anything under a; a middle '*' (a.*.view) matches exactly one segment."""
    if pattern == "*" or pattern == code:
        return True
    ps, cs = pattern.split("."), code.split(".")
    for i, seg in enumerate(ps):
        if seg == "*" and i == len(ps) - 1:
            return len(cs) > i
        if i >= len(cs) or (seg != "*" and seg != cs[i]):
            return False
    return len(ps) == len(cs)


def _spec(pattern: str) -> int:
    return 0 if pattern == "*" else len(pattern.rstrip("*"))


def _scope_single(perms: dict, code: str):
    if code.startswith("__undeclared__"):
        return None
    """Most specific rule wins; on a tie, deny wins. Among matching allows the broadest scope applies."""
    best, allow_spec, deny_spec = None, -1, -1
    for k, scope in perms.items():
        neg = k.startswith("!")
        pat = k[1:] if neg else k
        if not _matches(pat, code):
            continue
        sp = _spec(pat)
        if neg:
            deny_spec = max(deny_spec, sp)
        else:
            allow_spec = max(allow_spec, sp)
            if best is None or SCOPE_ORDER.index(scope) > SCOPE_ORDER.index(best):
                best = scope
    if best is None or (deny_spec >= 0 and deny_spec >= allow_spec):
        return None
    return best


class PermSet:
    """Union of several roles. Each role's deny rules only constrain that role's own grants."""
    def __init__(self, role_perms, view_only=False):
        self.role_perms = [dict(p) for p in role_perms]
        self.view_only = view_only

    def scope(self, code):
        if self.view_only and not code.endswith(".view"):
            return None
        best = None
        for p in self.role_perms:
            sc = _scope_single(p, code)
            if sc and (best is None or SCOPE_ORDER.index(sc) > SCOPE_ORDER.index(best)):
                best = sc
        return best

    def to_dict(self):
        allow, deny = {}, None
        for p in self.role_perms:
            for k, v in p.items():
                if k.startswith("!"):
                    deny = (set(p_k for p_k in p if p_k.startswith("!")) if deny is None else deny & {x for x in p if x.startswith("!")})
                elif k not in allow or SCOPE_ORDER.index(v) > SCOPE_ORDER.index(allow[k]):
                    allow[k] = v
        return {"allow": allow, "deny": sorted(x[1:] for x in (deny or [])), "view_only": self.view_only}


def scope_for(perms, code: str):
    if isinstance(perms, PermSet):
        return perms.scope(code)
    return _scope_single(perms or {}, code)


def merge_role_perms(role_perm_dicts, view_only=False):
    return PermSet(role_perm_dicts, view_only=view_only)
