import os
import re

os.makedirs("templates", exist_ok=True)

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

def clean_php_expr(expr):
    """Converts a PHP expression string to Jinja2 syntax."""
    s = expr.strip()
    # Strip htmlspecialchars(...)
    m = re.match(r'^htmlspecialchars\s*\((.*)\)$', s, re.DOTALL)
    if m:
        inner = m.group(1).strip()
        # Remove ENT_QUOTES, "UTF-8" if present
        inner = re.sub(r',\s*ENT_QUOTES.*$', '', inner)
        s = inner.strip()
    
    # Strip nl2br(htmlspecialchars(...))
    m = re.match(r'^nl2br\s*\(\s*htmlspecialchars\s*\((.*)\)\s*\)$', s, re.DOTALL)
    if m:
        s = m.group(1).strip()
    
    # Strip str_replace / number_format / date
    m = re.match(r'^date\s*\(\s*["\']([^"\']+)["\']\s*,\s*strtotime\s*\((.*)\)\s*\)$', s)
    if m:
        fmt = m.group(1)
        var = m.group(2).strip()
        return f"{clean_var(var)}|date_fmt"
    
    m = re.match(r'^number_format\s*\(\s*(.*?)(?:,\s*\d+)?\s*\)$', s)
    if m:
        var = m.group(1).strip()
        return f"{clean_var(var)}|currency"
    
    # Handle ternary operator: condition ? a : b
    m = re.match(r'^(.*?)\s*\?\s*(.*?)\s*:\s*(.*)$', s)
    if m:
        cond, val_if, val_else = m.groups()
        return f"{clean_php_expr(val_if)} if {clean_php_cond(cond)} else {clean_php_expr(val_else)}"
    
    return clean_var(s)

def clean_var(s):
    """Strips $ signs and handles PHP array or property access."""
    # Replace $var with var
    s = re.sub(r'\$([a-zA-Z0-9_]+)', r'\1', s)
    # Replace -> with .
    s = s.replace('->', '.')
    # Replace === with ==, !== with !=
    s = s.replace('===', '==').replace('!==', '!=')
    # Replace count(x) > 0 with x
    s = re.sub(r'count\s*\((.*?)\)', r'\1|length', s)
    # Replace !x with not x
    s = re.sub(r'!([a-zA-Z0-9_]+)', r'not \1', s)
    return s.strip()

def clean_php_cond(cond):
    """Converts a PHP condition to Jinja2 condition."""
    c = cond.strip()
    # Strip outer parentheses if balanced
    if c.startswith('(') and c.endswith(')'):
        c = c[1:-1].strip()
    c = clean_var(c)
    c = re.sub(r'\b&&\b', 'and', c)
    c = re.sub(r'\b\|\|\b', 'or', c)
    c = re.sub(r'\bempty\s*\((.*?)\)', r'not \1', c)
    c = re.sub(r'\b!empty\s*\((.*?)\)', r'\1', c)
    return c

def convert_file(src_php, dest_html):
    if not os.path.isfile(src_php):
        print(f"File not found: {src_php}")
        return
    with open(src_php, "r", encoding="utf-8", errors="ignore") as f:
        content = f.read()
    
    # For lab-test-management.php, it has an early exit for mode=manage
    if src_php == "lab-test-management.php":
        # Extract both manage HTML and add HTML
        pass

    # Find where HTML starts
    m = re.search(r'(<!DOCTYPE|<html)', content, flags=re.IGNORECASE)
    if m:
        html_part = content[m.start():]
    else:
        html_part = content

    # 1. Convert echo tags: <?= ... ?> and <?php echo ...; ?>
    def replace_echo(match):
        expr = match.group(1).rstrip("; \t\r\n")
        return "{{ " + clean_php_expr(expr) + " }}"

    html_part = re.sub(r'<\?=\s*(.*?)\s*\?>', replace_echo, html_part, flags=re.DOTALL)
    html_part = re.sub(r'<\?php\s+echo\s+(.*?)\s*\?>', replace_echo, html_part, flags=re.DOTALL)

    # 2. Convert foreach loops: <?php foreach ($items as $item): ?>
    def replace_foreach(match):
        arr = clean_var(match.group(1).strip())
        val = clean_var(match.group(2).strip())
        return f"{{% for {val} in {arr} %}}"

    html_part = re.sub(r'<\?php\s+foreach\s*\(\s*(.*?)\s+as\s+(.*?)\s*\)\s*:\s*\?>', replace_foreach, html_part)
    html_part = re.sub(r'<\?php\s+foreach\s*\(\s*(.*?)\s+as\s+(.*?)\s*\)\s*\{\s*\?>', replace_foreach, html_part)
    html_part = re.sub(r'<\?php\s+endforeach;\s*\?>', '{% endfor %}', html_part)

    # 3. Convert if / elseif / else
    def replace_if(match):
        cond = clean_php_cond(match.group(1))
        return f"{{% if {cond} %}}"

    def replace_elif(match):
        cond = clean_php_cond(match.group(1))
        return f"{{% elif {cond} %}}"

    html_part = re.sub(r'<\?php\s+if\s*\((.*?)\)\s*:\s*\?>', replace_if, html_part)
    html_part = re.sub(r'<\?php\s+if\s*\((.*?)\)\s*\{\s*\?>', replace_if, html_part)
    html_part = re.sub(r'<\?php\s+elseif\s*\((.*?)\)\s*:\s*\?>', replace_elif, html_part)
    html_part = re.sub(r'<\?php\s*\}\s*elseif\s*\((.*?)\)\s*\{\s*\?>', replace_elif, html_part)
    html_part = re.sub(r'<\?php\s+else\s*:\s*\?>', '{% else %}', html_part)
    html_part = re.sub(r'<\?php\s*\}\s*else\s*\{\s*\?>', '{% else %}', html_part)
    html_part = re.sub(r'<\?php\s+endif;\s*\?>', '{% endif %}', html_part)
    html_part = re.sub(r'<\?php\s*\}\s*\?>', '{% endif %}', html_part)

    # Clean any lingering empty <?php ?> tags
    html_part = re.sub(r'<\?php\s*\?>', '', html_part)

    dest_path = os.path.join("templates", dest_html)
    with open(dest_path, "w", encoding="utf-8") as f:
        f.write(html_part)
    print(f"Converted {src_php} -> {dest_path}")

for src, dest in files_map.items():
    convert_file(src, dest)
