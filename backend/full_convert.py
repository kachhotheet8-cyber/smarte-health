import os
import re
from jinja2 import Environment, FileSystemLoader

files_map = {
    "login_signup.php": "login_signup.html",
    "home.php": "home.html",
    "about.php": "about.html",
    "services.php": "services.html",
    "contact.php": "contact.html",
    "profile.php": "profile.html",
    "update_profile.php": "update_profile.html",
    "appointment-booking.php": "appointment-booking.html",
    "doctor.php": "doctor.html",
    "doctor_dashboard.php": "doctor_dashboard.html",
    "doctor_appointments.php": "doctor_appointments.html",
    "doctor_availability.php": "doctor_availability.html",
    "doctor_profile.php": "doctor_profile.html",
    "doctor_update_profile.php": "doctor_update_profile.html",
    "doctor_reviews.php": "doctor_reviews.html",
    "doctor_online_consultation.php": "doctor_online_consultation.html",
    "patient_online_consultation.php": "patient_online_consultation.html",
    "lab-testing.php": "lab-testing.html",
    "lab-booking.php": "lab-booking.html",
    "lab_assistant_dashboard.php": "lab_assistant_dashboard.html",
    "lab_assistant_profile.php": "lab_assistant_profile.html",
    "lab_assistant_update_profile.php": "lab_assistant_update_profile.html",
    "lab-test-management.php": "lab-test-management.html",
    "lab_report_types.php": "lab_report_types.html",
    "lab_bookings.php": "lab_bookings.html",
    "lab_reports.php": "lab_reports.html",
    "medicine-store.php": "medicine-store.html",
    "medicine-details.php": "medicine-details.html",
    "medicine-cart.php": "medicine-cart.html",
    "medicine-checkout.php": "medicine-checkout.html",
    "medicine-order-history.php": "medicine-order-history.html",
    "store_owner_dashboard.php": "store_owner_dashboard.html",
    "store_owner_profile.php": "store_owner_profile.html",
    "store_owner_update_profile.php": "store_owner_update_profile.html",
    "add-update-medicines.php": "add-update-medicines.html",
    "update-delete-medicines.php": "update-delete-medicines.html",
    "store_owner_orders.php": "store_owner_orders.html",
    "admin_dashboard.php": "admin_dashboard.html",
    "admin_add_staff.php": "admin_add_staff.html",
    "admin_leave_applications.php": "admin_leave_applications.html",
    "admin_platform_overview.php": "admin_platform_overview.html",
    "admin_profile.php": "admin_profile.html",
}

def extract_parens_content(s, keyword="if"):
    idx = s.find(keyword)
    if idx == -1:
        start = s.find("(")
    else:
        start = s.find("(", idx)
    if start == -1:
        return s.strip()
    depth = 0
    for i in range(start, len(s)):
        if s[i] == "(":
            depth += 1
        elif s[i] == ")":
            depth -= 1
            if depth == 0:
                return s[start+1:i]
    return s[start+1:].rstrip("):;{ ")

def parse_ternary(s):
    s = s.strip()
    while s.startswith("(") and s.endswith(")"):
        depth = 0
        enclosing = True
        for ch in s[:-1]:
            if ch == "(": depth += 1
            elif ch == ")":
                depth -= 1
                if depth == 0:
                    enclosing = False
                    break
        if enclosing:
            s = s[1:-1].strip()
        else:
            break

    depth_paren = 0
    depth_bracket = 0
    q_pos = -1
    colon_pos = -1
    in_quote = None
    
    for i, ch in enumerate(s):
        if in_quote:
            if ch == in_quote and (i == 0 or s[i-1] != '\\'):
                in_quote = None
            continue
        if ch in ('"', "'"):
            in_quote = ch
            continue
        if ch == '(':
            depth_paren += 1
        elif ch == ')':
            depth_paren -= 1
        elif ch == '[':
            depth_bracket += 1
        elif ch == ']':
            depth_bracket -= 1
        elif depth_paren == 0 and depth_bracket == 0:
            if ch == '?' and q_pos == -1:
                q_pos = i
            elif ch == ':' and q_pos != -1 and colon_pos == -1:
                colon_pos = i
                break
                
    if q_pos != -1 and colon_pos != -1:
        cond = s[:q_pos].strip()
        val_true = s[q_pos+1:colon_pos].strip()
        val_false = s[colon_pos+1:].strip()
        # Strip trailing comma from val_false (arises from multi-arg function calls)
        val_false = val_false.rstrip(',')
        return f"({clean_expr(val_true)}) if ({clean_var(cond)}) else ({clean_expr(val_false)})"
    return clean_var(s)

def clean_var(s):
    s = s.strip().rstrip(";,")
    # FIX B/F: Replace logical operators FIRST before any regex with \b
    s = s.replace('||', ' or ').replace('&&', ' and ')
    s = re.sub(r'\((?:int|float|string)\)\s*', '', s)
    s = re.sub(r'\$([a-zA-Z0-9_]+)', r'\1', s)
    s = re.sub(r'\["([a-zA-Z0-9_]+)"\]', r"['\1']", s)
    s = s.replace('===', '==').replace('!==', '!=')
    s = re.sub(r'\s*\?\?\s*', ' or ', s)
    s = re.sub(r'\s*\?:\s*', ' or ', s)
    s = re.sub(r'!empty\s*\(\s*([^()]+)\s*\)', r'(\1)', s)
    s = re.sub(r'empty\s*\(\s*([^()]+)\s*\)', r'(not \1)', s)
    s = re.sub(r'!(?!=)', 'not ', s)
    s = re.sub(r'count\s*\(\s*([^()]+)\s*\)', r'\1|length', s)
    s = re.sub(r'trim\s*\(\s*([^()]+)\s*\)', r'\1|trim', s)
    # FIX C: Map $_SESSION variables to Jinja2 variables
    s = re.sub(r"_SESSION\['([a-zA-Z0-9_]+)'\]", r'\1', s)
    s = re.sub(r'_SESSION\["([a-zA-Z0-9_]+)"\]', r'\1', s)
    # FIX E: PHP string concatenation . -> Jinja2 ~
    # Only replace . when surrounded by identifier chars, quotes, or closing brackets
    s = re.sub(r"(?<=['\"\w\]])\s*\.\s*(?=['\"\w\$])", ' ~ ', s)
    return s.strip()

def clean_expr(s):
    s = s.strip().rstrip(";,")
    # FIX B/F: Replace logical operators first
    s = s.replace('||', ' or ').replace('&&', ' and ')
    s = re.sub(r'\((?:int|float|string)\)\s*', '', s)
    
    # Strip htmlspecialchars / nl2br
    s = re.sub(r'htmlspecialchars\s*\(\s*(.*?)(?:,\s*ENT_QUOTES.*?)?\s*\)', r'\1', s, flags=re.DOTALL)
    s = re.sub(r'nl2br\s*\(\s*(.*?)\s*\)', r'\1', s, flags=re.DOTALL)
    s = s.strip().rstrip(";,")

    # Stars
    if "str_repeat" in s and ("★" in s or "&#9733;" in s):
        m = re.search(r'\$([a-zA-Z0-9_]+)(?:\[["\']([ a-zA-Z0-9_]+)["\']\])?', s)
        if m:
            v = m.group(1) + (f"['{m.group(2)}']" if m.group(2) else "")
            return f"render_stars({v})"
        return "render_stars(rating)"

    # str_pad
    m = re.match(r'^str_pad\s*\(\s*(?:(?:\(string\)\s*)?\$?([a-zA-Z0-9_]+))\s*,\s*(\d+).*?\)$', s)
    if m:
        return f"pad_id({m.group(1)}, {m.group(2)})"

    # date(fmt, strtotime(x))
    m = re.match(r'^date\s*\(\s*["\']([ ^"\']+)["\']\s*,\s*strtotime\s*\((.*?)\)\s*\)$', s, flags=re.DOTALL)
    if m:
        fmt, inner = m.group(1), m.group(2).strip()
        inner_clean = clean_var(inner)
        if "h:i" in fmt or "H:i" in fmt:
            return f"{inner_clean}|datetime_fmt"
        return f"{inner_clean}|date_fmt"

    # number_format / money
    m = re.match(r'^(?:number_format|money)\s*\(\s*(.*?)(?:,\s*\d+)?\s*\)$', s, flags=re.DOTALL)
    if m:
        return f"{clean_var(m.group(1))}|currency"

    # Status helpers
    m = re.match(r'^(?:doctorStatusClass|ownerOrderClass|safeOrderClass|statusClass)\s*\((.*?)\)$', s)
    if m:
        return f"status_class({clean_var(m.group(1))})"

    m = re.match(r'^statusLabel\s*\((.*?)\)$', s)
    if m:
        return f"status_label({clean_var(m.group(1))})"

    # Icons
    m = re.match(r'^(historyIcon|documentIcon)\s*\((.*?)\)$', s)
    if m:
        return f"{m.group(1)}({clean_var(m.group(2))})"

    # Ternary check
    if "?" in s and ":" in s:
        return parse_ternary(s)

    return clean_var(s)

def split_php_statements(code):
    kw_pattern = re.compile(r'\b(if|foreach|for|while|else|elseif|endif|endforeach|echo)\b')
    matches = list(kw_pattern.finditer(code))
    if not matches:
        return [code]
    parts = []
    for i in range(len(matches)):
        start = matches[i].start()
        end = matches[i+1].start() if i+1 < len(matches) else len(code)
        part = code[start:end].strip().rstrip(";:")
        if part:
            parts.append(part)
    return parts

def convert_php_file(src, dest):
    with open(src, "r", encoding="utf-8", errors="ignore") as f:
        content = f.read()

    m = re.search(r'(<!DOCTYPE|<html)', content, flags=re.IGNORECASE)
    if not m:
        return
    html = content[m.start():]

    prefix_macro = ""
    if src == "profile.php":
        prefix_macro = """{% macro render_history_item(type, item) %}
<div class="history-item">
 <div class="history-item-date">
  {{ item.history_date|date_fmt("%d") }}
  <small>{{ item.history_date|date_fmt("%b") }}</small>
 </div>
 <div class="history-item-content">
  <div class="history-item-title-row">
   <h4>{{ item.title }}</h4>
   <span class="history-status status-{{ status_class(item.status) }}">{{ status_label(item.status) }}</span>
  </div>
  <p>{{ item.details or "No additional details available." }}</p>
  <div class="history-meta-row">
   <span>{{ item.history_date|datetime_fmt }}</span>
   {% if item.payment_status %}
   <span class="payment-status">Payment: {{ item.payment_status }}</span>
   {% endif %}
  </div>
  {% if type == "Doctor Appointment" and item.cancel_allowed %}
  <form action="/cancel_appointment" class="cancel-appointment-form" method="POST" onsubmit="return confirm('Are you sure you want to cancel this appointment?');">
   <input name="appointment_id" type="hidden" value="{{ item.id }}"/>
   <button class="cancel-appointment-btn" type="submit">Cancel Appointment</button>
  </form>
  {% endif %}
  {% if type == "Doctor Appointment" and (item.status|lower) == "completed" %}
   {% if item.review_id %}
    <div class="appointment-review-display">★ {{ item.review_rating }}/5{% if item.review_text %} — {{ item.review_text }}{% endif %}</div>
   {% else %}
    <button class="review-appointment-btn" onclick="openAppointmentReview({{ item.id }})" type="button">★ Review &amp; Rating</button>
   {% endif %}
  {% endif %}
  {% if type == "Online Chat" %}
   <a class="history-open-chat-btn" href="/patient_online_consultation?chat={{ item.id }}">Open Chat →</a>
  {% endif %}
  {% if type == "Lab Testing" and item.report_id %}
   <a class="history-open-chat-btn" href="/patient_lab_report?booking={{ item.id }}" target="_blank">View Lab Report →</a>
  {% endif %}
 </div>
</div>
{% endmacro %}
"""
        html = re.sub(r'<\?php\s*//\s*Render one history record.*?\?>\s*<div class="history-item">.*?<\?php\s*\}\s*\?>', '', html, flags=re.DOTALL)
        html = re.sub(r'<\?php\s*renderHistoryItem\(\s*\$type\s*,\s*\$item\s*\);\s*\?>', r'{{ render_history_item(type, item) }}', html)
        html = re.sub(r'<\?php\s*\$historyGroups\s*=\s*\[.*?\];\s*\?>', '', html, flags=re.DOTALL)

    pattern = re.compile(r'<\?(?:php|=)(.*?)\?>', re.DOTALL)
    parts = []
    last_end = 0
    stack = []

    for match in pattern.finditer(html):
        start, end = match.span()
        parts.append(html[last_end:start])
        raw_code = match.group(1).strip()
        last_end = end

        is_short_echo = html[start:start+3] == "<?="
        if is_short_echo:
            parts.append("{{ " + clean_expr(raw_code) + " }}")
            continue

        code = re.sub(r'//.*$', '', raw_code, flags=re.MULTILINE).strip()

        # FIX A: Handle leading "}" carefully — check for "} else" or "} elseif"
        if code.startswith("}"):
            rest = code[1:].strip()
            rest_lower = rest.lower()
            if rest_lower.startswith("elseif") or rest_lower.startswith("else if"):
                # } elseif (...) { — emit elif, do NOT pop
                keyword = "elseif" if rest_lower.startswith("elseif") else "else if"
                cond = extract_parens_content(rest, "if")
                parts.append(f"{{% elif {clean_var(cond)} %}}")
                # skip past the { opening
                code = ""
            elif rest_lower.startswith("else"):
                # } else { — emit else, do NOT pop stack
                parts.append("{% else %}")
                # skip to after the { 
                after_else = rest[4:].strip().lstrip("{").strip()
                code = after_else if after_else else ""
            else:
                # Plain closing brace — pop stack
                popped = stack.pop() if stack else "if"
                parts.append("{% endif %}" if popped == "if" else "{% endfor %}")
                code = rest

        if not code:
            continue

        stmts = split_php_statements(code)
        for s in stmts:
            s = s.strip()
            if not s:
                continue

            if s.startswith("echo"):
                expr = s[4:].strip()
                # FIX C: skip pure $_SESSION unset/assignment lines
                if re.match(r'^unset\s*\(', expr):
                    continue
                parts.append("{{ " + clean_expr(expr) + " }}")
            elif s.startswith("if"):
                cond = extract_parens_content(s, "if")
                stack.append("if")
                parts.append(f"{{% if {clean_var(cond)} %}}")
            elif s.startswith("foreach"):
                m_kv = re.search(r'foreach\s*\(\s*(.*?)\s+as\s+\$([a-zA-Z0-9_]+)\s*=>\s*\$([a-zA-Z0-9_]+)\s*\)', s, re.DOTALL)
                if m_kv:
                    arr, k, v = clean_var(m_kv.group(1)), m_kv.group(2), m_kv.group(3)
                    stack.append("for")
                    if "historyGroups" in arr:
                        parts.append(f"{{% for {k}, {v} in {arr}.items() %}}")
                    else:
                        parts.append(f"{{% for {k}, {v} in {arr} %}}")
                else:
                    m_v = re.search(r'foreach\s*\(\s*(.*?)\s+as\s+\$([a-zA-Z0-9_]+)\s*\)', s, re.DOTALL)
                    if m_v:
                        arr, v = clean_var(m_v.group(1)), m_v.group(2)
                        if "array_slice(history[type], 0, 2)" in arr:
                            arr = "history[type][:2]"
                        elif "array_slice(history[type], 2)" in arr:
                            arr = "history[type][2:]"
                        stack.append("for")
                        parts.append(f"{{% for {v} in {arr} %}}")
            elif s.startswith("endforeach"):
                if stack and stack[-1] == "for":
                    stack.pop()
                parts.append("{% endfor %}")
            elif s.startswith("endif"):
                if stack and stack[-1] == "if":
                    stack.pop()
                parts.append("{% endif %}")
            elif s.startswith("elseif"):
                cond = extract_parens_content(s, "elseif")
                parts.append(f"{{% elif {clean_var(cond)} %}}")
            elif s.startswith("else"):
                parts.append("{% else %}")

    parts.append(html[last_end:])
    final_output = prefix_macro + "".join(parts)

    while stack:
        tag = stack.pop()
        final_output += "\n{% endif %}" if tag == "if" else "\n{% endfor %}"

    # Post-process: clean up any remaining SESSION vars in Jinja output blocks
    # Remove lines like {{ unset(...) }} that slipped through
    final_output = re.sub(r'\{\{[^}]*unset\([^)]*\)[^}]*\}\}', '', final_output)
    # Fix session vars left as _SESSION['key'] -> key in {{ }} blocks
    final_output = re.sub(r"\{\{\s*_SESSION\['([a-zA-Z0-9_]+)'\][^}]*\}\}", r"{{ \1 }}", final_output)
    final_output = re.sub(r'\{\{\s*_SESSION\["([a-zA-Z0-9_]+)"\][^}]*\}\}', r"{{ \1 }}", final_output)
    # Fix stray semicolons inside {{ }} blocks (e.g. {{ expr; unset(...) }})
    final_output = re.sub(r'\{\{([^}]+?);\s*[^}]*\}\}', lambda mo: '{{ ' + mo.group(1).strip() + ' }}', final_output)
    # Fix PHP string concatenation dot that survived as " . " in {{ }} expressions
    final_output = re.sub(r'\{\{([^}]+)\}\}', lambda mo: '{{ ' + re.sub(r"(?<=['\"\w\]])\s*\.\s*(?=['\"\w])", ' ~ ', mo.group(1)) + ' }}', final_output)
    # Fix "} else {" leftover patterns in {% %} tags
    # Fix trailing commas in src/href attributes like src="{{ (x, ) }}" -> src="{{ x }}"
    final_output = re.sub(r'\{\{\s*\(([^,}]+),\s*\)\s*\}\}', r'{{ \1 }}', final_output)

    dest_file = os.path.join("templates", dest)
    with open(dest_file, "w", encoding="utf-8") as f:
        f.write(final_output)

for s, d in files_map.items():
    convert_php_file(s, d)

print("Checking Jinja2 compilation for all converted templates...")
env = Environment(loader=FileSystemLoader("templates"))
env.filters["currency"] = lambda x: f"{x:.2f}" if x else "0.00"
env.filters["date_fmt"] = lambda x, fmt="%d %b %Y": str(x)
env.filters["datetime_fmt"] = lambda x, fmt="%d %b %Y, %I:%M %p": str(x)
env.filters["status_cls"] = lambda x: str(x).lower()
env.filters["pad_id"] = lambda x, l=4: str(x).zfill(l)

errors = []
for s, d in files_map.items():
    try:
        env.get_template(d)
        print(f"PASS: {d}")
    except Exception as e:
        print(f"FAIL: {d} -> {e}")
        errors.append((d, str(e)))

print(f"\nResult: {len(files_map) - len(errors)} / {len(files_map)} passed, {len(errors)} failed.")
