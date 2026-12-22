#!/usr/bin/env python3
"""Reprova card fora do formato 2 (ver AGENTS.md, secao 4)."""
import collections, json, re, sys

# Cards antigos e quantas questoes tinham. Recebeu questao nova: tem de converter.
LEGADOS = {"CC-1.8": 1, "CC-1.9": 9, "CC-2.1": 26, "CC-2.EX": 1, "CC-4.1": 5, "CC-4.4": 6, "CC-4.9": 1, "CE-1.1": 10, "CE-2.1": 6, "CE-7.4": 10}
PROIBIDO = re.compile(r"gabarito [A-E]\b|usu[aá]rio|acerto=", re.I)
# Tetos do formato 2: cartão é destilado do assunto, não histórico das questões.
MAX_MATERIA = 4
MAX_MAPAS = 2
MAX_PEGADINHAS = 6


def nos(o):
    if isinstance(o, dict):
        yield o
        o = list(o.values())
    if isinstance(o, list):
        for v in o:
            yield from nos(v)


def mapa_ok(m):
    if not isinstance(m, dict):
        return False
    titulo = str(m.get("titulo") or "")
    if len(titulo) > 60:
        return False
    ramos = m.get("ramos", [])
    return (
        bool(str(m.get("centro") or "").strip())
        and 2 <= len(ramos) <= 5
        and all(
            isinstance(r, dict)
            and 1 <= len(r.get("itens", [])) <= 5
            and all(len(str(x)) <= 40 for x in r.get("itens", []))
            for r in ramos
        )
    )


def main():
    with open("mapa.json", encoding="utf-8") as f:
        mapa = json.load(f)
    with open("questoes.jsonl", encoding="utf-8") as f:
        bruto = [json.loads(l) for l in f if l.strip()]
    total = collections.Counter(q["assunto"] for q in bruto)
    ultimo_erro = {q["assunto"]: "#" + q["id"] for q in bruto if q["acerto"] is False}
    falhas = []
    for n in nos(mapa):
        i = n.get("id")
        if not total[i] and not n.get("incidencias"):
            continue
        if n.get("formato") != 2:
            if i not in LEGADOS or total[i] > LEGADOS[i]:
                falhas.append(f"{i}: recebeu questao e precisa ir para o formato 2")
            continue
        exp, peg = n.get("explicacao", []), n.get("pegadinhas", [])
        if len(exp) > 4 or any(len(p) > 200 for p in exp):
            falhas.append(f"{i}: explicacao passa de 4 linhas de 200 caracteres")
        if len(peg) > MAX_PEGADINHAS:
            falhas.append(f"{i}: pegadinhas tem {len(peg)} itens (max {MAX_PEGADINHAS})")
        visivel = exp + peg + list(n.get("decore", {}).values())
        if any(PROIBIDO.search(t) for t in visivel + n.get("fontes", [])):
            falhas.append(f"{i}: letra de gabarito solta ou anotacao interna")
        blocos = n.get("materia", [])
        campos_bloco = ("titulo", "regra", "porque", "exemplo", "cai_assim")
        if not blocos or not all(b.get(c) for b in blocos for c in campos_bloco):
            falhas.append(f"{i}: materia precisa de 1+ blocos completos")
        if len(blocos) > MAX_MATERIA:
            falhas.append(f"{i}: materia tem {len(blocos)} blocos (max {MAX_MATERIA}); divida em subtopico")
        textos = [str(t) for b in blocos for t in b.values()]
        if any(len(t) > 240 or PROIBIDO.search(t) for t in textos):
            falhas.append(f"{i}: texto da materia longo demais ou com anotacao interna")
        mapas = n.get("mapas")
        if isinstance(mapas, list):
            if not mapas or len(mapas) > MAX_MAPAS or any(not mapa_ok(m) for m in mapas):
                falhas.append(f"{i}: mapas precisa de 1 a {MAX_MAPAS} mapas com centro e 2 a 5 ramos curtos")
        elif not mapa_ok(n.get("mapa")):
            falhas.append(f"{i}: mapa precisa de centro e 2 a 5 ramos com itens curtos")
        if not n.get("pergunta"):
            falhas.append(f"{i}: falta a pergunta de lembranca")
        if i in ultimo_erro:
            e = n.get("meu_erro", {})
            campos = ("marquei", "por_que", "certa", "como_nao_cair")
            if e.get("questao") != ultimo_erro[i] or not all(e.get(c) for c in campos):
                falhas.append(f"{i}: meu_erro deve explicar {ultimo_erro[i]}")
    print("\n".join(falhas) or "Cards OK")
    return 1 if falhas else 0


if __name__ == "__main__":
    sys.exit(main())
