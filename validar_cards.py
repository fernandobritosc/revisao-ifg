#!/usr/bin/env python3
"""Reprova card fora do formato 2 (ver AGENTS.md, secao 4)."""
import collections, json, re, sys

# Cards antigos e quantas questoes tinham. Recebeu questao nova: tem de converter.
LEGADOS = {"CC-1.8": 1, "CC-1.9": 9, "CC-2.1": 26, "CC-2.EX": 1, "CC-4.1": 5, "CC-4.4": 6, "CC-4.9": 1, "CE-1.1": 10, "CE-2.1": 6, "CE-7.4": 10}
PROIBIDO = re.compile(r"gabarito [A-E]\b|usu[aá]rio|acerto=", re.I)
# Tetos do formato 2: cartão é destilado do assunto, não histórico das questões.
MAX_MATERIA = 4
MAX_PEGADINHAS = 6
# Campos do formato antigo: não podem sobrar no formato 2 (é dado morto na tela).
CAMPOS_LEGADOS = ("decore", "mapa", "mapas")
CAMPOS_BLOCO = ("titulo", "regra", "porque", "exemplo", "cai_assim")


def nos(o):
    if isinstance(o, dict):
        yield o
        o = list(o.values())
    if isinstance(o, list):
        for v in o:
            yield from nos(v)


def ids_incidencia(node):
    ids = set()
    for inc in node.get("incidencias", []) or []:
        if not isinstance(inc, dict):
            continue
        for q in inc.get("questoes", []) or []:
            ids.add(str(q).split("(")[0].strip())
    return ids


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
        if not isinstance(i, str) or not i:
            continue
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
        restos = [c for c in CAMPOS_LEGADOS if n.get(c)]
        if restos:
            falhas.append(f"{i}: formato 2 nao usa {', '.join(restos)}")
        visivel = exp + peg
        blocos = n.get("materia", [])
        if any(PROIBIDO.search(t) for t in visivel + n.get("fontes", [])):
            falhas.append(f"{i}: letra de gabarito solta ou anotacao interna")
        if not blocos or not all(
            isinstance(b, dict) and all(isinstance(b.get(c), str) and b.get(c).strip() for c in CAMPOS_BLOCO)
            for b in blocos
        ):
            falhas.append(f"{i}: materia precisa de 1+ blocos completos")
        if len(blocos) > MAX_MATERIA:
            falhas.append(f"{i}: materia tem {len(blocos)} blocos (max {MAX_MATERIA}); divida em subtopico")
        textos = [b[c] for b in blocos if isinstance(b, dict) for c in CAMPOS_BLOCO if isinstance(b.get(c), str)]
        if any(len(t) > 240 or PROIBIDO.search(t) for t in textos):
            falhas.append(f"{i}: texto da materia longo demais ou com anotacao interna")
        ids_validos = ids_incidencia(n)
        for b in blocos:
            if not isinstance(b, dict):
                continue
            titulo = b.get("titulo", "?")
            refs = b.get("incidencias")
            if not isinstance(refs, list) or (ids_validos and not refs):
                falhas.append(f"{i}: bloco '{titulo}' precisa listar 'incidencias' (IDs das incidências)")
                continue
            for ref in refs:
                if str(ref).split("(")[0].strip() not in ids_validos:
                    falhas.append(f"{i}: bloco '{titulo}' cita {ref} sem incidência correspondente")
        pergunta = n.get("pergunta")
        if not (isinstance(pergunta, dict) and str(pergunta.get("pergunta", "")).strip() and str(pergunta.get("resposta", "")).strip()):
            falhas.append(f"{i}: pergunta de lembranca precisa de pergunta e resposta")
        if i in ultimo_erro:
            e = n.get("meu_erro", {})
            campos = ("marquei", "por_que", "certa", "como_nao_cair")
            if e.get("questao") != ultimo_erro[i] or not all(e.get(c) for c in campos):
                falhas.append(f"{i}: meu_erro deve explicar {ultimo_erro[i]}")
    print("\n".join(falhas) or "Cards OK")
    return 1 if falhas else 0


if __name__ == "__main__":
    sys.exit(main())
