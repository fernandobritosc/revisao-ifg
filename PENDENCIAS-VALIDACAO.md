# Pendências de validação — Revisão-IFG

**Atualizado:** 1º de dezembro de 2026

**Uso:** checklist incremental. Pendências deste arquivo não bloqueiam o estudo dos assuntos já cobertos pelo mapa canônico.

## Estado atual

O repositório estava limpo na `main`, alinhado com `origin/main` em `420726c`. Os oito objetos `no_atual` dos arquivos de consolidação disponíveis coincidem com os respectivos nós do `mapa.json` canônico; portanto, não há neste momento alteração desses cards a copiar para a produção. O snapshot de mapa incluído no pacote é que está desatualizado em CC-1.9 (10 questões/`mapeado` no snapshot versus 9/`em-mapeamento` no canônico).

O usuário relatou que uma nova versão da ficha CE-4.1, do `00-controle.json` e do `README-RETOMADA.md` recebeu correções. A cópia acessível neste ambiente ainda contém as versões anteriores. Aguardamos o envio/localização da versão corrigida para conferir os arquivos — o relato não é tratado como confirmação nem como ausência das alterações na cópia do usuário.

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
