#!/usr/bin/env python3
html = open("C:\\\\IFG\\\\revisao-ifg\\\\index.html", encoding="utf-8").read()

# Elements to check
checks = {
    'data-section-target="sec-materia"': 'data-section-target="sec-materia' in html,
    'data-section-target="sec-memorizar"': 'data-section-target="sec-memorizar' in html,
    'data-section-target="sec-incidencias"': 'data-section-target="sec-incidencias' in html,
    'class="memory-grid"': 'class="memory-grid"' in html,
    'class="inc-overview"': 'class="inc-overview"' in html,
    'class="recall"': 'class="recall"' in html,
    'lesson-outline': 'lesson-outline' in html,
    'study-board': 'study-board' in html,
    'quick-rules': 'quick-rules' in html,
    'inc-list': 'inc-list' in html,
    'freq-badge': 'freq-badge' in html,
}

print("Global checks across entire HTML:")
all_ok = True
for name, result in checks.items():
    status = "OK" if result else "MISSING"
    if not result:
        all_ok = False
    print(f"  {status}: {name}")

# Now check per-cartao
print("\nPer-cartao analysis:")
idx = 0
cartao_num = 0
while True:
    idx = html.find('class="cartao"', idx)
    if idx < 0:
        break
    cartao_num += 1
    # Find end of this cartao
    next_idx = html.find('class="cartao"', idx + 1)
    if next_idx >= 0:
        card_text = html[idx:next_idx]
    else:
        card_text = html[idx:]
    
    present = {}
    for name, check_fn in [
        ('sec-materia', 'sec-materia' in card_text),
        ('sec-memorizar', 'sec-memorizar' in card_text),
        ('sec-incidencias', 'sec-incidencias' in card_text),
        ('memory-grid', 'memory-grid' in card_text),
        ('inc-overview', 'inc-overview' in card_text),
        ('recall', 'recall' in card_text),
        ('lesson-outline', 'lesson-outline' in card_text),
        ('study-board', 'study-board' in card_text),
        ('quick-rules', 'quick-rules' in card_text),
        ('inc-list', 'inc-list' in card_text),
        ('freq-badge', 'freq-badge' in card_text),
    ]:
        present[name] = check_fn
        if not check_fn:
            all_ok = False
    
    missing = [k for k, v in present.items() if not v]
    if missing:
        print(f"  Cartao {cartao_num}: MISSING {missing}")
    else:
        print(f"  Cartao {cartao_num}: OK")
    
    idx = next_idx

print(f"\nTotal cartoes: {cartao_num}")
print(f"\nAll OK: {all_ok}")