#!/usr/bin/env python3
html = open("C:\\IFG\\revisao-ifg\\index.html", encoding="utf-8").read()

# Find the first cartao
idx = html.find('class="cartao"')
if idx >= 0:
    next_idx = html.find('class="cartao"', idx + 1)
    if next_idx >= 0:
        full = html[idx:next_idx]
    else:
        full = html[idx:]
    
    checks = {
        'data-section-target="sec-materia"': 'data-section-target="sec-materia' in full,
        'data-section-target="sec-memorizar"': 'data-section-target="sec-memorizar' in full,
        'data-section-target="sec-incidencias"': 'data-section-target="sec-incidencias' in full,
        'class="memory-grid"': 'class="memory-grid"' in full,
        'class="inc-overview"': 'class="inc-overview"' in full,
        'class="recall"': 'class="recall"' in full,
        'class="lesson-outline"': 'lesson-outline' in full,
        'study-board': 'study-board' in full,
        'quick-rules': 'quick-rules' in full,
        'inc-list': 'inc-list' in full,
        'freq-badge': 'freq-badge' in full,
    }
    
    print(f"Cartao total: {len(full)} chars")
    print()
    all_ok = True
    for name, result in checks.items():
        status = "OK" if result else "MISSING"
        if not result:
            all_ok = False
        print(f"  {status}: {name}")
    
    print(f"\nAll elements present: {all_ok}")