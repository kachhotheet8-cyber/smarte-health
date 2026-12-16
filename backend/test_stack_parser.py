import re

def tokenize_php_blocks(text):
    """
    Finds all PHP tags <?php ... ?> or <?= ... ?> and parses statements.
    """
    # Regex to find all PHP blocks
    pattern = re.compile(r'<\?(?:php|=)(.*?)\?>', re.DOTALL)
    
    parts = []
    last_end = 0
    stack = []
    
    for match in pattern.finditer(text):
        start, end = match.span()
        parts.append(text[last_end:start])
        raw_code = match.group(1).strip()
        last_end = end
        
        # Determine what kind of PHP code this is
        # Is it an echo / print shorthand?
        is_echo = text[start:start+3] == "<?=" or raw_code.startswith("echo ")
        
        if is_echo:
            expr = raw_code if text[start:start+3] == "<?=" else raw_code[5:]
            parts.append("{{ " + clean_expression(expr) + " }}")
            continue
            
        # Check for control structures
        # Remove comments
        code = re.sub(r'//.*$', '', raw_code, flags=re.MULTILINE).strip()
        
        # Check if closing brace or endif/endforeach
        # Handle combinations like "} else {" or "} elseif (...) {"
        if code.startswith("}"):
            rest = code[1:].strip()
            popped = stack.pop() if stack else "if"
            closing_tag = "{% endif %}" if popped == "if" else "{% endfor %}"
            
            if rest.startswith("else"):
                else_rest = rest[4:].strip()
                if else_rest.startswith("if"):
                    cond = re.search(r'\((.*)\)', else_rest).group(1)
                    stack.append("if")
                    parts.append(closing_tag + "{% elif " + clean_condition(cond) + " %}")
                else:
                    stack.append("if")
                    parts.append(closing_tag + "{% else %}")
            else:
                parts.append(closing_tag)
                # If there's more after closing brace
                if rest:
                    parts.append(f"<!-- unprocessed: {rest} -->")
            continue
            
        if code == "endif;" or code == "endif":
            if stack and stack[-1] == "if":
                stack.pop()
            parts.append("{% endif %}")
            continue
            
        if code == "endforeach;" or code == "endforeach":
            if stack and stack[-1] == "for":
                stack.pop()
            parts.append("{% endfor %}")
            continue
            
        if code.startswith("else"):
            parts.append("{% else %}")
            continue
            
        if code.startswith("elseif"):
            m = re.search(r'elseif\s*\((.*?)\)', code)
            cond = m.group(1) if m else "true"
            parts.append("{% elif " + clean_condition(cond) + " %}")
            continue
            
        if code.startswith("if"):
            m = re.search(r'if\s*\((.*?)\)', code, re.DOTALL)
            cond = m.group(1) if m else "true"
            stack.append("if")
            parts.append("{% if " + clean_condition(cond) + " %}")
            continue
            
        if code.startswith("foreach"):
            m = re.search(r'foreach\s*\(\s*(.*?)\s+as\s+(?:(?:\$([a-zA-Z0-9_]+)\s*=>\s*)?\$([a-zA-Z0-9_]+))\s*\)', code, re.DOTALL)
            if m:
                arr = clean_condition(m.group(1))
                key = m.group(2)
                val = m.group(3)
                stack.append("for")
                if key:
                    parts.append(f"{{% for {key}, {val} in {arr} %}}")
                else:
                    parts.append(f"{{% for {val} in {arr} %}}")
            continue
            
        # Empty or single statement
        # Check if single echo inside
        if "echo " in code:
            parts.append("{{ " + clean_expression(code.split("echo ", 1)[1]) + " }}")
        else:
            # Maybe comment or assignment like $totalCount = ...
            pass
            
    parts.append(text[last_end:])
    return "".join(parts)

def clean_condition(c):
    c = c.strip().rstrip(":{; ")
    c = re.sub(r'\$([a-zA-Z0-9_]+)', r'\1', c)
    c = re.sub(r'\["([a-zA-Z0-9_]+)"\]', r"['\1']", c)
    c = c.replace('===', '==').replace('!==', '!=')
    c = re.sub(r'\b&&\b', ' and ', c)
    c = re.sub(r'\b\|\|\b', ' or ', c)
    c = re.sub(r'!empty\s*\(\s*([^()]+)\s*\)', r'\1', c)
    c = re.sub(r'empty\s*\(\s*([^()]+)\s*\)', r'not \1', c)
    c = re.sub(r'!([a-zA-Z0-9_]+)', r'not \1', c)
    c = re.sub(r'count\s*\(\s*([^()]+)\s*\)', r'\1|length', c)
    return c.strip()

def clean_expression(expr):
    s = expr.strip().rstrip(";")
    s = re.sub(r'\((?:int|float|string)\)\s*', '', s)
    s = re.sub(r'htmlspecialchars\s*\(\s*(.*?)(?:,\s*ENT_QUOTES.*?)?\s*\)', r'\1', s, flags=re.DOTALL)
    s = re.sub(r'nl2br\s*\(\s*(.*?)\s*\)', r'\1', s, flags=re.DOTALL)
    
    # date(fmt, strtotime(x))
    m = re.match(r'^date\s*\(\s*["\']([^"\']+)["\']\s*,\s*strtotime\s*\((.*?)\)\s*\)$', s, flags=re.DOTALL)
    if m:
        fmt, inner = m.group(1), m.group(2).strip()
        inner_clean = clean_condition(inner)
        if "h:i" in fmt or "H:i" in fmt:
            return f"{inner_clean}|datetime_fmt"
        return f"{inner_clean}|date_fmt"
        
    m = re.match(r'^(?:number_format|money)\s*\(\s*(.*?)(?:,\s*\d+)?\s*\)$', s, flags=re.DOTALL)
    if m:
        return f"{clean_condition(m.group(1))}|currency"
        
    # Ternary
    m = re.match(r'^([^?:]+)\s*\?\s*([^?:]+)\s*:\s*([^?:]+)$', s)
    if m:
        c, t, f = m.groups()
        return f"({clean_condition(t)}) if ({clean_condition(c)}) else ({clean_condition(f)})"
        
    return clean_condition(s)

print("Tokenizer logic compiled")
