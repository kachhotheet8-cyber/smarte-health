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

    # Find top-level '?' and matching ':'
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
        return f"({parse_ternary(val_true)}) if ({cond}) else ({parse_ternary(val_false)})"
    return s

ex = 'editing ? "Update Medicine" : (pageMode == "add" ? "Add Medicine" : "Manage Medicines")'
print(ex, "==>", parse_ternary(ex))
