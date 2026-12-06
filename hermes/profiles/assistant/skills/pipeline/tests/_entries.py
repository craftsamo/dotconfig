"""The Assistant's entry skills as the pipeline tests expect them on disk.

One row each: skill name -> (mode, capability). A capability has only the
modes with an entry of their own, so a row is added or removed on purpose.
"""

ENTRIES = {
    "chat-assistant": ("chat", None),
    "plan-creative": ("plan", "creative"),
    "execute-creative": ("execute", "creative"),
    "qa-creative": ("quality-assurance", "creative"),
    "plan-engineering": ("plan", "engineering"),
    "execute-engineering": ("execute", "engineering"),
    "qa-engineering": ("quality-assurance", "engineering"),
    "plan-marketing": ("plan", "marketing"),
    "execute-marketing": ("execute", "marketing"),
    "qa-marketing": ("quality-assurance", "marketing"),
    "plan-research": ("plan", "research"),
    "execute-research": ("execute", "research"),
    "qa-research": ("quality-assurance", "research"),
    "plan-search": ("plan", "search"),
    "execute-search": ("execute", "search"),
    "qa-search": ("quality-assurance", "search"),
    "plan-writing": ("plan", "writing"),
    "execute-writing": ("execute", "writing"),
    "qa-writing": ("quality-assurance", "writing"),
}


def entry_dir(name):
    """The entry's directory under the pipeline root."""
    if name == "chat-assistant":
        return "chat"
    mode, _, domain = name.partition("-")
    return f"{domain}/{mode}"
