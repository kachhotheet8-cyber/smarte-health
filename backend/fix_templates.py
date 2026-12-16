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

def transform_php_expression(expr):
    """Transforms a single PHP expression into a valid Jinja2 expression."""
    s = expr.strip().rstrip(";")

    # Remove (int), (float), (string) casts
    s = re.sub(r'\((?:int|float|string)\)\s*', '', s)

    # Convert str_repeat stars pattern
    if "str_repeat" in s and ("★" in s or "&#9733;" in s):
        m = re.search(r'VAR\[STR\]|\$[a-zA-Z0-9_]+\[["\'][a-zA-Z0-9_]+["\']\]|\$[a-zA-Z0-9_]+', s)
        var_name = m.group(0).lstrip("$") if m else "rating"
        return f"render_stars({var_name})"

    # Convert str_pad($x, 4, '0', STR_PAD_LEFT)
    m = re.match(r'^str_pad\s*\(\s*(?:(?:\(string\)\s*)?\$?([a-zA-Z0-9_]+))\s*,\s*(\d+).*?\)$', s)
    if m:
        return f"pad_id({m.group(1)}, {m.group(2)})"

    # Convert htmlspecialchars / nl2br
    s = re.sub(r'htmlspecialchars\s*\(\s*(.*?)(?:,\s*ENT_QUOTES.*?)?\s*\)', r'\1', s, flags=re.DOTALL)
    s = re.sub(r'nl2br\s*\(\s*(.*?)\s*\)', r'\1', s, flags=re.DOTALL)

    # Convert date(fmt, strtotime(x))
    m = re.match(r'^date\s*\(\s*["\']([^"\']+)["\']\s*,\s*strtotime\s*\((.*?)\)\s*\)$', s, flags=re.DOTALL)
    if m:
        fmt, inner = m.group(1), m.group(2).strip()
        inner_clean = clean_var(inner)
        if "h:i" in fmt or "H:i" in fmt:
            return f"{inner_clean}|datetime_fmt"
        return f"{inner_clean}|date_fmt"

    # Simple date(fmt)
    m = re.match(r'^date\s*\(\s*["\']([^"\']+)["\']\s*\)$', s)
    if m:
        return f"'{m.group(1)}'"

    # Convert number_format(x, 2)
    m = re.match(r'^(?:number_format|money)\s*\(\s*(.*?)(?:,\s*\d+)?\s*\)$', s, flags=re.DOTALL)
    if m:
        return f"{clean_var(m.group(1))}|currency"

    # Convert doctorStatusClass / ownerOrderClass / safeOrderClass / statusClass
    m = re.match(r'^(?:doctorStatusClass|ownerOrderClass|safeOrderClass|statusClass)\s*\((.*?)\)$', s)
    if m:
        return f"status_class({clean_var(m.group(1))})"

    # Convert statusLabel
    m = re.match(r'^statusLabel\s*\((.*?)\)$', s)
    if m:
        return f"status_label({clean_var(m.group(1))})"

    # Convert historyIcon / documentIcon
    m = re.match(r'^(historyIcon|documentIcon)\s*\((.*?)\)$', s)
    if m:
        return f"{m.group(1)}({clean_var(m.group(2))})"

    # Convert simple ternary: A ? B : C
    # Be careful not to break when there are nested parentheses
    ternary_match = re.match(r'^([^?:]+)\s*\?\s*([^?:]+)\s*:\s*([^?:]+)$', s)
    if ternary_match:
        c, t, f = ternary_match.groups()
        return f"({clean_var(t.strip())}) if ({clean_var(c.strip())}) else ({clean_var(f.strip())})"

    return clean_var(s)

def clean_var(s):
    """Clean variable references, array access, operators."""
    # Convert $var to var
    s = re.sub(r'\$([a-zA-Z0-9_]+)', r'\1', s)
    # Convert ['abc'] to ['abc'] (safe single quotes inside dict)
    s = re.sub(r'\["([a-zA-Z0-9_]+)"\]', r"['\1']", s)
    # Convert ?? to or
    s = re.sub(r'\s*\?\?\s*', ' or ', s)
    # Convert ?: to or
    s = re.sub(r'\s*\?:\s*', ' or ', s)
    # Convert === to ==, !== to !=
    s = s.replace('===', '==').replace('!==', '!=')
    # Convert count(x) to x|length
    s = re.sub(r'count\s*\(\s*([^()]+)\s*\)', r'\1|length', s)
    # Convert empty(x) to (not x)
    s = re.sub(r'empty\s*\(\s*([^()]+)\s*\)', r'(not \1)', s)
    s = re.sub(r'!empty\s*\(\s*([^()]+)\s*\)', r'(\1)', s)
    # Convert !x to not x
    s = re.sub(r'!([a-zA-Z0-9_]+)', r'not \1', s)
    # Convert string concatenation . to ~ (in Jinja2 string concat is ~)
    # only when used between expressions
    s = re.sub(r'\s*\.\s*', ' ~ ', s)
    return s.strip()

def process_file(src_php, dest_html):
    with open(src_php, "r", encoding="utf-8", errors="ignore") as f:
        content = f.read()

    # For profile.php, add macro at beginning of template if not present
    macro_def = """{% macro render_history_item(type, item) %}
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
  <form action="cancel_appointment.php" class="cancel-appointment-form" method="POST" onsubmit="return confirm('Are you sure you want to cancel this appointment?');">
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
   <a class="history-open-chat-btn" href="patient_online_consultation.php?chat={{ item.id }}">Open Chat →</a>
  {% endif %}
  {% if type == "Lab Testing" and item.report_id %}
   <a class="history-open-chat-btn" href="patient_lab_report.php?booking={{ item.id }}" target="_blank">View Lab Report →</a>
  {% endif %}
 </div>
</div>
{% endmacro %}
"""

    # Isolate HTML
    m = re.search(r'(<!DOCTYPE|<html)', content, flags=re.IGNORECASE)
    html_text = content[m.start():] if m else content

    # Profile historyGroups setup
    if src_php == "profile.php":
        # Remove definition of renderHistoryItem function inside HTML if any
        html_text = re.sub(r'<\?php\s*//\s*Render one history record.*?\?>\s*<div class="history-item">.*?<\?php\s*\}\s*\?>', '', html_text, flags=re.DOTALL)
        # Replace renderHistoryItem($type, $item) call
        html_text = re.sub(r'<\?php\s*renderHistoryItem\(\s*\$type\s*,\s*\$item\s*\);\s*\?>', r'{{ render_history_item(type, item) }}', html_text)
        # Replace $historyGroups definition
        html_text = re.sub(r'<\?php\s*\$historyGroups\s*=\s*\[.*?\];\s*\?>', '', html_text, flags=re.DOTALL)
        html_text = macro_def + html_text

    # Convert foreach
    html_text = re.sub(
        r'<\?php\s+foreach\s*\(\s*(.*?)\s+as\s+\$([a-zA-Z0-9_]+)\s*=>\s*\$([a-zA-Z0-9_]+)\s*\)\s*:\s*\?>',
        lambda m: f"{{% for {m.group(2)}, {m.group(3)} in {clean_var(m.group(1))}.items() %}}" if 'historyGroups' in m.group(1) else f"{{% for {m.group(2)}, {m.group(3)} in {clean_var(m.group(1))} %}}",
        html_text
    )
    html_text = re.sub(
        r'<\?php\s+foreach\s*\(\s*(.*?)\s+as\s+\$([a-zA-Z0-9_]+)\s*\)\s*[:\{]\s*\?>',
        lambda m: f"{{% for {m.group(2)} in {clean_var(m.group(1))} %}}",
        html_text
    )
    html_text = re.sub(r'<\?php\s+(?:endforeach;|\}\s*)\s*\?>', '{% endfor %}', html_text)

    # Convert array_slice($history[$type], 0, 2)
    html_text = re.sub(r'array_slice\(\s*history\[type\]\s*,\s*0\s*,\s*2\s*\)', 'history[type][:2]', html_text)
    html_text = re.sub(r'array_slice\(\s*history\[type\]\s*,\s*2\s*\)', 'history[type][2:]', html_text)

    # Convert if / elseif / else
    html_text = re.sub(r'<\?php\s+if\s*\((.*?)\)\s*[:\{]\s*\?>', lambda m: f"{{% if {clean_var(m.group(1))} %}}", html_text)
    html_text = re.sub(r'<\?php\s+(?:elseif|\}\s*elseif)\s*\((.*?)\)\s*[:\{]\s*\?>', lambda m: f"{{% elif {clean_var(m.group(1))} %}}", html_text)
    html_text = re.sub(r'<\?php\s+(?:else|\}\s*else)\s*[:\{]\s*\?>', '{% else %}', html_text)
    html_text = re.sub(r'<\?php\s+(?:endif;|\}\s*)\s*\?>', '{% endif %}', html_text)

    # Convert echo
    def do_echo(m):
        expr = m.group(1)
        return "{{ " + transform_php_expression(expr) + " }}"

    html_text = re.sub(r'<\?=\s*(.*?)\s*\?>', do_echo, html_text, flags=re.DOTALL)
    html_text = re.sub(r'<\?php\s+echo\s+(.*?)\s*\?>', do_echo, html_text, flags=re.DOTALL)

    # Clean leftover <?php ... ?> blocks
    html_text = re.sub(r'<\?php.*?\?>', '', html_text, flags=re.DOTALL)

    # Clean up double curly braces or syntax flaws
    html_text = html_text.replace("{{ {{", "{{").replace("}} }}", "}}")

    dest_file = os.path.join("templates", dest_html)
    with open(dest_file, "w", encoding="utf-8") as f:
        f.write(html_text)

for s, d in files_map.items():
    process_file(s, d)

print("All template files processed. Now validating syntax...")
env = Environment(loader=FileSystemLoader("templates"))
env.filters["currency"] = lambda x: f"{x:.2f}"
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

print(f"\nValidation finished. Pass: {len(files_map) - len(errors)} / {len(files_map)}, Fail: {len(errors)}")
