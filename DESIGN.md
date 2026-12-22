# DESIGN.md — Mapa de revisão

<!-- impeccable:design-schema 1 -->

## Direção

Redesign aprovado pelo usuário a partir de capturas de um protótipo. A página passa de um painel de filtros escuro para um **caderno de estudo aberto**: matéria primeiro, memorização depois, evidência por último. O tema claro é o padrão; o escuro é uma escolha explícita.

## Tokens

| Papel | Valor |
|---|---|
| Fundo | `#f7f6f2` (bege-quente) |
| Superfície | `#ffffff` |
| Tinta principal | `#123047` (azul-marinho) |
| Texto de apoio | `#486073` |
| Muted | `#718294` |
| Borda | `#e5e7e4` |
| Ação / seleção | `#1f6f69` (teal) |
| Atenção / incidência alta | `#bd7618` (âmbar) |
| Incidência média | `#3b6ea8` (azul) |
| Incidência baixa | `#718294` (cinza) |
| Placa de memorização | `#102b3f` (navy) |
| Raio | `14px` (cartões), `8–10px` (botões) |
| Sombra | `0 1px 2px rgba(18,48,71,.04), 0 10px 26px rgba(18,48,71,.06)` |

## Tipografia

- **Display e títulos de seção:** Georgia, com fallback de serif do sistema. Tamanho `clamp(1.25rem, 2vw, 2.15rem)`; tracking `-.02em`.
- **Corpo e interface:** system-ui / -apple-system / Segoe UI. Body `15px/1.6`.
- **Rótulos:** caixa alta, `letter-spacing .08–.13em`, tamanho `.6–.72rem`, cor teal ou muted. Fazem parte do protótipo aprovado — não elevar sem pedido.

## Componentes

- `app-header`: marca TF, nome do produto e abas Estudar / Matéria do tópico / Incidências.
- `breadcrumb`: navegável — "Mapa de revisão" abre a visão geral; o segundo nível abre a matéria do assunto atual no índice; o último indica a página corrente. Na visão geral, só o primeiro nível aparece (sem separadores pendurados). O assunto e a seção ficam no hash (`#ASSUNTO/SECAO`); refresh restaura o mesmo ponto, e o botão "Visão geral do mapa" limpa o hash.
- `overview-groups`: cards das matérias (CC-1..CC-4 em 2×2; CE ocupa a linha inteira, com barra de progresso de mapeamento e botão "Ver assuntos").
- `indice-assuntos`: a árvore de assuntos vive dentro da visão geral, centralizada abaixo dos cards. Não existe mais na lateral. O acordeão tem três níveis: matéria (CE/CC) → grupo (CE-1..CE-10, linha inteira) → assuntos numa grade de largura total. Cada botão "Ver assuntos" abre somente a matéria clicada; as demais permanecem fechadas. Ao voltar à visão geral, tudo fecha de novo.
- `nav-collapse` / `nav-expand`: a lateral pode ser recolhida com « Recolher, liberando toda a largura para a leitura (de 511px para 797px em 1440px). O botão » no cabeçalho a restaura. A preferência fica em `localStorage`; em telas até 720px os botões não aparecem (o menu mobile já existe).
- `topic-pulse`: resumo do tópico na lateral (questões, erros, padrões, incidência máxima) e CTA "Fazer uma revisão rápida".
- `topic-hero`: código, kicker, título serif, descrição e quatro stat chips.
- `topic-mode`: abas "1 · Estudar tópico" e "2 · Analisar incidências".
- `topic-nav`: no formato 2, cinco seções — Matéria, Questões, Pegadinhas, Onde já caiu, Fontes; o legado ainda inclui Como decorar. Uma visível por vez.
- `study-board`: placa navy com o "Seu último erro" (topo de Questões no formato 2) ou âncoras de memorização (legado).
- `notice`: aviso âmbar (armadilhas) e azul (rastreabilidade).
- `recall`: teste rápido com resposta oculta até "Revelar resposta"; fecha a Matéria no formato 2 e fica em Como decorar no legado.
- `lesson-layout`: roteiro sticky à esquerda e `lesson-card` numeradas à direita. No formato 2, os blocos são ordenados por incidência e os de `2×` ou mais ganham selo de frequência no cabeçalho.
- `inc-card`: badge de frequência colorido + enunciado + IDs em `<details>`.

## Regras de conteúdo

Os dados continuam vindo de `mapa.json` e `questoes.jsonl`. Nenhuma incidência, fonte ou pegadinha é inventada. O texto integral das questões fica no bruto; o cartão mostra apenas a referência curta. A mudança é apenas de apresentação.

## Arquivos

`build.py` é a única fonte de HTML/CSS/JS. `index.html` é gerado e nunca editado à mão. Após qualquer mudança: `python build.py` e `python test_rapido.py`.
