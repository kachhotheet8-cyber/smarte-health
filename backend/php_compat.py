"""
php_compat.py
Purpose: Python versions of the PHP functions that the converted HTML templates
still call (date, strtotime, strtolower, in_array, substr, ...).

They are registered as Jinja globals in app.py, so every template can keep
using them and the pages no longer crash with "'date' is undefined".
"""

from datetime import datetime, date as _date, timedelta

ENT_QUOTES = 3  # PHP constant; some templates still pass it to substr()

# ------------------------------------------------------------------
# PHP date() format letters  ->  Python values
# ------------------------------------------------------------------
_FORMATTERS = {
    "d": lambda t: f"{t.day:02d}",              # 01..31
    "j": lambda t: str(t.day),                  # 1..31
    "D": lambda t: t.strftime("%a"),            # Mon
    "l": lambda t: t.strftime("%A"),            # Monday
    "m": lambda t: f"{t.month:02d}",            # 01..12
    "n": lambda t: str(t.month),                # 1..12
    "M": lambda t: t.strftime("%b"),            # Jan
    "F": lambda t: t.strftime("%B"),            # January
    "Y": lambda t: f"{t.year:04d}",             # 2026
    "y": lambda t: f"{t.year % 100:02d}",       # 26
    "H": lambda t: f"{t.hour:02d}",             # 00..23
    "G": lambda t: str(t.hour),                 # 0..23
    "h": lambda t: f"{(t.hour % 12) or 12:02d}",  # 01..12
    "g": lambda t: str((t.hour % 12) or 12),    # 1..12
    "i": lambda t: f"{t.minute:02d}",           # 00..59
    "s": lambda t: f"{t.second:02d}",           # 00..59
    "A": lambda t: "AM" if t.hour < 12 else "PM",
    "a": lambda t: "am" if t.hour < 12 else "pm",
}

_PARSE_FORMATS = (
    "%Y-%m-%d %H:%M:%S",
    "%Y-%m-%d %H:%M",
    "%Y-%m-%d",
    "%H:%M:%S",
    "%H:%M",
)


def strtotime(value):
    """PHP strtotime(): turn a DB value or text into a datetime (None if it cannot be read)."""
    if value is None or value == "":
        return None
    if isinstance(value, datetime):
        return value
    if isinstance(value, _date):
        return datetime(value.year, value.month, value.day)
    if isinstance(value, timedelta):  # MySQL TIME columns arrive as timedelta
        base = datetime.combine(_date.today(), datetime.min.time())
        return base + value
    text = str(value).strip()
    if text.lower() in ("now", "today"):
        return datetime.now()
    for fmt in _PARSE_FORMATS:
        try:
            parsed = datetime.strptime(text, fmt)
        except ValueError:
            continue
        if fmt.startswith("%H"):  # time only -> use today's date, like PHP
            today = _date.today()
            parsed = parsed.replace(year=today.year, month=today.month, day=today.day)
        return parsed
    return None


_NOW = object()  # marks "no timestamp given" so date("Y-m-d") means "now"


def date(fmt, timestamp=_NOW):
    """PHP date(): format a datetime / date / strtotime() result."""
    if timestamp is _NOW:
        moment = datetime.now()
    else:
        moment = strtotime(timestamp)
        if moment is None:
            return ""
    out, i = [], 0
    while i < len(fmt):
        ch = fmt[i]
        if ch == "\\" and i + 1 < len(fmt):  # \x = literal x
            out.append(fmt[i + 1])
            i += 2
            continue
        out.append(_FORMATTERS[ch](moment) if ch in _FORMATTERS else ch)
        i += 1
    return "".join(out)


# ------------------------------------------------------------------
# Simple string / array helpers
# ------------------------------------------------------------------
def strtolower(value):
    return str(value if value is not None else "").lower()


def strtoupper(value):
    return str(value if value is not None else "").upper()


def ucfirst(value):
    text = str(value if value is not None else "")
    return text[:1].upper() + text[1:]


def strlen(value):
    return len(str(value if value is not None else ""))


def in_array(needle, haystack, strict=False):
    return needle in haystack


def substr(value, start, length=None, *_ignored):
    """PHP substr(); extra arguments (a leftover ENT_QUOTES) are ignored."""
    text = str(value if value is not None else "")
    if length is None:
        return text[start:]
    return text[start:start + int(length)]


def str_repeat(text, times):
    return str(text) * max(0, int(times or 0))


def str_replace(search, replace, subject):
    return str(subject if subject is not None else "").replace(search, replace)


def number_format(number, decimals=0):
    try:
        return f"{float(number):,.{int(decimals)}f}"
    except (TypeError, ValueError):
        return f"{0:.{int(decimals)}f}"


# ------------------------------------------------------------------
# Port of the PHP function incomeTotal() from admin_platform_overview.php
# ------------------------------------------------------------------
def incomeTotal(row):
    """Total income of one row = appointment + lab + medicine income."""
    def num(key):
        try:
            return float(row.get(key) or 0)
        except (TypeError, ValueError):
            return 0.0

    return num("appointment_income") + num("lab_income") + num("medicine_income")


TEMPLATE_GLOBALS = {
    "ENT_QUOTES": ENT_QUOTES,
    "date": date,
    "strtotime": strtotime,
    "strtolower": strtolower,
    "strtoupper": strtoupper,
    "ucfirst": ucfirst,
    "strlen": strlen,
    "in_array": in_array,
    "substr": substr,
    "str_repeat": str_repeat,
    "str_replace": str_replace,
    "number_format": number_format,
    "incomeTotal": incomeTotal,
}
