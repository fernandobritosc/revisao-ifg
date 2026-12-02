#!/usr/bin/env python3
html = open("C:\\\\IFG\\\\revisao-ifg\\\\index.html", encoding="utf-8").read()

# Check recall broadly
import re

# Find all div.recall patterns
matches = re.findall(r'<div class="recall"', html)
print('recall div count:', len(matches))

# Also check for the button.reveal
button_matches = re.findall(r'<button class="reveal"', html)
print('reveal button count:', len(button_matches))

# Check for 'recall' string anywhere
print('recall keyword in html:', 'recall' in html)

# Print first few chars where recall appears
idx = html.find('recall')
if idx >= 0:
    print('Around first recall:', html[max(0, idx - 50):idx + 100])