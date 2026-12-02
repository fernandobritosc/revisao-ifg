import sys

# Read current build.py
with open('C:\\\\IFG\\\\revisao-ifg\\\\build.py', 'r', encoding='utf-8') as f:
    content = f.read()

# Functions to append
new_funcs = """

def _gerar_lista_questoes(registros):
    if not registros:
        return '<p>Nenhuma questão registrada.</p>'
    itens = []
    for linha in registros[:8]:
        itens.append('<li>' + linha + '</li>')
    if len(registros) > 8:
        itens.append('<li><a href=\"#\" class=\"ver-mais\">Ver mais ' + str(len(registros) - 8) + '</a></li>')
    return '<ul>' + ''.join(itens) + '</ul>'

def _gerar_faq_badges(node):
    incidencias = node.get('incidencias', [])
    if not incidencias:
        return ''
    badges = []
    for inc in incidencias[:5]:
        vezes = inc.get('vezes', 0)
        cor = {'1': 'gray', '2': 'amber', '3': 'teal', '4': 'blue', '5+': 'red'}.get(str(vezes), 'gray')
        badges.append('<span class=\"freq-badge\" style=\"color: var(--' + cor + ');\">' + str(vezes) + 'x</span>')
    if len(incidencias) > 5:
        badges.append('<span class=\"freq-badge\" style=\"color: var(--gray);\">Ver mais ' + str(len(incidencias) - 5) + '</span>')
    return ''.join(badges)

def _topico(node, bruto):
    import re
    prefixo = re.sub(r'[^A-Za-z0-9_-]+', '-', str(node.get('id') or 'assunto')).strip('-')
    titulo = node.get('titulo', 'Tópico')
    status = node.get('status', 'nao-mapeado')
    questoes, erros = _contagens_assunto(node, bruto)
    vezes_max = _max_incidencia(node)
    badge_vezes = '<span class=\"vezes-badge\">' + str(vezes_max) + 'x</span>' if vezes_max >= 2 else ''

    sidebar = '<aside class=\"sidebar\">\n        <div class=\"topico-info\">\n            <div class=\"topico-header\">\n                <span class=\"topico-code\">' + node.get('id', '') + '</span>\n                <span class=\"topico-title\">' + titulo + '</span>\n            </div>\n            <div class=\"topico-stats\">\n                <div class=\"stat\"><span>' + str(node.get('questoes', 0)) + '</span><span>questões</span></div>\n                <div class=\"stat\"><span>' + str(node.get('erros', 0)) + '</span><span>erros</span></div>\n                <div class=\"stat\"><span>' + str(node.get('padrões', 0)) + '</span><span>padrões</span></div>\n                <div class=\"stat\"><span>' + str(node.get('mais_recorrente', 0)) + '</span><span>mais recorrente</span></div>\n            </div>\n        </div>\n        <div class=\"topico-nav\">\n            <button type=\"button\" class=\"topic-link\" data-section-target=\"matéria\">' + node.get('titulo', 'Tópico') + '</button>\n            <button type=\"button\" class=\"topic-link\" data-section-target=\"memorizar\">Como memorizar</button>\n            <button type=\"button\" class=\"topic-link\" data-section-target=\"incidências\">Incidências</button>\n        </div>\n        <div class=\"topico-actions\">\n            <a href=\"#revisar\" class=\"btn btn-primary\">Fazer uma revisão rápida</a>\n        </div>\n    </aside>'

    content = '<main class=\"main-content\">\n        <nav class=\"topic-nav\" aria-label=\"Seções deste assunto\">\n            <button type=\"button\" class=\"topic-section-link\" data-section-target=\"matéria\">' + titulo + '</button>\n            <button type=\"button\" class=\"topic-section-link\" data-section-target=\"memorizar\">Como memorizar</button>\n            <button type=\"button\" class=\"topic-section-link\" data-section-target=\"incidências\">Incidências</button>\n        </nav>\n\n        <section class=\"topic-header\">\n            <h2>' + titulo + '</h2>\n            <p class=\"topic-description\">' + node.get('descricao', '').strip() + '</p>\n        </section>\n\n        <div class=\"topic-stats\">\n            <span class=\"stat-value\">' + str(node.get('questoes', 0)) + '</span>\n            <span class=\"stat-label\">questões registradas</span>\n            <span class=\"stat-value\">' + str(node.get('erros', 0)) + '</span>\n            <span class=\"stat-label\">erros</span>\n            <span class=\"stat-value\">' + str(node.get('padrões', 0)) + '</span>\n            <span class=\"stat-label\">padrões</span>\n            <span class=\"stat-value\">' + str(node.get('mais_recorrente', 0)) + '</span>\n            <span class=\"stat-label\">mais recorrente</span>\n        </div>\n\n        <section class=\"como-decorar\">\n            <h3>Entenda a regra. Depois, memorize.</h3>\n            <p>' + node.get('descricao_curta', '').strip() + '</p>\n        </section>\n\n        <section class=\"memoria-grid\">\n            <div class=\"grid-header\">Art. 37 e 38 — mapa mental curto</div>\n            <div class=\"memory-cards\">'

    decore = node.get('decore', {})
    chave = decore.get('chave', '')
    truque = decore.get('truque', '')
    erro = decore.get('erro', '')

    memoria_cards_html = ''
    if chave:
        memoria_cards_html += '<div class=\"memory-card\">\n                <div class=\"memory-index\">1</div>\n                <div class=\"memory-top\">\n                    <strong>' + chave + '</strong>\n                </div>\n                <p>' + truque + '</p>\n            </div>'

    if erro:
        memoria_cards_html += '<div class=\"memory-card\">\n                <div class=\"memory-index\">2</div>\n                <div class=\"memory-top\">\n                    <strong>' + erro + '</strong>\n                </div>\n                <p>Pegadinha principal</p>\n            </div>'

    memoria_cards_html += '</div>\n        </section>'

    quiz_html = '<section class=\"quiz-recall\">\n            <h3>Quiz de Memorização</h3>\n            <p>Responda para fixar o conteúdo:</p>\n            <button class=\"reveal-btn\">Revelar dicas</button>\n            <div class=\"reveal-content\">\n                <p>' + chave + '</p>\n                <p>' + truque + '</p>\n            </div>\n        </section>'

    inc_overview = ''
    inc_tools = ''
    if node.get('incidencias'):
        inc_overview = '<div class=\"inc-overview\">\n                <h4>Resumo das incidências</h4>' + _gerar_faq_badges(node) + '<p class=\"inc-total\">Total: ' + str(len(node['incidencias'])) + ' ponto(s)</p>\n            </div>'

        inc_tools = '<div class=\"inc-tools\">\n                <button class=\"filtro-btn\" data-filtro=\"todos\">Todos</button>\n                <button class=\"filtro-btn\" data-filtro=\"erros\">Erros</button>\n                <button class=\"filtro-btn\" data-filtro=\"acertos\">Acertos</button>\n            </div>'

    registros_lista = _registros_do_assunto(node, bruto)
    questoes_html = _gerar_lista_questoes(registros_lista)

    fontes_lista = node.get('fontes', [])
    fontes_html = ''
    if fontes_lista:
        fontes_html = \"<details class='bloco-dobra'><summary>Fontes <span>('\" + str(len(fontes_lista)) + ')</span></summary><ul>' + ''.join('<li>' + f + '</li>' for f in fontes_lista) + '</ul></details>'

    pegadinhas = node.get('pegadinhas', [])
    pegadinhas_html = ''
    if pegadinhas:
        pegadinhas_html = \"<details class='bloco-dobra'><summary>Pegadinhas <span>('\" + str(len(pegadinhas)) + ')</span></summary><ul>' + ''.join('<li>' + p + '</li>' for p in pegadinhas) + '</ul></details>'

    content += memoria_cards_html + quiz_html + inc_overview + inc_tools + questoes_html + fontes_html + pegadinhas_html

    content += '</div>\n    </main>'

    html_principal = '<!DOCTYPE html>\n<html lang=\"pt-br\">\n<head>\n    <meta charset=\"UTF-8\">\n    <meta name=\"viewport\" content=\"width=device-width, initial-scale=1.0\">\n    <title>Mapa de Revisão - ' + titulo + '</title>\n    <style>\n        :root {\n            --teal: #0d9488;\n            --amber: #d97706;\n            --blue: #2563eb;\n            --red: #dc2626;\n            --teal-soft: #eff6ff;\n            --amber-soft: #fef3c7;\n            --blue-soft: #dbeafe;\n            --red-soft: #fee2e2;\n            --background: #f8fafc;\n            --text: #1e293b;\n        }\n\n        body {\n            font-family: system-ui, -apple-system, sans-serif;\n            margin: 0;\n            background: var(--background);\n            color: var(--text);\n            min-height: 100vh;\n        }\n\n        .page-header {\n            display: flex;\n            justify-content: space-between;\n            align-items: center;\n            padding: 1rem 2rem;\n            background: white;\n            box-shadow: 0 1px 3px rgba(0,0,0,0.1);\n            margin-bottom: 2rem;\n        }\n\n        .logo {\n            font-size: 1.5rem;\n            font-weight: bold;\n            color: var(--blue);\n        }\n\n        .main-nav {\n            display: flex;\n            gap: 1rem;\n        }\n\n        .nav-item {\n            padding: 0.5rem 1rem;\n            border: 1px solid #ddd;\n            border-radius: 6px;\n            cursor: pointer;\n            font-size: 0.9rem;\n        }\n\n        .nav-item[aria-selected=\"true\"] {\n            background: var(--teal);\n            color: white;\n            border-color: var(--teal);\n        }\n\n        .sidebar {\n            width: 280px;\n            flex-shrink: 0;\n            background: white;\n            padding: 1.5rem;\n            height: fit-content;\n            box-shadow: 2px 0 5px rgba(0,0,0,0.05);\n        }\n\n        .topico-info .topico-header {\n            display: flex;\n            justify-content: space-between;\n            align-items: baseline;\n            margin-bottom: 1rem;\n            padding-bottom: 1rem;\n            border-bottom: 2px solid var(--teal-soft);\n        }\n\n        .topico-code {\n            font-size: 0.8rem;\n            color: #64748b;\n            margin-right: 0.5rem;\n        }\n\n        .topico-title {\n            font-size: 1.2rem;\n            font-weight: bold;\n        }\n\n        .topico-stats .stat {\n            display: flex;\n            align-items: baseline;\n            font-size: 0.85rem;\n            margin-bottom: 0.5rem;\n        }\n\n        .topico-stats .stat span:first-child {\n            font-weight: bold;\n            margin-right: 0.3rem;\n        }\n\n        .topico-nav .topic-link {\n            width: 100%;\n            padding: 0.5rem;\n            margin-bottom: 0.5rem;\n            border: none;\n            background: transparent;\n            font-size: 0.9rem;\n            color: var(--teal);\n            text-align: left;\n            cursor: pointer;\n            border-bottom: 2px solid transparent;\n        }\n\n        .topico-nav .topic-link:hover {\n            background: var(--teal-soft);\n        }\n\n        .topico-nav .topic-link.active {\n            border-bottom: 2px solid var(--teal);\n            color: var(--teal);\n        }\n\n        .topico-actions {\n            margin-top: 1rem;\n            display: flex;\n            gap: 0.5rem;\n        }\n\n        .btn {\n            padding: 0.5rem 1rem;\n            border: none;\n            border-radius: 6px;\n            cursor: pointer;\n            font-size: 0.9rem;\n        }\n\n        .btn-primary {\n            background: var(--teal);\n            color: white;\n        }\n\n        .main-content {\n            flex: 1;\n            padding: 0 2rem;\n        }\n\n        .topic-nav .topic-section-link {\n            padding: 0.5rem 1rem;\n            margin-right: 0.5rem;\n            background: transparent;\n            border: 1px solid #e2e8f0;\n            border-radius: 6px;\n            font-size: 0.85rem;\n            cursor: pointer;\n        }\n\n        .topic-nav .topic-section-link.active {\n            background: var(--teal);\n            color: white;\n            border-color: var(--teal);\n        }\n\n        .topic-header h2 {\n            margin: 0 0 0.5rem 0;\n            font-size: 1.5rem;\n        }\n\n        .topic-description {\n            color: #64748b;\n            margin: 0;\n            font-size: 0.95rem;\n        }\n\n        .topic-stats .stat-value {\n            font-weight: bold;\n            font-size: 0.9rem;\n        }\n\n        .topic-stats .stat-label {\n            color: #64748b;\n            font-size: 0.8rem;\n        }\n\n        .como-decorar {\n            margin: 2rem 0;\n            padding: 1rem;\n            background: var(--blue-soft);\n            border-radius: 8px;\n        }\n\n        .como-decorar h3 {\n            margin: 0 0 0.5rem 0;\n            color: var(--blue);\n        }\n\n        .como-decorar p {\n            margin: 0;\n        }\n\n        .memoria-grid {\n            margin: 2rem 0;\n        }\n\n        .grid-header {\n            font-size: 0.8rem;\n            font-weight: bold;\n            text-transform: uppercase;\n            color: #64748b;\n            margin-bottom: 1rem;\n        }\n\n        .memory-cards {\n            display: grid;\n            grid-template-columns: repeat(auto-fill, minmax(200px, 1fr));\n            gap: 1rem;\n        }\n\n        .memory-card {\n            background: white;\n            padding: 1rem;\n            border-radius: 8px;\n            box-shadow: 0 1px 3px rgba(0,0,0,0.1);\n        }\n\n        .memory-index {\n            font-size: 0.7rem;\n            color: var(--teal);\n            font-weight: bold;\n            margin-bottom: 0.5rem;\n        }\n\n        .memory-top strong {\n            color: var(--teal);\n            font-size: 1.1rem;\n        }\n\n        .quiz-recall {\n            margin: 2rem 0;\n        }\n\n        .reveal-btn {\n            padding: 0.5rem 1rem;\n            background: var(--teal);\n            color: white;\n            border: none;\n            border-radius: 6px;\n            cursor: pointer;\n            margin-bottom: 1rem;\n        }\n\n        .reveal-content {\n            margin-top: 1rem;\n            padding: 1rem;\n            background: var(--teal-soft);\n            border-radius: 6px;\n            display: none;\n        }\n\n        .reveal-content.show {\n            display: block;\n        }\n\n        .inc-overview {\n            margin: 2rem 0;\n        }\n\n        .inc-overview h4 {\n            margin: 0 0 0.5rem 0;\n            font-size: 0.9rem;\n        }\n\n        .inc-total {\n            font-size: 0.85rem;\n            color: #64748b;\n        }\n\n        .inc-tools {\n            display: flex;\n            gap: 0.5rem;\n            margin-top: 0.5rem;\n        }\n\n        .filtro-btn {\n            padding: 0.4rem 0.8rem;\n            background: transparent;\n            border: 1px solid #e2e8f0;\n            border-radius: 4px;\n            font-size: 0.8rem;\n            cursor: pointer;\n        }\n\n        .filtro-btn.active {\n            background: var(--teal);\n            color: white;\n            border-color: var(--teal);\n        }\n\n        .inc-list {\n            margin: 2rem 0;\n        }\n\n        .inc-card {\n            background: white;\n            padding: 1rem;\n            border-radius: 8px;\n            box-shadow: 0 1px 3px rgba(0,0,0,0.1);\n            margin-bottom: 0.5rem;\n        }\n\n        .bloco-dobra summary {\n            cursor: pointer;\n            font-weight: bold;\n            color: var(--teal);\n        }\n\n        .bloco-dobra ul {\n            margin: 0.5rem 0 0 0;\n            padding: 0 0 0 1rem;\n        }\n\n        @media (max-width: 768px) {\n            .sidebar {\n                width: 100%;\n                order: 2;\n            }\n\n            .main-content {\n                margin-left: 0;\n                order: 1;\n            }\n\n            .page-header {\n                flex-direction: column;\n                gap: 1rem;\n            }\n        }\n    </style>\n</head>\n<body>\n    <div class=\"container\">\n        ' + header + '\n        ' + sidebar + '\n        ' + content + '\n    </div>\n</body>\n</html>'

content += new_funcs

# Write back
with open('C:\\\\IFG\\\\revisao-ifg\\\\build.py', 'w', encoding='utf-8') as f:
    f.write(content)

print('Append complete. New length:', len(content))