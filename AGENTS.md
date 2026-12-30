# AGENTS.md — manual de operação do Mapa de revisão

**Leia isto antes de responder.** Se você é uma LLM, um agente ou uma sessão nova,
este arquivo é a memória do projeto. Ele viaja junto com a pasta: onde o usuário
abrir o projeto, a essência está aqui.

## TL;DR — 6 regras

1. O usuário **aprende com questões**, não com PDF. O mapa existe para **revisar e memorizar**.
2. **Bruto se acumula** (`questoes.jsonl`); **explicação se comprime** (cartão com teto).
3. **Fonte vem da resolução da questão** — nunca invente artigo, lei, manual ou edição.
4. Todo card usa o **formato 2** (§4 e §6), inclusive o de **assunto novo**.
5. Após qualquer mudança, **rode `python build.py` e confira no navegador** —
   ligando **e desligando** cada filtro.
6. **Skill recém-instalada a pedido do usuário vira o padrão da missão**; skill
   antiga/preexistente só entra com autorização explícita dele.

---

## 1. O que este projeto é

Um **mapa de incidência para revisão** do concurso IFG 2026, cargo **301 — Assistente em Administração** (Edital 001/2026, banca Instituto AOCP, prova 14/02/2027).

A prova tem 50 questões e 100 pontos: Língua Portuguesa 10q/peso 2/mín 12; Legislação 10q/peso 1/mín 5; RLM 5q/peso 1/mín 2; Informática 5q/peso 1/mín 2; Específicos 20q/peso 3/mín 39. Para aprovar: 60 pontos **e** o mínimo em cada disciplina.

O usuário **aprende com questões**. O mapa existe para **revisar e memorizar**, não para estudar teoria.

## 2. O que este projeto NÃO é — erros já cometidos

Não refaça estes erros:

- ❌ Não é resumo de PDF. PDF de cursinho (Estratégia etc.) é consulta eventual do usuário; **nunca transcreva** a teoria dele para o mapa.
- ❌ Não é caderno de estudo. O aprendizado vem das questões que o usuário responde.
- ❌ Não jogue a resolução longa da questão dentro do card. Comprima.
- ❌ Não invente incidência, peso, "o que mais cai" ou teoria sem questão que sustente.
- ❌ Não crie HTML grande, dependências externas ou JavaScript fora do arquivo gerado.
- ❌ Não acumule bullets sem fim. Informação bruta se acumula; **explicação se comprime**.
- ❌ Não controle revisão espaçada na página (`revisado_em`, "Marcar revisado", "Revisar hoje"): o usuário faz o controle de revisões fora do mapa. O mapa cuida de conteúdo, incidências e erros.
- ❌ Não edite `index.html` na mão. Ele é gerado.
- ❌ Não rode skill antiga/preexistente quando o usuário instalou uma nova para a missão (foi o erro da auditoria refeita em dez/2026 com o `impeccable`); a recém-instalada é o padrão até ele dizer o contrário.
- ❌ Não dispare fluxo longo (subagentes, varredura, roll-out) sem confirmar ferramenta/método com o usuário — 1 pergunta barata evita 1 rodada inteira errada.
- ❌ Não misture fato com método: números medidos (contraste, contagens) valem de qualquer fonte; o enquadramento (score, rubrica, veredito) vem só da ferramenta combinada da missão.
- ❌ Não aplique mudança em tudo sem piloto: comece pequeno com portão de aprovação (foi assim com o wizard do CE-7.5) e prove com screenshot/contagem — evidência, não opinião.

## 3. Arquivos

| Arquivo | Papel |
|---|---|
| `AGENTS.md` | Este manual. Leia primeiro. |
| `edital-001-2026.md` | Fonte da hierarquia (Anexo III). |
| `mapa.json` | Árvore de assuntos + cards (explicação, incidência, pegadinhas). |
| `questoes.jsonl` | Arquivo bruto: uma linha por questão, com texto completo. Cresce livre, nunca é podado. |
| `build.py` | Gera `index.html`. Sem dependências. |
| `README.md` | Visão geral para humanos. |

A hierarquia espelha o edital: `CC-1.1`, `CC-2.3`, `CE-7.5` etc. O edital pulou o item 6 dos específicos; aqui ele virou `CE-6` com nota explicando.

## 4. Protocolo para cada questão que o usuário mandar

1. **Identificar**: ID, banca, ano, cargo de origem, acerto/erro, assunto. Questão de outro cargo serve — o filtro é o assunto, não o cargo.
2. **Gravar o bruto**: acrescente uma linha em `questoes.jsonl` com o texto completo que o usuário colou (`bruto`), mais `id`, `assunto`, `banca`, `ano`, `cargo`, `acerto`, e — quando existirem — `resposta_dada` e `gabarito`. Sem cortes.
   O formato é **um só** (ver §6.1): os dois campos de letra podem ser `null`, mas devem existir na linha. Rode `python normalizar_jsonl.py` depois de acrescentar: ele padroniza a ordem dos campos, cria os `null` que faltarem e falha se houver `id` duplicado. **Nunca edite o campo `bruto` com esse script** — ele não toca no conteúdo, só no formato.
3. **Classificar**: escolha o nó do edital (`id` no `mapa.json`). Se não houver nó adequado, crie um com numeração coerente e avise.
   Ao iniciar o envio de questões, o usuário declara a matéria/assunto da sessão (ex.: "só Treinamento e Desenvolvimento") — use como contexto inicial de classificação das próximas questões, sem re-perguntar a cada uma. Se uma questão claramente for de outro assunto, sinalize antes de gravar em vez de forçar no nó declarado.
**Assunto novo** (sem card): siga os mesmos passos e já crie o card no formato 2.

4. **Comparar o núcleo** com as `incidencias` existentes do nó:
   - **Mesmo núcleo com palavras diferentes** → some `+1` em `vezes`, inclua o ID em `questoes` e registre a variação curta se trouxer nuance nova. **Não crie outro ponto.**
   - **Núcleo novo** → crie incidência com `vezes: 1`.
5. **Atualizar** `questoes`, `erros`, `fontes`. **Não digite `questoes_lista`**: desde a mudança do `build.py`, a lista de "Questões" de cada card é **derivada do `questoes.jsonl`** pelo campo `assunto` — o `mapa.json` é a fonte do texto, o bruto é a fonte das questões. Digitar as duas coisas à mão é o que gerava divergência de formato entre `#2016286` (nas incidências) e `#2016286 · AOCP 2022 · …` (na lista). Se existir uma linha legada no `mapa.json` cujo ID não esteja no bruto, o build a preserva no fim, para nada se perder.
6. **Reescrever o card no formato 2** (`"formato": 2`). Não emende: junte o que já havia com a questão nova.
   - `materia`: é onde o aluno ENTENDE. Blocos `{titulo, regra, porque, exemplo, cai_assim, incidencias}`, até 240 caracteres por campo. Sem teto rígido: os 4 primeiros (maior incidência) ficam visíveis e o excedente vai em `Ver mais`; bloco novo só para núcleo/discriminador novo — o resto funde no bloco existente.
     - `incidencias`: IDs de questão ligados ao bloco (ex.: `["#3851035"]`); precisam existir nas `incidencias` do nó. O `build.py` ordena os blocos por `vezes` (maior primeiro); empate mantém a ordem editorial; bloco com `vezes >= 2` ganha selo `N×` no topo. Atualizar a incidência reordena a matéria sozinho.
     - Ideia repetida melhora o bloco existente. O exemplo ilustra e não acrescenta regra. O porquê vem da resolução.
     - Bloco novo só para núcleo/discriminador novo; o resto funde no bloco existente. Se um tema crescer demais, proponha dividi-lo em subtópicos em vez de empilhar blocos.
   - `pegadinhas`: distintas, que façam sentido sem a questão na frente; as 4 primeiras ficam visíveis e o excedente vai em `Ver mais N` dentro da própria seção (sem teto rígido).
   - `perguntas`: lista de `{pergunta, resposta}` (o deck de teste rápido estilo Anki, sem agendamento de revisão espaçada); aparece no fim da etapa Matéria, com rolagem/setas entre cards e "Revelar resposta" por card.
   - Se errou: `meu_erro`: `{questao, marquei, por_que, certa, como_nao_cair}`; aparece no topo da aba **Questões**.
   - O formato 2 **não tem** `decore`, `mapa`, `mapas` nem `explicacao`, e a ficha não tem a etapa "Como decorar" (o validador reprova se sobrar). As etapas do wizard são Matéria, Questões, Pegadinhas, Onde já caiu e Fontes. Os 12 registrados já estão convertidos; card novo nasce no formato 2.
   - Nunca escreva "gabarito A" nem anotação interna no card.
   - Estes limites substituem os tetos das regras 4 e da seção 5 nos cards do formato 2.
7. **Fechar**: `python validar_cards.py` e `python build.py`. Se o validador reprovar, corrija antes de enviar. Nunca escreva HTML na mão.
8. **Deploy**: envie as alterações ao repositório remoto (`git add -A`, `git commit`, `git push`) para o GitHub Pages refletir a mudança; faça isso antes de responder.
9. **Responder ensinando.** Se errou: o que marcou, por que está errado, qual a certa e como não cair de novo.
   Depois, em uma linha, onde a questão foi registrada. Termine com a `pergunta`, sem mostrar a resposta.

Status: `nao-mapeado` → `em-mapeamento` → `mapeado`. Só mude para `mapeado` quando o usuário disser explicitamente `fechou <id>`.

**Cabeçalho "(e mais N concursos)": desconsiderar.** É ruído estatístico: não entra
como incidência, não ganha destaque e nunca vira anotação como "forte sinal" ou
"reapareceu em N provas". O texto integral permanece no bruto apenas por fidelidade
à questão original. Incidência é contada por questão efetivamente mapeada, não por
quantas vezes o enunciado diz ter sido aplicado.

## 4.1 Das fontes — o edital não facilita

O edital dá **só o esqueleto**: os assuntos e a numeração. Ele **não** nomeia o MRPR,
não cita artigos de lei, decretos, regulamentos, autores ou manuais. Quem faz essa
ponte é a **resolução da questão** (TEC Concursos e bancas), onde aparecem:

- a letra da lei / o artigo exato (ex.: CF art. 37, Lei 8.112, MRPR 3.1 e 3.6);
- regulamentos, normas e técnicas;
- conceitos e autores de referência (ex.: KASPARY 2017, p. 136).

**Regra:** a fonte entra no cartão **porque a questão a citou**. Registre o item/trecho
exato em `fontes` e mantenha o texto integral no `questoes.jsonl`. Nunca invente
fonte, nunca "deduza" artigo de memória, nunca complete a citação sem lastro.
Se a resolução não trouxer a fonte e ela precisar ser consultada, diga isso
explicitamente ao usuário antes de registrar.

É esse trabalho de "achar a fonte" que transforma uma questão solta em material
de revisão rastreável — e é por isso que o PDF do cursinho fica como consulta
eventual, nunca como fonte do cartão.

## 5. Regras de volume e memória (usuário tem TDH)

- Bruto se acumula; explicação se comprime.
- O tamanho do card é o do **formato 2** (§4, passo 6), conferido por `validar_cards.py`.
- Incidências continuam registradas: as 5 maiores ficam visíveis e as demais em "Ver mais".
- Não existe limite de questões: cada uma gera uma linha no bruto. Quem cresce é o arquivo, não o cartão.
- **Saturação:** depois de ~25–30 questões no mesmo assunto, se a maioria apenas reconfirma núcleos já registrados, diga ao usuário que o assunto está mapeado e sugira `fechou <id>` — parar de questionalo é parte do método.
- O botão **⚡ Revisão rápida (3+ vezes)** filtra só o que caiu 3+ vezes e esconde tudo que não é âncora. É a visão de revisão do usuário.
- Incidência decide prioridade: o que caiu 5 vezes vem primeiro; 1 ou 2 vezes pode ser ignorado na revisão final.

## 5.1 Regras de interface — lições aprendidas na prática

Estes erros já aconteceram e o usuário os pegou. Não repita:

- **IDs das questões:** ficam **inline em cada incidência**, dentro de um `<details>`
  com `<summary>IDs</summary>` (`▸ IDs`). Nunca remova os IDs do cartão, nunca
  crie um bloco global "Ver IDs das questões", nunca esconda dizendo "está no bruto".
- **Não mostre `(N concursos)`** ao lado da incidência. O dado fica no `mapa.json`,
  mas a leitura do cartão fica limpa.
- **Excedente** de incidências (acima de 5) e de pegadinhas (acima de 4) vai em
  `<details class="cauda">` com "Ver mais N...", **dentro do cartão**. Nunca use
  texto como "+ N no arquivo bruto" — isso foi um erro e era mentira. No formato 2
  matéria e pegadinhas mostram 4 itens e o excedente vai para a cauda.
- **Questões e Fontes** ficam sempre dobradas em `<details class="bloco-dobra">`
  com contador (`7 questão(ões) — ver mais`). Não aparecem abertas.
- **"Fora do resumo"** só é renderizado se houver conteúdo. Nunca mostre o
  placeholder "Nada marcado como teoria de baixo rendimento".
- **Nunca duplique rótulo** entre CSS `::before` e `<summary>` — isso gerou
  "IDsIDs" na tela. O `::before` só coloca a seta (`▸` / `▾`).
- **Contadores das disciplinas** contam **mapeamento iniciado**, não só `mapeado`:
  `status != nao-mapeado` OU `questoes > 0` OU `incidencias` não vazia. Assim
  CE-1.1 (`em-mapeamento`, 7 questões) aparece como `1/36`, não `0/36`.
- **Termos importantes em negrito:** o `build.py` aplica `_negrito()` em explicações,
  incidências, pegadinhas e notas, com uma única passada de regex (evita `<strong>`
  aninhado). Não remova esse destaque — é âncora visual para o usuário (TDH).
  A regex usa `(?<!\w)…(?!\w)` — sem isso, "culta" casava dentro de "ocultar" e
  "formalidade" dentro de "informalidade", corrompendo a palavra na tela. `"não"`
  **não** está na lista: destacá-lo em toda frase dilui a âncora (36 ocorrências).
  O `test_rapido.py` verifica as três coisas.
- **Contar itens com `conteudo.count("<li")`, nunca `"<li>"`:** itens marcados
  (erros em vermelho) usam `<li class="...">` e eram subcontados no rótulo do
  "ver mais".
- **Padronizar valores dos filtros no JS:** use sempre `'todos'` para "sem filtro"
  (status e prioridade) e `'todas'` apenas para incidência. Um `todos`/`todas`
  trocado fez todos os assuntos com score 0 ficarem escondidos para sempre.
- **Sempre conferir no navegador após mudança visual**: procurar texto duplicado,
  contadores zerados, toggles que não abrem e `innerText` com IDs indevidos. Teste
  cada filtro **liga e desliga**, não só liga.

## 6. Formato de dados — modelo canônico (formato 2)

Exemplo abreviado do CE-7.5 (um item por lista):

```json
{
  "id": "CE-7.5",
  "titulo": "Recrutamento e seleção",
  "status": "em-mapeamento",
  "questoes": 3,
  "erros": 1,
  "incidencias": [
    {
      "titulo": "Recrutamento externo",
      "texto": "Recrutamento externo: candidatos vindos de fora preenchem a vaga e agregam novas habilidades, perspectivas e renovação",
      "vezes": 1,
      "questoes": [
        "#3255257"
      ]
    }
  ],
  "pegadinhas": [
    "Admissão ou estágio probatório não são recrutamento."
  ],
  "questoes_lista": [],
  "fora_do_resumo": [],
  "fontes": [
    "Questão #3255257 — Instituto AOCP 2023; recrutamento externo"
  ],
  "formato": 2,
  "meu_erro": {
    "questao": "#2868429",
    "marquei": "A — sequência que vai até o estágio probatório",
    "por_que": "Começa certo, mas inclui admissão e estágio probatório, que já passaram do recrutamento.",
    "certa": "C — da necessidade à homologação das inscrições",
    "como_nao_cair": "Leia até o FIM da alternativa: admissão ou estágio = passou do ponto."
  },
  "pergunta": {
    "pergunta": "No setor público, qual é a última fase do recrutamento citada na questão?",
    "resposta": "A homologação das inscrições."
  },
  "materia": [
    {
      "titulo": "Recrutamento × seleção",
      "regra": "Recrutar é atrair candidatos; selecionar é escolher entre eles.",
      "porque": "O recrutamento aumenta a entrada; a seleção filtra.",
      "exemplo": "Publicar edital e receber inscrições é recrutar. Aplicar prova e classificar é selecionar.",
      "cai_assim": "Prova, entrevista ou teste aparecem como se fossem recrutamento.",
      "incidencias": [
        "#3255257"
      ]
    }
  ]
}
```

`questoes_lista` é **derivado** (ver §4, passo 5) e não precisa ser preenchido à mão.

Cada incidência em `incidencias` é um objeto com:
- **`titulo`** (opcional, até 80 chars): identificador curto e auditável do padrão de seleção (ex.: "Recrutamento externo", "Improbidade: suspensão de direitos"). Se presente, o validador exige que tenha até 80 caracteres para ser auditável. Se ausente, a incidence continua válida e o cartão funciona normalmente.
- **`texto`** (obrigatório): descrição completa do padrão que sustenta a questão.
- **`vezes`** (obrigatório): quantas vezes esse padrão apareceu.
- **`questoes`** (obrigatório): lista de IDs de questões que sustentam esse padrão.

**Sem teto rígido no formato 2** (conferido por `validar_cards.py`): sem `decore`/`mapa`/`mapas`/`explicacao`; matéria e pegadinhas mostram os 4 primeiros e o excedente em "Ver mais". Cada bloco de `materia` cita `incidencias` existentes e é exibido por `vezes` (maior primeiro; empate preserva a ordem editorial). O cartão é o destilado do assunto, não o histórico das questões; bloco novo só para núcleo/discriminador novo — o resto funde no existente ou vira subtópico.

### 6.1 `questoes.jsonl` — formato único

Uma linha JSON por questão, campos **sempre nesta ordem** (os extras, se houver, ficam no fim):

```json
{"id": "3803997", "assunto": "CE-1.1", "banca": "Instituto AOCP", "ano": 2026,
 "cargo": "Fiscal Sanitarista (SES SC)", "acerto": true,
 "resposta_dada": "E", "gabarito": "E", "bruto": "#3803997 Instituto AOCP - 2026 - ..."}
```

- `id`: **sem** `#` no JSON (o `#` é só de exibição).
- `acerto`: booleano de verdade (`true`/`false`), não `"sim"`/`"errei"`.
- `resposta_dada` / `gabarito`: letra `A`–`E` **ou** `null`. Obrigatoriamente `null` quando não registrados — nunca omita o campo, é isso que fazia metade do arquivo ter formato diferente.
- Se `acerto` for `false`, `resposta_dada` é obrigatória (o script falha sem ela).
- `bruto`: texto integral colado pelo usuário. **Nunca** resumido, nunca reformatado, nunca reescrito pelo `normalizar_jsonl.py`.
- Quando a resolução traz o gabarito só no corpo do texto ("Gabarito: LETRA C", "A RESPOSTA É A LETRA D"), o `build.py` extrai a letra sozinho para montar a linha do card — mas o campo `gabarito` continua sendo o lugar correto para registrá-lo quando você o conhece.

## 7. Comandos

```bash
python build.py                       # regera index.html (lê mapa.json + questoes.jsonl)
python normalizar_jsonl.py             # padroniza o formato do bruto
python normalizar_jsonl.py --check     # só verifica o formato, sem escrever
python -m json.tool mapa.json          # checa JSON
python -c "import json; [json.loads(l) for l in open('questoes.jsonl',encoding='utf-8') if l.strip()]"  # checa bruto
```

Abra `index.html` no navegador para conferir o resultado visual.

---

## 8. Como retomar em outra LLM / outra sessão

Cole isto no início da conversa, junto com a pasta do projeto:

> Leia `AGENTS.md` e `README.md` na raiz deste projeto antes de responder. Siga o
> protocolo da seção 4. Não resuma PDF, não invente incidência, não inche os cards.
> Trabalhe só com as questões que eu mandar e com os arquivos `mapa.json` e
> `questoes.jsonl`. Sempre rode `python build.py` e confira a interface no navegador
> antes de responder (seção 5.1).

Se a outra LLM não puder ler arquivos, cole o conteúdo deste `AGENTS.md` junto.
