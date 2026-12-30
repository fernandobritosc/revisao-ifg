# DESIGN.md — Mapa de revisão

<!-- impeccable:design-schema 1 -->

## Direção

Redesign aprovado pelo usuário a partir de capturas de um protótipo. A página passa de um painel de filtros escuro para um **caderno de estudo aberto**: matéria primeiro, memorização depois, evidência por último. O tema claro é o padrão; o escuro é uma escolha explícita.

## Tokens

| Papel | Valor |
|---|---|
| Fundo | `#F6F7F9` (papel neutro frio) |
| Superfície | `#ffffff` |
| Tinta principal | `#14213D` (tinta-caneta) |
| Texto de apoio | `#3D4E6B` |
| Muted | `#5B6B82` (≥4,5:1 sobre fundo e card) |
| Borda | `#D8DEE9` |
| Ação / seleção | `#0F766E` (teal, ≥4,5:1) |
| Atenção / incidência alta (`N×` carimbo) | `#92400E` sobre `#FEF3C7` |
| Incidência média | `#1D6FB8` (azul) |
| Incidência baixa | `#5B6B82` (cinza) |
| Placa de memorização | `#14213D` (navy) |
| Raio | `14px` (cartões), `8–10px` (botões) |
| Sombra | `0 1px 2px rgba(18,48,71,.04), 0 10px 26px rgba(18,48,71,.06)` |

## Tipografia

- **Display e títulos de seção:** Georgia, com fallback de serif do sistema. Tamanho `clamp(1.25rem, 2vw, 2.15rem)`; tracking `-.02em`.
- **Corpo e interface:** system-ui / -apple-system / Segoe UI. Body `15px/1.6`.
- **Rótulos:** caixa alta, `letter-spacing .08–.13em`, tamanho `.6–.72rem`, cor teal ou muted. Fazem parte do protótipo aprovado — não elevar sem pedido.

## Componentes

- `app-header`: marca TF e nome do produto (sem abas — a navegação vive no wizard da ficha).
- `breadcrumb`: navegável — "Mapa de revisão" abre a visão geral; o segundo nível abre a matéria do assunto atual no índice; o último indica a página corrente. Na visão geral, só o primeiro nível aparece (sem separadores pendurados). O assunto e a seção ficam no hash (`#ASSUNTO/SECAO`); refresh restaura o mesmo ponto, e o botão "Visão geral do mapa" limpa o hash.
- `overview-groups`: cards das matérias (CC-1..CC-4 em 2×2; CE ocupa a linha inteira, com barra de progresso de mapeamento e botão "Ver assuntos").
- `indice-assuntos`: a árvore de assuntos vive dentro da visão geral, centralizada abaixo dos cards. Não existe mais na lateral. O acordeão tem três níveis: matéria (CE/CC) → grupo (CE-1..CE-10, linha inteira) → assuntos numa grade de largura total. Cada botão "Ver assuntos" abre somente a matéria clicada; as demais permanecem fechadas. Ao voltar à visão geral, tudo fecha de novo.
- `nav-collapse` / `nav-expand`: a lateral pode ser recolhida com « Recolher, liberando toda a largura para a leitura (de 511px para 797px em 1440px). O botão » no cabeçalho a restaura. A preferência fica em `localStorage`; em telas até 720px os botões não aparecem (o menu mobile já existe).
- `topic-pulse`: resumo do tópico na lateral (questões, erros, padrões, incidência máxima) e CTA "Fazer uma revisão rápida".
- `topic-hero`: código, kicker, título serif, descrição e quatro stat chips.
- `topic-mode`: abas "1 · Estudar tópico" e "2 · Analisar incidências".
- `topic-nav` (wizard): etapas numeradas em segmentos iguais — 1 Matéria · 2 Questões · 3 Pegadinhas · 4 Onde já caiu · 5 Fontes (todos os registrados estão no formato 2). Uma visível por vez; reabrir o assunto volta à etapa inicial (`#ASSUNTO/SECAO`).
- `wizard-nav`: rodapé fixo da ficha com Voltar · `Etapa X de N` · Continuar (última etapa vira `Concluir` e volta à visão geral). Substitui as antigas abas do cabeçalho e o `topic-mode`, ambos removidos.
- `study-board`: placa navy com o "Seu último erro" (topo de Questões no formato 2) ou âncoras de memorização (legado).
- `notice`: aviso âmbar (armadilhas) e azul (rastreabilidade).
- `recall`: deck de teste rápido estilo Anki (cards roláveis com snap, Anterior/Próxima, contador `1/N`, revelar por card; sem agendamento espaçado); fecha a Matéria no formato 2. Card legado sem `perguntas` cai no lembrete único antigo.
- `lesson-layout`: roteiro sticky à esquerda e `lesson-card` numeradas à direita. No formato 2, os blocos são ordenados por incidência e os de `2×` ou mais ganham selo de frequência no cabeçalho.
- `inc-card`: badge de frequência colorido + enunciado + IDs em `<details>`.

## Regras de conteúdo

Os dados continuam vindo de `mapa.json` e `questoes.jsonl`. Nenhuma incidência, fonte ou pegadinha é inventada. O texto integral das questões fica no bruto; o cartão mostra apenas a referência curta. A mudança é apenas de apresentação.

## Arquivos

`build.py` é a única fonte de HTML/CSS/JS. `index.html` é gerado e nunca editado à mão. Após qualquer mudança: `python build.py` e `python test_rapido.py`.
