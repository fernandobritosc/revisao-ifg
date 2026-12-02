import json
import re

with open('C:\\IFG\\revisao-ifg\\questoes.jsonl', 'r', encoding='utf-8') as f:
    lines = f.readlines()

# Check line 48 (index 47)
line = lines[47]
print(f'Line 48 length: {len(line)}')
print(f'Line 48 starts with: {line[:60]}...')

# Try to parse
try:
    obj = json.loads(line)
    print('JSON parse: OK')
    print(f'id: {obj["id"]}')
    print(f'assunto: {obj["assunto"]}')
except json.JSONDecodeError as e:
    print(f'JSON parse ERROR: {e}')

# Check for control characters in bruto
if line.strip().startswith('{'):
    parts = line.strip().split('"bruto"')
    if len(parts) > 1:
        bruto_start = parts[1].find(':') + 2
        bruto_content = parts[1][bruto_start:]
        bruto_ends = bruto_content.rfind('"')
        if bruto_ends > 0:
            bruto_quoted = bruto_content[:bruto_ends]
            print(f'bruto quoted length: {len(bruto_quoted)}')
            # Check for control chars (0x00-0x1f, 0x7f)
            control_chars = re.findall(r'[\x00-\x1f\x7f]', bruto_quoted)
            if control_chars:
                print(f'Control chars found: {control_chars[:5]}')
            else:
                print('No control characters found in bruto')

# Also check json_seguro if available
try:
    import json_seguro
    with open('C:\\IFG\\revisao-ifg\\questoes.jsonl', 'r', encoding='utf-8') as f:
        content = f.read()
    # Check line 48 specifically
    lines_data = content.split('\n')
    if len(lines_data) > 47:
        line_48 = lines_data[47]
        obj_seguro = json_seguro.loads(line_48)
        print('json_seguro parse: OK for line 48')
except ImportError:
    print('json_seguro not available')
except Exception as e:
    print(f'json_seguro error: {e}')

# Count total lines
print(f'Total lines in file: {len(lines)}')

# Check all lines for validity
valid = 0
invalid = 0
for i, line in enumerate(lines):
    line = line.strip()
    if not line:
        continue
    try:
        json.loads(line)
        valid += 1
    except:
        invalid += 1
        if invalid <= 3:
            print(f'Invalid line {i+1}: {line[:80]}...')
print(f'Valid: {valid}, Invalid: {invalid}')