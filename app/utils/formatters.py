"""
formatters.py

Small Jinja filters for formatting numbers/currency in templates. Indian
retail numbers should show up in Rupees with proper comma grouping
(lakhs/crores style would be nice but that's a rabbit hole -- just doing
standard comma grouping with a rupee symbol for now, good enough for a
portfolio project).
"""


def format_currency(value):
    if value is None:
        return "₹0"
    try:
        value = float(value)
    except (TypeError, ValueError):
        return value
    return f"₹{value:,.0f}"


def format_currency_precise(value):
    if value is None:
        return "₹0.00"
    try:
        value = float(value)
    except (TypeError, ValueError):
        return value
    return f"₹{value:,.2f}"


def format_number(value):
    if value is None:
        return "0"
    try:
        value = float(value)
    except (TypeError, ValueError):
        return value
    if value >= 1_00_00_000:  # 1 crore
        return f"{value / 1_00_00_000:.2f}Cr"
    if value >= 1_00_000:  # 1 lakh
        return f"{value / 1_00_000:.2f}L"
    if value >= 1_000:
        return f"{value / 1_000:.1f}K"
    return f"{value:,.0f}"


def format_pct(value, decimals=1):
    if value is None:
        return "0%"
    try:
        value = float(value)
    except (TypeError, ValueError):
        return value
    return f"{value:.{decimals}f}%"


def register_template_filters(app):
    app.jinja_env.filters["currency"] = format_currency
    app.jinja_env.filters["currency_precise"] = format_currency_precise
    app.jinja_env.filters["shortnum"] = format_number
    app.jinja_env.filters["pct"] = format_pct
