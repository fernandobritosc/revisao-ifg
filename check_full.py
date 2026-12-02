#!/usr/bin/env python3
html = open("C:\\IFG\\revisao-ifg\\index.html", encoding="utf-8").read()

# Find the first cartao
idx = html.find('class="cartao"')
if idx >= 0:
    # Print everything from this cartao to the next cartao or end
    next_idx = html.find('class="cartao"', idx + 1)
    if next_idx >= 0:
        full = html[idx:next_idx]
    else:
        full = html[idx:]
    
    print(f"First cartao length: {len(full)} chars")
    print("=" * 60)
    print(full[:2000])
    print("...")
    print(f"\nLast 500 chars:")
    print(full[-500:])