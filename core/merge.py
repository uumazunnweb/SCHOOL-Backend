"""Modules register callables that re-point their rows from a duplicate account to the primary one."""
MERGE_HOOKS = []


def register_merge_hook(fn):
    MERGE_HOOKS.append(fn)
    return fn
