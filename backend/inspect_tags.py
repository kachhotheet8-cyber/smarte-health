import glob
import re

echos = set()
tags = set()

for f in sorted(glob.glob("*.php")):
    with open(f, "r", encoding="utf-8", errors="ignore") as fp:
        c = fp.read()
    m = re.search(r"(<!DOCTYPE|<html)", c, flags=re.IGNORECASE)
    if not m:
        continue
    html = c[m.start():]
    
    for tag in re.findall(r"<\?php(.*?)\?>", html, flags=re.DOTALL):
        tag_str = tag.strip()
        first_word = tag_str.split()[0] if tag_str.split() else ""
        tags.add(first_word)
        if first_word == "echo":
            expr = tag_str[4:].strip().rstrip(";")
            pattern = re.sub(r'"[^"]*"', "STR", expr)
            pattern = re.sub(r"'[^']*'", "STR", pattern)
            pattern = re.sub(r"\$[a-zA-Z0-9_]+", "VAR", pattern)
            echos.add(pattern[:70])

print("PHP tags first words:", tags)
print("Sample echo patterns (total", len(echos), "):")
for p in sorted(echos):
    print("  ", p)
