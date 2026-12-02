with open('C:\\IFG\\revisao-ifg\\index.html', 'r', encoding='utf-8') as f:
    content = f.read()
idx = content.find('class="chips"')
if idx >= 0:
    print(content[idx:idx+500])
else:
    print('NOT FOUND')