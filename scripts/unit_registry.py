"""Single canonical unit registry shared by BOQ validation and commercial comparison.
Aliases are equivalent tokens only; no dimensional conversion is implied.
Commercial units (lot/set/item) are not physically convertible.
"""
import re

def token(value):
    s = (value or "").strip().lower().replace("\u00a0", " ")
    s = re.sub(r"\s+", " ", s)
    return s

# canonical unit -> equivalent source spellings
UNIT_ALIASES = {
    "m": {"m", "lm", "l.m", "l.m.", "mtr", "meter", "metre", "م", "م.ط"},
    "m2": {"m2", "m²", "sqm", "sq.m", "sq m", "square metre", "square meter", "م2", "م²"},
    "m3": {"m3", "m³", "cum", "cu.m", "cubic metre", "cubic meter", "م3", "م³"},
    "nr": {"nr", "no", "no.", "nos", "each", "ea", "pcs", "pc", "unit", "units", "number", "عدد"},
    "kg": {"kg", "kgs", "kilogram", "kilograms", "كجم"},
    "ton": {"ton", "tons", "t", "tonne", "tonnes", "metric ton", "metric tonne", "طن"},
    "set": {"set", "sets", "طقم"},
    "ls": {"ls", "l.s", "l.s.", "lump sum", "lumpsum", "مقطوعية"},
    "l": {"l", "ltr", "litre", "liter", "litres", "liters", "لتر"},
    "mm": {"mm", "millimetre", "millimeter"},
    "cm": {"cm", "centimetre", "centimeter"},
    "day": {"day", "days", "d"},
    "hr": {"hr", "hrs", "hour", "hours"},
    "month": {"month", "months", "mo"},
    "lot": {"lot", "lots"},
    "item": {"item", "items"},
}
TOKEN_TO_CANON = {token(alias): canonical for canonical, aliases in UNIT_ALIASES.items() for alias in aliases}
TOKEN_TO_CANON.update({k: k for k in UNIT_ALIASES})
COMMERCIAL_UNITS = {"nr", "set", "ls", "lot", "item"}

def canonical_unit(value):
    return TOKEN_TO_CANON.get(token(value))

def unit_family(value):
    """Return comparable canonical token; deliberately no cross-dimensional conversion."""
    return canonical_unit(value)

def is_known_unit(value):
    return canonical_unit(value) is not None
