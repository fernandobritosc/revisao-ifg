# Pendências de validação — Revisão-IFG

**Atualizado:** 5 de dezembro de 2026

**Uso:** checklist incremental. Pendências deste arquivo não bloqueiam o estudo dos assuntos já cobertos pelo mapa canônico.

## Estado atual

Sincronizado com `origin/main` em `a0ec32a`, sem alterações locais pendentes. O layout passou por sucessivos ajustes aprovados pelo usuário: breadcrumb navegável, índice de assuntos centralizado na visão geral (sem árvore na lateral), refresh sempre na visão geral, aba "Como decorar" com âncoras do próprio assunto, títulos dos trechos a partir de conceitos-chave, leitura em sequência padronizada, lateral recolhível e cards do mapa mental por assunto.

Três questões de Motivação foram mapeadas em CE-7.4: `#4003740` (Herzberg), `#4013458` (Maslow) e `#3539299` (fundida em Herzberg). Os erros do usuário nestas duas últimas ficaram registrados nas pegadinhas. Fontes: Herzberg (resolução), Maslow (resolução), Chiavenato 2008 e Ribas/Salim 2015 (citadas na resolução de #3539299).

**Números em 5/12/2026, após integrar 9 commits remotos de mapeamento em CE-7.4:** 83 assuntos · 9 tocados · 74 vazios · 9 com incidência · 69 questões · 17 erros. `python build.py` OK; `python test_rapido.py` 608 verificações OK; `normalizar_jsonl.py --check` OK; JSON/JSONL válidos; `compileall` OK nos arquivos de produção.

Novas questões vindas do remoto em CE-7.4: `#2853353` (Robbins), `#3035449` (McClelland), `#4077134` (Maslow), `#3626127` (McGregor), `#3539308` (Maslow), `#2984579` e `#3145583` (Herzberg). Também houve ajuste na aba "Como decorar" para remover duplicação e usar conceito-âncora no recall.

Registro anterior (mantido para rastreabilidade):

Os oito objetos `no_atual` dos arquivos de consolidação disponíveis coincidem com os respectivos nós do `mapa.json` canônico; portanto, não há alteração desses cards a copiar para a produção. O snapshot de mapa incluído no pacote está desatualizado em CC-1.9 (10 questões/`mapeado` no snapshot versus 9/`em-mapeamento` no canônico). A cópia acessível da ficha CE-4.1, do `00-controle.json` e do `README-RETOMADA.md` ainda não foi conferida contra a nova versão relatada pelo usuário.

## Lote de layout — 1º de dezembro de 2026

- Interface integrada ao gerador de produção (não foi copiado o HTML estático do protótipo): árvore lateral completa, busca/filtros sincronizados, ficha única no painel central, atalhos para as seis seções e visão geral; controles móveis preservados.
- Funcionalidades anteriores mantidas: cartões e seus dados, revisão espaçada, persistência local, erros refeitos e filtros.
- Validação funcional no navegador: fichas preenchida e vazia; seis seções; visão geral; busca sem acento e por `#3136680`; status, incidência, prioridade Alta (9+), erros, revisão rápida e revisar hoje em estados ligados/desligados. Em viewport móvel 390×844, 9/9 verificações passaram, inclusive menu e ausência de rolagem horizontal. O filtro `mapeado` retornou zero porque nenhum assunto está atualmente com esse status.
- Validações finais: build passou (83 assuntos, 8 com incidência, 59 questões e 11 erros); suíte rápida passou (565 verificações); `normalizar_jsonl.py --check`, compilação Python, validação de JSON/JSONL (59 linhas), `node --check` do JavaScript gerado e `git diff --check` passaram.
- Arquivos do lote: `build.py`, `index.html` (gerado), `test_rapido.py`, `README.md` e este registro.
- Commit/push: `85a11c40501264c85ff014ef1037e303465182b6` — `Integra layout aprovado ao gerador do Revisão-IFG`; publicado em `origin/main`. As pendências 1–5 abaixo permanecem abertas e não bloqueiam este lote nem o estudo.

## Pendências, em ordem de retomada

1. **Conferir o novo handoff.** Receber o RAR atualizado ou os três arquivos corrigidos; preservar o original e extrair a nova versão em pasta separada. Revalidar só as mudanças anunciadas contra a auditoria v3, sem repetir o que não mudou.
2. **Revisar CE-4.1.** Confirmar no arquivo novo as correções normativas já relatadas: Decreto nº 1.171/1994, Lei nº 8.429/1992, Lei nº 8.112/1990, Súmula 442/TST, art. 216-A/CP, Leis nº 14.457/2022 e 14.540/2023, Convenção 190/OIT e Decreto nº 10.206/2020. Manter o status de rascunho preliminar não validado e a revisão humana.
3. **Conferir controle e README.** Validar que CC-1.8 (Crase) e CC-1.9 (Morfologia) estejam identificadas corretamente; que as contagens distingam seis consolidações em escopo, uma fora (CC-2.EX) e CC-4.9 sem correspondência expressa; e que CC-4.9 não seja chamada de consolidação concluída sem explicação.
4. **Atualizar snapshots do handoff, se ele continuar em uso.** Comparar o `dados/mapa.json` empacotado com o canônico e corrigir a divergência CC-1.9 na cópia de trabalho do pacote. Não substituir o mapa canônico por um snapshot desatualizado.
5. **Validar incidência de banca quando possível.** Obter questões AOCP/IFG identificáveis por prova, ano e fonte para CE-4.x; até lá, “frequente”, “clássico” e “já cobrado” continuam hipóteses, não incidência comprovada.
6. **Integrar em lotes pequenos.** Para cada lote, selecionar apenas arquivos conferidos e pertencentes ao repositório, revisar o diff, rodar as validações pertinentes e registrar um commit específico. Não aguardar o fechamento de todas as pendências para enviar um lote independente e pronto.

## O que não deve bloquear o estudo

Continuar usando o edital, `mapa.json` e `questoes.jsonl` canônicos nos assuntos que já possuem material. A lacuna de CE-4.x no banco e no conteúdo atual do mapa permanece registrada; o rascunho de Ética pode servir como apoio provisório, não como conteúdo validado nem como prova de incidência. Nenhuma pendência desta lista impede estudar os tópicos já mapeados.

## Regra para cada novo lote

Registrar aqui a data/versão, os arquivos efetivamente conferidos, o resultado dos testes e o hash/commit resultante. Marcar apenas o item realmente verificado como concluído. Mudanças futuras devem continuar pequenas, rastreáveis e reversíveis; não incluir arquivo desatualizado ou não revisado só para aumentar o lote.
