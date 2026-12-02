import json
import sys

# Read existing file
with open('C:\\IFG\\revisao-ifg\\questoes.jsonl', 'r', encoding='utf-8') as f:
    lines = f.readlines()

# Get the last line to model after
last_line = lines[-1].strip()
last_obj = json.loads(last_line)

# Build the new entry
# Fields in order: id, assunto, banca, ano, cargo, acerto, resposta_dada, gabarito, bruto
new_id = "3136680"
new_assunto = "CC-2.1"
new_banca = "Instituto AOCP"
new_ano = 2024
new_cargo = "Assistente de Trânsito (DETRAN AC) (e mais 2 concursos)"
new_acerto = True
new_resposta_dada = "B"
new_gabarito = "B"

# For the bruto, I'll construct it following the exact pattern of existing entries
# The bruto in the file uses \\n for newlines (JSON escaping)
# When parsed by json.loads, \\n becomes actual \n
#
# Pattern from line 48 bruto (when parsed):
# - Starts with "#ID Instituto Banca - Ano - Cargo"
# - Then "\n\n" (two backslash-n = actual blank line in JSON)
# - Then question text with "\n" for each newline
# - Then options "A\n", "B\n", etc.
# - Then "Parabéns, você selecionou: X, alternativa correta.\n"
# - Then "Você acertou! Mandou bem! Ver resolução\n\n"
# - Then "**Gabarito: Letra X**\n\n"
# - Then the explanation text with "\n" for newlines

# BRUTO CONTENT - using \\n to represent newlines in the JSON string
# In the actual file, these appear as \\n (backslash-n)
# When JSON is parsed, they become actual newlines

bruto_content = "#3136680 Instituto AOCP - 2024 - Assistente de Trânsito (DETRAN AC) (e mais 2 concursos)" + "\\n\\n" + \
"Constituição Federal, em vários dispositivos, emprega os vocábulos \"cargo\", \"emprego\" e \"função\" para designar realidades diversas que, porém, existem paralelamente na Administração. A respeito de cargo, emprego e função pública, assinale a alternativa correta." + "\\n" + \
"A" + "\\n" + \
"Os cargos são criados por decreto que lhes confere denominação própria, define suas atribuições e fixa o padrão de vencimento ou remuneração." + "\\n" + \
"B" + "\\n" + \
"O ocupante de emprego público tem um vínculo contratual sob a regência da Consolidação das Leis Trabalhistas, enquanto o ocupante de cargo público tem um vínculo estatutário." + "\\n" + \
"A função pública exercida por servidores contratados temporariamente exige a aprovação em concurso público." + "\\n" + \
"Não é necessária a elaboração de lei de iniciativa do Presidente da República para a criação de cargos, funções ou empregos públicos na Administração Direta." + "\\n" + \
"As funções de confiança podem ser exercidas por empregados públicos admitidos no serviço público por meio de processo seletivo simplificado." + "\\n\\n" + \
"Parabéns, você selecionou: B, alternativa correta." + "\\n" + \
"Você acertou! Mandou bem! Ver resolução" + "\\n\\n" + \
"**Gabarito: Letra B**" + "\\n\\n" + \
"De fato, a Constituição Federal emprega, em diversos dispositivos, os vocábulos \"cargo\", \"emprego\" e \"função\" para designar realidades jurídicas distintas que coexistem na Administração Pública." + "\\n\\n" + \
"Em linhas gerais, podemos condensar tais conceitos da seguinte forma:" + "\\n" + \
"*(i) cargo público:** conjunto de atribuições e responsabilidades criado por lei e ocupado por agente submetido a regime estatutário, podendo ser de provimento efetivo ou em comissão;" + "\\n" + \
"*(ii) emprego público:** núcleo de atribuições ocupado por agente que mantém vínculo contratual com a Administração, regido predominantemente pela Consolidação das Leis do Trabalho (CLT); e" + "\\n" + \
"*(iii) função pública:** conjunto de atribuições exercidas sem correspondência necessária com um cargo ou emprego público autônomo, como ocorre nas funções de confiança e nas atividades desempenhadas por agentes temporários." + "\\n\\n" + \
"Dito isso, passemos à análise das alternativas..." + "\\n" + \
"A) Os cargos são criados por **decreto** que lhes confere denominação própria, define suas atribuições e fixa o padrão de vencimento ou remuneração." + "\\n\\n" + \
"**INCORRETA.** A assertiva está incorreta, pois a criação de cargos públicos se submete à reserva de lei, conforme se depreeende dos arts. 48, X, e 61, § 1°, II, \"a\", CRFB/1988:" + "\\n" + \
"> *Art. 48. Cabe ao Congresso Nacional, com a sanção do Presidente da República, não exigida esta para o especificado nos arts. 49, 51 e 52, dispor sobre todas as matérias de competência da União, especialmente sobre:" + "\\n" + \
"> " + "\\n" + \
"> *X - criação, transformação e extinção de cargos, empregos e funções públicas, observado o que estabelece o art. 84, VI, b ;*" + "\\n" + \
"> " + "\\n" + \
"> *Art. 61. A iniciativa das leis complementares e ordinárias cabe a qualquer membro ou Comissão da Câmara dos Deputados, do Senado Federal ou do Congresso Nacional, ao Presidente da República, ao Supremo Tribunal Federal, aos Tribunais Superiores, ao Procurador-Geral da República e aos cidadãos, na forma e nos casos previstos nesta Constituição.*" + "\\n" + \
"> " + "\\n" + \
"> *§ 1º São de iniciativa privativa do Presidente da República as leis que:*" + "\\n" + \
"> " + "\\n" + \
"> *II - disponham sobre:*" + "\\n" + \
"> " + "\\n" + \
"> *a) criação de cargos, funções ou empregos públicos na administração direta e autárquica ou aumento de sua remuneração;" + "\\n" + \
"No âmbito federal, a Lei nº 8.112/1990, em seu art. 3°, igualmente estabelece que os cargos públicos são criados por lei, possuem denominação própria e têm seus vencimentos pagos pelos cofres públicos, podendo ser providos em caráter efetivo ou em comissão." + "\\n" + \
"Nesse sentido, já decidiu o STF ser inconstitucional lei que autorize o chefe do Poder Executivo a dispor, mediante decreto, sobre criação de cargos públicos remunerados (ADI n° 3.232/TO, Rel.: Min. Cezar Peluso, Pleno, j. em 14.8.2008)." + "\\n" + \
"Deve-se ressalvar que o Presidente da República pode, mediante decreto autônomo, extinguir funções ou cargos públicos quando estiverem vagos, conforme o art. 84, VI, \"b\", da CRFB/1988. Essa competência, entretanto, não abrange a criação de cargos públicos." + "\\n\\n" + \
"**b)** O ocupante de emprego público tem um vínculo contratual sob a regência da Consolidação das Leis Trabalhistas, enquanto o ocupante de cargo público tem um vínculo estatutário." + "\\n\\n" + \
"**CORRETA.** O empregado público mantém vínculo contratual com a Administração Pública, regido predominantemente pela Consolidação das Leis do Trabalho (CLT), sem prejuízo da incidência das normas e dos princípios constitucionais aplicáveis à Administração Pública." + "\\n" + \
"Embora sujeito ao regime celetista, o ingresso em emprego público depende, em regra, de aprovação prévia em concurso público, nos termos do art. 37, II, da Constituição Federal." + "\\n" + \
"Já o ocupante de cargo público mantém vínculo de natureza legal ou estatutária com a Administração. Seus direitos, deveres e responsabilidades decorrem diretamente da Constituição e do estatuto funcional aplicável, e não de contrato de trabalho." + "\\n" + \
"**c) A função pública exercida por servidores contratados temporariamente ~exige a aprovação em concurso público~." + "\\n\\n" + \
"**INCORRETA.** A função pública corresponde a um conjunto de atribuições públicas que não necessariamente está associado a um cargo ou emprego público autônomo. Entre suas manifestações, destacam-se: a **(i) função de confiança**; e **(ii) a função exercida por agentes contratados temporariamente.**" + "\\n" + \
"A função de confiança destina-se exclusivamente às atribuições de direção, chefia e assessoramento e somente pode ser exercida por servidor ocupante de cargo efetivo, conforme o art. 37, V, da Constituição Federal." + "\\n" + \
"Já a contratação por tempo determinado destina-se a atender necessidade temporária de excepcional interesse público, nas hipóteses estabelecidas em lei, nos termos o art. 37, IX, da CRFB/1988." + "\\n" + \
"O agente temporário não ocupa cargo nem emprego público: ele exerce função pública temporária e mantém vínculo jurídico especial com a Administração." + "\\n" + \
"Além disso, a contratação temporária não exige concurso público, mas deve ser precedida, em regra, de processo seletivo simplificado, observados os princípios da impessoalidade, da isonomia e da moralidade. Entretanto, a legislação pode admitir a dispensa do processo seletivo em situações verdadeiramente excepcionais, como determinadas hipóteses de calamidade ou emergência pública." + "\\n" + \
"No mais, segundo o STF, a contratação temporária deve observar os seguintes requisitos: previsão legal dos casos de contratação; prazo determinado; necessidade temporária; excepcional interesse público; e indispensabilidade da contratação temporária, vedada sua utilização para suprir necessidades ordinárias e permanentes da Administração (nesse sentido: RE n° 658.026/MG, Rel.: Min. Dias Toffoli, Pleno, j. em 9.4.2014, Tema 612)." + "\\n" + \
"**d) ~Não~ é necessária a elaboração de lei de iniciativa do Presidente da República para a criação de cargos, funções ou empregos públicos na Administração Direta." + "\\n\\n" + \
"**INCORRETA.** No âmbito da Administração Pública federal, compete privativamente ao Presidente da República iniciar o processo legislativo destinado à criação de cargos, funções ou empregos públicos na Administração direta e autárquica ou ao aumento de sua remuneração, conforme o art. 61, § 1º, II, \"a\", CRFB/1988." + "\\n" + \
"Nos demais entes federativos, essa regra é aplicada, por simetria, ao respectivo chefe do Poder Executivo, sem prejuízo das iniciativas reservadas constitucionalmente aos demais Poderes (v.g., art. 96, II, \"b\", CRFB/1988) e aos órgãos autônomos, a exemplo do Ministério Público." + "\\n" + \
"**e) As funções de confiança podem ser exercidas por ~empregados públicos admitidos no serviço público por meio de processo seletivo simplificado~." + "\\n\\n" + \
"**INCORRETA.** Nos termos do art. 37, V, CRFB/1988, as funções de confiança: **(i) são exercidas exclusivamente por servidores ocupantes de cargo efetivo**; e **(ii) destinam-se apenas às atribuições de direção, chefia e assessoramento.**" + "\\n" + \
"Consequentemente, empregados públicos não podem ser designados para funções de confiança em sentido constitucional estrito, ainda que tenham ingressado regularmente no serviço público." + "\\n" + \
"Além disso, a investidura em emprego público depende, em regra, de aprovação prévia em concurso público, nos termos do art. 37, II, da CRFB/1988, e não de processo seletivo simplificado." + "\\n" + \
"O processo seletivo simplificado é empregado, em regra, na seleção de agentes que serão contratados temporariamente para atender necessidade temporária de excepcional interesse público, conforme o art. 37, IX, CRFB/1988." + "\\n" + \
"Logo, há dois erros na assertiva: atribui função de confiança a empregado público e afirma que o ingresso em emprego público ocorre mediante processo seletivo simplificado, o que contraria as disposições constitucionais."

# Create the new entry dictionary
new_entry = {
    "id": new_id,
    "assunto": new_assunto,
    "banca": new_banca,
    "ano": new_ano,
    "cargo": new_cargo,
    "acerto": new_acerto,
    "resposta_dada": new_resposta_dada,
    "gabarito": new_gabarito,
    "bruto": bruto_content
}

# Serialize to JSON string
serialized = json.dumps(new_entry, ensure_ascii=False)
print("Serialized length:", len(serialized))

# Append to the file
with open('C:\\IFG\\revisao-ifg\\questoes.jsonl', 'a', encoding='utf-8') as f:
    f.write(serialized + '\n')

print("New line appended successfully")
print("Total lines should now be: ", len(lines) + 1)