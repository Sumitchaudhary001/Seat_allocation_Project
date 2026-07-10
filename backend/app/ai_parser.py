"""Rule-based natural language query parser.

Turns free-form English into a structured intent {entity, filters, aggregate}.
Deliberately deterministic — no external LLM required.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class Intent:
    entity: str = "employees"  # employees | seats | projects
    aggregate: Optional[str] = None  # count | list
    filters: dict = field(default_factory=dict)
    raw: str = ""


DEPARTMENTS = [
    "Engineering",
    "Product",
    "Design",
    "Marketing",
    "Sales",
    "HR",
    "Finance",
    "Operations",
    "Support",
    "Data",
]


def _has_word(text: str, *words: str) -> bool:
    return any(re.search(rf"\b{re.escape(w)}\b", text) for w in words)


def parse(query: str) -> Intent:
    q = query.strip()
    lower = q.lower()
    intent = Intent(raw=q)

    # ---- entity detection ----
    # Any explicit mention of "employee(s)/people/staff/joiner(s)" pins the entity
    # to employees, even if "seat" also appears (e.g. "employees without a seat").
    employee_words = _has_word(
        lower, "employee", "employees", "people", "staff", "joiner",
        "joiners", "hire", "hires",
    )
    project_words = _has_word(lower, "project", "projects")
    seat_words = _has_word(
        lower, "seat", "seats", "desk", "desks", "workstation", "workstations"
    )

    if employee_words:
        intent.entity = "employees"
    elif project_words and "in project" not in lower and "on project" not in lower:
        intent.entity = "projects"
    elif seat_words:
        intent.entity = "seats"
    else:
        intent.entity = "employees"

    # ---- aggregate ----
    if re.search(r"\b(how many|count|number of|total)\b", lower):
        intent.aggregate = "count"
    else:
        intent.aggregate = "list"

    # ---- filters ----
    if re.search(r"\bnew joiner(s)?\b|\bnew hire(s)?\b", lower):
        intent.filters["is_new_joiner"] = True

    # without / no seat  (allow optional article: "without a seat", "no seat")
    if (
        re.search(r"\b(without|no|unassigned)\s+(?:a\s+|any\s+)?(?:seat|desk)", lower)
        or "not allocated" in lower
        or "unallocated" in lower
    ):
        intent.filters["has_seat"] = False
    elif re.search(r"\b(with|has|having)\s+(?:a\s+)?(?:seat|desk)", lower):
        intent.filters["has_seat"] = True

    # seat status (only relevant when the query is about seats)
    if intent.entity == "seats":
        if _has_word(lower, "available", "free", "empty", "vacant"):
            intent.filters["status"] = "available"
        elif _has_word(lower, "occupied", "taken", "used", "assigned"):
            intent.filters["status"] = "occupied"
        elif "reserved" in lower:
            intent.filters["status"] = "reserved"

    # department
    for dept in DEPARTMENTS:
        if re.search(rf"\b{re.escape(dept.lower())}\b", lower):
            intent.filters["department"] = dept
            break

    # project code (e.g. P001, PRJ-12)
    m = re.search(r"\b(p(?:rj)?-?\d{2,4})\b", lower)
    if m:
        code = m.group(1).upper().replace("PRJ-", "P").replace("-", "")
        intent.filters["project_code"] = code

    # building: "Building A" / "building b"
    m = re.search(r"\bbuilding\s+([a-z0-9]+)\b", lower)
    if m:
        intent.filters["building"] = f"Building {m.group(1).upper()}"

    # floor
    m = re.search(r"\bfloor\s+(\d+)\b|\b(\d+)(?:st|nd|rd|th)\s+floor\b", lower)
    if m:
        intent.filters["floor_number"] = int(m.group(1) or m.group(2))

    # employee status
    if "inactive" in lower:
        intent.filters["employee_status"] = "inactive"
    elif "on leave" in lower:
        intent.filters["employee_status"] = "on_leave"

    # project status
    if intent.entity == "projects":
        if _has_word(lower, "active"):
            intent.filters["project_status"] = "active"
        elif "on hold" in lower or "on_hold" in lower:
            intent.filters["project_status"] = "on_hold"
        elif _has_word(lower, "completed", "finished"):
            intent.filters["project_status"] = "completed"

    # name search: "named X" or "called X"
    m = re.search(
        r"(?:named|called|name is)\s+([a-z][a-z\-']+(?:\s+[a-z][a-z\-']+)?)", lower
    )
    if m:
        needle = m.group(1)
        idx = lower.find(needle)
        if idx >= 0:
            intent.filters["q"] = q[idx : idx + len(needle)]

    return intent
