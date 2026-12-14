# Monitor do Diário Oficial do MPCE

Baixa todo dia o Diário Oficial Eletrônico do MPCE (<https://consultaexternadoe.mpce.mp.br/>), separa os atos do PDF e alimenta um site estático (`docs/index.html`) com estas abas:

| Aba | Critério (`config/regras.json`) |
|---|---|
| Lara Dourado Mapurunga | qualquer ato em que conste o nome (tolera acento, hifenização e texto justificado) |
| Atos normativos | tipo do ato: ato normativo, resolução, instrução normativa, provimento, regulamento, regimento, súmula, orientação |
| Diárias | concessões a Procuradores e Promotores de Justiça, mais os servidores listados em `diarias.incluir_servidores` (hoje, Alane Gonçalves Pinto). Por pessoa, com o número de cada portaria concessiva; ou em lançamentos numerados. Revogações/devoluções aparecem marcadas e ficam fora da soma |
| Diárias do PGJ | diárias cujo beneficiário está em `pgj.nomes` (atualizar quando mudar o PGJ) |
| Diárias – eventos esportivos | diárias (de membros e servidores) cujo ato menciona jogo, campeonato, estádio, NUDETOR, "TIME X TIME" etc. (`esportes.termos`) |
| Respondências – Caucaia | só portarias da Secretaria-Geral que citam Caucaia com designação, respondência, substituição, representação, acúmulo, auxílio, remoção ou lotação; filtro "só Regional de Caucaia" |
| Revogações – SEGE | portarias da Secretaria-Geral que revogam (total ou parcialmente) ou tornam sem efeito portaria anterior, com o número da portaria atingida |
| Designações para grupos e órgãos | designações da Secretaria-Geral e da PGJ cujo destino é grupo de atuação, núcleo, CAO, comissão, comitê, conselho, assessoria, DECON etc.; ficam fora as designações para Promotoria/Procuradoria, júri, plantão e processo |
| Colégio de Procuradores | atos do grupo "Colégio de Procuradores de Justiça" e tipos `/Cpj` |
| Editais de remoção e promoção | editais cujo cabeçalho trata de remoção ou promoção (exclui "promoção de arquivamento" e afins); selo "aberto" quando há abertura de inscrições |
| Licitações | extratos, avisos, homologações, contratações diretas |

## Como funciona

1. `src/coletar.py` consulta `/edicoes?data=` para cada dia dos últimos 7 (idempotente), baixa o PDF de cada edição nova, extrai o texto respeitando as duas colunas e segmenta pelos marcadores "Início/Final do ato".
2. `src/classifica.py` aplica as regras. Só os atos relevantes são gravados em `data/atos/AAAA-MM-DD-<edição>.json` (o PDF não é versionado); `data/estado.json` registra o que já foi processado.
3. `src/site.py` agrega tudo em `docs/dados.js`. O `docs/index.html` funciona abrindo o arquivo direto no navegador.
4. GitHub Actions (`.github/workflows/coleta.yml`) roda à noite, a partir das 20h (Fortaleza), com novas tentativas até pouco depois da meia-noite, e faz commit se houver novidade.

## Uso manual

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python src/coletar.py --desde 2026-01-01      # carga histórica
.venv/bin/python src/site.py && open docs/index.html
```

Ajustar o que cada aba pega: editar `config/regras.json` e rodar `src/coletar.py --refazer --desde ...` (ou o workflow com "refazer").

## Limites

- A extração vem de PDF em duas colunas; ato que atravessa página pode sair com ruído. Cada item traz o link do PDF da edição e o texto completo para conferência.
- Diárias: o valor exibido é o bruto (quantidade × valor unitário); o líquido, após desconto do auxílio-alimentação, fica em `valor_liquido` nos dados.
- Briefing: `src/briefing.py --teste` envia a última edição só ao remetente; `--teste-destinatario` envia a última edição ao `BRIEFING_TO`, sem marcar como enviada (opções equivalentes no workflow manual).
- "Aberto" nos editais indica que o texto trata de abertura/inscrição; o prazo deve ser conferido no edital.
