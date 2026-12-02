#!/usr/bin/env python3
html = open("C:\\\\IFG\\\\revisao-ifg\\\\index.html", encoding="utf-8").read()

checks = {
    '3 tabs navigation': html.count('data-section-target') >= 3,
    'Memory grid present': 'class="memory-grid"' in html,
    'Incidence dashboard (inc-overview)': 'inc-overview' in html,
    'Filter buttons (inc-tools)': 'inc-tools' in html,
    'Frequency badges (freq-badge)': 'freq-badge' in html,
    'Recall quiz (recall)': 'recall' in html,
    'Lesson outline': 'lesson-outline' in html,
    'Study board': 'study-board' in html,
    'Quick rules': 'quick-rules' in html,
    'Incidence list': 'inc-list' in html,
    'Old 5 tabs eliminated': html.count('data-section-target="sec-decore"') == 0 
                          and html.count('data-section-target="sec-questoes"') == 0
                          and html.count('data-section-target="sec-pegadinhas"') == 0
                          and html.count('data-section-target="sec-fontes"') == 0,
}

print('=== FINAL VERIFICATION ===')
all_ok = True
for name, result in checks.items():
    status = 'PASS' if result else 'FAIL'
    if not result:
        all_ok = False
    print(f'  [{status}] {name}')

print(f'\nOverall: {"ALL CHECKS PASSED" if all_ok else "SOME CHECKS FAILED"}')