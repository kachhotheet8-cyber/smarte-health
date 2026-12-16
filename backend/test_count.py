def extract_parens_content(s, keyword="if"):
    idx = s.find(keyword)
    if idx == -1:
        return ""
    start = s.find("(", idx)
    if start == -1:
        return ""
    depth = 0
    for i in range(start, len(s)):
        if s[i] == "(":
            depth += 1
        elif s[i] == ")":
            depth -= 1
            if depth == 0:
                return s[start+1:i]
    return s[start+1:]

code = "if (count($doctors) > 0):"
cond = extract_parens_content(code, "if")
print("Extracted condition:", repr(cond))
