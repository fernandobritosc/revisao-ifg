# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users

Primary user: Fernando, preparing for IFG concurso cargo **301 — Assistente em Administração** (Edital 001/2026, AOCP, prova 14/02/2027). Situation: studying/memorizing between questions, reviewing what the bank actually asks, fixing personal errors. Needs fast recall, low visual noise, and clear evidence. User has TDH; strong anchors and clutter reduction matter.

## Product Purpose

`revisao-ifg` is a **mapa de incidência**, not a summary notebook or first-study PDF. It records what appears in questions, how often, which trap occurs, what the user got wrong, and which source the question used. Success: user reviews the right high-incidence points quickly, knows personal errors, and can check source.

## Positioning

Learn from questions, not transcribed PDF. Same nucleus with different words merges; new nucleus creates incidence. `mapa de incidência`, not `caderno de resumo`.

## Operating Context

- Local `C:\IFG\revisao-ifg`, GitHub Pages `https://fernandobritosc.github.io/revisao-ifg`, GitHub `fernandobritosc/revisao-ifg`, `main`.
- Static Python build: `mapa.json` + `questoes.jsonl` + `build.py` -> generated `index.html`. No JS framework, no external runtime. Python 3.10+, no dependencies for base project.
- Protocol in `AGENTS.md`. Question id/banca/ano/cargo/acerto/resposta_dada/gabarito; `null` when unknown; `(e mais N concursos)` noise.
- Source from question resolution; never invent article/law/manual/edition. `fora_do_resumo` for theory not in questions.
- `python normalizar_jsonl.py`, `python build.py`, `python test_rapido.py`; CI before Pages; `index.html` generated, not hand-edited.
- `questoes_lista` derived from `questoes.jsonl`; `questoes`, `erros`, `incidencias`, `decore`, `pegadinhas`, `fontes`, `Como decorar`, `Onde já caiu`, `Pegadinhas`, `Questões`, `Fontes`.
- Harness engineering scaffold: `HARNESS-ENGINEERING.md`, `agent/`, `memory/`, `evals/`; propose patch; human approves; test; commit; revert; no auto-merge. Optional Pydantic AI scaffold; no LangSmith/Pydantic paid dependency for base project.

## Capabilities and Constraints

- 83 edital subjects; `CC-1`, `CC-2`, `CC-3`, `CC-4`, `CE-*`; source hierarchy `edital-001-2026.md`.
- `Como decorar`; `CHAVE`, `TRUQUE`, `ERRO CLÁSSICO`; `decore`; responsive collapsible matérias/assuntos; closed by default; click to open; assuntos internos close when matéria toggles.
- `PARTE N`, negrito + cor, `_negrito` key terms; `não` not bolded; no false-positive inside word; `Pegadinhas` `<details>`; `Questões`/`Fontes`/`Pegadinhas`; `Ver mais`; `Revisão rápida`, `Meus erros`, `Revisar hoje`, filters; `revisado_em`; no `(N concursos)`; IDs only inside `▸ IDs`.
- Not a PDF summarizer; no invented incidence; no `mapeado` unless user says `fechou <id>`; no auto-apply harness changes; no auto-merge.
- untracked helper scripts, `.env`, secrets: preserve; don't delete; don't commit secrets. `index (4).html` removed; base `python test_rapido.py` requires generated `index.html`.

## Brand Commitments

Existing product name `Mapa de revisão — Assistente em Administração`; title `Mapa de revisão`; no logo/asset commitment stated. Keep current incumbent visual world unless redesign requested. No invented testimonials, customers, pricing, licensing, benchmarks.

## Evidence on Hand

`AGENTS.md`, `README.md`, `edital-001-2026.md`, `mapa.json`, `questoes.jsonl`, `build.py`, generated `index.html`, `test_rapido.py`, `normalizar_jsonl.py`, `json_seguro.py`, `PLANO-MELHORIAS.md`, `.github/workflows/pages.yml`, `HARNESS-ENGINEERING.md`, `agent/`, `memory/`, `evals/`. No external testimonials/case studies. Question source/fonte only from collected questions/resolutions. No claim LangSmith/Pydantic Engine connected.

## Product Principles

1. Incidência real vence teoria: só registra o que apareceu em questão; não inventar.
2. Bruto acumula; explicação comprime; memória fica visível.
3. Fonte rastreável; `null` quando desconhecido; sem fingir verificação.
4. TDH/clareza: âncora curta, negrito/cor em termo-chave, baixo ruído, seções fechadas, responsivo.
5. Controle humano: patch pequeno, teste, aprovação, commit, revert; nada auto-merge/auto-edit.

## Accessibility & Inclusion

Known user need: TDH. Require clear hierarchy, short lines, `PARTE N`, `CHAVE/TRUQUE`, `PARTE`, negrito + cor seletiva, no noisy decoration. `não` not bolded. Responsive collapsible sections; keyboard `Enter`/click; `focus-visible`; `aria-pressed`; `skip link`; dark/light modes; reduced motion. No extra formal standard claimed.
