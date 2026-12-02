#!/usr/bin/env python3
import sys

html = open("C:\\IFG\\revisao-ifg\\index.html", encoding="utf-8").read()

# Find all cartao elements
idx = 0
count = 0
while True:
    idx = html.find('class="cartao"', idx)
    if idx < 0:
        break
    count += 1
    if count <= 2:  # Show first two
        print(f"--- Cartao #{count} (starts at {idx}) ---")
        snippet = html[idx:idx+3000]
        # Check for key elements
        checks = [
            'data-section-target="sec-materia"',
            'data-section-target="sec-memorizar"',
            'data-section-target="sec-incidencias"',
            'class="memory-grid"',
            'class="inc-overview"',
            'class="recall"',
            'class="lesson-outline"',
            'study-board',
            'quick-rules',
            'inc-list',
            'freq-badge',
        ]
        for c in checks:
            present = c in snippet
            print(f"  {c}: {'OK' if present else 'MISSING'}")
    idx += len('class="cartao"')

print(f"\nTotal cartoes: {count}")
