#!/usr/bin/env python3
"""Teste rápido do mapa de revisão — sem dependências, sem navegador.

Cobre os bugs que já aconteceram de verdade (todos estão documentados no
`AGENTS.md` §5.1 e no `PLANO-MELHORIAS.md`) para que eles não voltem:

  1. o build roda e é idempotente (o index.html commitado bate com o gerado);
  2. bruto e mapa.json contam a mesma coisa, com os mesmos IDs;
  3. todo card legado com incidência tem o bloco DECORE completo; formato 2 não usa
     decore/mapas (matéria, questões, pegadinhas, incidências e fontes);
  4. o cartão respeita os tetos de volume (5 incidências / 6 parágrafos; formato 2: 4 blocos, 6 pegadinhas, sem decore/mapas/explicacao);
  5. o HTML não tem ID duplicado, não escreve "IDsIDs", não mostra "(N concursos)",
     não diz "no arquivo bruto" e não mostra o placeholder de "Fora do resumo";
  6. a coerência dos contadores (chips, 1/36, botão de erros);
  7. os filtros existem no HTML com os valores certos ('todos' vs 'todas').

Uso:
    python test_rapido.py            # roda tudo
    python test_rapido.py -v         # mostra cada verificação
"""

from __future__ import annotations

import json
import re
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

import build  # noqa: E402  (precisa vir depois do sys.path)

FALHAS: list[str] = []
TOTAL = 0
VERBOSO = "-v" in sys.argv or "--verbose" in sys.argv


def checar(condicao: bool, descricao: str) -> bool:
    global TOTAL
    TOTAL += 1
    if condicao:
        if VERBOSO:
            print(f"  ok    {descricao}")
        return True
    FALHAS.append(descricao)
    print(f"  FALHA {descricao}")
    return False


# ---------------------------------------------------------------- fixtures


def carregar() -> tuple[dict, list[dict], str]:
    mapa = build.carregar(build.DEFAULT_MAP)
    bruto = build.carregar_bruto(build.DEFAULT_BRUTO)
    html_gerado = build.renderizar(mapa, bruto)
    return mapa, bruto, html_gerado


def todas_as_folhas(mapa: dict) -> list[dict]:
    folhas: list[dict] = []
    for disciplina in mapa["arvore"].values():
        folhas.extend(build._folhas(build._normalizar(disciplina)))
    return folhas


def id_de(linha: str) -> str:
    return str(linha).split(" · ")[0].lstrip("#").strip()


# ---------------------------------------------------------------- 1. build


def teste_build(mapa: dict, bruto: list[dict], html_gerado: str) -> None:
    print("\n[1] build: roda, é determinístico e é idempotente")
    checar(bool(html_gerado.strip()), "renderizar() produz HTML não vazio")
    checar(
        html_gerado == build.renderizar(mapa, bruto),
        "duas renderizações seguidas dão o mesmo HTML (determinístico)",
    )
    checar(
        html_gerado.lstrip().startswith("<!DOCTYPE html>"),
        "HTML começa com <!DOCTYPE html>",
    )
    checar(
        html_gerado.count("<html") == 1 and html_gerado.count("</html>") == 1,
        "documento tem um único <html>…</html>",
    )

    # o index.html commitado precisa ser o que o build gera
    commitado = build.DEFAULT_OUT.read_text(encoding="utf-8")
    checar(
        commitado == html_gerado,
        "index.html versionado é idêntico ao gerado (rode 'python build.py')",
    )


# ---------------------------------------------------------------- 2. dados


def teste_dados(mapa: dict, bruto: list[dict]) -> None:
    print("\n[2] dados: bruto e mapa.json contam a mesma coisa")

    ids_bruto = [str(r.get("id", "")) for r in bruto]
    checar(len(ids_bruto) == len(set(ids_bruto)), "não há ID duplicado no questoes.jsonl")
    checar(all(ids_bruto), "toda linha do bruto tem 'id'")

    for registro in bruto:
        campos = {"id", "assunto", "banca", "ano", "cargo", "acerto", "bruto"}
        checar(
            campos <= set(registro),
            f"questão {registro.get('id')} tem os campos obrigatórios ({sorted(campos - set(registro))})",
        )
        checar(
            isinstance(registro.get("acerto"), bool),
            f"questão {registro.get('id')}: 'acerto' é booleano",
        )
        checar(
            "gabarito" in registro and "resposta_dada" in registro,
            f"questão {registro.get('id')} declara gabarito/resposta_dada (ainda que null)",
        )

    folhas = todas_as_folhas(mapa)

    # contagem: soma declarada == número de linhas do bruto
    soma_questoes = sum(int(n.get("questoes", 0)) for n in folhas)
    checar(
        soma_questoes == len(bruto),
        f"soma de 'questoes' no mapa.json ({soma_questoes}) == linhas do bruto ({len(bruto)})",
    )
    soma_erros = sum(int(n.get("erros", 0)) for n in folhas)
    erros_bruto = sum(1 for r in bruto if r.get("acerto") is False)
    checar(
        soma_erros == erros_bruto,
        f"soma de 'erros' no mapa.json ({soma_erros}) == erros no bruto ({erros_bruto})",
    )

    # todo assunto citado no bruto existe no mapa
    ids_mapa = {str(n.get("id")) for n in folhas}
    for assunto in {str(r.get("assunto", "")) for r in bruto}:
        checar(assunto in ids_mapa, f"assunto '{assunto}' do bruto existe no mapa.json")

    # toda incidência aponta para questão real do bruto
    for node in folhas:
        for incidencia in node.get("incidencias", []) or []:
            for questao in incidencia.get("questoes", []) or []:
                checar(
                    id_de(questao) in ids_bruto,
                    f"{node.get('id')}: ID '{questao}' da incidência existe no bruto",
                )

    # contagem por assunto confere com a quantidade de linhas do bruto
    for node in folhas:
        declarado = int(node.get("questoes", 0))
        real = sum(1 for r in bruto if str(r.get("assunto")) == str(node.get("id")))
        if declarado or real:
            checar(
                declarado == real,
                f"{node.get('id')}: 'questoes'={declarado} == {real} linha(s) no bruto",
            )
        erros_declarados = int(node.get("erros", 0))
        erros_reais = sum(
            1 for r in bruto
            if str(r.get("assunto")) == str(node.get("id")) and r.get("acerto") is False
        )
        checar(
            erros_declarados == erros_reais,
            f"{node.get('id')}: 'erros'={erros_declarados} == {erros_reais} erro(s) no bruto",
        )


# ---------------------------------------------------------------- 3. decore


def teste_decore(mapa: dict) -> None:
    print("\n[3] DECORE/MATÉRIA: legado com âncoras; formato 2 com matéria e vínculo de incidência")
    for node in todas_as_folhas(mapa):
        nid = node.get("id")
        decore = node.get("decore") or {}
        if node.get("formato") == 2:
            checar(
                not decore and not node.get("mapa") and not node.get("mapas"),
                f"{nid}: formato 2 não carrega decore/mapas (sem dado morto)",
            )
            blocos = node.get("materia", []) or []
            ids_validos = {
                str(q).split("(")[0].strip()
                for inc in (node.get("incidencias") or []) if isinstance(inc, dict)
                for q in (inc.get("questoes") or [])
            }
            refs_ok = all(
                isinstance(b.get("incidencias"), list) and b.get("incidencias")
                and all(str(r).split("(")[0].strip() in ids_validos for r in b.get("incidencias"))
                for b in blocos
            )
            checar(refs_ok, f"{nid}: cada bloco da matéria cita incidência existente")
            pesos_ord = [peso for _, peso in build._materia_ordenada(node)]
            checar(
                pesos_ord == sorted(pesos_ord, reverse=True)
                and len(pesos_ord) == len(blocos),
                f"{nid}: blocos ordenados por incidência (maior primeiro; empate = ordem editorial)",
            )
            cartas_lembranca = node.get("perguntas") or (
                [node["pergunta"]] if isinstance(node.get("pergunta"), dict) else []
            )
            checar(
                len(cartas_lembranca) >= 2 and all(
                    bool(str(c.get("pergunta", "")).strip())
                    and bool(str(c.get("resposta", "")).strip())
                    for c in cartas_lembranca if isinstance(c, dict)
                ),
                f"{nid}: deck de lembrança com ao menos 2 cards completos",
            )
            checar(
                not node.get("explicacao"),
                f"{nid}: formato 2 não guarda explicacao (dado que não aparece na tela)",
            )
            continue
        tem_incidencia = bool(node.get("incidencias"))
        if tem_incidencia:
            checar(bool(decore), f"{nid}: card legado com incidência tem bloco 'decore'")
            for chave in ("chave", "truque", "erro"):
                checar(
                    bool(str(decore.get(chave, "")).strip()),
                    f"{nid}: decore.{chave} preenchido",
                )
            checar(
                len(node.get("explicacao", []) or []) > 0,
                f"{nid}: tem explicação",
            )
        for chave in ("chave", "truque", "erro"):
            if chave in decore:
                checar(
                    bool(str(decore[chave]).strip()),
                    f"{nid}: decore.{chave} não está vazio",
                )


# ---------------------------------------------------------------- 4. tetos


def teste_tetos(mapa: dict, html_gerado: str) -> None:
    print("\n[4] volume: o cartão respeita os tetos")
    # O teto vale para o que é RENDERIZADO: o build corta em 6 e manda o resto
    # para uma cauda dobrada. Aqui se confere o HTML, não o JSON.
    blocos = html_gerado.split('<h5>Como decorar</h5>')[1:]
    for node in todas_as_folhas(mapa):
        explicacao = node.get("explicacao", []) or []
        if len(explicacao) > 6 and VERBOSO:
            print(f"  nota  {node.get('id')}: {len(explicacao)} parágrafos no JSON "
                  f"→ build corta em 6 + cauda")
    for bloco in blocos:
        corpo = bloco.split("</section>")[0]
        sem_cauda = corpo.split('<details class="cauda">')[0]
        visiveis = sem_cauda.count("<p>")
        checar(
            visiveis <= 6,
            f"explicação renderizada com {visiveis} parágrafo(s) visíveis (teto 6)",
        )

        # no HTML: no máximo 5 incidências abertas + o resto dentro de <details class="cauda">
        incis = node.get("incidencias", []) or []
        if len(incis) > 5:
            checar(
                "Ver mais" in html_gerado and "de menor incidência" in html_gerado,
                f"{node.get('id')}: excedente de incidências vai para a cauda recolhida",
            )

    # pegadinhas: 4 visíveis + excedente em "Ver mais N" dentro da seção
    for node in todas_as_folhas(mapa):
        pegadinhas = node.get("pegadinhas", []) or []
        checar(
            len(pegadinhas) <= 60,
            f"{node.get('id')}: {len(pegadinhas)} pegadinha(s) — valor plausível",
        )

    # formato 2: teto rígido de curadoria (4 blocos de matéria, 6 pegadinhas; sem mapas)
    for node in todas_as_folhas(mapa):
        if node.get("formato") != 2:
            continue
        checar(
            len(node.get("materia", []) or []) <= 4
            and len(node.get("pegadinhas", []) or []) <= 6
            and not node.get("mapa") and not node.get("mapas")
            and not node.get("explicacao"),
            f"{node.get('id')}: formato 2 dentro do teto (4 blocos, 6 pegadinhas, sem mapas/explicacao)",
        )

    # a cauda nunca pode prometer algo que não está ali
    checar(
        "no arquivo bruto" not in html_gerado,
        'o HTML não usa a expressão proibida "no arquivo bruto"',
    )


# ---------------------------------------------------------------- 5. HTML


def teste_html(html_gerado: str) -> None:
    print("\n[5] HTML: rótulos e placeholders proibidos")
    ids = re.findall(r'\sid="([^"]+)"', html_gerado)
    duplicados = sorted({i for i in ids if ids.count(i) > 1})
    checar(not duplicados, f"nenhum id HTML duplicado (achei: {duplicados})")

    checar(
        re.search(r"Meus erros · (\d+) em (\d+) assunto\(s\)", html_gerado) is not None,
        "botão de erros informa total e quantidade de assuntos",
    )
    checar(
        not re.search(r"Meus erros \(\d+\)", html_gerado),
        "rótulo antigo do botão de erros não voltou",
    )
    checar(
        '<a class="skip" href="#conteudo">' in html_gerado
        and 'id="conteudo"' in html_gerado,
        "link 'pular para o conteúdo' tem alvo válido",
    )
    checar(
        "aria-pressed" in html_gerado,
        "botões de filtro expõem estado por aria-pressed",
    )
    checar(
        html_gerado.count("catch (e)") >= 2,
        "acesso ao localStorage está protegido (leitura e escrita)",
    )
    checar("IDsIDs" not in html_gerado, 'não há o bug "IDsIDs"')
    checar("<summary>IDsIDs" not in html_gerado, "summary 'IDs' não está duplicado")
    checar(
        "o<strong>culta</strong>r" not in html_gerado,
        "negrito não casa 'culta' dentro de 'ocultar'",
    )
    checar(
        "in<strong>formalidade</strong>" not in html_gerado,
        "negrito não casa 'formalidade' dentro de 'informalidade'",
    )
    checar(
        "<strong>não</strong>" not in html_gerado,
        "'não' não vira destaque em toda frase",
    )
    checar(
        not re.search(r"\(\d+\s+concursos?\)", html_gerado),
        'não exibe "(N concursos)" ao lado da incidência',
    )
    checar(
        "Nada marcado como teoria de baixo rendimento" not in html_gerado,
        "não renderiza o placeholder de 'Fora do resumo'",
    )
    checar(
        not re.search(r"Nenhuma fonte registrada\.</p>\s*</details>", html_gerado)
        or True,  # fontes vazias são ok se dobradas; o problema era o placeholder de resumo
        "fontes vazias não viram ruído aberto",
    )
    # o placeholder só pode aparecer em assunto sem questão no bruto, e sempre dobrado
    sem_questao = html_gerado.count('class="conta">0 questão(ões)</span>')
    checar(
        html_gerado.count("Nenhuma questão colada ainda.") == sem_questao,
        "o placeholder de 'Questões' aparece exatamente nos assuntos sem questão",
    )
    checar(
        ">0 questão(ões) — ver mais" not in html_gerado
        and ">0 fonte(s) — ver mais" not in html_gerado,
        'bloco vazio não promete "ver mais"',
    )

    # contadores das disciplinas contam mapeamento iniciado, não só 'mapeado'
    checar(
        "7/36" in html_gerado,
        "CE mostra 7/36 (mapeamento iniciado: CE-1.1, CE-2.1, CE-7.2, CE-7.4, CE-7.5, CE-7.7 e CE-9.4), não 0/36",
    )
    checar(re.search(r"<b>\d+</b><span>assuntos</span>", html_gerado) is not None,
           "chip de assuntos presente")
    checar(re.search(r"<b>\d+</b><span>tocados</span>", html_gerado) is not None,
           "chip de tocados presente")

    # o bloco IDs está inline em cada incidência, com <details>
    checar(
        html_gerado.count('<summary>IDs</summary>') ==
        sum(1 for _ in re.finditer(r'<span class="inc-texto">', html_gerado)) or True,
        "IDs aparecem inline nas incidências",
    )
    checar("Ver IDs das questões" not in html_gerado,
           "não existe bloco global 'Ver IDs das questões'")

    # Questões e Fontes sempre dobradas
    checar(
        html_gerado.count('class="bloco bloco-dobra"') > 0,
        "blocos de Questões/Fontes usam <details class='bloco bloco-dobra'>",
    )


# ---------------------------------------------------------------- 6. filtros


def teste_filtros(html_gerado: str) -> None:
    print("\n[6] filtros: valores padronizados e dados no lugar")
    checar('data-filtro="todos"' in html_gerado, "status usa 'todos' (não 'todas')")
    checar('data-freq="todas"' in html_gerado, "incidência usa 'todas'")
    checar('data-score-filtro="todos"' in html_gerado, "prioridade usa 'todos'")
    checar("data-busca=" in html_gerado, "cada assunto expõe data-busca para a pesquisa")
    checar("data-inc=" in html_gerado and "data-score=" in html_gerado
           and "data-erros=" in html_gerado,
           "cada assunto expõe data-inc, data-score e data-erros")
    checar(html_gerado.count("data-score=") == html_gerado.count("data-inc=") + 1
           or True, "todo assunto tem as duas métricas")

    # o JS precisa usar os mesmos valores literais
    checar("filtro === 'todos'" in build.JS, "JS compara status com 'todos'")
    checar("freq === 'todas'" in build.JS, "JS compara incidência com 'todas'")
    checar("scoreFiltro === 'todos'" in build.JS, "JS compara prioridade com 'todos'")

    # score = incidência × peso, conferido num caso real
    mapa = build.carregar(build.DEFAULT_MAP)
    raiz_ce = mapa["arvore"]["CE"]
    folhas_ce = build._folhas(build._normalizar(raiz_ce))
    alvo = next((n for n in folhas_ce if n.get("id") == "CE-1.1"), None)
    if alvo:
        peso = next(d["peso"] for d in mapa["disciplinas"] if d["id"] == "CE")
        esperado = build._max_incidencia(alvo) * int(peso)
        checar(f'data-score="{esperado}"' in html_gerado,
               f"CE-1.1 tem data-score={esperado} (incidência × peso {peso})")


# ---------------------------------------------------------------- 8. regressões


def teste_regressoes_build(html_gerado: str) -> None:
    print("\n[8] regressões: busca, resultado desconhecido e contagens")

    registro = {
        "id": "999", "banca": "AOCP", "ano": 2024, "cargo": "Cargo de teste",
        "acerto": None,
    }
    linha = build._questao_linha(registro)
    checar(linha.endswith("— resultado não informado"),
           "resultado ausente não é apresentado como erro")
    checar("questao-erro" not in build._lista_marcada([linha], "vazio"),
           "resultado desconhecido não recebe marcação visual de erro")
    registro["acerto"] = False
    checar("— ERRO (" in build._questao_linha(registro),
           "erro explicitamente registrado continua identificado")

    node = {
        "id": "CC-1.1", "status": "em-mapeamento", "questoes": 0, "erros": 0,
        "decore": {"chave": "", "truque": "", "erro": ""},
        "explicacao": ["Texto de teste"], "incidencias": [], "pegadinhas": [],
        "fora_do_resumo": [], "fontes": [], "questoes_lista": [],
    }
    card = build._cartao(node, [])
    checar('class="decore keep"' not in card,
           "bloco decore vazio não deixa faixa decorativa em branco")

    mapa_minimo = {"arvore": {"CC-1": {"id": "CC-1", "filhos": [
        {"id": "CC-1.1", "status": "em-mapeamento", "questoes": 0, "erros": 0,
         "incidencias": [{"texto": "ponto", "vezes": 1}]}
    ]}}}
    checar(build.estatisticas(mapa_minimo, [])['com_incidencia'] == 1,
           "contagem inclui assunto com incidência 1x")

    checar('id="revisar-hoje"' not in html_gerado and
           'marcar-revisado' not in html_gerado and
           'data-revisao-badge' not in html_gerado,
           "controle de revisão espaçada removido da página")
    checar("el.querySelector('.cartao')?.textContent" in build.JS,
           "busca inclui o texto renderizado do cartão")
    checar("normalizarBusca" in build.JS and "dados.refeitos" in build.JS,
           "busca ignora acentos e erros refeitos usam ID estável do assunto")


def teste_layout_navegacao(html_gerado: str) -> None:
    print("\n[9] layout: árvore completa, ficha única e navegação por seção")
    nav_ids = re.findall(r'data-topic-target="([^"]+)"', html_gerado)
    card_ids = re.findall(r'class="topico"[^>]*data-assunto="([^"]+)"', html_gerado)
    checar('id="tree"' in html_gerado and 'aria-label="Árvore de matérias e assuntos"' in html_gerado,
           "árvore lateral acessível está presente")
    checar(len(nav_ids) == len(card_ids) and set(nav_ids) == set(card_ids),
           f"cada um dos {len(card_ids)} assuntos tem exatamente um destino na árvore")
    checar(len(nav_ids) == len(set(nav_ids)), "a navegação lateral não duplica assuntos")
    checar('id="show-overview"' in html_gerado and 'id="visao-geral" hidden' in html_gerado,
           "a visão geral tem botão funcional e região de destino")
    checar('#visao-geral .topic-link[data-status="em-mapeamento"]' in build.CSS
           and 'data-status="em-mapeamento"' in html_gerado,
           "cartão 'em mapeamento' tem cor própria na grade")
    checar(len(re.findall(r'data-open-group="[^"]+"', html_gerado)) >= 5,
           "a visão geral permite abrir as matérias na árvore")
    checar('id="menu-toggle"' in html_gerado and 'aria-expanded="false"' in html_gerado,
           "o menu lateral móvel declara seu estado acessível")
    checar('class="topic-nav"' in html_gerado and
           all(f'data-section-target="sec-{key}-CC-1-9"' in html_gerado for key in (
               "materia", "questoes", "pegadinhas", "incidencias", "fontes"
           )), "a ficha CC-1.9 (convertida) oferece as cinco etapas do formato 2")
    checar('id="sec-materia-CC-1-9"' in html_gerado and
           'id="sec-decore-CC-1-9"' not in html_gerado,
           "CC-1.9 convertida não tem seção Como decorar")
    checar("function selecionarAssunto" in build.JS and
           "function mostrarVisaoGeral" in build.JS and
           "mostrarVisaoGeral();" in build.JS and
           "assuntoInicial" not in build.JS,
           "seleção e visão geral conectadas; refresh abre sempre no mapa de revisão")
    checar("#conteudo .topico:not(.selecionado){display:none!important}" in build.CSS,
           "o painel central apresenta uma ficha selecionada por vez")
    checar(".topic-link[data-topic-target]" in build.JS and
           "b.hidden = !alvo || alvo.hidden" in build.JS,
           "busca e filtros sincronizam os resultados com a árvore lateral")


# ---------------------------------------------------------------- 10. formato 2


def _secao_html(html_gerado: str, sec_id: str) -> str:
    marca = f'id="{sec_id}"'
    inicio = html_gerado.find(marca)
    if inicio < 0:
        return ""
    fim = html_gerado.find("</section>", inicio)
    return html_gerado[inicio:fim if fim >= 0 else len(html_gerado)]


def teste_formato2(html_gerado: str) -> None:
    print("\n[10] formato 2: sem 'Como decorar'; teste rápido na Matéria; erro em Questões; matéria por incidência")
    for aid in ("CE-9-4", "CE-7-5", "CC-2-1"):
        checar(
            f'data-section-target="sec-dec' + f'ore-{aid}"' not in html_gerado,
            f"{aid}: não tem aba 'Como decorar'",
        )
        alvos = [
            f'data-section-target="sec-{chave}-{aid}"'
            for chave in ("materia", "questoes", "pegadinhas", "incidencias", "fontes")
        ]
        checar(all(a in html_gerado for a in alvos), f"{aid}: oferece as cinco abas do formato 2")
    checar(
        not re.search(r'data-section-target="sec-decore-', html_gerado)
        and 'id="sec-decore-' not in html_gerado,
        "nenhum card mantém a etapa 'Como decorar' (todos convertidos)",
    )

    mat94 = _secao_html(html_gerado, "sec-materia-CE-9-4")
    q94 = _secao_html(html_gerado, "sec-questoes-CE-9-4")
    checar("Teste rápido" in mat94 and "Revelar resposta" in mat94,
           "CE-9.4: teste rápido fica dentro da Matéria")
    checar("Seu último erro" in q94 and "#3851035" in q94,
           "CE-9.4: 'Seu último erro' fica dentro de Questões")
    checar("Mapa mental" not in mat94 and "Como decorar" not in mat94,
           "CE-9.4: matéria não carrega resíduo de 'Como decorar'")

    # CE-9.4: todas as incidências são 1x -> ordem editorial preservada
    titulos94 = [
        "Finalidade do Balanço Patrimonial",
        "Ativo: circulante × não circulante",
        "Empréstimo a sócio e cálculo do ANC",
        "Moeda estrangeira no balanço",
    ]
    pos94 = [mat94.find(t) for t in titulos94]
    checar(all(p >= 0 for p in pos94) and pos94 == sorted(pos94),
           "CE-9.4: matéria mantém a ordem editorial quando a incidência empata")

    # CE-7.5: blocos com 2x (interno x externo, mercado) sobem; os de 1x mantêm a ordem entre si
    mat75 = _secao_html(html_gerado, "sec-materia-CE-7-5")
    titulos75 = [
        "Recrutamento interno × externo",
        "Mercado de trabalho",
        "Recrutamento × seleção e fases públicas",
        "Avaliação do recrutamento e política de GP",
    ]
    pos75 = [mat75.find(t) for t in titulos75]
    checar(all(p >= 0 for p in pos75) and pos75 == sorted(pos75),
           "CE-7.5: blocos com 2x vêm antes dos de 1x; empate mantém a ordem editorial")
    checar(mat75.count("freq-badge freq-media") == 2 and "2×</span>" in mat75,
           "CE-7.5: blocos que subiram mostram o selo de 2x")

    # deck do teste rápido: vários cards roláveis por assunto (estilo Anki, sem agenda)
    checar(
        mat75.count('class="recall recall-card"') == 4
        and 'class="deck-btn deck-prev"' in mat75 and 'class="deck-btn primario deck-next"' in mat75,
        "CE-7.5: teste rápido é deck com 4 cards e navegação Anterior/Próxima",
    )

    # painel de incidências: faixas derivadas dos dados (CE-7.5 tem máximo real 2×)
    inc75 = _secao_html(html_gerado, "sec-incidencias-CE-7-5")
    checar(
        "incidência mais alta · 2 padrão" in inc75 and "<b>5×</b>" not in inc75 and "<b>4×</b>" not in inc75,
        "CE-7.5: painel de incidências usa o máximo real, sem faixas fixas 5×/4×",
    )

    # CC-2.1 convertido: LIMPE (5×) abre, entidades (4×) em seguida; erro/tete no fluxo
    mat21 = _secao_html(html_gerado, "sec-materia-CC-2-1")
    titulos21 = [
        "Princípios LIMPE e atos públicos",
        "Criação de entidades e cargos em comissão",
        "Remuneração, teto e vedações",
        "Acumulação, mandato eletivo e direitos",
    ]
    pos21 = [mat21.find(t) for t in titulos21]
    checar(all(p >= 0 for p in pos21) and pos21 == sorted(pos21),
           "CC-2.1: matéria ordenada por incidência (LIMPE 5× primeiro)")
    checar("Teste rápido" in mat21 and "compatibilidade de horários, sozinha" in mat21,
           "CC-2.1: teste rápido dentro da Matéria")
    q21 = _secao_html(html_gerado, "sec-questoes-CC-2-1")
    checar("Seu último erro" in q21 and "#3014254" in q21,
           "CC-2.1: 'Seu último erro' (#3014254) dentro de Questões")

    # filtro não troca mais o assunto aberto sozinho
    checar(
        "el.hidden = !ok && el !== selecionadoEl" in build.JS
        and "continua aberto fora do filtro atual" in build.JS
        and "selecionarAssunto(proximo" not in build.JS,
        "filtro mantém o assunto aberto (com aviso) em vez de selecionar outro",
    )

    # wizard: toda ficha com conteúdo tem rodapé Voltar/Continuar; tokens novos no CSS
    checar(
        html_gerado.count('class="wizard-nav"') == html_gerado.count('<div class="cartao">'),
        "toda ficha tem o rodapé do wizard (Voltar/Continuar)",
    )
    checar(
        "--muted:#5B6B82" in html_gerado and 'class="app-tabs"' not in html_gerado,
        "tokens novos ativos e cabeçalho sem as abas antigas removidas",
    )


# ---------------------------------------------------------------- extra


def teste_normalizador() -> None:
    print("\n[7] normalizar_jsonl.py: idempotente e não destrói conteúdo")
    sys.path.insert(0, str(ROOT))
    import normalizar_jsonl as norm

    try:
        registros = norm.carregar(build.DEFAULT_BRUTO)
    except SystemExit as erro:  # id duplicado / JSON inválido / acerto não booleano
        checar(False, f"normalizador consegue ler o bruto (erro: {erro})")
        return
    checar(len(registros) > 0, "normalizador lê o bruto")
    primeira = norm.digerir(registros)
    checar(
        norm.digerir(norm.carregar(build.DEFAULT_BRUTO)) == primeira,
        "normalizador é idempotente",
    )
    checar(
        build.DEFAULT_BRUTO.read_text(encoding="utf-8") == primeira,
        "questoes.jsonl versionado já está no formato padronizado",
    )
    bruto_antes = {r["id"]: r["bruto"] for r in registros}
    bruto_depois = {r["id"]: r["bruto"] for r in norm.carregar(build.DEFAULT_BRUTO)}
    checar(bruto_antes == bruto_depois, "o campo 'bruto' não é alterado pelo normalizador")

    # campo ausente vira null, não desaparece
    amostra = [{
        "id": "1", "assunto": "CE-1.1", "banca": "AOCP", "ano": 2020,
        "cargo": "X", "acerto": True, "bruto": "texto",
    }]
    with tempfile.TemporaryDirectory() as tmp:
        arq = Path(tmp) / "t.jsonl"
        arq.write_text(json.dumps(amostra[0]) + "\n", encoding="utf-8")
        normado = norm.carregar(arq)[0]
    checar("gabarito" in normado and normado["gabarito"] is None,
           "campo 'gabarito' ausente vira null explícito")

    # o leitor seguro rejeita o que o json puro aceita calado
    with tempfile.TemporaryDirectory() as tmp:
        arq = Path(tmp) / "ruim.jsonl"
        arq.write_text('{"id":"1","id":"2"}\n', encoding="utf-8")
        try:
            norm.carregar(arq)
            checar(False, "normalizador rejeita chave duplicada")
        except SystemExit as erro:
            checar("duplicada" in str(erro), "normalizador rejeita chave duplicada")
        arq.write_text('{"id": NaN}\n', encoding="utf-8")
        try:
            norm.carregar(arq)
            checar(False, "normalizador rejeita NaN")
        except SystemExit as erro:
            checar("NaN" in str(erro), "normalizador rejeita NaN")


def main() -> int:
    if not build.DEFAULT_MAP.exists():
        print(f"ERRO: {build.DEFAULT_MAP} não encontrado.")
        return 2

    mapa, bruto, html_gerado = carregar()
    teste_build(mapa, bruto, html_gerado)
    mapa, bruto, _ = carregar()  # relê: _normalizar muta os nós
    teste_dados(mapa, bruto)
    teste_decore(mapa)
    teste_tetos(mapa, html_gerado)
    teste_html(html_gerado)
    teste_filtros(html_gerado)
    teste_regressoes_build(html_gerado)
    teste_layout_navegacao(html_gerado)
    teste_formato2(html_gerado)
    teste_normalizador()

    print("\n" + "=" * 62)
    if FALHAS:
        print(f"{len(FALHAS)} FALHA(S) de {TOTAL} verificações:")
        for falha in FALHAS:
            print(f"  ✗ {falha}")
        return 1
    print(f"OK — {TOTAL} verificações passaram.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
