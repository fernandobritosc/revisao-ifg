#!/usr/bin/env python3
"""Gera a página índice do mapa de revisão a partir de mapa.json.

Card = explicação para memorizar + incidência (quantas vezes o mesmo ponto
já caiu, com palavras diferentes ou não) + pegadinhas + questões.

Uso:
    python build.py                 # lê mapa.json -> index.html
    python build.py --out site.html # saída alternativa

Sem dependências externas.
"""

from __future__ import annotations

import argparse
import html
import json
import re
from pathlib import Path
from typing import Any

from json_seguro import loads

ROOT = Path(__file__).resolve().parent
DEFAULT_MAP = ROOT / "mapa.json"
DEFAULT_OUT = ROOT / "index.html"
DEFAULT_BRUTO = ROOT / "questoes.jsonl"

CORES = {
    "CC-1": ("#2563eb", "#e8effd"),
    "CC-2": ("#7c3aed", "#f1eafe"),
    "CC-3": ("#d97706", "#fdf1e0"),
    "CC-4": ("#0891b2", "#e2f5f8"),
    "CE": ("#059669", "#e4f6ee"),
}
STATUS_LABEL = {
    "nao-mapeado": "não mapeado",
    "em-mapeamento": "em mapeamento",
    "mapeado": "mapeado",
}


def esc(value: Any) -> str:
    return html.escape(str(value), quote=True)


TERMOS_IMPORTANTES = [
    "suspensão dos direitos políticos", "perda dos direitos políticos",
    "perda da função pública", "indisponibilidade dos bens",
    "ressarcimento ao erário", "suspensão", "indisponibilidade", "ressarcimento",
    "readaptação", "enquanto permanecer", "acréscimos pecuniários",
    "não serão computados", "não serão acumulados", "rompimento do vínculo",
    "promoção pessoal", "não podendo constar", "culta", "rebuscada",
    "figuras de linguagem", "regionalismos", "modismos", "jargão burocrático",
    "até dois anos", "Supremo Tribunal Federal", "Superior Tribunal de Justiça",
    "funções de confiança", "cargos em comissão", "direção, chefia e assessoramento",
    "natureza e complexidade",
    "LIMPE", "Legalidade", "Impessoalidade", "Moralidade", "Publicidade",
    "Eficiência", "princípios expressos",
    "hierarquia", "razoabilidade", "autotutela", "economicidade", "finalidade",
    "continuidade", "supremacia do interesse público",
    "autarquia", "lei específica", "ato administrativo",
    "estrangeiros", "deficiência", "readaptação", "subsidiárias",
    "controle social", "Tribunais de Contas", "sociedade civil",
    "Ministério Público", "controle externo", "transparência",
    "qualquer natureza", "técnico ou científico", "EC 138/2025",
    "inacumulabilidade", "sociedade de economia mista",
    "condição necessária", "acumulação", "profissões regulamentadas", "administração indireta",
    "compatibilidade de horários",
    "teto do Executivo", "vinculação", "equiparação", "estrangeiros",
    "Legislativo", "Judiciário", "Executivo", "vencimentos",
    "clareza", "precisão", "objetividade", "concisão", "coesão", "coerência",
    "impessoalidade", "formalidade", "padronização", "norma padrão",
    "art. 37, §4º", "art. 37, §13", "art. 37, §14", "art. 37, XIV",
    "art. 37, §1º", "art. 18", "art. 20", "art. 21", "art. 26", "art. 28",
    "§4º", "§13", "§14", "§1º", "XIV", "CF/88", "MRPR",
    "territórios", "entes autônomos", "recursos minerais", "subsolo",
    "primeiro domingo", "último domingo", "material bélico",
    "mandato eletivo", "vereador", "compatibilidade de horários", "afastamento",
    "art. 38",
    "artigo indefinido", "artigos indefinidos", "artigo definido", "artigos definidos",
    "classe gramatical", "referente novo", "pronome demonstrativo", "gênero e número",
    "artigo", "artigos",
    "crase", "preposição", "a + verbo", "artigo indefinido feminino", "artigo definido feminino",
    "ERRO", "acerto",
]
# Lookarounds de palavra: sem eles, "culta" casava dentro de "ocultar" e
# "formalidade" dentro de "informalidade", corrompendo o texto exibido.
_palavras = re.compile(
    "|".join(
        r"(?<!\w)" + re.escape(t) + r"(?!\w)"
        for t in sorted(TERMOS_IMPORTANTES, key=len, reverse=True)
    ),
    re.IGNORECASE,
)


def _negrito(texto: Any) -> str:
    """Escapa e coloca em negrito os termos importantes, numa única passada."""
    return _palavras.sub(lambda m: f"<strong>{m.group(0)}</strong>", esc(texto))


def _titulo_trecho(paragrafo: Any) -> str:
    """Rótulo curto e legível para um trecho sem roteiro editorial.

    Prefere os conceitos-chave que o próprio _negrito já destaca. Só cai para
    a primeira frase completa quando o parágrafo não tem termo importante.
    """
    texto = str(paragrafo or "")
    if not texto.strip():
        return "Trecho"
    realcados = [m.group(1) for m in re.finditer(r"<strong>(.*?)</strong>", _negrito(texto))]
    if len(realcados) >= 2:
        segundo = realcados[1]
        if len(segundo) > 3 and segundo[0].isupper() and segundo[1].islower():
            segundo = segundo[0].lower() + segundo[1:]
        titulo = f"{realcados[0]} e {segundo}"
    elif realcados:
        titulo = realcados[0]
    else:
        titulo = re.split(r"[.;:]", texto, maxsplit=1)[0].strip()
        if len(titulo) > 56:
            titulo = " ".join(titulo.split()[:8])
    return titulo[:1].upper() + titulo[1:]


def _data_pt(value: Any) -> str:
    """Converte AAAA-MM-DD em DD/MM/AAAA para exibição."""
    if not isinstance(value, str):
        return ""
    partes = value.split("-")
    if len(partes) == 3 and all(p.isdigit() for p in partes):
        return f"{partes[2]}/{partes[1]}/{partes[0]}"
    return value


def carregar(caminho: Path) -> dict[str, Any]:
    with caminho.open(encoding="utf-8") as arquivo:
        dados = loads(arquivo.read())
    if not isinstance(dados, dict):
        raise ValueError("mapa.json precisa ser um objeto JSON")
    return dados


def carregar_bruto(caminho: Path) -> list[dict[str, Any]]:
    """Lê questoes.jsonl. Arquivo ausente = lista vazia (o build não quebra)."""
    if not caminho.exists():
        return []
    registros: list[dict[str, Any]] = []
    with caminho.open(encoding="utf-8") as arquivo:
        for numero, linha in enumerate(arquivo, 1):
            if not linha.strip():
                continue
            try:
                registros.append(loads(linha))
            except ValueError as erro:
                raise ValueError(f"{caminho.name} linha {numero}: JSON inválido ({erro})") from erro
    return registros


# O gabarito nem sempre está num campo próprio: muitas resoluções do TEC trazem
# "Gabarito: LETRA C" ou "A RESPOSTA É A LETRA D" no corpo do texto do bruto.
_PADROES_GABARITO = (
    re.compile(r"gabarito\s*:?\s*(?:letra\s*)?([A-E])\b", re.IGNORECASE),
    re.compile(r"resposta\s+[ée]\s+(?:a\s+)?letra\s*([A-E])\b", re.IGNORECASE),
    re.compile(r"alternativa\s+correta\s+[ée]\s+(?:a\s+)?letra\s*([A-E])\b", re.IGNORECASE),
)


def _letra(registro: dict[str, Any]) -> str:
    """Letra da resposta: resposta_dada > gabarito > texto do bruto."""
    for campo in ("resposta_dada", "gabarito"):
        valor = registro.get(campo)
        if isinstance(valor, str) and valor.strip():
            return valor.strip()[0].upper()
        if isinstance(valor, int):
            return str(valor)
    texto = str(registro.get("bruto", ""))
    for padrao in _PADROES_GABARITO:
        achado = padrao.search(texto)
        if achado:
            return achado.group(1).upper()
    return "?"


def _banca_curta(banca: Any) -> str:
    """'Instituto AOCP' -> 'AOCP'; preserva o que já é curto."""
    texto = str(banca or "").strip()
    return texto[len("Instituto "):] if texto.lower().startswith("instituto ") else texto


def _questao_linha(registro: dict[str, Any]) -> str:
    """Linha do cartão derivada do bruto: '#ID · BANCA ANO · CARGO — resultado'."""
    cabeca = (
        f"#{registro.get('id', '?')} · {_banca_curta(registro.get('banca'))} "
        f"{registro.get('ano', '?')} · {registro.get('cargo', '')}"
    )
    letra = _letra(registro)
    if registro.get("acerto") is True:
        return f"{cabeca} — acerto ({letra})"
    if registro.get("acerto") is False:
        gabarito = _letra(
            {"gabarito": registro.get("gabarito"), "bruto": registro.get("bruto", "")}
        )
        return f"{cabeca} — ERRO (marquei {letra}, gabarito {gabarito})"
    return f"{cabeca} — resultado não informado"


def _registros_do_assunto(
    node: dict[str, Any], bruto: list[dict[str, Any]]
) -> list[str]:
    """Questões do assunto, derivadas do bruto na ordem de registro.

    O `questoes_lista` do mapa.json deixa de ser fonte: se ainda houver linhas
    lá que não existam no bruto, elas são preservadas no fim, para nada se perder.
    """
    ident = str(node.get("id", ""))
    derivadas = [
        _questao_linha(r) for r in bruto
        if str(r.get("assunto", "")) == ident
    ]
    ids_bruto = {str(r.get("id", "")) for r in bruto}
    legado = []
    for linha in node.get("questoes_lista", []) or []:
        texto = str(linha).split(" · reapareceu em")[0]
        id_linha = texto.split(" · ")[0].lstrip("#").strip()
        if id_linha and id_linha not in ids_bruto:
            legado.append(texto)
    return derivadas + legado


def _contagens_assunto(
    node: dict[str, Any], bruto: list[dict[str, Any]]
) -> tuple[int, int]:
    """Retorna questões e erros a partir da mesma lista exibida no cartão."""
    registros = _registros_do_assunto(node, bruto)
    erros = sum(1 for linha in registros if " — ERRO (" in linha)
    return len(registros), erros


def _divergencias_contagens(
    dados: dict[str, Any], bruto: list[dict[str, Any]]
) -> list[str]:
    """Aponta diferenças entre contagens legadas no mapa e as listas geradas."""
    avisos: list[str] = []
    for raiz in dados["arvore"].values():
        for node in _folhas(_normalizar(raiz)):
            questoes, erros = _contagens_assunto(node, bruto)
            mapa_questoes = int(node.get("questoes", 0))
            mapa_erros = int(node.get("erros", 0))
            if (questoes, erros) != (mapa_questoes, mapa_erros):
                avisos.append(
                    f"{node.get('id', '?')}: mapa={mapa_questoes}q/{mapa_erros}e, "
                    f"lista exibida={questoes}q/{erros}e"
                )
    return avisos


def _filhos(node: dict[str, Any]) -> list[dict[str, Any]]:
    return [f for f in node.get("filhos", []) if isinstance(f, dict)]


def _numero(node: dict[str, Any]) -> str:
    if "numero" in node:
        return str(node["numero"])
    ident = str(node.get("id", ""))
    return ident.split("-")[-1] if "-" in ident else ident


def _normalizar(node: dict[str, Any]) -> dict[str, Any]:
    node.setdefault("status", "nao-mapeado")
    node.setdefault("questoes", 0)
    node.setdefault("erros", 0)
    for campo in (
        "explicacao", "incidencias", "pegadinhas", "fora_do_resumo",
        "fontes", "questoes_lista",
    ):
        node.setdefault(campo, [])
    for filho in _filhos(node):
        _normalizar(filho)
    return node


def _folhas(node: dict[str, Any]) -> list[dict[str, Any]]:
    filhos = _filhos(node)
    if not filhos:
        return [node]
    return [folha for filho in filhos for folha in _folhas(filho)]


def _progresso(
    folhas: list[dict[str, Any]], bruto: list[dict[str, Any]] | None = None
) -> tuple[int, int]:
    """Conta assuntos com mapeamento iniciado, não só os fechados."""
    bruto = bruto or []
    total = len(folhas)
    iniciados = sum(
        1 for n in folhas
        if _contagens_assunto(n, bruto)[0] > 0
        or n.get("status") != "nao-mapeado"
        or int(n.get("questoes", 0)) > 0
        or bool(n.get("incidencias"))
    )
    return iniciados, total


def _max_incidencia(node: dict[str, Any]) -> int:
    return max(
        (int(i.get("vezes", 0)) for i in node.get("incidencias", []) if isinstance(i, dict)),
        default=0,
    )


def _pesos_incidencia(node: dict[str, Any]) -> dict[str, int]:
    """ID da questão -> maior 'vezes' entre as incidências que a citam."""
    pesos: dict[str, int] = {}
    for inc in node.get("incidencias", []) or []:
        if not isinstance(inc, dict):
            continue
        vezes = int(inc.get("vezes", 0) or 0)
        for q in inc.get("questoes", []) or []:
            qid = str(q).split("(")[0].strip()
            if qid:
                pesos[qid] = max(pesos.get(qid, 0), vezes)
    return pesos


def _materia_ordenada(node: dict[str, Any]) -> list[tuple[dict[str, Any], int]]:
    """Blocos da matéria por incidência (maior primeiro); empate mantém a ordem editorial."""
    pesos = _pesos_incidencia(node)
    blocos = [b for b in (node.get("materia") or []) if isinstance(b, dict)]

    def peso(b: dict[str, Any]) -> int:
        ids = [str(x).split("(")[0].strip() for x in (b.get("incidencias") or [])]
        return max((pesos.get(x, 0) for x in ids), default=0)

    ordenados = sorted(enumerate(blocos), key=lambda par: (-peso(par[1]), par[0]))
    return [(b, peso(b)) for _, b in ordenados]


def estatisticas(
    dados: dict[str, Any], bruto: list[dict[str, Any]] | None = None
) -> dict[str, int]:
    bruto = bruto or []
    todas: list[dict[str, Any]] = []
    for disciplina in dados["arvore"].values():
        todas.extend(_folhas(_normalizar(disciplina)))
    contagens = [_contagens_assunto(n, bruto) for n in todas]
    tocados = sum(
        1 for n in todas
        if _contagens_assunto(n, bruto)[0] > 0
        or int(n.get("questoes", 0)) > 0
        or n.get("status") != "nao-mapeado"
        or bool(n.get("incidencias"))
    )
    return {
        "assuntos": len(todas),
        "tocados": tocados,
        "vazios": len(todas) - tocados,
        "mapeados": sum(1 for n in todas if n["status"] == "mapeado"),
        "em_mapeamento": sum(1 for n in todas if n["status"] == "em-mapeamento"),
        "questoes": sum(q for q, _ in contagens),
        "erros": sum(e for _, e in contagens),
        "assuntos_com_erros": sum(1 for _, e in contagens if e > 0),
        "com_incidencia": sum(1 for n in todas if _max_incidencia(n) >= 1),
    }


def _lista(itens: Any, vazio: str) -> str:
    if not itens:
        return f'<p class="vazio">{esc(vazio)}</p>'
    return "<ul>" + "".join(
        f"<li>{_negrito(item.get('texto', item)) if isinstance(item, dict) else _negrito(item)}</li>"
        for item in itens
    ) + "</ul>"


def _inc_linha(item: dict[str, Any]) -> str:
    vezes = int(item.get("vezes", 0))
    classe = "alta" if vezes >= 3 else ("media" if vezes == 2 else "baixa")
    prioritaria = " prioritaria" if vezes >= 3 else ""
    questoes = [str(q) for q in item.get("questoes", [])]
    ids_html = ""
    if questoes:
        limpos = [q.split("(")[0].strip() for q in questoes]
        ids_html = (
            '<details class="ids-linha"><summary>IDs</summary>'
            f'<small>{", ".join(esc(q) for q in limpos)}</small></details>'
        )
    return (
        f'<li class="incidencias-item{prioritaria}"><span class="vezes vezes-{classe}">{vezes}x</span>'
        f'<span class="inc-texto">{_negrito(item.get("texto", ""))}{ids_html}</span></li>'
    )


def _incidencias_html(incidencias: list[dict[str, Any]]) -> str:
    """Mostra no máximo 5 incidências (as maiores); o resto vai numa cauda recolhida.

    O cartão precisa continuar curto mesmo depois de dezenas de questões.
    Nenhuma informação é perdida: a cauda traz todas as demais e o texto integral
    está em questoes.jsonl.
    """
    validas = [i for i in incidencias if isinstance(i, dict)]
    if not validas:
        return '<p class="vazio">Nenhuma incidência registrada ainda.</p>'
    ordenadas = sorted(validas, key=lambda i: int(i.get("vezes", 0)), reverse=True)
    principais, cauda = ordenadas[:5], ordenadas[5:]
    html = f'<ul class="incidencias">{"".join(_inc_linha(i) for i in principais)}</ul>'
    if cauda:
        linhas = "".join(_inc_linha(i) for i in cauda)
        html += (
            f'<details class="cauda"><summary>Ver mais {len(cauda)} ponto(s) '
            f'de menor incidência</summary><ul class="incidencias">{linhas}</ul></details>'
        )

    return html


def _lista_marcada(itens: list[Any], vazio: str) -> str:
    """Lista que marca somente erros conhecidos, com checkbox Refazer."""
    if not itens:
        return f'<p class="vazio">{esc(vazio)}</p>'
    linhas = []
    for item in itens:
        texto = str(item)
        is_erro = " — ERRO (" in texto
        classe = ' class="questao-erro"' if is_erro else ""
        refiz = ''
        if is_erro:
            refiz = f' <label class="refiz"><input type="checkbox" aria-label="Marcar como refeito"> Refazer</label>'
        linhas.append(f"<li{classe}>{_negrito(texto)}{refiz}</li>")
    return "<ul>" + "".join(linhas) + "</ul>"


def _lista_com_cauda(
    itens: list[Any], vazio: str, limite: int, rotulo: str
) -> str:
    """Lista curta + details com o excedente, sem esconder dados atrás de aviso."""
    if not itens:
        return f'<p class="vazio">{esc(vazio)}</p>'
    html = "<ul>" + "".join(f"<li>{_negrito(i)}</li>" for i in itens[:limite]) + "</ul>"
    resto = itens[limite:]
    if resto:
        linhas = "".join(f"<li>{_negrito(i)}</li>" for i in resto)
        html += (
            f'<details class="cauda"><summary>Ver mais {len(resto)} {rotulo}</summary>'
            f'<ul class="incidencias">{linhas}</ul></details>'
        )
    return html


def _bloco_html(titulo: str, conteudo: str, manter: bool, bloco_id: str = "") -> str:
    """Renderiza uma seção navegável, mantendo questões/fontes/pegadinhas dobradas."""
    id_attr = f' id="{esc(bloco_id)}"' if bloco_id else ""
    if titulo in {"Questões", "Fontes", "Pegadinhas"}:
        total = conteudo.count("<li")
        if titulo == "Questões":
            rotulo = "questão(ões)"
        elif titulo == "Fontes":
            rotulo = "fonte(s)"
        else:
            rotulo = "pegadinha(s)"
        contador = f"{total} {rotulo} · ver mais" if total else f"{total} {rotulo}"
        return (
            f'<details class="bloco bloco-dobra"{id_attr}>'
            f'<summary>{esc(titulo)} · <span class="conta">{contador}</span>'
            '</summary>'
            f'<div class="dobra-conteudo">{conteudo}</div></details>'
        )
    classe = " keep" if manter else ""
    extra = " como-decorar" if titulo == "Como decorar" else (" onde-caiu" if titulo.startswith("Onde já caiu") else "")
    return f'<section class="bloco{classe}{extra}"{id_attr}><h5>{esc(titulo)}</h5>{conteudo}</section>'


def _cartao(node: dict[str, Any], bruto: list[dict[str, Any]]) -> str:
    # Verificar se o tópico tem conteúdo real
    tem_decore = bool(node.get("decore") and any(node["decore"].get(k) for k in ("chave", "truque", "erro")))
    tem_explicacao = bool(node.get("explicacao") and any(str(p).strip() for p in node["explicacao"]))
    tem_materia = bool(node.get("materia"))
    eh_f2 = node.get("formato") == 2
    tem_incidencias = bool(node.get("incidencias") and any(isinstance(i, dict) and i.get("vezes", 0) > 0 for i in node["incidencias"]))
    tem_questoes = bool(_registros_do_assunto(node, bruto))
    tem_fora_resumo = bool(node.get("fora_do_resumo"))
    tem_fontes = bool(node.get("fontes"))
    tem_pegadinhas = bool(node.get("pegadinhas"))
    tem_nota = bool(node.get("notas") or node.get("nota"))

    if eh_f2:
        tem_decore = False

    if not (tem_decore or tem_explicacao or tem_materia or tem_incidencias or tem_questoes or tem_fora_resumo or tem_fontes or tem_pegadinhas or tem_nota):
        return '<div class="cartao-vazio">Nenhum conteúdo registrado para este assunto ainda. não mapeado; nada foi inventado.</div>'

    prefixo = re.sub(r"[^A-Za-z0-9_-]+", "-", str(node.get("id") or "assunto")).strip("-")
    decore = node.get("decore")
    if isinstance(decore, dict) and decore:
        linhas = "".join(
            f'<div><span>{esc(rotulo)}</span><b>{esc(decore[chave])}</b></div>'
            for rotulo, chave in (
                ("CHAVE", "chave"), ("TRUQUE", "truque"), ("ERRO CLÁSSICO", "erro")
            )
            if decore.get(chave)
        )
    else:
        linhas = ""
    conteudo_decore = (
        f'<div class="decore keep">{linhas}</div>'
        if linhas else '<p class="vazio">Nenhum lembrete de memorização cadastrado.</p>'
    )

    # --- Memory grid (estudo ativo) ---
    if str(node.get("id") or "") == "CC-2.1":
        # Roteiro editorial aprovado nas capturas: quatro âncoras do Art. 37/38.
        mem_cards = [
            '<article class="memory-card featured"><div class="memory-top"><span class="memory-ref">Art. 37, caput · princípios</span><span class="memory-index">01 / BASE</span></div><h3>LIMPE</h3><p>Os cinco princípios expressos que abrem o artigo.</p><div class="chips"><span>Legalidade</span><span>Impessoalidade</span><span>Moralidade</span><span>Publicidade</span><span>Eficiência</span></div></article>',
            '<article class="memory-card"><div class="memory-top"><span class="memory-ref">Art. 37, §4º · improbidade</span><span class="memory-index">02 / SPIR</span></div><h3>Sanções em quatro verbos</h3><p><b>S</b>uspensão dos direitos políticos · <b>P</b>erda da função · <b>I</b>ndisponibilidade dos bens · <b>R</b>essarcimento ao erário.</p><p class="micro">Atenção: suspensão dos direitos políticos; não "perda".</p></article>',
            '<article class="memory-card"><div class="memory-top"><span class="memory-ref">Art. 38 · mandato eletivo</span><span class="memory-index">03 / SITUAÇÃO</span></div><h3>Vereador: olhe a compatibilidade</h3><p>Com horários compatíveis, mantém vantagens do cargo sem prejuízo do mandato. Sem compatibilidade, afasta-se e opta pela remuneração.</p><p class="micro">Prefeito e mandato federal/estadual/distrital têm regras próprias de afastamento.</p></article>',
            '<article class="memory-card"><div class="memory-top"><span class="memory-ref">Art. 37, XVI, "b" · EC 138/2025</span><span class="memory-index">04 / EXCEÇÃO</span></div><h3>Professor + outro cargo</h3><p>Um cargo de professor pode ser acumulado com outro de <b>qualquer natureza</b>, desde que haja compatibilidade de horários e respeito ao teto.</p><p class="micro">É uma exceção à regra geral de inacumulabilidade.</p></article>',
        ]
        quick_rules_html = '<div class="quick-rules"><strong>Outras âncoras</strong><p><b>XIX</b> lei específica: cria autarquia, autoriza as demais entidades · <b>I</b> brasileiros e estrangeiros, na forma da lei · <b>XII</b> teto do Legislativo/Judiciário não supera o Executivo · <b>XIII–XIV</b> sem equiparação e sem acumular acréscimos · <b>§13–§14</b> readaptação / ruptura do vínculo · <b>§1º</b> sem promoção pessoal.</p></div>'
        memoria_html = '<div class="study-board"><div class="study-board-head"><strong>Art. 37 e 38 — mapa mental curto</strong><span>4 âncoras de revisão</span></div><div class="memory-grid">' + "".join(mem_cards) + '</div>' + quick_rules_html + '</div>'
    elif tem_decore:
        # Demais assuntos: as âncoras vêm do próprio bloco decore do mapa.json.
        chave = str(decore.get("chave") or "")
        truque = str(decore.get("truque") or "")
        erro = str(decore.get("erro") or "")
        mem_cards = []
        if chave:
            mem_cards.append(
                '<article class="memory-card featured"><div class="memory-top"><span class="memory-ref">Conceito-chave</span><span class="memory-index">01 / CHAVE</span></div>'
                f'<h3>{esc(chave)}</h3></article>'
            )
        if truque:
            mem_cards.append(
                '<article class="memory-card"><div class="memory-top"><span class="memory-ref">Regra para decorar</span><span class="memory-index">02 / TRUQUE</span></div>'
                f'<h3>O que lembrar</h3><p>{esc(truque[:240])}</p></article>'
            )
        if erro:
            mem_cards.append(
                '<article class="memory-card"><div class="memory-top"><span class="memory-ref">Erro clássico</span><span class="memory-index">03 / PEGADINHA</span></div>'
                f'<h3>Onde a banca engana</h3><p>{esc(erro[:240])}</p></article>'
            )
        memoria_html = (
            '<div class="study-board"><div class="study-board-head"><strong>Mapa mental — âncoras do assunto</strong>'
            f'<span>{len(mem_cards)} âncoras de revisão</span></div><div class="memory-grid">'
            + "".join(mem_cards) + '</div></div>'
        )
    else:
        memoria_html = ''

    mapas = node.get("mapas")
    if not isinstance(mapas, list) or not mapas:
        mapas = [node.get("mapa")] if node.get("mapa") else []
    if mapas:
        estilo = (
            "<style>.mm{text-align:center}.mm-centro{display:inline-block;padding:12px 22px;border:3px solid currentColor;border-radius:99px;font-weight:800}"
            ".mm-tronco{width:3px;height:22px;background:currentColor;margin:auto;opacity:.4}"
            ".mm-ramos{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:12px;border-top:3px solid rgba(128,128,128,.4);padding-top:14px;text-align:left}"
            ".mm-ramo{border:1px solid rgba(128,128,128,.4);border-top:5px solid #2f7d5b;border-radius:10px;padding:10px 12px}"
            ".mm-ramo.alerta{border-top-color:#c0392b}.mm-ramo h4{margin:0 0 6px}.mm-ramo ul,.mm-ramo ol{margin:0;padding-left:18px}</style>"
        )
        pedacos = []
        for indice, mapa in enumerate(mapas, 1):
            if not isinstance(mapa, dict):
                continue
            ramos = ""
            for r in mapa.get("ramos", []):
                tag = "ol" if r.get("ordem") else "ul"
                itens = "".join(f"<li>{esc(i)}</li>" for i in r.get("itens", []))
                alerta = " alerta" if r.get("alerta") else ""
                ramos += f'<div class="mm-ramo{alerta}"><h4>{esc(r.get("titulo", ""))}</h4><{tag}>{itens}</{tag}></div>'
            titulo = str(mapa.get("titulo") or "").strip()
            rotulo = (
                f"Mapa mental: {esc(titulo)}" if titulo
                else ("Mapa mental" if len(mapas) == 1 else f"Mapa mental {indice}")
            )
            pedacos.append(
                f'<div class="study-board">{estilo if indice == 1 else ""}'
                f'<div class="study-board-head"><strong>{rotulo}</strong></div>'
                f'<div class="mm"><div class="mm-centro">{esc(mapa.get("centro", ""))}</div><div class="mm-tronco"></div>'
                f'<div class="mm-ramos">{ramos}</div></div></div>'
            )
        memoria_html = "".join(pedacos)

    meu_erro = node.get("meu_erro")
    erro_board_html = ""
    if meu_erro:
        linhas_erro = "".join(
            f"<p><b>{rotulo}:</b> {esc(meu_erro.get(k, ''))}</p>"
            for rotulo, k in (("Marquei", "marquei"), ("Por que está errado", "por_que"),
                              ("Certa", "certa"), ("Para não cair de novo", "como_nao_cair"))
        )
        erro_board_html = (
            '<div class="study-board"><div class="study-board-head"><strong>Seu último erro</strong>'
            f'<span>{esc(meu_erro.get("questao", ""))}</span></div>{linhas_erro}</div>'
        )
        if not eh_f2:
            memoria_html = erro_board_html + memoria_html

    # --- Incidence dashboard with filters ---
    inc_dashboard = ""
    if tem_incidencias:
        all_inc = sorted(
            [i for i in node.get("incidencias", []) if isinstance(i, dict)],
            key=lambda i: int(i.get("vezes", 0)),
            reverse=True,
        )
        # Dashboard stats — derivados dos dados (nada de faixa fixa sem padrão)
        freq3mais = sum(1 for i in all_inc if int(i.get("vezes", 0)) >= 3)
        freq2 = sum(1 for i in all_inc if int(i.get("vezes", 0)) == 2)
        freq1 = sum(1 for i in all_inc if int(i.get("vezes", 0)) == 1)
        maior_vezes = int(all_inc[0].get("vezes", 0)) if all_inc else 0
        qtd_maior = sum(1 for i in all_inc if int(i.get("vezes", 0)) == maior_vezes)
        total_inc = len(all_inc)

        dashboard = (
            '<div class="inc-overview">'
            f'<div class="inc-stat"><b>{maior_vezes}×</b><span>incidência mais alta · {qtd_maior} padrão(ões)</span></div>'
            f'<div class="inc-stat"><b>{freq3mais}</b><span>padrões com 3× ou mais</span></div>'
            f'<div class="inc-stat"><b>{freq2}</b><span>padrões apareceram 2 vezes</span></div>'
            f'<div class="inc-stat"><b>{freq1}</b><span>padrões apareceram 1 vez</span></div>'
            '</div>'
        )
        # Filter buttons
        filtros = f'<div class="inc-tools"><div class="filters" role="group" aria-label="Filtrar padrões por frequência"><button class="active" data-filter="all">Todos <span id="all-count-{prefixo}">{total_inc}</span></button><button data-filter="3">3+ vezes</button><button data-filter="2">2 vezes</button><button data-filter="1">1 vez</button></div><span class="sort-note">Ordenado da maior para a menor recorrência</span></div>'
        # Incidence list
        def _inc_linha_prototipo(item: dict[str, Any]) -> str:
            vezes = int(item.get("vezes", 0))
            ids = [str(q) for q in item.get("questoes", [])]
            limpos = [q.split("(")[0].strip() for q in ids]
            ids_html = ""
            if limpos:
                ids_html = '<details class="ids-linha"><summary>IDs</summary><small>' + ", ".join(esc(q) for q in limpos) + '</small></details>'
            freq_class = "freq-alta" if vezes >= 3 else ("freq-media" if vezes == 2 else "")
            titulo_padrao = str(item.get("titulo", "")).strip()
            titulo_html = f'<h4 class="inc-title">{esc(titulo_padrao)}</h4>' if titulo_padrao else ""
            return f'<article class="inc-card" data-vezes="{vezes}"><div class="freq-badge {freq_class}">{vezes}×</div><div class="inc-body">{titulo_html}<p class="inc-text">{_negrito(item.get("texto", ""))}</p><div class="inc-meta"><span class="inc-meta-label">Questões</span>' + (ids_html or '<span class="qid">IDs não informados</span>') + '</div></div></article>'
        ordenadas = all_inc
        lista_html = "".join(_inc_linha_prototipo(i) for i in ordenadas)
        inc_dashboard = f'{dashboard}{filtros}<div class="inc-list" id="inc-list-{prefixo}">{lista_html}</div><p class="source-note">Os números e IDs abaixo vêm das incidências registradas para {esc(node.get("id", "este assunto"))}; não são estimativas de provas futuras.</p>'
    else:
        inc_dashboard = '<p class="vazio">Nenhuma incidência registrada ainda.</p>'

    # --- Recall quiz (deck tipo Anki: vários cards, rolagem lateral entre eles) ---
    recall_html = ""
    cartas = node.get("perguntas")
    if not (isinstance(cartas, list) and cartas):
        unica = node.get("pergunta")
        cartas = [unica] if isinstance(unica, dict) and unica.get("pergunta") else []
    cartas = [c for c in cartas if isinstance(c, dict) and c.get("pergunta") and c.get("resposta")]
    if cartas:
        artigos = "".join(
            '<article class="recall recall-card">'
            f'<div class="recall-question">{esc(c.get("pergunta", ""))}</div>'
            f'<div class="recall-answer">{esc(c.get("resposta", ""))}</div></article>'
            for c in cartas
        )
        navegacao_deck = ""
        if len(cartas) > 1:
            navegacao_deck = (
                '<div class="recall-nav">'
                '<button type="button" class="deck-btn deck-prev" aria-label="Card anterior">Anterior</button>'
                '<button type="button" class="deck-btn deck-reveal" aria-expanded="false">Revelar resposta</button>'
                '<button type="button" class="deck-btn primario deck-next" aria-label="Próximo card">Próxima</button>'
                '</div>'
            )
        else:
            navegacao_deck = (
                '<div class="recall-nav">'
                '<button type="button" class="deck-btn deck-reveal unico" aria-expanded="false">Revelar resposta</button>'
                '</div>'
            )
        recall_html = (
            f'<div class="recall-deck" id="recall-{prefixo}">'
            '<div class="recall-deck-head"><span class="recall-label">Teste rápido · sem olhar</span>'
            f'<span class="recall-count" aria-live="polite">1 / {len(cartas)}</span></div>'
            f'<div class="recall-viewport" tabindex="0" aria-label="Cards do teste rápido — role ou use as setas do teclado">{artigos}</div>'
            f'{navegacao_deck}</div>'
        )
    elif tem_decore:
        # O teste recupera o conceito-âncora, curto; a resposta só aparece ao revelar.
        resposta = (
            str(decore.get("chave") or "").strip()
            or str(decore.get("truque") or "").strip()
            or str(decore.get("erro") or "").strip()
        )
        if resposta:
            recall_html = (
                f'<div class="recall" id="recall-{prefixo}"><div>'
                '<div class="recall-label">Teste de lembrança · sem olhar</div>'
                '<div class="recall-question">O que você precisa lembrar deste assunto?</div>'
                f'<div class="recall-answer">{esc(resposta)}</div></div>'
                '<button class="reveal" type="button" aria-expanded="false">Revelar resposta</button></div>'
            )
    elif tem_explicacao:
        primeiro = next((p for p in (node.get("explicacao") or []) if str(p).strip()), "")
        if primeiro:
            recall_html = (
                f'<div class="recall" id="recall-{prefixo}"><div>'
                '<div class="recall-label">Teste de lembrança · sem olhar</div>'
                '<div class="recall-question">Qual é a ideia central deste assunto?</div>'
                f'<div class="recall-answer">{esc(primeiro)}</div></div>'
                '<button class="reveal" type="button" aria-expanded="false">Revelar resposta</button></div>'
            )

    # --- Lesson outline ---
    explicacao = [p for p in (node.get("explicacao") or []) if str(p).strip()]
    # O CC-2.1 tem o roteiro editorial aprovado nas capturas. Os demais assuntos
    # recebem um roteiro automático a partir dos parágrafos realmente cadastrados.
    if str(node.get("id") or "") == "CC-2.1":
        study_groups = [
            {'title':'Princípios expressos e implícitos','ref':'Art. 37, caput','paragraphs':[0]},
            {'title':'Concurso, acesso e organização dos cargos','ref':'Art. 37, incisos II, III, V e XI','paragraphs':[7,8]},
            {'title':'Servidor em mandato eletivo','ref':'Art. 38','paragraphs':[1]},
            {'title':'Entidades da administração indireta','ref':'Art. 37, XIX · SV 37 do STF','paragraphs':[2]},
            {'title':'Acumulação de cargos e exceções','ref':'Art. 37, XVI e XVII · EC 138/2025','paragraphs':[3,6,9]},
            {'title':'Teto, remuneração, publicidade e vínculo','ref':'Art. 37, incisos XII–XIV · §§ 1º e 14','paragraphs':[4,5]},
            {'title':'Improbidade e readaptação','ref':'Art. 37, § 4º e § 13','paragraphs':[10,11,12,13]}
        ]
    else:
        study_groups = []
        for inicio in range(0, len(explicacao), 2):
            fim = min(inicio + 2, len(explicacao))
            titulo_auto = _titulo_trecho(explicacao[inicio])
            study_groups.append({
                "title": titulo_auto or "Trecho",
                "ref": f"Trecho {inicio // 2 + 1:02d}",
                "paragraphs": list(range(inicio, fim)),
            })
    outline = f"<nav class='lesson-outline' id='lesson-outline-{prefixo}' aria-label='Roteiro de estudo'>"
    outline += "".join(f'<a href="#lesson-{prefixo}-{str(i+1).zfill(2)}"><span class="outline-n">{str(i+1).zfill(2)}</span><span>{esc(g["title"])}</span></a>' for i, g in enumerate(study_groups))
    outline += "</nav>"
    lesson_list = f"<div class='lesson-list' id='lesson-list-{prefixo}'>"
    for i, g in enumerate(study_groups):
        paragrafos = "".join(
            f'<p>{_negrito(explicacao[ix])}</p>' for ix in g["paragraphs"] if ix < len(explicacao)
        )
        lesson_list += (
            f'<article class="lesson-card" id="lesson-{prefixo}-{str(i+1).zfill(2)}">'
            '<div class="lesson-card-head">'
            f'<span class="lesson-number">{str(i+1).zfill(2)}</span><div>'
            f'<div class="lesson-ref">{esc(g["ref"])}</div><h3>{esc(g["title"])}</h3>'
            '</div></div>'
            f'<div class="lesson-copy">{paragrafos}</div></article>'
        )
    lesson_list += "</div>"

    # --- Seções do protótipo: uma pergunta por vista ---
    # Matéria: roteiro + cards agrupados. A leitura linear em sequência fica
    # escondida, mas usa exatamente o mesmo card do padrão novo.
    if explicacao:
        materia_corpo = (
            '<div class="lesson-layout">'
            f'{outline}{lesson_list}'
            '</div>'
        )
        sequencia = []
        for i, paragrafo in enumerate(explicacao):
            titulo_seq = _titulo_trecho(paragrafo)
            sequencia.append(
                f'<article class="lesson-card" id="seq-{prefixo}-{str(i+1).zfill(2)}">'
                '<div class="lesson-card-head">'
                f'<span class="lesson-number">{str(i+1).zfill(2)}</span><div>'
                f'<div class="lesson-ref">Trecho {str(i+1).zfill(2)}</div>'
                f'<h3>{esc(titulo_seq)}</h3></div></div>'
                f'<div class="lesson-copy"><p>{_negrito(paragrafo)}</p></div></article>'
            )
        materia_corpo += (
            f'<details class="cauda"><summary>Ver os {len(explicacao)} trechos em sequência</summary>'
            f'<div class="lesson-list lesson-list-sequencia">{"".join(sequencia)}</div></details>'
        )
    else:
        materia_corpo = '<p class="vazio">Sem explicações cadastradas para este assunto.</p>'

    blocos = _materia_ordenada(node)
    if blocos:
        def _bloco_materia(i: int, b: dict[str, Any], peso: int = 0) -> str:
            selo = ""
            if peso > 1:
                classe = "freq-alta" if peso >= 3 else "freq-media"
                selo = (
                    f'<span class="freq-badge {classe}" '
                    f'title="Incidência mais alta ligada a este bloco">{peso}×</span>'
                )
            return (
                '<article class="lesson-card"><div class="lesson-card-head">'
                f'<span class="lesson-number">{i:02d}</span><div><h3>{esc(b.get("titulo", ""))}</h3></div>{selo}</div>'
                '<div class="lesson-copy">' + "".join(
                    f'<p><b>{rotulo}:</b> {_negrito(b.get(k, ""))}</p>'
                    for rotulo, k in (("Regra", "regra"), ("Por quê", "porque"),
                                      ("Exemplo", "exemplo"), ("Cai assim", "cai_assim"))
                ) + '</div></article>'
            )

        visiveis = blocos[:4]
        excedente = blocos[4:]
        materia_corpo = "<div class='lesson-list'>" + "".join(
            _bloco_materia(i, b, peso) for i, (b, peso) in enumerate(visiveis, 1)
        ) + "</div>"
        if excedente:
            materia_corpo += (
                f'<details class="cauda"><summary>Ver mais {len(excedente)} bloco(s)...</summary>'
                '<div class="lesson-list">' + "".join(
                    _bloco_materia(i, b, peso) for i, (b, peso) in enumerate(excedente, 5)
                ) + '</div></details>'
            )
    if eh_f2 and recall_html:
        materia_corpo += recall_html

    questoes_registros = _registros_do_assunto(node, bruto)
    questoes_corpo = _lista_marcada(questoes_registros, "Nenhuma questão colada ainda.")
    pegadinhas = [str(p) for p in (node.get("pegadinhas") or []) if str(p).strip()]
    pegadinhas_visiveis = pegadinhas[:4]
    pegadinhas_excedente = pegadinhas[4:]
    pegadinhas_corpo = _lista_marcada(pegadinhas_visiveis, "Nenhuma pegadinha registrada ainda.")
    if pegadinhas_excedente:
        pegadinhas_corpo += (
            f'<details class="cauda"><summary>Ver mais {len(pegadinhas_excedente)} pegadinha(s)...</summary>'
            f'<div class="dobra-conteudo">{_lista_marcada(pegadinhas_excedente, "")}</div></details>'
        )
    fontes = [str(f) for f in (node.get("fontes") or []) if str(f).strip()]
    fontes_corpo = _lista_marcada(fontes, "Nenhuma fonte registrada ainda.")

    secao_padrao = "materia" if eh_f2 else "decore"

    def _secao(chave: str, rotulo: str, eyebrow: str, titulo: str, intro: str, corpo: str, extra: str = "") -> str:
        inicial = "" if chave == secao_padrao else " hidden"
        return (
            f'<section class="view-section" id="sec-{chave}-{prefixo}" '
            f'data-view-section="{chave}" aria-label="{esc(rotulo)}"{extra}{inicial}>'
            '<div class="section-head">'
            f'<p class="eyebrow">{esc(eyebrow)}</p>'
            f'<h3>{esc(titulo)}</h3>'
            f'<p>{esc(intro)}</p></div>{corpo}</section>'
        )

    sec_materia = _secao(
        "materia", "Matéria do tópico", f"CONTEÚDO DO {node.get('id', 'ASSUNTO')} · O QUE ESTUDAR",
        "A matéria vem primeiro",
        "Este roteiro agrupa os trechos explicativos já cadastrados em blocos de estudo. O conteúdo abaixo está visível — não escondido atrás de um resumo ou de “ver mais”.",
        '<div class="notice notice-blue"><span class="notice-icon">i</span><div><strong>Rastreabilidade do conteúdo atual.</strong> Cada trecho vem das questões já mapeadas; não há teoria inventada para preencher o roteiro.</div></div>'
        + materia_corpo,
    )

    if eh_f2:
        sec_decore = ""
    else:
        sec_decore = _secao(
            "decore", "Como decorar", "COMO DECORAR · EM BLOCOS",
            "Entenda a regra. Depois, memorize.",
            "Veja o mapa, feche os olhos e reconstrua os ramos. Depois responda à pergunta antes de revelar.",
            (memoria_html or '<p class="vazio">Sem material de memorização cadastrado.</p>')
            + recall_html,
        )

    sec_questoes = _secao(
        "questoes", "Questões", "PRÁTICA · O QUE A BANCA COBROU",
        "As questões que sustentam o mapa",
        "Cada linha é uma questão efetivamente mapeada. Aqui aparece a referência curta de cada uma.",
        (erro_board_html if eh_f2 else "")
        + f'<details class="bloco bloco-dobra" open><summary>Questões · <span class="conta">{len(questoes_registros)} questões</span></summary>'
        f'<div class="dobra-conteudo">{questoes_corpo}</div></details>',
    )

    sec_pegadinhas = _secao(
        "pegadinhas", "Pegadinhas", "PRÁTICA · ONDE O ENUNCIADO ENGANE",
        "As armadilhas repetidas",
        "A pegadinha é o que a banca usa para confundir quem decorou sem entender. Ela entra no cartão porque apareceu numa resolução.",
        f'<details class="bloco bloco-dobra" open><summary>Pegadinhas · <span class="conta">{len(pegadinhas)} pegadinhas</span></summary>'
        f'<div class="dobra-conteudo">{pegadinhas_corpo}</div></details>',
    )

    sec_incidencias = _secao(
        "incidencias", "Incidências", "ONDE JÁ CAIU · EVIDÊNCIA ORGANIZADA",
        "Quais padrões se repetem?",
        "Frequência primeiro; em seguida, o enunciado do padrão e os IDs que sustentam a contagem. Assim dá para comparar recorrência sem perder a origem.",
        inc_dashboard,
    )

    sec_fontes = _secao(
        "fontes", "Fontes", "INVESTIGAÇÃO · LASTRO DAS RESOLUÇÕES",
        "De onde veio cada afirmação",
        "A fonte entra no cartão porque a resolução da questão a citou. Nada foi deduzido de memória.",
        f'<details class="bloco bloco-dobra" open><summary>Fontes · <span class="conta">{len(fontes)} fontes</span></summary>'
        f'<div class="dobra-conteudo">{fontes_corpo}</div></details>',
    )

    if eh_f2:
        secoes = (sec_materia, sec_questoes, sec_pegadinhas, sec_incidencias, sec_fontes)
        rotulos = (
            ("Matéria", "materia"), ("Questões", "questoes"), ("Pegadinhas", "pegadinhas"),
            ("Onde já caiu", "incidencias"), ("Fontes", "fontes"),
        )
    else:
        secoes = (sec_materia, sec_decore, sec_questoes, sec_pegadinhas, sec_incidencias, sec_fontes)
        rotulos = (
            ("Matéria", "materia"), ("Como decorar", "decore"), ("Questões", "questoes"),
            ("Pegadinhas", "pegadinhas"), ("Onde já caiu", "incidencias"), ("Fontes", "fontes"),
        )
    navegacao = '<nav class="topic-nav" aria-label="Seções deste assunto">' + "".join(
        f'<button type="button" class="topic-section-link" data-section-target="sec-{chave}-{prefixo}">{esc(rotulo)}</button>'
        for rotulo, chave in rotulos
    ) + "</nav>"

    titulo_no = str(node.get("titulo") or node.get("id") or "Assunto")
    titulo_hero = {
        "CC-2.1": "Administração Pública e regras do servidor",
        "CE-1.1": "Aspectos gerais da redação oficial",
        "CE-2.1": "Gestão, classificação e avaliação de documentos",
    }.get(str(node.get("id") or ""), titulo_no)
    codigo_no = str(node.get("id") or "ASSUNTO")
    questoes_n, erros_n = _contagens_assunto(node, bruto)
    maior_valor = int(_max_incidencia(node) or 0)
    total_padroes = len(node.get("incidencias") or [])
    if codigo_no.startswith("CC-2"):
        kicker = "CONSTITUIÇÃO FEDERAL"
        descricao = (
            "CF/88 — Título III, Cap. VII; Título VIII, Caps. III e IV. "
            "O conteúdo continua vindo das questões já mapeadas."
        )
    else:
        kicker = "MAPA DE INCIDÊNCIA · EDITAL 001/2026"
        descricao = "O conteúdo deste assunto continua vindo das questões já mapeadas. Nada foi acrescentado de memória."
    hero = (
        '<div class="topic-hero"><div class="hero-top">'
        f'<span class="hero-code">{esc(codigo_no)}</span>'
        f'<span class="hero-kicker">{esc(kicker)}</span></div>'
        f'<h2>{esc(titulo_hero)}</h2>'
        f'<p class="hero-desc">{esc(descricao)}</p>'
        '<div class="hero-stats">'
        f'<span class="hero-stat"><b>{questoes_n}</b> questões registradas</span>'
        f'<span class="hero-stat"><b>{erros_n}</b> erros</span>'
        f'<span class="hero-stat destaque"><b>{maior_valor}×</b> incidência mais alta</span>'
        f'<span class="hero-stat"><b>{total_padroes}</b> padrões observados</span>'
        '</div></div>'
    )
    modos = (
        '<div class="topic-mode" role="group" aria-label="Modo de estudo">'
        '<button type="button" class="mode-tab ativo" data-mode="estudar">1 · Estudar tópico</button>'
        '<button type="button" class="mode-tab" data-mode="incidencias">2 · Analisar incidências</button>'
        '</div>'
    )

    nota = node.get("notas") or node.get("nota")
    nota_html = f'<p class="nota"><strong>Edital:</strong> {_negrito(nota)}</p>' if nota else ""

    wizard_html = (
        '<div class="wizard-nav">'
        '<button type="button" class="wizard-btn wizard-prev">Voltar</button>'
        '<span class="wizard-status" aria-live="polite"></span>'
        '<button type="button" class="wizard-btn wizard-next primario">Continuar</button>'
        '</div>'
    )
    return (
        '<div class="cartao">'
        f'{hero}{modos}{navegacao}{"".join(secoes)}{wizard_html}{nota_html}'
        '</div>'
    )


def _topico(
    node: dict[str, Any], peso: int = 1, bruto: list[dict[str, Any]] | None = None, tid: int = 0
) -> str:
    numero = _numero(node)
    titulo = node.get("titulo", "")
    status = node["status"]
    vezes = _max_incidencia(node)
    score = vezes * int(peso)
    busca = f"{numero} {titulo}".lower()
    freq = ""
    if vezes:
        classe = "alta" if vezes >= 3 else ("media" if vezes == 2 else "baixa")
        freq = f'<span class="freq freq-{classe}">{vezes}x</span>'
        freq += f'<span class="score" title="incidência × peso da disciplina">P{score}</span>'
    extra = ""
    questoes_count, erros_count = _contagens_assunto(node, bruto or [])
    if questoes_count or erros_count:
        extra = f'<span class="conta">{questoes_count} q · {erros_count} e</span>'
    cobertura = min(questoes_count, 3)
    assunto_id = esc(node.get("id") or f"t{tid}")
    return (
        f'<details class="topico" data-status="{esc(status)}" data-inc="{vezes}" '
        f'data-score="{score}" data-erros="{erros_count}" data-questoes="{questoes_count}" '
        f'data-busca="{esc(busca)}" data-tid="t{tid}" data-assunto="{assunto_id}">'
        f'<summary><span class="num cobertura-{cobertura}">{esc(numero)}</span>'
        f'<span class="titulo">{esc(titulo)}</span>{freq}'
        f'<span class="ponto ponto-{esc(status)}" title="{esc(STATUS_LABEL.get(status, status))}"></span>'
        f'{extra}</summary>{_cartao(node, bruto or [])}</details>'
    )


def _grupo(
    node: dict[str, Any], peso: int = 1, bruto: list[dict[str, Any]] | None = None, tid_counter: list[int] | None = None
) -> str:
    filhos = _filhos(node)
    if tid_counter is None:
        tid_counter = [0]
    if not filhos:
        tid = tid_counter[0]
        tid_counter[0] += 1
        return _topico(node, peso, bruto, tid)
    itens = []
    for filho in filhos:
        if _filhos(filho):
            itens.append(_grupo(filho, peso, bruto, tid_counter))
        else:
            tid = tid_counter[0]
            tid_counter[0] += 1
            itens.append(_topico(filho, peso, bruto, tid))
    return (
        f'<div class="grupo" data-status="{esc(node["status"])}">'
        f'<div class="grupo-head"><span class="num">{esc(_numero(node))}</span>'
        f'<h4>{esc(node.get("titulo", ""))}</h4>'
        f'<span class="conta">{len(filhos)} assuntos</span></div>'
        f'<div class="topicos">{"".join(itens)}</div></div>'
    )


def _disciplina(
    dados: dict[str, Any], disc_id: str, bruto: list[dict[str, Any]] | None = None
) -> str:
    disc = next(d for d in dados["disciplinas"] if d["id"] == disc_id)
    raiz = dados["arvore"][disc_id]
    raiz.setdefault("id", disc_id)
    raiz.setdefault("numero", "" if disc_id == "CE" else disc_id.split("-")[-1])
    _normalizar(raiz)
    folhas = _folhas(raiz)
    feitos, total = _progresso(folhas, bruto)
    pct = round(100 * feitos / total) if total else 0
    peso = int(disc["peso"])
    tid_counter = [0]
    corpo_parts = []
    for f in _filhos(raiz):
        if _filhos(f):
            corpo_parts.append(_grupo(f, peso, bruto, tid_counter))
        else:
            tid = tid_counter[0]
            tid_counter[0] += 1
            corpo_parts.append(_topico(f, peso, bruto, tid))
    corpo = "".join(corpo_parts)
    return (
        f'<details class="disciplina" id="disc-{esc(disc_id)}" '
        f'style="--accent:{CORES[disc_id][0]};--soft:{CORES[disc_id][1]}">'
        '<summary class="disc-head">'
        f'<span class="disc-num">{esc(disc_id.split("-")[-1])}</span>'
        '<span class="disc-info">'
        f'<h3>{esc(disc["nome"])}</h3>'
        f'<span class="disc-meta">{disc["questoes"]} questões · peso {disc["peso"]} · '
        f'mín {disc["minimo"]:.1f} / máx {disc["maximo"]:.1f} pts</span></span>'
        f'<span class="donut" style="--p:{pct}%" title="{feitos} de {total} com mapeamento iniciado">'
        f'<span>{feitos}/{total}</span></span></summary>'
        f'<div class="grupos">{corpo}</div></details>'
    )


def _nav_no(
    node: dict[str, Any], bruto: list[dict[str, Any]], peso: int, raiz: bool = False
) -> str:
    filhos = _filhos(node)
    ident = str(node.get("id", ""))
    titulo = str(node.get("titulo", "Sem título"))
    if filhos:
        folhas = _folhas(node)
        feitos, total = _progresso(folhas, bruto)
        filhos_html = "".join(_nav_no(filho, bruto, peso) for filho in filhos)
        classe = "tree-branch tree-group" if raiz else "tree-branch"
        # Grupos (CE-1, CE-2...) viram uma lista vertical; assuntos viram grade.
        lista_grupos = any(_filhos(filho) for filho in filhos)
        classe_filhos = "tree-children tree-children-grupos" if lista_grupos else "tree-children"
        return (
            f'<details class="{classe}" data-tree-branch data-tree-group="{esc(ident)}">'
            f'<summary><span class="group-code">{esc(ident)}</span>'
            f'<span class="group-title">{esc(titulo)}</span>'
            f'<span class="group-meta"><span class="group-count">{total} assuntos</span>'
            f'<span class="group-progress">{feitos}/{total}</span>'
            f'<span class="chevron" aria-hidden="true">›</span></span></summary>'
            f'<div class="{classe_filhos}">{filhos_html}</div></details>'
        )

    questoes, erros = _contagens_assunto(node, bruto)
    vezes = _max_incidencia(node)
    score = vezes * peso
    status = str(node.get("status", "nao-mapeado"))
    status_label = STATUS_LABEL.get(status, status)
    conteudo = bool(
        node.get("decore") or node.get("explicacao") or node.get("materia") or node.get("incidencias")
        or node.get("pegadinhas") or node.get("fontes") or questoes
    )
    status_classe = "ready" if conteudo else "pending"
    return (
        f'<button type="button" class="topic-link" data-topic-target="{esc(ident)}" data-status="{esc(status)}" '
        f'data-nav-search="{esc((ident + " " + titulo).lower())}" '
        f'aria-label="{esc(ident)} {esc(titulo)}; {questoes} questões; {status_label}">'
        f'<span class="topic-main"><span class="topic-code">{esc(ident)}</span>'
        f'<span class="topic-title">{esc(titulo)}</span></span>'
        f'<span class="topic-count">{questoes} q.</span>'
        f'<span class="topic-status {status_classe}">{esc(status_label)}</span>'
        f'<span class="topic-nav-metrics">{vezes}× · P{score} · {erros} erro(s)</span></button>'
    )


def _nav(dados: dict[str, Any], bruto: list[dict[str, Any]] | None = None) -> str:
    bruto = bruto or []
    disciplinas = {d["id"]: d for d in dados["disciplinas"]}
    partes: list[str] = []
    for area in dados["areas"]:
        itens: list[str] = []
        for did in area["disciplinas"]:
            disc = disciplinas[did]
            raiz = dados["arvore"][did]
            raiz.setdefault("id", did)
            raiz.setdefault("numero", "" if did == "CE" else did.split("-")[-1])
            raiz.setdefault("titulo", disc["nome"])
            raiz = _normalizar(raiz)
            itens.append(_nav_no(raiz, bruto, int(disc["peso"]), raiz=True))
        partes.append(f'<div class="nav-area"><p class="nav-titulo">{esc(area["titulo"])}</p>{"".join(itens)}</div>')
    return '<nav class="tree" id="tree" aria-label="Árvore de matérias e assuntos">' + "".join(partes) + "</nav>"


CSS = """\
:root{--bg:#f4f5f7;--card:#fff;--ink:#1b2430;--text2:#4d586b;--muted:#5b6779;
--line:#e3e6eb;--shadow:0 2px 6px rgba(20,30,50,.05),0 10px 24px rgba(20,30,50,.04);--r:14px;
--teal:#176b66;--teal-soft:#e6f3f0;--amber:#9b5a0a;--amber-soft:#fff3dc;
--blue:#345c92;--blue-soft:#edf3fb;--red:#9f3f36;--red-soft:#fff0ed}
html.modo-escuro{--bg:#11151c;--card:#1a2029;--ink:#e9edf4;--text2:#b4bfce;
--muted:#8592a3;--line:#2b3441;--shadow:none}
html.modo-escuro .num{color:#93c5fd}
html.modo-escuro .num.cobertura-1{color:#fbbf24;background:rgba(245,158,11,.18)}
html.modo-escuro .num.cobertura-2{color:#fdba74;background:rgba(249,115,22,.18)}
html.modo-escuro .num.cobertura-3{color:#86efac;background:rgba(34,197,94,.16)}
html.modo-escuro .revisao-btn{color:#f472b6;border-color:#f472b6}
html.modo-escuro .erro-btn,html.modo-escuro .questao-erro{color:#f87171;border-color:#f87171}
html.modo-escuro .explicacao strong{color:#93c5fd}
html.modo-escuro .score{color:#d8b4fe;background:rgba(168,85,247,.16)}
/* Tema claro é o padrão; o escuro é uma escolha explícita do usuário. */
*{box-sizing:border-box}
@media(prefers-reduced-motion:no-preference){html{scroll-behavior:smooth}}
body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.55 system-ui,-apple-system,"Segoe UI",sans-serif;-webkit-text-size-adjust:100%}
button,input{font:inherit}
.topo{background:linear-gradient(120deg,#123047,#1f6f69);color:#fff;padding:1.4rem 0 1.6rem}
.topo-inner{max-width:1400px;margin:0 auto;padding:0 1.5rem;display:flex;flex-wrap:wrap;gap:1.2rem;align-items:flex-end;justify-content:space-between}
.eyebrow{font-size:.72rem;letter-spacing:.14em;text-transform:uppercase;opacity:.8;margin:0 0 .3rem}
.topo h1{font-size:clamp(1.5rem,3vw,2.1rem);line-height:1.15;margin:0}
.topo h1 span{font-weight:400;opacity:.85}
.meta{opacity:.85;font-size:.86rem;margin:.35rem 0 0}
.chips{display:flex;gap:.55rem;flex-wrap:wrap}
.chip{background:rgba(255,255,255,.14);border:1px solid rgba(255,255,255,.22);border-radius:12px;padding:.55rem .85rem;min-width:78px}
.chip b{display:block;font-size:1.35rem;line-height:1}
.chip span{font-size:.72rem;text-transform:uppercase;letter-spacing:.06em;opacity:.85}
.layout{max-width:1400px;margin:0 auto;padding:1.4rem 1.5rem 4rem;display:grid;grid-template-columns:250px minmax(0,1fr);gap:1.5rem;align-items:start}
@media(max-width:900px){.layout{grid-template-columns:1fr}.nav{position:static!important;max-height:none!important}.disciplina{margin-bottom:1rem}.disc-head{gap:.6rem;padding:.85rem 1rem}.donut{width:46px;height:46px;font-size:.72rem}.grupos{padding:.55rem .75rem 1rem}}
.nav{position:sticky;top:1rem;max-height:calc(100vh - 2rem);overflow:auto;background:var(--card);border:1px solid var(--line);border-radius:var(--r);padding:1rem;box-shadow:var(--shadow)}
.busca{width:100%;padding:.65rem .8rem;border:1px solid var(--line);border-radius:9px;background:var(--bg);color:var(--ink);outline:none}
.busca:focus{border-color:#2563eb;box-shadow:0 0 0 3px rgba(37,99,235,.12)}
.filtros{display:flex;gap:.3rem;margin:.7rem 0 .2rem}
.filtros button{flex:1;font-size:.72rem;padding:.35rem .2rem;border:1px solid var(--line);border-radius:7px;background:transparent;color:var(--text2);cursor:pointer}
.filtros button.ativo{background:var(--ink);color:var(--card);border-color:var(--ink)}
.revisao-btn{width:100%;margin-top:.7rem;padding:.55rem;border:1px solid #be185d;border-radius:9px;background:transparent;color:#be185d;font-size:.8rem;font-weight:700;cursor:pointer}
.revisao-btn[hidden]{display:none}
.revisao-btn.ligado{background:#be185d;color:#fff}
.erro-btn{border-color:#b91c1c;color:#b91c1c}
.erro-btn.ligado{background:#b91c1c;color:#fff}
.questao-erro{color:#b91c1c;font-weight:600;background:rgba(220,38,38,.08);border:1px solid rgba(185,28,28,.25);padding:.15rem .45rem;border-radius:4px}
.legenda{font-size:.72rem;color:var(--muted);margin:.85rem 0 0;line-height:1.5}
.nav-titulo{font-size:.72rem;text-transform:uppercase;letter-spacing:.09em;color:var(--muted);margin:1rem 0 .45rem}
.nav-item{display:grid;grid-template-columns:20px 1fr auto;grid-template-rows:auto auto;gap:.1rem .5rem;text-decoration:none;color:var(--ink);padding:.5rem .35rem;border-radius:9px}
.nav-item:hover{background:var(--bg)}
.nav-num{font-weight:800;color:var(--accent);grid-row:1}
.nav-nome{font-size:.86rem;grid-column:2/4;line-height:1.25}
.nav-bar{grid-column:2;height:5px;background:var(--bg);border-radius:9px;overflow:hidden;align-self:center}
.nav-bar i{display:block;height:100%;background:var(--accent);border-radius:9px}
.nav-conta{font-size:.72rem;color:var(--muted);grid-column:3}
.resultado{font-size:.75rem;color:var(--muted);margin:.8rem 0 0}
.disciplina{background:var(--card);border:1px solid var(--line);border-radius:var(--r);box-shadow:var(--shadow);margin:0 0 1.4rem;overflow:hidden;scroll-margin-top:1rem;max-width:100%;min-width:0}
.disciplina>summary{list-style:none;cursor:pointer;min-width:0}
.disciplina>summary::-webkit-details-marker{display:none}
.disciplina[open]{border-color:var(--accent)}
.disciplina[open]>summary{border-bottom:1px solid var(--line)}
.disciplina>summary:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
.disc-head{display:flex;gap:.85rem;align-items:center;padding:1rem 1.2rem;background:var(--soft);border-bottom:1px solid var(--line);border-top:3px solid var(--accent);min-width:0;flex-wrap:wrap}
.disc-info p{overflow-wrap:anywhere}
.disc-num{font-size:1.6rem;font-weight:800;color:var(--accent);line-height:1}
.disc-info{flex:1;min-width:0}
.disc-info h3{margin:0;font-size:1.05rem}
.disc-info p,.disc-info .disc-meta{display:block;margin:.15rem 0 0;font-size:.78rem;color:var(--text2)}
.donut{width:52px;height:52px;border-radius:50%;flex:none;background:conic-gradient(var(--accent) var(--p),rgba(127,127,127,.14) 0);display:grid;place-items:center;position:relative}
.donut::before{content:"";position:absolute;width:40px;height:40px;border-radius:50%;background:var(--card)}
.donut span{position:relative;z-index:1;font-size:.72rem;font-weight:700;color:var(--text2)}
.grupos{padding:.6rem 1.1rem 1.2rem}
.grupo{margin:.8rem 0}
.grupo-head{display:flex;align-items:baseline;gap:.5rem;padding:.35rem 0;border-bottom:1px solid var(--line);margin-bottom:.35rem}
.grupo-head h4{margin:0;font-size:.9rem;flex:1}
.grupo .topicos{padding-left:.9rem;border-top:1px solid var(--soft)}
.topicos{display:grid;gap:.35rem}
.topico{border:1px solid var(--line);border-radius:9px;background:var(--card);max-width:100%;min-width:0}
.topico[open]{border-color:var(--accent);box-shadow:0 4px 14px rgba(20,30,50,.06)}
.topico summary{list-style:none;cursor:pointer;padding:.6rem .75rem;display:flex;align-items:center;gap:.55rem;font-size:.88rem;min-width:0;flex-wrap:wrap}
.topico summary::-webkit-details-marker{display:none}
.topico summary:hover{background:var(--soft)}
.topico summary:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
.num{font-size:.72rem;font-weight:700;color:var(--accent);background:var(--soft);border-radius:5px;padding:.1rem .35rem;flex:none}
.num.cobertura-0{background:rgba(127,127,127,.13);color:var(--muted)}
.num.cobertura-1{background:#fef3c7;color:#b45309}
.num.cobertura-2{background:#fed7aa;color:#9a3412}
.num.cobertura-3{background:#d1fae5;color:#047857}
.titulo{flex:1;min-width:0}
.freq{font-size:.72rem;font-weight:800;border-radius:99px;padding:.1rem .45rem;flex:none;background:#eef1f5;color:#526071}
.freq-media{background:#fef3c7;color:#b45309}
.freq-alta{background:#fee2e2;color:#b91c1c}
.score{font-size:.72rem;font-weight:800;border-radius:6px;padding:.1rem .35rem;flex:none;background:#e7f3f1;color:#1f6f69}
.ponto{width:9px;height:9px;border-radius:50%;background:#b6bfcb;flex:none}
.ponto-em-mapeamento{background:#f59e0b}
.ponto-mapeado{background:#10b981;box-shadow:0 0 0 3px rgba(16,185,129,.16)}
.conta{font-size:.72rem;color:var(--muted);flex:none}
.cartao{padding:.2rem 1rem 1.1rem;display:grid;gap:1rem;grid-template-columns:repeat(3,minmax(0,1fr))}
@media(max-width:860px){.cartao{grid-template-columns:1fr}.como-decorar,.onde-caiu{grid-column:1/-1}}
.decore{grid-column:1/-1;background:linear-gradient(120deg,#1e293b,#0f766e);color:#fff;border-radius:10px;padding:.8rem 1rem;display:grid;gap:.45rem}
.decore div{display:grid;grid-template-columns:104px 1fr;gap:.6rem;align-items:start}
.decore span{font-size:.72rem;letter-spacing:.1em;text-transform:uppercase;opacity:.7;font-weight:700;padding-top:.15rem}
.decore b{font-size:.9rem;line-height:1.4}
.cauda{margin-top:.5rem}
.cauda summary{font-size:.75rem;color:var(--muted);cursor:pointer;list-style:none}
.cauda summary::-webkit-details-marker{display:none}
.cauda summary::before{content:"▸ ";font-weight:700}
.cauda[open] summary::before{content:"▾ "}
.bloco-dobra{border-top:1px solid var(--line);padding-top:.5rem}.como-decorar{grid-column:1/span 2}.onde-caiu{grid-column:3}.como-decorar .explicacao{display:block}.como-decorar .explic-par{margin-top:.55rem}
.bloco-dobra summary{list-style:none;cursor:pointer;display:flex;align-items:baseline;gap:.35rem;font-size:.72rem;text-transform:uppercase;letter-spacing:.08em;color:var(--muted)}
.bloco-dobra summary::-webkit-details-marker{display:none}
.bloco-dobra summary::before{content:"▸";font-weight:700}
.bloco-dobra[open] summary::before{content:"▾"}
.bloco-dobra .conta{text-transform:none;letter-spacing:0}
.dobra-conteudo{margin-top:.45rem}
.modo-revisao .bloco:not(.keep),.modo-revisao .nota,.modo-revisao .cauda{display:none}
.modo-revisao .cartao{gap:.7rem}
.modo-revisao .decore{background:linear-gradient(120deg,#7c3aed,#be185d)}
.bloco h5{font-size:.72rem;text-transform:uppercase;letter-spacing:.08em;color:var(--muted);margin:0 0 .3rem}
.bloco ul{margin:0;padding-left:1.1rem;font-size:.85rem}
.bloco strong{font-weight:700;color:var(--ink)}
.bloco li{margin:.18rem 0}
.explicacao{font-size:.9rem;color:var(--text2);counter-reset:explic}
.explicacao p{margin:0 0 .55rem}
.explicacao p:last-child{margin:0}
.explicacao strong{color:var(--accent);font-weight:800}
.explic-par{counter-increment:explic;border-top:1px solid var(--line);padding-top:.55rem;margin-top:.55rem}
.explic-par:first-child{border-top:0;padding-top:0;margin-top:0}
.explic-par::before{content:'PARTE ' counter(explic);display:block;font-size:.72rem;letter-spacing:.08em;text-transform:uppercase;color:var(--accent);font-weight:800;margin-bottom:.25rem}
.cauda .explic-par::before{counter-increment:explic}
.incidencias{list-style:none;padding:0;margin:0}
.incidencias li{display:flex;gap:.5rem;align-items:flex-start;padding:.3rem 0;border-bottom:1px solid var(--line)}
.incidencias li:last-child{border-bottom:0}
.incidencias-item.prioritaria{border:1px solid var(--line);box-shadow:0 1px 4px rgba(0,0,0,.05);transition:box-shadow .2s}
.incidencias-item.prioritaria:hover{box-shadow:0 2px 8px rgba(0,0,0,.1)}
.vezes{font-size:.72rem;font-weight:800;border-radius:6px;padding:.1rem .35rem;flex:none;background:#eef1f5;color:#526071}
.vezes-media{background:#fef3c7;color:#b45309}
.vezes-alta{background:#fee2e2;color:#b91c1c}
.vezes-badge{display:inline-block;padding:2px 6px;margin-left:.5rem;font-size:.65rem;font-weight:600;border-radius:4px;background:#eab308;color:white;min-width:18px;text-align:center}
.inc-texto{font-size:.85rem}
.inc-texto small{display:block;font-size:.72rem;color:var(--muted);margin-top:.1rem}
.ids-linha{display:inline-block;margin-left:.4rem}
.ids-linha summary{list-style:none;display:inline;font-size:.72rem;color:var(--muted);cursor:pointer}
.ids-linha summary::-webkit-details-marker{display:none}
.ids-linha summary::before{content:"▸";font-weight:700;margin-right:.2rem}
.ids-linha[open] summary::before{content:"▾"}
.vazio{color:var(--muted);font-style:italic;font-size:.82rem;margin:0}
.nota{grid-column:1/-1;font-size:.8rem;color:var(--text2);background:var(--soft);padding:.55rem .7rem;border-radius:8px;margin:0}
.rodape{max-width:1400px;margin:0 auto;padding:0 1.5rem 2rem;color:var(--muted);font-size:.78rem}
.skip{position:absolute;left:-9999px;top:0;z-index:999;background:var(--card);color:var(--ink);
padding:.6rem .9rem;border:2px solid var(--ink);border-radius:8px;text-decoration:none;font-weight:700}
.skip:focus{left:.75rem;top:.75rem}
main:focus{outline:none}
@media print{.nav{display:none}.layout{display:block;padding:0}.topo{background:#333}.disciplina,.topico{box-shadow:none;break-inside:avoid}}

[hidden]{display:none!important}
button:focus-visible,summary:focus-visible,a:focus-visible{outline:2px solid #2563eb;outline-offset:2px}
.filtros button{min-width:0}
.cartao-vazio{display:block;padding:.1rem 1rem .8rem}
.onboarding{margin:0 0 1rem;padding:1rem 1.2rem;border:1px solid var(--line);border-radius:var(--r);background:var(--card);box-shadow:var(--shadow)}
.onboarding[hidden]{display:none}
.onboarding h2{margin:0 0 .45rem;font-size:1.05rem;line-height:1.25}
.onboarding p{margin:0;color:var(--text2);font-size:.9rem}
.onboarding-steps{margin:.65rem 0 0;padding-left:1.15rem;color:var(--text2);font-size:.88rem}
.onboarding-steps li{margin:.25rem 0}
.onboarding-actions{display:flex;flex-wrap:wrap;gap:.5rem;margin-top:.75rem}
.onboarding-actions button{padding:.45rem .75rem;border-radius:8px;border:1px solid var(--line);background:transparent;color:var(--ink);cursor:pointer;font-weight:700}
.onboarding-start{background:#2563eb;color:#fff;border-color:#2563eb!important}
.onboarding-actions button:focus-visible{outline:2px solid #2563eb;outline-offset:2px}
@media(max-width:900px){.onboarding{padding:.85rem 1rem}.onboarding-actions{align-items:stretch}.onboarding-actions button{width:100%}}
/* Polish: contraste, mínimos legíveis, hierarquia; sem side-tab */
html.modo-escuro{--muted:#c1cad8;--text2:#cbd5e1}
@media(prefers-color-scheme:dark){html:not(.modo-claro){--muted:#c1cad8;--text2:#cbd5e1}}
html.modo-escuro .num{color:#93c5fd}
html.modo-escuro .num.cobertura-1{color:#fbbf24;background:rgba(245,158,11,.18)}
html.modo-escuro .num.cobertura-2{color:#fdba74;background:rgba(249,115,22,.18)}
html.modo-escuro .num.cobertura-3{color:#86efac;background:rgba(34,197,94,.16)}
html.modo-escuro .revisao-btn{color:#f472b6;border-color:#f472b6}
html.modo-escuro .erro-btn,html.modo-escuro .questao-erro{color:#f87171;border-color:#f87171}
html.modo-escuro .explicacao strong{color:#93c5fd}
html.modo-escuro .score{color:#d8b4fe;background:rgba(168,85,247,.16)}
.bloco h5{font-size:.8rem!important}
.grupo-head h4{font-size:1rem!important}
.disc-info h3{font-size:1.25rem!important}
.onboarding h2{font-size:1.25rem!important}
.freq,.score,.num,.vezes,.nav-conta,.legenda,.resultado,.explic-par::before,.chip span,.refiz{font-size:.75rem!important}
.donut{font-size:.75rem!important}
.bloco strong{font-weight:800}.num,.freq,.score,.vezes{padding:.18rem .42rem}.bloco-dobra{padding-top:.65rem}.onboarding-steps li{margin:.35rem 0}
.nav-filtros>summary{list-style:none;cursor:pointer;font-weight:700;font-size:.85rem;color:var(--text2);padding:.7rem 0 .1rem}
.nav-filtros>summary::-webkit-details-marker{display:none}
.nav-filtros>summary::after{content:" ▾"}
.nav-filtros[open]>summary::after{content:" ▴"}
@media(min-width:901px){.nav-filtros>summary{display:none}}
.acoes{display:flex;gap:.4rem;flex-wrap:wrap;margin:.6rem 0 0}
.acoes button,.vazio-geral button{font-size:.75rem;padding:.35rem .6rem;border:1px solid var(--line);border-radius:7px;background:transparent;color:var(--text2);cursor:pointer}
.acoes button:hover,.vazio-geral button:hover{background:var(--bg)}
.vazio-geral{background:var(--card);border:1px dashed var(--line);border-radius:var(--r);padding:1.2rem;color:var(--text2);text-align:center;margin:0 0 1.4rem}
@media print{.acoes,.vazio-geral{display:none!important}}
.refiz{margin-left:.6rem;font-size:.75rem;font-weight:600;white-space:nowrap;cursor:pointer;color:var(--text2)}
.refiz input{margin-right:.25rem}
.questao-erro.refeito{color:#047857;background:rgba(16,185,129,.1);border-left-color:#047857}
@media print{.refiz{display:none!important}}
/* Layout integrado do protótipo: árvore lateral e ficha única selecionada. */
.layout{max-width:1600px;grid-template-columns:310px minmax(0,1fr);gap:1.25rem;padding-top:1.1rem}
.nav{display:flex;flex-direction:column;padding:.85rem;overflow:hidden}
.nav-filtros{display:flex;flex:1;flex-direction:column;min-height:0;overflow:hidden}
.busca{margin:.15rem 0 .25rem}
.tree{flex:1;min-height:0;overflow:auto;overscroll-behavior:contain;padding:.2rem .2rem .75rem}
.nav-area{margin:.1rem 0 .8rem}
.tree-branch{margin:.2rem 0}
.tree-branch>summary{list-style:none;cursor:pointer;display:flex;align-items:center;justify-content:space-between;gap:.5rem;padding:.55rem .6rem;border-radius:9px;color:var(--ink);font-weight:750;font-size:.82rem}
.tree-branch>summary::-webkit-details-marker{display:none}
.tree-branch>summary:hover{background:var(--bg)}
.group-name{min-width:0;overflow-wrap:anywhere}
.group-meta{display:flex;align-items:center;gap:.35rem;color:var(--muted);font-size:.67rem;font-weight:600;white-space:nowrap}
.chevron{transition:transform .15s}
.tree-branch[open]>summary .chevron{transform:rotate(90deg)}
.tree-children{padding:.1rem 0 .25rem .55rem;border-left:1px solid var(--line);margin-left:.55rem}
.topic-link{width:100%;display:grid;grid-template-columns:minmax(0,1fr) auto;gap:.12rem .4rem;text-align:left;border:0;background:transparent;padding:.48rem .5rem;border-radius:9px;color:var(--ink);cursor:pointer}
.topic-link:hover{background:var(--bg)}
.topic-link.active{background:#edf3ff;color:#2048ae}
.topic-main{min-width:0;display:block}
.topic-code{display:block;font-size:.65rem;font-weight:800;letter-spacing:.035em;color:var(--muted)}
.topic-title{display:block;font-size:.76rem;line-height:1.3;overflow-wrap:anywhere}
.topic-count{font-size:.66rem;color:var(--muted);white-space:nowrap}
.topic-status{grid-column:1/-1;font-size:.64rem;color:#9b6b20}
.topic-status.ready{color:#167353}
.topic-nav-metrics{grid-column:1/-1;font-size:.63rem;color:var(--muted)}
.topic-link[hidden],.tree-branch[hidden]{display:none!important}
.tree-head{display:flex;gap:.4rem;margin:.35rem 0 .6rem}
.tree-head button{width:100%;padding:.5rem .65rem;border:1px solid var(--line);border-radius:9px;background:var(--card);color:var(--text2);font-size:.77rem;font-weight:750;cursor:pointer;text-align:left}
.tree-head button:hover{background:var(--bg)}
.mobile-bar{display:none}
#conteudo{min-width:0}
#conteudo .disciplina:not(.selected-path),#conteudo .grupo:not(.selected-path){display:none}
#conteudo .topico:not(.selecionado){display:none!important}
#conteudo .topico.selecionado{display:block!important}
#conteudo .disciplina.selected-path,#conteudo .grupo.selected-path{display:block}
#conteudo .cartao{display:block;padding:.25rem 1.1rem 1.2rem}
#conteudo .bloco{margin:.9rem 0;padding:.8rem 0;border-top:1px solid var(--line)}
#conteudo .bloco:first-of-type{border-top:0}
#conteudo .bloco-dobra{padding:.65rem 0}
#conteudo .como-decorar,#conteudo .onde-caiu{grid-column:auto}
#conteudo .decore{margin:.2rem 0 .8rem}
.topic-nav{position:sticky;top:0;z-index:4;display:flex;gap:.25rem;overflow-x:auto;padding:.5rem .2rem;border-bottom:1px solid var(--line);background:var(--card)}
.topic-section-link{border:0;background:transparent;color:var(--muted);white-space:nowrap;padding:.48rem .6rem;border-radius:8px;font-size:.72rem;font-weight:750;cursor:pointer}
.topic-section-link:hover,.topic-section-link:focus-visible{background:var(--bg);color:var(--ink)}
.mapa-overview{background:var(--card);border:1px solid var(--line);border-radius:var(--r);box-shadow:var(--shadow);padding:1.4rem;margin-bottom:1rem}
.mapa-overview h2{margin:0 0 .4rem;font-size:1.35rem}
.mapa-overview p{margin:.25rem 0;color:var(--text2)}
.overview-groups{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:.7rem;margin-top:1.05rem}
.overview-group{display:grid;grid-template-columns:minmax(0,1fr) auto;grid-template-areas:"head button" "stats button" "progress button";gap:.28rem .85rem;align-items:center;min-width:0;border:1px solid var(--line);border-radius:12px;padding:.8rem .9rem;background:var(--card)}
.overview-group--ampla{grid-column:1/-1;border-color:#c9dedb;box-shadow:inset 3px 0 0 var(--teal)}
.overview-head{grid-area:head;display:flex;align-items:center;gap:.45rem;min-width:0}
.overview-code{flex:none;display:inline-flex;align-items:center;border-radius:6px;padding:.14rem .42rem;background:var(--navy);color:#fff;font-size:.62rem;font-weight:800;letter-spacing:.02em;white-space:nowrap;font-variant-numeric:tabular-nums}
.overview-group h3{margin:0;min-width:0;font:700 .92rem/1.25 var(--serif);letter-spacing:-.01em;color:var(--ink);overflow-wrap:anywhere}
.overview-group p{grid-area:stats;margin:0;font-size:.72rem;line-height:1.45;color:var(--muted)}
.overview-progress-row{grid-area:progress;display:flex;align-items:center;gap:.45rem;min-width:0}
.overview-progress{flex:1;max-width:170px;height:5px;border-radius:99px;background:var(--bg);border:1px solid var(--line);overflow:hidden}
.overview-progress i{display:block;height:100%;border-radius:99px;background:var(--teal)}
.overview-frac{font-size:.64rem;font-weight:800;color:var(--text2);white-space:nowrap;font-variant-numeric:tabular-nums}
.overview-group button{grid-area:button;padding:.46rem .7rem;border:1px solid var(--line);border-radius:8px;background:var(--bg);color:var(--ink);font-size:.72rem;font-weight:750;cursor:pointer;white-space:nowrap}
.overview-group button:hover{border-color:var(--teal);background:var(--teal);color:#fff}
.overview-group button:focus-visible{outline:2px solid var(--teal);outline-offset:2px}
html.modo-escuro .overview-group--ampla{border-color:#2c4a5c}
.topo{background:transparent;color:var(--ink);padding:0;margin:0 0 .9rem}
.topo-inner{display:block;max-width:none;margin:0;padding:0}
.topo-inner>div:first-child{min-width:0}
.topo .eyebrow,.topo .meta{color:var(--muted);opacity:1}
.topo h1{font-size:clamp(1.5rem,2.4vw,2rem)}
.topo h1 span{color:var(--text2);opacity:1}
.topo .chips{display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:.4rem;margin-top:.75rem}
.topo .chip{min-width:0;padding:.5rem .6rem;background:var(--card);border-color:var(--line);box-shadow:var(--shadow);color:var(--ink)}
.topo .chip span{color:var(--muted);opacity:1}
.nav{height:calc(100vh - 2rem);max-height:calc(100vh - 2rem)}
@media(max-width:980px){.layout{grid-template-columns:270px minmax(0,1fr);gap:.85rem;padding:1rem}.nav{top:.7rem;max-height:calc(100vh - 1.4rem)}.disc-head{flex-wrap:wrap}}
@media(max-width:720px){
 .mobile-bar{display:flex;position:sticky;top:0;z-index:18;align-items:center;justify-content:space-between;gap:.6rem;padding:.55rem .75rem;border-bottom:1px solid var(--line);background:rgba(244,246,250,.96);backdrop-filter:blur(9px)}
 .mobile-bar button{border:1px solid var(--line);border-radius:9px;background:var(--card);color:var(--ink);padding:.45rem .65rem;font-size:.75rem;font-weight:750}
 .mobile-title{font-size:.78rem;font-weight:800}
 .layout{display:block;padding:.7rem}
 .nav{display:none;position:fixed;z-index:17;top:3.2rem;left:.6rem;right:.6rem;width:auto;height:min(80vh,720px);max-height:none;min-height:0;box-shadow:0 18px 55px rgba(20,31,55,.2)}
 body.nav-open .nav{display:flex}
 .nav-filtros{overflow:auto}
 .nav-filtros>summary{display:block}
 .tree{min-height:12rem}
 .overview-groups{grid-template-columns:1fr}
 .mapa-overview{padding:1.05rem .9rem}
 .overview-group{grid-template-areas:"head head" "stats stats" "progress button";gap:.28rem .7rem;padding:.75rem .85rem}
 .overview-head{flex-wrap:wrap}
 .topo{margin-bottom:.75rem}
 .topo-inner>div:first-child{width:100%}
 .topo .chips{grid-template-columns:repeat(2,minmax(0,1fr))}
 #conteudo .disc-head{padding:.8rem}
 #conteudo .cartao{padding:.15rem .7rem .9rem}
 .topic-nav{top:0}
 .topic-section-link{font-size:.68rem;padding:.42rem .48rem}
}
@media(prefers-color-scheme:dark){html:not(.modo-claro) .topic-link.active{background:rgba(59,130,246,.2);color:#bfdbfe}}
html.modo-escuro .topic-link.active{background:rgba(59,130,246,.2);color:#bfdbfe}

/* ============================================================
   Redesign visual — protótipo aprovado pelo usuário.
   A cascata abaixo substitui a aparência; os dados e o JS de
   filtros/seleção continuam os mesmos de antes.
   ============================================================ */
:root{
  --bg:#F6F7F9;--card:#fff;--ink:#14213D;--text2:#3D4E6B;--muted:#5B6B82;
  --line:#D8DEE9;--shadow:0 1px 2px rgba(20,33,61,.05),0 12px 32px rgba(20,33,61,.08);--r:14px;
  --teal:#0F766E;--teal-soft:#E0F5F0;--amber:#92400E;--amber-soft:#FEF3C7;
  --blue:#1D6FB8;--blue-soft:#E8F2FC;--red:#B91C1C;--red-soft:#FDECEC;
  --navy:#14213D;--navy-2:#1D3357;--serif:Georgia,"Times New Roman",serif;
}
html.modo-escuro{--bg:#0D1420;--card:#16202E;--ink:#EDF2F8;--text2:#B9C8DC;--muted:#93A5BC;--line:#2A3948;
  --teal:#2DD4BF;--teal-soft:#0B2E2A;--amber:#FCD34D;--amber-soft:#3A2A12;--blue:#7DB8EC;--blue-soft:#123049;--red:#FCA5A5;--red-soft:#3A1D1D}
html.modo-escuro .app-header,html.modo-escuro .topic-hero,html.modo-escuro .lesson-card,
html.modo-escuro .inc-card,html.modo-escuro .notice,html.modo-escuro .recall{background:#182531}
html.modo-escuro .study-board{background:#0c1d2b}
html.modo-escuro .memory-card{background:#173247;border-color:#27475f}
html.modo-escuro .memory-card.featured{background:#e7f3f1;color:#123047}
html.modo-escuro .breadcrumb a{color:#9fb6c9}
body{background:var(--bg);font-size:15px;line-height:1.6}

/* Cabeçalho do aplicativo */
.app-header{position:sticky;top:0;z-index:20;display:flex;align-items:center;justify-content:space-between;gap:1rem;
  min-height:64px;padding:.55rem 1.5rem;background:var(--card);border-bottom:1px solid var(--line)}
.app-brand{display:flex;align-items:center;gap:.7rem;min-width:0}
.brand-mark{width:36px;height:36px;flex:none;border-radius:9px;background:var(--navy);color:#fff;
  display:grid;place-items:center;font:800 .8rem/1 system-ui,sans-serif;letter-spacing:.02em}
.brand-name{font-size:.78rem;font-weight:800;letter-spacing:.09em;color:var(--ink);text-transform:uppercase;line-height:1.15}
.brand-sub{font-size:.63rem;color:var(--muted);letter-spacing:.04em;line-height:1.15;margin-top:.12rem}

/* Faixa de contexto do concurso (discreta, abaixo do cabeçalho) */
.topo{background:transparent;padding:.85rem 0 .2rem;border-bottom:1px solid var(--line)}
.topo-inner{display:flex;align-items:flex-end;justify-content:space-between;gap:1rem;flex-wrap:wrap}
.topo .eyebrow{margin:0 0 .1rem;font-size:.62rem;letter-spacing:.12em;color:var(--muted);opacity:1}
.topo h1{font:700 1.05rem/1.2 var(--serif);margin:0;color:var(--ink)}
.topo h1 span{font-weight:400;color:var(--text2)}
.topo .meta{margin:.1rem 0 0;font-size:.7rem;color:var(--muted);opacity:1}
.topo .chips{display:flex;gap:.35rem;flex-wrap:wrap}
.topo .chip{background:var(--card);border:1px solid var(--line);border-radius:9px;padding:.35rem .55rem;min-width:0;box-shadow:none}
.topo .chip b{font-size:.95rem;color:var(--ink)}
.topo .chip span{font-size:.58rem;color:var(--muted);opacity:1}

/* Estrutura: barra lateral + painel */
.layout{max-width:1440px;margin:0 auto;padding:1.1rem 1.5rem 3rem;grid-template-columns:264px minmax(0,1fr);gap:1.4rem}
.nav{background:transparent;border:0;box-shadow:none;padding:0;border-radius:0;height:auto;max-height:none;position:sticky;top:4.6rem}
.busca{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:.6rem .75rem;font-size:.8rem}
.nav-filtros{display:block;overflow:visible}
.nav-titulo{font-size:.62rem;letter-spacing:.1em;color:var(--muted);margin:1rem 0 .4rem}
.filtros button{font-size:.68rem;border-radius:8px;padding:.35rem .25rem}
.revisao-btn{font-size:.75rem;border-radius:9px;margin-top:.5rem}
.tree{border:1px solid var(--line);border-radius:12px;background:var(--card);padding:.4rem;max-height:none;overflow:visible}
.tree-branch>summary{font-size:.78rem;padding:.5rem .55rem}
.topic-link{padding:.45rem .5rem;border-radius:8px}
.topic-link.active{background:var(--teal-soft);color:var(--teal)}
.topic-title{font-size:.78rem}
.topic-code{font-size:.62rem;color:var(--teal);font-weight:800}
.topic-status.ready{color:var(--teal)}
.tree-head button{font-size:.74rem;border-radius:9px}
.legenda,.resultado{font-size:.7rem}

/* Breadcrumb + cartão-herói do tópico */
.breadcrumb{margin:0 0 .9rem;font-size:.73rem;color:var(--muted)}
.breadcrumb .crumb-link{border:0;background:transparent;color:var(--muted);cursor:pointer;
  padding:.15rem .1rem;font:inherit;border-radius:4px;text-decoration:none}
.breadcrumb .crumb-link:hover{color:var(--teal);text-decoration:underline}
.breadcrumb .crumb-link:focus-visible{outline:2px solid var(--teal);outline-offset:2px}
.breadcrumb .sep{margin:0 .4rem;color:#b6c0cb}
.breadcrumb .atual{color:var(--teal);font-weight:800}
/* Na visão geral só o primeiro nível faz sentido: sem separadores pendurados. */
.breadcrumb .crumb-extra{display:none}
body.tem-selecao .breadcrumb .crumb-extra{display:inline}
body.tem-selecao .breadcrumb button.crumb-extra{display:inline-block}
.topic-hero{background:var(--card);border:1px solid var(--line);border-radius:var(--r);box-shadow:var(--shadow);
  padding:1.4rem 1.5rem;margin:0 0 1.1rem}
.hero-top{display:flex;align-items:center;gap:.6rem;flex-wrap:wrap;margin-bottom:.55rem}
.hero-code{font-size:.66rem;font-weight:800;color:var(--teal);background:var(--teal-soft);
  border-radius:6px;padding:.25rem .5rem;letter-spacing:.04em}
.hero-kicker{font-size:.63rem;font-weight:800;letter-spacing:.12em;text-transform:uppercase;color:var(--muted)}
.topic-hero h2{font:700 clamp(1.55rem,2.6vw,2.15rem)/1.14 var(--serif);letter-spacing:-.02em;
  color:var(--ink);margin:0 0 .45rem;max-width:32ch}
.hero-desc{font-size:.83rem;color:var(--text2);margin:0;max-width:72ch}
.hero-stats{display:flex;gap:.45rem;flex-wrap:wrap;margin-top:1.05rem}
.hero-stat{font-size:.73rem;font-weight:700;color:var(--text2);background:var(--bg);
  border:1px solid var(--line);border-radius:9px;padding:.4rem .65rem}
.hero-stat.destaque{color:var(--amber);background:var(--amber-soft);border-color:#f0dcb5}
.hero-stat b{color:var(--ink);font-weight:800}

/* Abas do tópico: 1 · Estudar / 2 · Analisar */
.topic-mode{display:flex;gap:.35rem;margin:0 0 1.1rem;padding-bottom:.7rem;border-bottom:1px solid var(--line)}
.mode-tab{border:1px solid var(--line);background:var(--card);color:var(--text2);border-radius:99px;
  padding:.42rem .9rem;font-size:.75rem;font-weight:700;cursor:pointer}
.mode-tab:hover{background:var(--bg)}
.mode-tab.ativo{background:var(--navy);border-color:var(--navy);color:#fff}

/* Navegação de seis seções */
.topic-nav{position:sticky;top:64px;z-index:6;display:flex;gap:.3rem;overflow-x:auto;
  padding:.45rem 0 .55rem;margin:0 0 .6rem;border-bottom:1px solid var(--line);background:var(--bg);
  scrollbar-width:none;-ms-overflow-style:none}
.topic-nav::-webkit-scrollbar{display:none}
.topic-section-link{border:1px solid transparent;background:transparent;color:var(--muted);white-space:nowrap;
  padding:.4rem .7rem;border-radius:8px;font-size:.73rem;font-weight:700;cursor:pointer}
.topic-section-link:hover{background:var(--card);color:var(--ink)}
.topic-section-link.ativo{background:var(--card);color:var(--teal);border-color:var(--line)}

/* Seções internas */
.view-section{margin:0 0 1.6rem;scroll-margin-top:7.5rem}
.section-head{margin:0 0 1rem}
.eyebrow{font-size:.63rem;font-weight:800;letter-spacing:.13em;text-transform:uppercase;color:var(--teal);margin:0 0 .4rem}
.section-head h3{font:700 clamp(1.25rem,2vw,1.6rem)/1.2 var(--serif);letter-spacing:-.015em;
  color:var(--ink);margin:0 0 .35rem}
.section-head p{font-size:.82rem;color:var(--text2);margin:0;max-width:70ch}
.count-pill{display:inline-block;margin-top:.6rem;font-size:.7rem;font-weight:800;color:var(--teal);
  background:var(--teal-soft);border-radius:7px;padding:.3rem .6rem}

/* Avisos */
.notice{display:flex;gap:.7rem;align-items:flex-start;border:1px solid #ecd9ae;border-radius:10px;
  background:var(--amber-soft);padding:.75rem .9rem;margin:.5rem 0 1rem;font-size:.76rem;color:var(--text2)}
.notice-icon{flex:none;width:18px;height:18px;border-radius:50%;background:#e3b869;color:#fff;
  display:grid;place-items:center;font:800 .7rem/1 system-ui,sans-serif}
.notice strong{color:var(--ink)}
.notice-blue{background:var(--blue-soft);border-color:#cadcf1}
.notice-blue .notice-icon{background:var(--blue)}

/* Mapa mental — placa navy */
.study-board{background:var(--navy);color:#eaf2f7;border-radius:var(--r);padding:1.15rem;margin:.8rem 0}
.study-board-head{display:flex;justify-content:space-between;gap:1rem;align-items:baseline;margin-bottom:.9rem}
.study-board-head strong{font-size:.82rem;color:#fff}
.study-board-head span{font-size:.64rem;letter-spacing:.08em;text-transform:uppercase;color:#8fb0c4}
.memory-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:.7rem}
.memory-card{background:var(--navy-2);border:1px solid #2a5269;border-radius:11px;padding:.95rem;min-width:0}
.memory-card.featured{background:#e7f3f1;color:#123047;border-color:#bcded8}
.memory-top{display:flex;justify-content:space-between;gap:.5rem;align-items:baseline;margin-bottom:.5rem}
.memory-ref{font-size:.6rem;font-weight:800;letter-spacing:.08em;text-transform:uppercase;color:#9fc2d4}
.memory-card.featured .memory-ref{color:#1f6f69}
.memory-index{font-size:.6rem;color:#8fb0c4;white-space:nowrap}
.memory-card.featured .memory-index{color:#4e8c85}
.memory-card h3{font:700 1.05rem/1.2 var(--serif);margin:0 0 .35rem;color:#fff}
.memory-card.featured h3{color:#123047}
.memory-card p{font-size:.76rem;margin:0 0 .3rem;line-height:1.5;color:#d5e4ed}
.memory-card.featured p{color:#35525f}
.memory-card p.micro{font-size:.68rem;color:#9fc2d4;margin-top:.4rem}
.memory-card.featured p.micro{color:#5a7b78}
.memory-card b{color:#fff;font-weight:800}
.memory-card.featured b{color:#1f6f69}
.chips{display:flex;gap:.3rem;flex-wrap:wrap;margin-top:.55rem}
.chips span{font-size:.66rem;font-weight:700;background:#d8ebe7;color:#17665f;border-radius:6px;padding:.22rem .42rem}
.quick-rules{margin-top:.7rem;border:1px solid #2a5269;border-radius:10px;padding:.7rem .8rem;background:rgba(255,255,255,.03)}
.quick-rules strong{font-size:.68rem;letter-spacing:.08em;text-transform:uppercase;color:#9fc2d4}
.quick-rules p{font-size:.7rem;margin:.35rem 0 0;color:#c9dce7;line-height:1.55}
.quick-rules b{color:#fff}

/* Teste de lembrança */
.recall{display:flex;justify-content:space-between;align-items:center;gap:1rem;
  border:1px solid var(--line);border-left:3px solid var(--teal);border-radius:10px;
  background:var(--card);padding:.9rem 1rem;margin:1rem 0 0}
.recall-label{font-size:.62rem;font-weight:800;letter-spacing:.1em;text-transform:uppercase;color:var(--teal)}
.recall-question{font:700 1rem/1.3 var(--serif);color:var(--ink);margin-top:.25rem}
.recall-answer{display:none;font-size:.8rem;color:var(--text2);margin-top:.4rem;padding-top:.4rem;border-top:1px dashed var(--line)}
.recall.revelada .recall-answer{display:block}
.reveal{flex:none;border:1px solid var(--teal);background:var(--card);color:var(--teal);
  border-radius:8px;padding:.45rem .75rem;font-size:.72rem;font-weight:800;cursor:pointer}
.reveal:hover{background:var(--teal-soft)}

/* Roteiro de estudo + trechos */
.lesson-layout{display:grid;grid-template-columns:210px minmax(0,1fr);gap:1rem;align-items:start}
.lesson-outline{position:sticky;top:8rem;border:1px solid var(--line);border-radius:12px;background:var(--card);padding:.7rem;
  scrollbar-width:none;-ms-overflow-style:none}
.lesson-outline::-webkit-scrollbar{display:none}
.lesson-outline a{display:grid;grid-template-columns:26px 1fr;gap:.45rem;align-items:baseline;
  padding:.42rem .35rem;border-radius:7px;text-decoration:none;color:var(--text2);font-size:.73rem;line-height:1.3}
.lesson-outline a:hover{background:var(--bg);color:var(--ink)}
.outline-n{font-size:.68rem;font-weight:800;color:var(--teal);font-variant-numeric:tabular-nums}
.lesson-list{display:grid;gap:.75rem}
.lesson-list-sequencia{margin-top:.85rem}
.lesson-card{scroll-margin-top:8rem;background:var(--card);border:1px solid var(--line);border-radius:12px;
  padding:1rem 1.15rem;box-shadow:var(--shadow)}
.lesson-card-head{display:flex;gap:.7rem;align-items:flex-start}
.lesson-card-head>div{flex:1;min-width:0}
.lesson-number{flex:none;width:26px;height:26px;border-radius:7px;background:var(--teal-soft);color:var(--teal);
  display:grid;place-items:center;font-size:.7rem;font-weight:800;font-variant-numeric:tabular-nums}
.lesson-ref{font-size:.6rem;font-weight:800;letter-spacing:.1em;text-transform:uppercase;color:var(--muted)}
.lesson-card h3{font:700 1.08rem/1.25 var(--serif);color:var(--ink);margin:.15rem 0 .5rem}
.lesson-copy p{font-size:.82rem;color:var(--text2);margin:0 0 .5rem;line-height:1.6}
.lesson-copy p:last-child{margin-bottom:0}
.lesson-copy strong{color:var(--teal);font-weight:800}

/* Evidência / incidências */
.inc-overview{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:.6rem;margin:0 0 1rem}
.inc-stat{background:var(--card);border:1px solid var(--line);border-radius:11px;padding:.75rem .8rem;min-width:0}
.inc-stat b{display:block;font:700 1.35rem/1.1 var(--serif);color:var(--teal);font-variant-numeric:tabular-nums}
.inc-stat span{display:block;font-size:.68rem;color:var(--muted);line-height:1.3;margin-top:.25rem}
.inc-tools{display:flex;justify-content:space-between;gap:1rem;align-items:center;flex-wrap:wrap;margin-bottom:.8rem}
.filters{display:flex;gap:.35rem;flex-wrap:wrap}
.filters button{border:1px solid var(--line);background:var(--card);color:var(--text2);border-radius:8px;
  padding:.38rem .65rem;font-size:.72rem;font-weight:700;cursor:pointer}
.filters button:hover{background:var(--bg)}
.filters button.active{background:var(--navy);border-color:var(--navy);color:#fff}
.filters button span{font-size:.62rem;opacity:.8}
.sort-note{font-size:.68rem;color:var(--muted)}
.inc-list{display:grid;gap:.55rem}
.inc-card{display:flex;gap:.85rem;align-items:flex-start;background:var(--card);border:1px solid var(--line);
  border-radius:11px;padding:.8rem 1rem;box-shadow:var(--shadow)}
.freq-badge{flex:none;min-width:38px;text-align:center;font-size:.78rem;font-weight:800;color:var(--muted);
  background:#eef1f5;border-radius:8px;padding:.3rem .35rem;font-variant-numeric:tabular-nums}
.freq-badge.freq-media{background:var(--blue-soft);color:var(--blue)}
.freq-badge.freq-alta{background:var(--amber-soft);color:var(--amber)}
.inc-body{min-width:0;flex:1}
.inc-title{font-size:.92rem;font-weight:800;color:var(--ink);margin:0 0 .25rem;line-height:1.3}
.inc-text{font-size:.82rem;color:var(--ink);margin:0 0 .35rem;line-height:1.5}
.inc-text strong{color:var(--teal);font-weight:800}
.inc-meta{display:flex;gap:.45rem;align-items:baseline;flex-wrap:wrap}
.inc-meta-label{font-size:.6rem;font-weight:800;letter-spacing:.09em;text-transform:uppercase;color:var(--muted)}
.qid{font-size:.72rem;color:var(--muted)}
.source-note{font-size:.7rem;color:var(--muted);margin:.8rem 0 0;font-style:italic}

/* Questões, pegadinhas, fontes — listas enxutas */
.bloco{margin:.8rem 0!important;border-top:1px solid var(--line)!important;padding-top:.8rem!important}
.bloco ul{font-size:.82rem}
.bloco strong{color:var(--teal)}

/* Lateral recolhível: mais espaço para leitura quando o usuário pede. */
.nav-collapse{width:100%;margin:0 0 .55rem;padding:.4rem .6rem;border:1px solid var(--line);
  border-radius:8px;background:var(--card);color:var(--muted);font-size:.7rem;
  font-weight:700;cursor:pointer;text-align:left}
.nav-collapse:hover{background:var(--teal-soft);color:var(--teal)}
.nav-expand{flex:none;width:32px;height:32px;border:1px solid var(--line);border-radius:8px;
  background:var(--card);color:var(--teal);font-size:1rem;font-weight:800;cursor:pointer}
.nav-expand:hover{background:var(--teal-soft)}
body.nav-recolhida .layout{grid-template-columns:minmax(0,1fr);gap:0}
body.nav-recolhida .nav{display:none}
body.nav-recolhida .nav-expand{display:grid;place-items:center}
@media(max-width:720px){.nav-collapse,.nav-expand{display:none!important}}

/* Resumo do tópico na lateral */
.topic-pulse{background:var(--card);border:1px solid var(--line);border-radius:12px;
  padding:.75rem .8rem .85rem;margin-bottom:.7rem;box-shadow:var(--shadow)}
.topic-pulse .nav-titulo{margin:0 0 .5rem;color:var(--muted)}
.pulse-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:.35rem}
.pulse-grid div{background:var(--bg);border-radius:8px;padding:.4rem .5rem;min-width:0}
.pulse-grid b{display:block;font-size:1rem;line-height:1.1;color:var(--ink);font-variant-numeric:tabular-nums}
.pulse-grid span{display:block;font-size:.6rem;color:var(--muted);line-height:1.2;margin-top:.12rem}
.pulse-note{font-size:.66rem;color:var(--muted);line-height:1.45;margin:.6rem 0}
.pulse-cta{width:100%;padding:.5rem .6rem;border:0;border-radius:9px;background:var(--teal);color:#fff;
  font-size:.74rem;font-weight:800;cursor:pointer}
.pulse-cta:hover{background:#185a55}

/* Com uma ficha aberta, o contexto do concurso e o cabeçalho da disciplina
   saem de cena: o breadcrumb e o cartão-herói passam a contar a história. */
body.tem-selecao .topo{display:none}
body.tem-selecao .disciplina.selected-path .disc-head,
body.tem-selecao .grupo.selected-path .grupo-head{display:none}
body.tem-selecao .topico.selecionado>summary{display:none}
body.tem-selecao .disciplina.selected-path,
body.tem-selecao .topico.selecionado{border-color:var(--line);box-shadow:none}
body.tem-selecao .breadcrumb{margin-top:.15rem}

/* Índice central: acordeão largo, sem grade de colunas espremidas.
   O root (CC-x/CE) abre uma lista vertical de grupos; cada grupo abre
   seus assuntos numa grade de largura total. */
.indice-assuntos{margin-top:1.5rem;border-top:1px solid var(--line);padding-top:1.2rem}
.indice-assuntos>h3{font:700 1.15rem/1.2 var(--serif);color:var(--ink);margin:0 0 .9rem}
#visao-geral .tree{border:0;padding:0;background:transparent;max-height:none;overflow:visible;
  display:grid;gap:1.5rem}
#visao-geral .nav-area{margin:0;min-width:0;display:flex;flex-direction:column;gap:.55rem}
#visao-geral .nav-area>.nav-titulo{margin:0;font-size:.66rem;letter-spacing:.12em;color:var(--muted)}
#visao-geral .tree-group{margin:0;border:1px solid var(--line);border-radius:12px;background:var(--card);
  overflow:hidden;box-shadow:var(--shadow)}
#visao-geral .tree-group[open],#visao-geral .tree-group.grupo-aberto{border-color:var(--teal)}
#visao-geral .tree-group>summary,
#visao-geral .tree-branch>summary{list-style:none;cursor:pointer;display:grid;align-items:center;
  gap:.65rem;color:var(--ink);min-width:0;border-radius:0;
  grid-template-columns:auto minmax(0,1fr) auto}
#visao-geral .tree-group>summary{padding:.8rem .95rem;background:var(--card)}
#visao-geral .tree-group>summary:hover{background:var(--teal-soft)}
#visao-geral summary:focus-visible{outline:2px solid var(--teal);outline-offset:-2px}
#visao-geral .tree-branch>summary{padding:.62rem .95rem;background:transparent;font-weight:700}
#visao-geral .tree-branch>summary:hover{background:var(--bg)}
#visao-geral .tree-branch[open]>summary{background:var(--bg)}
#visao-geral .group-code{display:inline-flex;align-items:center;justify-content:center;min-width:3.3rem;
  padding:.12rem .38rem;border-radius:6px;font-size:.62rem;font-weight:800;letter-spacing:.02em;
  white-space:nowrap;color:var(--teal);background:var(--teal-soft);font-variant-numeric:tabular-nums}
#visao-geral .tree-group>summary .group-code{background:var(--navy);color:#fff;font-size:.68rem;
  padding:.24rem .45rem}
#visao-geral .group-title{min-width:0;line-height:1.3;overflow-wrap:anywhere}
#visao-geral .tree-group>summary .group-title{font:700 1rem/1.25 var(--serif);letter-spacing:-.01em}
#visao-geral .group-meta{display:flex;align-items:center;gap:.5rem;white-space:nowrap;font-size:.67rem;
  color:var(--muted);font-weight:650}
#visao-geral .group-progress{display:inline-block;min-width:2.5rem;text-align:center;padding:.1rem .35rem;
  border-radius:6px;background:var(--bg);border:1px solid var(--line);color:var(--text2);
  font-size:.63rem;font-weight:800;font-variant-numeric:tabular-nums}
#visao-geral .tree-group>summary .group-progress{background:var(--teal-soft);border-color:transparent;
  color:var(--teal)}
#visao-geral .chevron{display:inline-block;font-size:.9rem;line-height:1;color:var(--muted);
  transition:transform .18s ease}
@media(prefers-reduced-motion:reduce){#visao-geral .chevron{transition:none}}
#visao-geral .tree-branch[open]>summary .chevron{transform:rotate(90deg)}

/* Root com grupos (CE): cada grupo é uma linha; o painel aberto ocupa a largura toda. */
#visao-geral .tree-group>.tree-children.tree-children-grupos{display:block;margin:0;padding:0;
  border:0;border-top:1px solid var(--line)}
#visao-geral .tree-children-grupos>.tree-branch{margin:0;border:0;border-radius:0;background:var(--card);
  border-bottom:1px solid var(--line)}
#visao-geral .tree-children-grupos>.tree-branch:last-child{border-bottom:0}
#visao-geral .tree-children-grupos>.tree-branch>.tree-children,
#visao-geral .tree-group>summary+.tree-children:not(.tree-children-grupos){
  margin:0;padding:.75rem .95rem .85rem;border:0;border-top:1px solid var(--line);background:var(--bg);
  display:grid;grid-template-columns:repeat(auto-fill,minmax(240px,1fr));gap:.55rem}

/* Cartão de assunto dentro da grade. */
#visao-geral .topic-link{display:grid;grid-template-columns:minmax(0,1fr) auto;
  grid-template-areas:"main count" "status metrics";gap:.3rem .5rem;align-items:start;
  text-align:left;width:100%;min-width:0;border:1px solid var(--line);border-radius:10px;
  background:var(--card);padding:.65rem .75rem;color:var(--ink);cursor:pointer}
#visao-geral .topic-link:hover{background:var(--teal-soft);border-color:var(--teal)}
#visao-geral .topic-link.active{background:var(--teal-soft);border-color:var(--teal);color:var(--teal)}
/* Em andamento (status em-mapeamento): cor própria no cartão. */
#visao-geral .topic-link[data-status="em-mapeamento"]{background:var(--teal-soft);border-color:var(--teal);box-shadow:inset 4px 0 0 var(--teal)}
#visao-geral .topic-link[data-status="em-mapeamento"] .topic-code{background:var(--card);color:var(--teal)}
.topic-link[data-status="em-mapeamento"]{box-shadow:inset 3px 0 0 var(--teal)}
#visao-geral .topic-main{grid-area:main;min-width:0;display:block}
#visao-geral .topic-code{display:inline-block;font-size:.6rem;font-weight:800;letter-spacing:.03em;
  color:var(--teal);background:var(--teal-soft);padding:.1rem .38rem;border-radius:5px;
  margin-bottom:.22rem;width:max-content}
#visao-geral .topic-title{display:block;font-size:.82rem;line-height:1.32;font-weight:650;
  overflow-wrap:anywhere}
#visao-geral .topic-count{grid-area:count;font-size:.7rem;font-weight:800;color:var(--text2);
  white-space:nowrap;font-variant-numeric:tabular-nums}
#visao-geral .topic-status{grid-area:status;font-size:.63rem;font-weight:700;color:var(--amber);
  white-space:nowrap}
#visao-geral .topic-status.ready{color:var(--teal)}
#visao-geral .topic-nav-metrics{grid-area:metrics;justify-self:end;font-size:.63rem;color:var(--muted);
  white-space:nowrap;font-variant-numeric:tabular-nums}
#visao-geral .topic-link.active .topic-code{background:var(--card)}
#visao-geral .topic-link:focus-visible{outline:2px solid var(--teal);outline-offset:1px}
html.modo-escuro #visao-geral .tree-group>summary:hover{background:#213746}
html.modo-escuro #visao-geral .topic-link:hover{background:#1d3443;border-color:#3f8f88}
html.modo-escuro #visao-geral .topic-link.active{background:#1b3a47;border-color:#3f8f88;color:#d5f1ec}
html.modo-escuro #visao-geral .topic-link.active .topic-code{background:#e7f3f1;color:#17605a}
html.modo-escuro #visao-geral .topic-status{color:#e2a85a}
html.modo-escuro #visao-geral .topic-status.ready{color:#6fc7bd}

@media(max-width:760px){
  #visao-geral .group-count{display:none}
  #visao-geral .tree-group>summary{padding:.72rem .8rem}
  #visao-geral .tree-branch>summary{padding:.58rem .8rem}
  #visao-geral .tree-children-grupos>.tree-branch>.tree-children,
  #visao-geral .tree-group>summary+.tree-children:not(.tree-children-grupos){
    padding:.6rem .8rem .7rem;grid-template-columns:1fr}
  #visao-geral .group-title{font-size:.82rem}
  #visao-geral .tree-group>summary .group-title{font-size:.93rem}
}

@media(max-width:980px){
  .lesson-layout{grid-template-columns:1fr}
  .lesson-outline{position:static;display:flex;gap:.3rem;overflow:auto;padding:.4rem}
  .lesson-outline a{white-space:nowrap}
  .inc-overview{grid-template-columns:repeat(2,minmax(0,1fr))}
}
@media(max-width:760px){
  .app-header{flex-wrap:wrap;padding:.55rem .8rem;gap:.5rem}
  .layout{padding:.8rem;gap:1rem}
  .nav{position:static;top:auto}
  .memory-grid{grid-template-columns:1fr}
  .topic-hero{padding:1.1rem}
  .topic-hero h2{font-size:1.5rem}
  .recall{flex-direction:column;align-items:stretch}
  .reveal{align-self:flex-start}
}
@media print{.app-header,.topic-nav,.topic-mode,.breadcrumb{display:none!important}
  #conteudo .topico{display:block!important}.topic-hero{border:1px solid #999}}

/* Redesenho wizard — escopo global das fichas (aprovado no piloto do CE-7.5).
   Tokens: papel neutro, tinta-caneta, carimbo âmbar de incidência, teal de ação.
   Sem eyebrows em caixa alta, stepper numerado (sequência real de estudo),
   alvos >=44px, texto >=12px, tabular-nums. */
.cartao{--p-ink:#14213D;--p-teal:#0F766E;--p-teal-bg:#CCFBF1;--p-amber:#92400E;--p-amber-bg:#FEF3C7;--p-line:#D8DEE9;color:var(--p-ink)}
.cartao .topic-mode{display:none}
.cartao .topic-hero{border:1px solid var(--p-line);border-radius:18px;box-shadow:0 12px 32px rgba(20,33,61,.10);padding:1.6rem 1.7rem;background:#fff}
.cartao .hero-kicker{display:none}
.cartao .hero-code{background:var(--p-ink);color:#fff;font-size:.8rem;padding:.35rem .65rem;border-radius:999px;letter-spacing:0}
.cartao .topic-hero h2{font-family:system-ui,-apple-system,"Segoe UI",sans-serif;font-weight:800;font-size:clamp(1.7rem,3vw,2.4rem);color:var(--p-ink);letter-spacing:-.02em}
.cartao .hero-desc{color:#3D4E6B;font-size:1rem;max-width:65ch}
.cartao .hero-stat{font-size:.9rem;min-height:44px;align-items:center;border:1px solid var(--p-line);background:#fff;border-radius:10px;padding:.55rem .8rem}
.cartao .hero-stat b{font-size:1.05rem;font-variant-numeric:tabular-nums;color:var(--p-ink)}
.cartao .hero-stat.destaque{background:var(--p-amber-bg);border-color:#D97706;color:var(--p-amber);font-weight:700}
.cartao .hero-stat.destaque b{color:var(--p-amber)}
.cartao .topic-nav{counter-reset:passo;border-bottom:2px solid var(--p-line);overflow-x:visible;flex-wrap:wrap}
.cartao .topic-section-link{counter-increment:passo;min-height:44px;display:inline-flex;align-items:center;gap:.5rem;padding:.55rem 1rem;border:1.5px solid var(--p-line);border-radius:999px;font-size:.95rem;font-weight:650;color:var(--p-ink);background:#fff}
.cartao .topic-section-link::before{content:counter(passo);width:24px;height:24px;border-radius:50%;background:var(--p-teal-bg);color:var(--p-teal);display:grid;place-items:center;font-size:.8rem;font-weight:800;font-variant-numeric:tabular-nums}
.cartao .topic-section-link.ativo{background:var(--p-ink);color:#fff;border-color:var(--p-ink)}
.cartao .topic-section-link.ativo::before{background:#fff;color:var(--p-ink)}
.cartao .eyebrow{display:none}
.cartao .section-head h3{font-family:system-ui,-apple-system,"Segoe UI",sans-serif;font-weight:750;color:var(--p-ink)}
.cartao .section-head p{color:#3D4E6B;font-size:.95rem}
.cartao .lesson-card{border:1px solid var(--p-line);border-radius:16px;background:#fff}
.cartao .lesson-list .lesson-card:first-child{border-left:8px solid #D97706}
.cartao .lesson-card h3{font-family:system-ui,-apple-system,"Segoe UI",sans-serif;font-weight:750;font-size:1.15rem;color:var(--p-ink)}
.cartao .lesson-copy p{font-size:.95rem;color:#24344E}
.cartao .freq-badge{background:var(--p-amber-bg);color:var(--p-amber);border:1.5px solid #D97706;font-size:.9rem;font-weight:800;padding:.35rem .65rem;border-radius:999px;font-variant-numeric:tabular-nums}
.cartao .recall-label{letter-spacing:0;text-transform:none;font-size:.85rem}
.cartao .reveal{min-height:44px;padding:.55rem 1.1rem}
/* Deck do teste rápido (estilo Anki, sem agendamento): rolagem lateral com snap. */
.cartao .recall-deck{margin-top:1rem;border:1px solid var(--line);border-left:4px solid var(--teal);border-radius:14px;background:var(--card);padding:.95rem 1.05rem}
.cartao .recall-deck-head{display:flex;justify-content:space-between;align-items:baseline;gap:1rem}
.cartao .recall-count{font-weight:800;color:var(--teal);font-variant-numeric:tabular-nums;font-size:.95rem}
.cartao .recall-viewport{display:flex;overflow-x:auto;scroll-snap-type:x mandatory;scrollbar-width:none;margin-top:.5rem;border-radius:8px}
.cartao .recall-viewport::-webkit-scrollbar{display:none}
.cartao .recall-viewport:focus-visible{outline:2px solid var(--teal);outline-offset:2px}
.cartao .recall-card{display:block;flex:0 0 100%;scroll-snap-align:start;scroll-snap-stop:always;border:0;background:transparent;padding:.45rem .15rem;min-height:6.5rem;margin:0}
.cartao .recall-card .recall-question{font:700 1.08rem/1.35 var(--serif);color:var(--ink)}
.cartao .recall-card .recall-answer{font-size:.98rem;color:var(--text2)}
.cartao .recall-nav{display:flex;gap:.5rem;align-items:center;margin-top:.7rem}
.cartao .deck-btn{min-height:44px;padding:.55rem 1.15rem;border-radius:999px;border:1.5px solid var(--teal);background:var(--card);color:var(--teal);font-weight:700;font-size:.95rem;cursor:pointer}
.cartao .deck-btn.primario{background:var(--teal);color:#fff}
.cartao .deck-btn:disabled{opacity:.35;cursor:default}
.cartao .deck-reveal{margin:0 auto}
.cartao .deck-reveal.unico{margin:0 auto}
/* Wizard (piloto C): uma etapa por vez, progresso e Voltar/Continuar no rodapé. */
.cartao .topic-nav{flex-wrap:nowrap}
.cartao .topic-section-link{flex:1 1 0;min-width:0;justify-content:center;text-align:center;padding:.5rem .25rem;font-size:.85rem;white-space:normal;line-height:1.15}
.cartao .view-section{min-height:45vh}
.cartao .wizard-nav{position:sticky;bottom:0;z-index:5;display:flex;align-items:center;gap:.8rem;background:#fff;border-top:2px solid var(--p-line);padding:.8rem .2rem;margin-top:1.2rem}
.cartao .wizard-btn{min-height:48px;padding:.6rem 1.4rem;border-radius:999px;border:1.5px solid var(--p-line);background:#fff;color:var(--p-ink);font-weight:700;font-size:1rem;cursor:pointer}
.cartao .wizard-btn:disabled{opacity:.35;cursor:default}
.cartao .wizard-btn.primario{background:var(--p-ink);color:#fff;border-color:var(--p-ink);margin-left:auto}
.cartao .wizard-status{margin:0 auto;font-weight:700;color:#3D4E6B;font-variant-numeric:tabular-nums;font-size:.95rem}
"""


JS = """
// Garantir que todos os tópicos começam fechados ao carregar a página
document.addEventListener('DOMContentLoaded', () => {
  document.querySelectorAll('.topico').forEach(t => {
    if (t.hasAttribute('open') && !t.classList.contains('selecionado')) t.removeAttribute('open');
  });
});

const busca = document.getElementById('busca');
const botoesStatus = document.querySelectorAll('[data-filtro]');
const botoesFreq = document.querySelectorAll('[data-freq]');
const botoesScore = document.querySelectorAll('[data-score-filtro]');
const btnErros = document.getElementById('meus-erros');
const btnLimpar = document.getElementById('limpar-filtros');
const btnExpandir = document.getElementById('expandir-todos');
const vazioGeral = document.getElementById('vazio-geral');
let filtro = 'todos';
let freq = 'todas';
let scoreFiltro = 'todos';
let soErros = false;

// Erros refeitos (localStorage)
function vazioDados() { return { refeitos: Object.create(null) }; }
let dados = vazioDados();
try {
  const s = localStorage.getItem('mapa-dados');
  if (s) {
    const salvo = JSON.parse(s);
    if (salvo && typeof salvo === 'object' && !Array.isArray(salvo)) {
      if (salvo.refeitos && typeof salvo.refeitos === 'object') dados.refeitos = salvo.refeitos;
    }
  }
} catch (e) { /* navegação restrita */ }
function salvar() { try { localStorage.setItem('mapa-dados', JSON.stringify(dados)); } catch (e) { /* navegação restrita */ } }
function normalizarBusca(texto) {
  return String(texto || '').normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLocaleLowerCase('pt-BR');
}

const assuntos = [...document.querySelectorAll('.topico')];
const assuntosPorId = new Map(assuntos.map(t => [t.dataset.assunto, t]));
const overview = document.getElementById('visao-geral');
const btnOverview = document.getElementById('show-overview');
const menuToggle = document.getElementById('menu-toggle');
let assuntoSelecionado = '';
let visaoGeralAtiva = false;

function limparSelecao() {
  assuntoSelecionado = '';
  document.body.classList.remove('tem-selecao');
  document.querySelectorAll('.selected-path').forEach(el => el.classList.remove('selected-path'));
  assuntos.forEach(t => { t.classList.remove('selecionado'); t.open = false; });
  document.querySelectorAll('[data-topic-target]').forEach(b => {
    b.classList.remove('active');
    b.removeAttribute('aria-current');
  });
}

function definirPulse(questoes, erros, padroes, max) {
  const p = (id, valor) => { const el = document.getElementById(id); if (el) el.textContent = valor; };
  p('pulse-questoes', questoes);
  p('pulse-erros', erros);
  p('pulse-padroes', padroes);
  p('pulse-max', max);
}

// Seção que abre ao escolher um assunto: legado ainda usa "Como decorar";
// formato 2 abre em "Matéria" (não tem a aba Como decorar).
function secaoPadrao(cartao) {
  if (cartao?.querySelector('.topic-section-link[data-section-target^="sec-decore-"]')) return 'decore';
  if (cartao?.querySelector('.topic-section-link[data-section-target^="sec-materia-"]')) return 'materia';
  return '';
}
function selecionarAssunto(id, atualizarHash = true, voltarTopo = true) {
  const alvo = assuntosPorId.get(String(id));
  if (!alvo || alvo.hidden) return false;
  visaoGeralAtiva = false;
  if (overview) overview.hidden = true;
  limparSelecao();
  document.body.classList.add('tem-selecao');
  assuntoSelecionado = String(id);
  const crumb = document.getElementById('crumb-atual');
  if (crumb) crumb.textContent = assuntoSelecionado;
  const crumbArea = document.getElementById('crumb-area');
  if (crumbArea) crumbArea.textContent = assuntoSelecionado.startsWith('CE-')
    ? 'Conhecimentos específicos' : 'Conhecimentos comuns';
  definirPulse(
    alvo.dataset.questoes || '0',
    alvo.dataset.erros || '0',
    String(alvo.querySelectorAll('.inc-card').length),
    (alvo.dataset.inc || '0') + '×'
  );
  alvo.classList.add('selecionado');
  alvo.open = true;
  let pai = alvo.parentElement;
  while (pai && pai.id !== 'conteudo') {
    if (pai.matches('.grupo,.disciplina')) pai.classList.add('selected-path');
    if (pai.matches('details')) pai.open = true;
    pai = pai.parentElement;
  }
  document.querySelectorAll('[data-topic-target]').forEach(b => {
    const ativo = b.dataset.topicTarget === assuntoSelecionado;
    b.classList.toggle('active', ativo);
    if (ativo) b.setAttribute('aria-current', 'page');
    else b.removeAttribute('aria-current');
  });
  if (menuToggle && window.matchMedia('(max-width: 720px)').matches) {
    document.body.classList.remove('nav-open');
    menuToggle.setAttribute('aria-expanded', 'false');
  }
  if (atualizarHash) {
    const secao = secaoPadrao(alvo);
    history.replaceState(null, '', `#${encodeURIComponent(assuntoSelecionado)}${secao ? '/' + secao : ''}`);
    sincronizarUrl();
  }
  const chavePadrao = secaoPadrao(alvo);
  const linkPadrao = chavePadrao
    ? alvo.querySelector(`.topic-section-link[data-section-target^="sec-${chavePadrao}-"]`)
    : null;
  if (linkPadrao) ativarSecao(linkPadrao.dataset.sectionTarget, false);
  if (voltarTopo) window.scrollTo({top: 0, behavior: 'smooth'});
  return true;
}

function mostrarVisaoGeral() {
  visaoGeralAtiva = true;
  limparSelecao();
  definirPulse('—', '—', '—', '—');
  // Nenhuma matéria fica aberta de antemão: só depois de "Ver assuntos".
  document.querySelectorAll('details[data-tree-group]').forEach(g => {
    g.open = false;
    g.classList.remove('grupo-aberto');
  });
  if (overview) overview.hidden = false;
  history.replaceState(null, '', location.pathname + location.search);
  sincronizarUrl();
  if (menuToggle && window.matchMedia('(max-width: 720px)').matches) {
    document.body.classList.remove('nav-open');
    menuToggle.setAttribute('aria-expanded', 'false');
  }
  window.scrollTo({top: 0, behavior: 'smooth'});
}

// O endereço guarda onde o aluno estava: #ASSUNTO/SECAO.
function restaurarDoHash() {
  const cru = decodeURIComponent(location.hash.replace(/^#/, ''));
  if (!cru) return false;
  const [id, secao] = cru.split('/');
  if (!assuntosPorId.has(id)) return false;
  if (overview) overview.hidden = true;
  visaoGeralAtiva = false;
  if (!selecionarAssunto(id, false, false)) return false;
  const card = assuntosPorId.get(id);
  const chave = ['materia', 'decore', 'questoes', 'pegadinhas', 'incidencias', 'fontes'].includes(secao)
    ? secao : secaoPadrao(card);
  const alvo = card?.querySelector(`.topic-section-link[data-section-target^="sec-${chave}-"]`)
    || card?.querySelector('.topic-section-link');
  if (alvo) ativarSecao(alvo.dataset.sectionTarget, false);
  return true;
}
window.addEventListener('hashchange', restaurarDoHash);

// A lateral pode sair de cena durante a leitura e voltar com um clique.
function alternarLateral(recolher) {
  document.body.classList.toggle('nav-recolhida', recolher);
  const expandir = document.getElementById('nav-expand');
  if (expandir) expandir.hidden = !recolher;
  const recolherBtn = document.getElementById('nav-collapse');
  if (recolherBtn) recolherBtn.setAttribute('aria-expanded', String(!recolher));
  try { localStorage.setItem('mapa-lateral', recolher ? 'recolhida' : 'aberta'); } catch (e) {}
}
document.getElementById('nav-collapse')?.addEventListener('click', () => alternarLateral(true));
document.getElementById('nav-expand')?.addEventListener('click', () => alternarLateral(false));
try {
  if (localStorage.getItem('mapa-lateral') === 'recolhida') alternarLateral(true);
} catch (e) {}

btnOverview?.addEventListener('click', mostrarVisaoGeral);
// O breadcrumb navega: o primeiro nível volta à visão geral; o segundo abre
// a matéria do assunto atual na árvore e na visão geral.
document.getElementById('crumb-root')?.addEventListener('click', mostrarVisaoGeral);
document.getElementById('crumb-area')?.addEventListener('click', () => {
  const did = assuntoSelecionado.split('.')[0];
  mostrarVisaoGeral();
  const grupo = [...document.querySelectorAll('[data-tree-group]')]
    .find(el => el.dataset.treeGroup === did);
  if (grupo) {
    grupo.open = true;
    const link = grupo.querySelector('.topic-link:not([hidden])');
    if (link) link.focus({preventScroll: true});
    grupo.scrollIntoView({behavior: 'smooth', block: 'center'});
  }
});
document.getElementById('pulse-revisao')?.addEventListener('click', () => {
  document.getElementById('revisao-rapida')?.click();
  window.scrollTo({top: 0, behavior: 'smooth'});
});
menuToggle?.addEventListener('click', () => {
  const aberto = document.body.classList.toggle('nav-open');
  menuToggle.setAttribute('aria-expanded', String(aberto));
});
document.querySelectorAll('[data-topic-target]').forEach(botao => {
  botao.addEventListener('click', () => selecionarAssunto(botao.dataset.topicTarget));
});
// Abre apenas uma seção da ficha por vez — cada vista responde a uma pergunta.
function ativarSecao(target, rolar = true) {
  const alvo = document.getElementById(target);
  if (!alvo) return;
  const cartao = alvo.closest('.cartao') || alvo;
  cartao.querySelectorAll('.view-section').forEach(s => { s.hidden = s.id !== target; });
  cartao.querySelectorAll('.topic-section-link').forEach(b => {
    b.classList.toggle('ativo', b.dataset.sectionTarget === target);
    b.setAttribute('aria-pressed', String(b.dataset.sectionTarget === target));
  });
  const prefixo = target.replace(/^sec-/, '');
  cartao.querySelectorAll('.mode-tab').forEach(m => {
    const modo = m.dataset.mode;
    m.classList.toggle('ativo', modo === 'incidencias' ? target.includes('incidencias') : !target.includes('incidencias'));
  });
  const wiz = cartao.querySelector('.wizard-nav');
  if (wiz) {
    const links = [...cartao.querySelectorAll('.topic-section-link')];
    const iWizard = links.findIndex(b => b.dataset.sectionTarget === target);
    if (iWizard >= 0) {
      wiz.querySelector('.wizard-status').textContent = `Etapa ${iWizard + 1} de ${links.length}`;
      wiz.querySelector('.wizard-prev').disabled = iWizard <= 0;
      wiz.querySelector('.wizard-next').textContent = iWizard === links.length - 1 ? 'Concluir' : 'Continuar';
    }
  }
  if (assuntoSelecionado && alvo.closest('.topico')?.classList.contains('selecionado')) {
    const chave = ['materia', 'decore', 'questoes', 'pegadinhas', 'incidencias', 'fontes']
      .find(k => target.includes('sec-' + k + '-'));
    if (chave) history.replaceState(null, '', `#${encodeURIComponent(assuntoSelecionado)}/${chave}`);
    sincronizarUrl();
  }
  if (rolar) alvo.scrollIntoView({behavior: 'smooth', block: 'start'});
}
document.querySelectorAll('.topic-section-link').forEach(botao => {
  botao.addEventListener('click', () => ativarSecao(botao.dataset.sectionTarget));
});
document.querySelectorAll('.cartao .wizard-prev,.cartao .wizard-next').forEach(botao => {
  botao.addEventListener('click', () => {
    const cartao = botao.closest('.cartao');
    const links = [...(cartao?.querySelectorAll('.topic-section-link') || [])];
    const atual = links.findIndex(b => b.classList.contains('ativo'));
    if (atual < 0) return;
    if (botao.classList.contains('wizard-prev')) {
      if (atual > 0) ativarSecao(links[atual - 1].dataset.sectionTarget);
    } else if (atual === links.length - 1) {
      mostrarVisaoGeral();
    } else {
      ativarSecao(links[atual + 1].dataset.sectionTarget);
    }
  });
});
document.querySelectorAll('.mode-tab').forEach(botao => {
  botao.addEventListener('click', () => {
    const cartao = botao.closest('.cartao');
    const chave = botao.dataset.mode === 'incidencias' ? 'incidencias' : secaoPadrao(cartao);
    const alvo = [...(cartao?.querySelectorAll('.topic-section-link') || [])]
      .find(b => b.dataset.sectionTarget.startsWith('sec-' + chave + '-'));
    ativarSecao(alvo?.dataset.sectionTarget || '');
  });
});
// Filtros locais do painel de incidências (3+, 2x, 1x).
document.querySelectorAll('.inc-tools [data-filter]').forEach(botao => {
  botao.addEventListener('click', () => {
    const ferramentas = botao.closest('.inc-tools');
    const secao = botao.closest('.view-section');
    ferramentas.querySelectorAll('[data-filter]').forEach(b => b.classList.toggle('active', b === botao));
    const valor = botao.dataset.filter;
    secao?.querySelectorAll('.inc-card').forEach(card => {
      const vezes = Number(card.dataset.vezes || 0);
      const ok = valor === 'all' || (valor === '3' ? vezes >= 3 : vezes === Number(valor));
      card.hidden = !ok;
    });
  });
});
// Teste de lembrança: a resposta só aparece quando o usuário pede.
document.querySelectorAll('.reveal').forEach(botao => {
  botao.addEventListener('click', () => {
    const recall = botao.closest('.recall');
    const aberto = recall?.classList.toggle('revelada') || false;
    botao.setAttribute('aria-expanded', String(aberto));
    botao.textContent = aberto ? 'Ocultar resposta' : 'Revelar resposta';
  });
});
// Deck de teste rápido: rolagem/setas/botões entre cards; revelar é por card.
document.querySelectorAll('.recall-deck').forEach(deck => {
  const viewport = deck.querySelector('.recall-viewport');
  const cards = [...deck.querySelectorAll('.recall-card')];
  if (!viewport || !cards.length) return;
  const count = deck.querySelector('.recall-count');
  const btnPrev = deck.querySelector('.deck-prev');
  const btnNext = deck.querySelector('.deck-next');
  const btnReveal = deck.querySelector('.deck-reveal');
  const reduzMovimento = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  const indiceAtual = () => {
    const largura = viewport.clientWidth || 1;
    return Math.min(cards.length - 1, Math.max(0, Math.round(viewport.scrollLeft / largura)));
  };
  const sincronizar = () => {
    const i = indiceAtual();
    if (count) count.textContent = `${i + 1} / ${cards.length}`;
    if (btnPrev) btnPrev.disabled = i <= 0;
    if (btnNext) btnNext.disabled = i >= cards.length - 1;
    if (btnReveal) {
      const aberto = cards[i].classList.contains('revelada');
      btnReveal.setAttribute('aria-expanded', String(aberto));
      btnReveal.textContent = aberto ? 'Ocultar resposta' : 'Revelar resposta';
    }
  };
  const irPara = alvo => {
    const i = Math.min(cards.length - 1, Math.max(0, alvo));
    viewport.scrollTo({left: i * viewport.clientWidth, behavior: reduzMovimento ? 'auto' : 'smooth'});
  };
  btnPrev?.addEventListener('click', () => irPara(indiceAtual() - 1));
  btnNext?.addEventListener('click', () => irPara(indiceAtual() + 1));
  btnReveal?.addEventListener('click', () => {
    cards[indiceAtual()].classList.toggle('revelada');
    sincronizar();
  });
  let temporizador = null;
  viewport.addEventListener('scroll', () => {
    clearTimeout(temporizador);
    temporizador = setTimeout(sincronizar, 80);
  }, {passive: true});
  viewport.addEventListener('keydown', evento => {
    if (evento.key === 'ArrowRight') { evento.preventDefault(); irPara(indiceAtual() + 1); }
    if (evento.key === 'ArrowLeft') { evento.preventDefault(); irPara(indiceAtual() - 1); }
  });
  sincronizar();
});
// "Ver assuntos" abre só a matéria clicada, dentro do índice central.
document.querySelectorAll('[data-open-group]').forEach(botao => {
  botao.addEventListener('click', () => {
    const did = botao.dataset.openGroup;
    document.querySelectorAll('details[data-tree-group]').forEach(g => {
      g.open = g.dataset.treeGroup === did;
      g.classList.toggle('grupo-aberto', g.open);
    });
    const grupo = document.querySelector(`details[data-tree-group="${CSS.escape(did)}"]`);
    if (!grupo) return;
    const indice = grupo.closest('.indice-assuntos');
    if (indice) indice.scrollIntoView({behavior: 'smooth', block: 'start'});
    const foco = grupo.querySelector(':scope > .tree-children:not(.tree-children-grupos) > .topic-link:not([hidden])')
      || grupo.querySelector(':scope > .tree-children.tree-children-grupos > .tree-branch:not([hidden]) > summary')
      || grupo.querySelector(':scope > summary');
    foco?.focus({preventScroll: true});
  });
});

// IDs estáveis para cada tópico
assuntos.forEach((t, i) => {
  t._tid = t.dataset.tid || `t${i}`;
  t._errosTotal = Number(t.dataset.erros || 0);
  t._temConteudo = !t.querySelector(':scope > .cartao-vazio');
  // Marcar erros refeitos salvos
  const mapa = dados.refeitos[t._tid] || {};
  t.querySelectorAll('li.questao-erro').forEach(li => {
    const id = li.textContent.match(/#(\\d+)/);
    if (id && mapa[id[1]]) li.classList.add('refeito');
  });
});

function marcar(botoes, ativo) {
  botoes.forEach(b => {
    const on = typeof ativo === 'function' ? ativo(b) : b === ativo;
    b.classList.toggle('ativo', on);
    b.setAttribute('aria-pressed', on ? 'true' : 'false');
  });
}

function atualizarVazioGeral(temFiltro = false) {
  const visiveis = [...document.querySelectorAll('.topico')].filter(t => !t.hidden).length;
  const temFiltroAtivo = temFiltro || filtro !== 'todos' || freq !== 'todas' || scoreFiltro !== 'todos' || soErros || document.body.classList.contains('modo-revisao');
  if (vazioGeral) {
    vazioGeral.hidden = !(temFiltroAtivo && visiveis === 0);
    const msg = document.getElementById('vazio-geral-texto');
    if (msg) msg.textContent = freq === '3+' || document.body.classList.contains('modo-revisao')
      ? 'Nenhum assunto com 3+ vezes no filtro atual. Limpe filtros ou use assuntos com incidência menor.'
      : 'Nenhum assunto encontrado com os filtros atuais. Limpe a busca/filtros para voltar.';
  }
}

function sincronizarUrl() {
  const p = new URLSearchParams();
  const q = (busca?.value || '').trim();
  if (q) p.set('q', q);
  if (filtro !== 'todos') p.set('status', filtro);
  if (freq !== 'todas') p.set('freq', freq);
  if (scoreFiltro !== 'todos') p.set('score', scoreFiltro);
  if (soErros) p.set('erros', '1');
  if (document.body.classList.contains('modo-revisao')) p.set('rev', '1');
  const query = p.toString();
  history.replaceState(null, '', location.pathname + (query ? '?' + query : '') + location.hash);
}

function restaurarFiltrosDaUrl() {
  const p = new URLSearchParams(location.search);
  const status = ['todos', 'mapeado', 'pendente'];
  const freqs = ['todas', '3+', '2x', '1x'];
  const scores = ['todos', 'alto'];
  const s = p.get('status');
  const f = p.get('freq');
  const sc = p.get('score');
  filtro = status.includes(s) ? s : 'todos';
  freq = freqs.includes(f) ? f : 'todas';
  scoreFiltro = scores.includes(sc) ? sc : 'todos';
  soErros = p.get('erros') === '1';
  if (busca) busca.value = p.get('q') || '';
  const revisao = p.get('rev') === '1';
  document.body.classList.toggle('modo-revisao', revisao);
  const btnRev = document.getElementById('revisao-rapida');
  btnRev?.classList.toggle('ligado', revisao);
  btnRev?.setAttribute('aria-pressed', String(revisao));
  btnErros.classList.toggle('ligado', soErros);
  btnErros.setAttribute('aria-pressed', String(soErros));
  marcar(botoesStatus, b => b.dataset.filtro === filtro);
  marcar(botoesFreq, b => b.dataset.freq === freq);
  marcar(botoesScore, b => b.dataset.scoreFiltro === scoreFiltro);
}

function aplicar() {
  const q = normalizarBusca(busca.value.trim());
  const selecionadoEl = assuntosPorId.get(assuntoSelecionado);
  let selecionadoForaDoFiltro = false;
  let encontrados = 0;
  document.querySelectorAll('.topico').forEach(el => {
    const conteudo = el.querySelector('.cartao')?.textContent || '';
    const textoBusca = normalizarBusca(`${el.dataset.busca || ''} ${conteudo}`);
    const okBusca = !q || textoBusca.includes(q);
    const okStatus = filtro === 'todos' ||
      (filtro === 'pendente' ? el.dataset.status !== 'mapeado' : el.dataset.status === filtro);
    const n = Number(el.dataset.inc || 0);
    const okFreq = freq === 'todas' || (freq === '3+' ? n >= 3 : n === Number(freq.replace('x','')));
    const okScore = scoreFiltro === 'todos' || Number(el.dataset.score || 0) >= 9;
    const okErro = !soErros || Number(el.dataset.erros || 0) > 0;
    const ok = okBusca && okStatus && okFreq && okScore && okErro;
    if (ok) encontrados++;
    if (el === selecionadoEl && !ok) selecionadoForaDoFiltro = true;
    // O assunto aberto nunca some nem troca sozinho por causa de filtro/busca.
    el.hidden = !ok && el !== selecionadoEl;
  });
  document.querySelectorAll('.grupo').forEach(g => {
    g.hidden = ![...g.querySelectorAll('.topico')].some(t => !t.hidden);
  });
  document.querySelectorAll('.disciplina').forEach(d => {
    d.hidden = ![...d.querySelectorAll('.topico')].some(t => !t.hidden);
  });
  document.querySelectorAll('.topic-link[data-topic-target]').forEach(b => {
    const alvo = assuntosPorId.get(b.dataset.topicTarget);
    b.hidden = !alvo || alvo.hidden;
  });
  document.querySelectorAll('.tree-branch').forEach(branch => {
    const temFilhoVisivel = [...branch.querySelectorAll('.topic-link')].some(b => !b.hidden);
    branch.hidden = !temFilhoVisivel;
    if (q && temFilhoVisivel) branch.open = true;
  });
  const visiveis = encontrados;
  if (!visaoGeralAtiva) {
    const atual = assuntosPorId.get(assuntoSelecionado);
    if (atual && atual.hidden) limparSelecao();
  }
  const temFiltro = !!q || filtro !== 'todos' || freq !== 'todas' || scoreFiltro !== 'todos' || soErros;
  const resultado = document.getElementById('resultado');
  if (resultado) resultado.textContent = temFiltro
    ? visiveis + ' assunto(s) encontrado(s)'
      + (selecionadoForaDoFiltro ? ` · ${assuntoSelecionado} continua aberto fora do filtro atual` : '')
    : '';
  atualizarVazioGeral(temFiltro);
  sincronizarUrl();
}
busca.addEventListener('input', aplicar);
botoesStatus.forEach(b => b.addEventListener('click', () => {
  filtro = b.dataset.filtro;
  marcar(botoesStatus, b);
  aplicar();
}));
botoesFreq.forEach(b => b.addEventListener('click', () => {
  freq = b.dataset.freq;
  marcar(botoesFreq, b);
  aplicar();
}));
botoesScore.forEach(b => b.addEventListener('click', () => {
  scoreFiltro = b.dataset.scoreFiltro;
  marcar(botoesScore, b);
  aplicar();
}));

btnErros.addEventListener('click', () => {
  soErros = !soErros;
  btnErros.classList.toggle('ligado', soErros);
  btnErros.setAttribute('aria-pressed', soErros ? 'true' : 'false');
  if (soErros) {
    filtro = 'todos';
    freq = 'todas';
    scoreFiltro = 'todos';
    marcar(botoesStatus, b => b.dataset.filtro === 'todos');
    marcar(botoesFreq, b => b.dataset.freq === 'todas');
    marcar(botoesScore, b => b.dataset.scoreFiltro === 'todos');
  }
  aplicar();
  if (soErros) document.querySelectorAll('.topico').forEach(t => {
    if (!t.hidden) t.open = true;
  });
});

function limparFiltros() {
  filtro = 'todos'; freq = 'todas'; scoreFiltro = 'todos'; soErros = false;
  document.body.classList.remove('modo-revisao');
  const btnRevisaoAtual = document.getElementById('revisao-rapida');
  if (btnRevisaoAtual) { btnRevisaoAtual.classList.remove('ligado'); btnRevisaoAtual.setAttribute('aria-pressed', 'false'); }
  btnErros.classList.remove('ligado'); btnErros.setAttribute('aria-pressed', 'false');
  if (busca) busca.value = '';
  marcar(botoesStatus, b => b.dataset.filtro === 'todos');
  marcar(botoesFreq, b => b.dataset.freq === 'todas');
  marcar(botoesScore, b => b.dataset.scoreFiltro === 'todos');
  aplicar();
}
btnLimpar?.addEventListener('click', limparFiltros);
document.getElementById('limpar-filtros-2')?.addEventListener('click', limparFiltros);

btnExpandir?.addEventListener('click', () => {
  document.querySelectorAll('.tree-branch:not([hidden])').forEach(branch => { branch.open = true; });
});

// Manter fechados os assuntos não selecionados ao alternar a disciplina.
document.querySelectorAll('details.disciplina').forEach(d => {
  d.addEventListener('toggle', () => {
    d.querySelectorAll('details.topico:not(.selecionado)').forEach(t => { t.open = false; });
  });
});

// Erros refeitos: click no label "Refazer" alterna classe e salva
document.querySelectorAll('.refiz input').forEach(cb => {
  cb.addEventListener('change', e => {
    const li = e.target.closest('li.questao-erro');
    if (!li) return;
    const t = li.closest('.topico');
    if (!t) return;
    const idMatch = li.textContent.match(/#(\\d+)/);
    if (!idMatch) return;
    const id = idMatch[1];
    const mapa = dados.refeitos[t._tid] || (dados.refeitos[t._tid] = Object.create(null));
    if (e.target.checked) mapa[id] = true;
    else { delete mapa[id]; if (!Object.keys(mapa).length) delete dados.refeitos[t._tid]; }
    li.classList.toggle('refeito', e.target.checked);
    salvar();
    // Atualizar contador de erros no botão
    const feitos = dados.refeitos[t._tid] || {};
    const pend = Math.max(0, t._errosTotal - Object.keys(feitos).length);
    const conta = t.querySelector('.conta');
    if (conta) conta.textContent = `${t.dataset.questoes || 0} q · ${pend} e`;
  });
});

// Inicializar checkboxes de refazer
document.querySelectorAll('.topico').forEach(t => {
  const feitos = dados.refeitos[t._tid] || {};
  t.querySelectorAll('li.questao-erro').forEach(li => {
    const idMatch = li.textContent.match(/#(\\d+)/);
    if (idMatch && feitos[idMatch[1]]) {
      const cb = li.querySelector('.refiz input');
      if (cb) cb.checked = true;
    }
  });
});

const btnRevisao = document.getElementById('revisao-rapida');
btnRevisao.addEventListener('click', () => {
  const ativo = document.body.classList.toggle('modo-revisao');
  btnRevisao.classList.toggle('ligado', ativo);
  btnRevisao.setAttribute('aria-pressed', ativo ? 'true' : 'false');
  freq = ativo ? '3+' : 'todas';
  scoreFiltro = 'todos';
  soErros = false;
  btnErros.classList.remove('ligado'); btnErros.setAttribute('aria-pressed', 'false');
  marcar(botoesFreq, b => b.dataset.freq === freq);
  marcar(botoesScore, b => b.dataset.scoreFiltro === 'todos');
  aplicar();
  if (ativo) document.querySelectorAll('.topico').forEach(t => {
    if (!t.hidden) t.open = true;
  });
});

// Onboarding opcional, não bloqueante, replayável; localStorage seguro.
const onboarding = document.getElementById('onboarding');
const onboardingDismiss = document.getElementById('onboarding-dismiss');
const onboardingStart = document.getElementById('onboarding-start');
const onboardingReplay = document.getElementById('onboarding-replay');
const ONBOARDING_KEY = 'onboarding-dismissed:v1';
let onboardingDismissed = false;
try { onboardingDismissed = localStorage.getItem(ONBOARDING_KEY) === '1'; } catch { onboardingDismissed = false; }
// A ajuda abre só quando o usuário pede (botão "Começar aqui").
if (onboarding) onboarding.hidden = true;
function closeOnboarding(remember) {
  if (!onboarding) return;
  onboarding.hidden = true;
  if (remember) { try { localStorage.setItem(ONBOARDING_KEY, '1'); } catch {} }
}
onboardingDismiss?.addEventListener('click', () => {
  closeOnboarding(true);
  onboardingReplay?.focus();
});
onboarding?.addEventListener('keydown', (e) => {
  if (e.key === 'Escape') {
    e.preventDefault();
    closeOnboarding(true);
    onboardingReplay?.focus();
  }
});
onboardingStart?.addEventListener('click', () => {
  closeOnboarding(true);
  const btnRevisaoAtual = document.getElementById('revisao-rapida');
  const buscaAtual = document.getElementById('busca');
  if (buscaAtual) buscaAtual.value = '';
  filtro = 'todos';
  freq = '3+';
  scoreFiltro = 'todos';
  soErros = false;
  document.body.classList.add('modo-revisao');
  btnRevisaoAtual?.classList.add('ligado');
  btnRevisaoAtual?.setAttribute('aria-pressed', 'true');
  btnErros.classList.remove('ligado'); btnErros.setAttribute('aria-pressed', 'false');
  marcar(botoesStatus, b => b.dataset.filtro === 'todos');
  marcar(botoesFreq, b => b.dataset.freq === '3+');
  marcar(botoesScore, b => b.dataset.scoreFiltro === 'todos');
  aplicar();
  document.querySelectorAll('.topico').forEach(t => { if (!t.hidden) t.open = true; });
  btnRevisaoAtual?.focus();
});
onboardingReplay?.addEventListener('click', () => {
  if (!onboarding) return;
  onboarding.hidden = false;
  try { localStorage.removeItem(ONBOARDING_KEY); } catch {}
  const navFiltros = document.getElementById('nav-filtros');
  if (navFiltros && 'open' in navFiltros) navFiltros.open = true;
  onboarding.scrollIntoView({ block: 'start' });
  onboarding.querySelector('h2')?.focus?.({ preventScroll: true });
});

const botoesModo = document.querySelectorAll('[data-modo]');
function aplicarModo(modo) {
  if (modo === 'escuro') {
    document.documentElement.classList.remove('modo-claro');
    document.documentElement.classList.add('modo-escuro');
  } else {
    document.documentElement.classList.remove('modo-escuro');
    document.documentElement.classList.add('modo-claro');
  }
  marcar(botoesModo, b => b.dataset.modo === modo);
  try { localStorage.setItem('mapa-modo', modo); } catch (e) { /* navegação restrita */ }
}
let savedModo = null;
try { savedModo = localStorage.getItem('mapa-modo'); } catch (e) { /* navegação restrita */ }
aplicarModo(savedModo || 'claro');
botoesModo.forEach(b => b.addEventListener('click', () => aplicarModo(b.dataset.modo)));
marcar(botoesStatus, b => b.classList.contains('ativo'));
marcar(botoesFreq, b => b.classList.contains('ativo'));
marcar(botoesScore, b => b.classList.contains('ativo'));
btnErros.setAttribute('aria-pressed', 'false');
btnRevisao.setAttribute('aria-pressed', 'false');
// Refresh restaura busca/filtros e o assunto/seção guardados na URL.
restaurarFiltrosDaUrl();
if (!restaurarDoHash()) mostrarVisaoGeral();
// Cada ficha abre na sua seção padrão (legado: "Como decorar"; formato 2: "Matéria"); a URL pode sobrescrever.
document.querySelectorAll('.mode-tab').forEach(b => {
  b.setAttribute('aria-pressed', String(b.classList.contains('ativo')));
});
document.querySelectorAll('.cartao').forEach(cartao => {
  if (cartao.closest('.topico.selecionado')) return;
  const chave = secaoPadrao(cartao);
  const inicial = chave ? cartao.querySelector(`.topic-section-link[data-section-target^="sec-${chave}-"]`) : null;
  if (inicial) ativarSecao(inicial.dataset.sectionTarget, false);
});
aplicar();
"""


def renderizar(dados: dict[str, Any], bruto: list[dict[str, Any]] | None = None) -> str:
    bruto = bruto or []
    concurso = dados["concurso"]
    stats = estatisticas(dados, bruto)
    conteudo = "".join(
        '<div class="area-bloco">'
        + "".join(_disciplina(dados, did, bruto) for did in a["disciplinas"])
        + "</div>"
        for a in dados["areas"]
    )
    overview_cards: list[str] = []
    for area in dados["areas"]:
        for did in area["disciplinas"]:
            disc = next(d for d in dados["disciplinas"] if d["id"] == did)
            raiz = dados["arvore"][did]
            raiz.setdefault("id", did)
            raiz.setdefault("titulo", disc["nome"])
            folhas = _folhas(_normalizar(raiz))
            feitos, total = _progresso(folhas, bruto)
            q_count = sum(_contagens_assunto(n, bruto)[0] for n in folhas)
            overview_cards.append(
                f'<article class="overview-group{" overview-group--ampla" if did == "CE" else ""}">'
                f'<div class="overview-head"><span class="overview-code">{esc(did)}</span>'
                f'<h3>{esc(disc["nome"])}</h3></div>'
                f'<p>{total} assuntos · {feitos} com mapeamento iniciado · {q_count} questões · peso {esc(disc["peso"])}</p>'
                f'<div class="overview-progress-row">'
                f'<span class="overview-progress" title="{feitos} de {total} assuntos com mapeamento iniciado" '
                f'aria-label="{feitos} de {total} assuntos com mapeamento iniciado" role="img">'
                f'<i style="width:{(round(100 * feitos / total) if total else 0)}%"></i></span>'
                f'<span class="overview-frac">{feitos}/{total}</span></div>'
                f'<button type="button" data-open-group="{esc(did)}">Ver assuntos</button></article>'
            )
    chips = "".join(
        f'<div class="chip"><b>{valor}</b><span>{rotulo}</span></div>'
        for valor, rotulo in [
            (stats["assuntos"], "assuntos"),
            (stats["tocados"], "tocados"),
            (stats["vazios"], "vazios"),
            (stats["questoes"], "questões"),
            (stats["erros"], "erros"),
        ]
    )
    return (
        "<!DOCTYPE html>\n<html lang=\"pt-BR\">\n<head>\n<meta charset=\"utf-8\">\n"
        '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
        f"<title>Mapa de revisão — {esc(concurso['cargo'])}</title>\n"
        f"<style>{CSS}</style>\n</head>\n<body>\n"
        '<a class="skip" href="#conteudo">Pular para o conteúdo</a>\n'
        '<header class="app-header">'
        '<button class="nav-expand" id="nav-expand" type="button" hidden '
        'aria-label="Mostrar barra lateral" title="Mostrar barra lateral">»</button>'
        '<div class="app-brand"><span class="brand-mark">TF</span><div>'
        '<div class="brand-name">Mapa de revisão</div>'
        '<div class="brand-sub">Assistente em Administração · 2026</div>'
        '</div></div>'
        '</header>'
        '<div class="mobile-bar"><button id="menu-toggle" type="button" aria-expanded="false">☰ Matérias e assuntos</button><span class="mobile-title">Revisão IFG</span></div>'
        '<div class="layout"><aside class="nav">'
        '<button class="nav-collapse" id="nav-collapse" type="button" '
        'aria-label="Recolher barra lateral" title="Recolher barra lateral">« Recolher</button>'
        '<section class="topic-pulse" id="topic-pulse" aria-label="Resumo do tópico aberto">'
        '<p class="nav-titulo">Este tópico</p>'
        '<div class="pulse-grid">'
        '<div><b id="pulse-questoes">—</b><span>questões</span></div>'
        '<div><b id="pulse-erros">—</b><span>erros</span></div>'
        '<div><b id="pulse-padroes">—</b><span>padrões</span></div>'
        '<div><b id="pulse-max">—</b><span>mais recorrente</span></div>'
        '</div>'
        '<p class="pulse-note">A proposta separa o que ajuda a memorizar do que serve para investigar recorrências.</p>'
        '<button class="pulse-cta" id="pulse-revisao" type="button">Fazer uma revisão rápida</button>'
        '</section>'
        '<input class="busca" id="busca" type="search" placeholder="Buscar assunto, termo ou #ID..." aria-label="Buscar assunto, termo ou número de questão">'
        '<div class="tree-head"><button type="button" id="show-overview">Visão geral do mapa</button></div>'
        '<details class="nav-filtros" id="nav-filtros" open><summary>Filtros e navegação</summary>'
        '<p class="nav-titulo">Aparência</p>'
        '<div class="filtros">'
        '<button data-modo="claro">Modo claro</button>'
        '<button data-modo="escuro">Modo escuro</button></div>'
        '<p class="nav-titulo">Status</p>'
        '<div class="filtros">'
        '<button data-filtro="todos" class="ativo">Todos</button>'
        '<button data-filtro="mapeado" title="Assuntos com status mapeado">Mapeados</button>'
        '<button data-filtro="pendente">Pendentes</button></div>'
        '<p class="nav-titulo">Filtrar por incidência</p>'
        '<div class="filtros">'
        '<button data-freq="todas" class="ativo">Todas</button>'
        '<button data-freq="3+">3+ vezes</button>'
        '<button data-freq="2x">2 vezes</button>'
        '<button data-freq="1x">1 vez</button></div>'
        '<button class="revisao-btn" id="revisao-rapida">⚡ Revisão rápida (3+ vezes)</button>'
        '<button class="revisao-btn erro-btn" id="meus-erros">'
        f'⚠ Meus erros · {stats["erros"]} em {stats["assuntos_com_erros"]} assunto(s)</button>'
        '<p class="nav-titulo">Prioridade (incidência × peso)</p>'
        '<div class="filtros">'
        '<button data-score-filtro="todos" class="ativo">Todas</button>'
        '<button data-score-filtro="alto">Alta (9+)</button></div>'
        '<p class="legenda">Cobertura: <b>cinza</b> = 0 questão · '
        '<b>âmbar</b> = 1–2 · <b>verde</b> = 3+</p>'
        '<details class="legenda"><summary><b>Estados e termos</b></summary>'
        '<p><code>não mapeado</code> = sem conteúdo registrado; <code>vazio</code> = filtro sem resultado. <code>não mapeado</code> não tem questão mapeada.</p>'
        '<p><b>CC-1..CC-4</b> conhecimentos comuns; <b>CE</b> específicos; <code>CC-1.1</code> assunto. <b>P</b> = incidência × peso; <b>1x/2x/3+</b>; <code>P3+</code>; <b>Alta (9+)</b>. <b>PARTE</b>; <code>CHAVE/TRUQUE</code>; <code>Pegadinhas</code>; <code>Fontes</code>; <code>Fora do resumo</code>.</p>'
        '</details>'
        '<div class="acoes">'
        '<button id="limpar-filtros" title="Limpar todos os filtros e busca">Limpar filtros</button>'
        '<button id="expandir-todos" title="Expandir as matérias e grupos visíveis">Expandir matérias</button>'
        '<button id="onboarding-replay" title="Abrir ajuda de início">Começar aqui</button>'
        '</div>'
        '<p class="resultado" id="resultado" role="status"></p>'
        '</details></aside>'
        '<main id="conteudo" tabindex="-1">'
        '<nav class="breadcrumb" aria-label="Localização no mapa">'
        '<button type="button" class="crumb-link" id="crumb-root">Mapa de revisão</button>'
        '<span class="sep crumb-extra">/</span>'
        '<button type="button" class="crumb-link crumb-extra" id="crumb-area">Conhecimentos específicos</button>'
        '<span class="sep crumb-extra">/</span>'
        '<span class="atual crumb-extra" id="crumb-atual" aria-current="page">CC-2.1</span></nav>'
        '<header class="topo"><div class="topo-inner">'
        f'<div><p class="eyebrow">{esc(concurso["edital"])} · {esc(concurso["banca"])}</p>'
        f'<h1>Mapa de revisão <span>— {esc(concurso["cargo"])}</span></h1>'
        f'<p class="meta">Prova {esc(_data_pt(concurso["prova"]))} · {esc(concurso["local"])} · '
        f'{esc(concurso["regra"])}</p></div>'
        f'<div class="chips">{chips}</div></div></header>'
        '<section class="onboarding" id="onboarding" hidden aria-labelledby="onboarding-title" role="region">'
        '<div class="onboarding-copy">'
        '<h2 id="onboarding-title" tabindex="-1">Mapa de incidência, não caderno de resumo.</h2>'
        f'<p><strong>Veja o que a banca cobra</strong>, quantas vezes, sob qual pegadinha e com qual fonte. <strong>Não inventar</strong>: <code>não mapeado</code> = sem conteúdo registrado; <code>vazio</code> = filtro sem resultado. <code>não mapeado</code> não tem questão mapeada. Assuntos <code>{stats["vazios"]}/{stats["assuntos"]} vazios</code> são honestos.</p>'
        '<ol class="onboarding-steps">'
        '<li>Clique numa <strong>matéria</strong>, depois num <strong>assunto</strong>.</li>'
        '<li>Leia <strong>CHAVE</strong>, <strong>TRUQUE</strong>, <strong>ERRO CLÁSSICO</strong>, <code>PARTE N</code>, <code>Onde já caiu</code>, <code>Pegadinhas</code>, <code>Fontes</code>. Para contexto completo, não ative <strong>Revisão rápida</strong> ainda.</li>'
        '<li>Acelerador opcional: <strong>Revisão rápida</strong> (<code>3+ vezes</code>) filtra e esconde <code>Pegadinhas</code>, <code>Fontes</code>, <code>Questões</code>, <code>cauda</code>; sair com <strong>Revisão rápida</strong> ou <strong>Limpar filtros</strong>.</li>'
        '</ol>'
        '<div class="onboarding-actions">'
        '<button class="onboarding-start" id="onboarding-start">Começar por Revisão rápida</button>'
        '<button class="onboarding-dismiss" id="onboarding-dismiss">Entendi, fechar</button>'
        '</div></div></section>'
        f'<section class="mapa-overview" id="visao-geral" hidden aria-labelledby="overview-title">'
        '<h2 id="overview-title">Visão geral do mapa</h2>'
        '<p>Escolha uma matéria e clique em <strong>Ver assuntos</strong>. Só a matéria selecionada abre — as demais ficam fechadas. Busca e filtros continuam valendo para todo o mapa.</p>'
        f'<div class="overview-groups">{"".join(overview_cards)}</div>'
        '<div class="indice-assuntos"><h3>Índice de assuntos</h3>'
        f'{_nav(dados, bruto)}</div></section>'
        '<div id="vazio-geral" class="vazio-geral" hidden role="status">'
        '<span id="vazio-geral-texto">Nenhum assunto encontrado com os filtros atuais. Limpe a busca/filtros para voltar.</span>'
        '<div class="acoes"><button id="limpar-filtros-2">Limpar filtros</button></div>'
        '</div>'
        + conteudo + '</main></div>'
        f'<footer class="rodape">Fonte da hierarquia: {esc(concurso["fonte"])}. '
        'Gerado por build.py a partir de mapa.json e questoes.jsonl.</footer>'
        f"<script>{JS}</script>\n</body>\n</html>\n"
    )


def main() -> int:
    parser = argparse.ArgumentParser(description="Gera o índice do mapa de revisão.")
    parser.add_argument("--mapa", type=Path, default=DEFAULT_MAP)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    parser.add_argument(
        "--bruto", type=Path, default=DEFAULT_BRUTO,
        help="questoes.jsonl de onde sai a lista de questões de cada assunto",
    )
    args = parser.parse_args()
    dados = carregar(args.mapa)
    bruto = carregar_bruto(args.bruto)
    args.out.write_text(renderizar(dados, bruto), encoding="utf-8")
    stats = estatisticas(dados, bruto)
    divergencias = _divergencias_contagens(dados, bruto)
    print(
        f"OK  {args.out} — {stats['assuntos']} assuntos, "
        f"{stats['com_incidencia']} com incidência, {stats['questoes']} questões, "
        f"{stats['erros']} erros, {len(bruto)} no bruto."
    )
    if divergencias:
        print(f"AVISO: {len(divergencias)} assunto(s) com contagens diferentes no mapa.json:")
        for aviso in divergencias[:10]:
            print(f"  - {aviso}")
        if len(divergencias) > 10:
            print(f"  - ... e mais {len(divergencias) - 10} divergência(s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
