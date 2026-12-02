#!/usr/bin/env python3
import json

html = open("C:\\IFG\\revisao-ifg\\index.html", encoding="utf-8").read()

checks = {
    "3 tabs (materia/memorizar/incidencias)": html.count('data-section-target') >= 3,
    "memory grid": 'class="memory-grid"' in html,
    "incidence dashboard": "inc-overview" in html and "inc-tools" in html,
    "recall quiz": 'class="recall"' in html,
    "lesson outline": 'lesson-outline' in html,
    "frequency badges": "freq-badge" in html,
    "study board": "study-board" in html,
    "quick-rules": "quick-rules" in html,
}

for name, result in checks.items():
    status = "OK" if result else "MISSING"
    print(f"  {status}: {name}")

# Also check that the old 5-tab navigation is replaced or complemented
old_tabs = ["Como decorar", "Questões", "Pegadinhas", "Onde já caiu", "Fontes"]
print("\nOld-style tabs (should be reduced):")
for t in old_tabs:
    count = html.count(f'data-section-target="{t.lower().replace(" ", "-")}"')
    print(f"  '{t}': {count} occurrences")
