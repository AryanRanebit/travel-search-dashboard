"""Role-based row-level scoping (DEMO ONLY).

Each role maps to a region filter that is added to every dashboard query.
This is a demonstration of the pattern. It is NOT real security: the role is
picked from a dropdown, there is no login, and anyone running the app can
change it.
"""
ROLES = {
    "Admin (all regions)": None,
    "North analyst": "North",
    "South analyst": "South",
    "East analyst": "East",
    "West analyst": "West",
}


def region_for(role):
    if role not in ROLES:
        raise ValueError(f"unknown role: {role}")
    return ROLES[role]


def scope(role, column="region"):
    """Return (sql_fragment, params) to append to a WHERE clause."""
    region = region_for(role)
    if region is None:
        return "TRUE", []
    return f"{column} = ?", [region]
