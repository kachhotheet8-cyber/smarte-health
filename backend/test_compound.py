import re

def split_php_statements(code):
    """Splits compound PHP control statements like 'if ($a): foreach ($b as $c):' or 'endforeach; else:'"""
    # Tokens can end with ';' or with ':' (when followed by another statement)
    tokens = []
    # Match keywords that open or close blocks or control statements
    kw_pattern = re.compile(r'\b(if|foreach|for|while|else|elseif|endif|endforeach|echo)\b')
    # If there are multiple keywords, split before each keyword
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

cases = [
    'if ($doctors): foreach ($doctors as $d):',
    'endforeach; else:',
    'endif;',
    'echo htmlspecialchars($x);',
    '} else {'
]

for c in cases:
    print(repr(c), "==>", split_php_statements(c))
