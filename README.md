# Monitor do Diário Oficial do MPCE

Baixa todo dia o Diário Oficial Eletrônico do MPCE (<https://consultaexternadoe.mpce.mp.br/>), separa os atos do PDF e alimenta um site estático (`docs/index.html`) com seis abas:

| Aba | Critério (`config/regras.json`) |
|---|---|
| Lara Dourado Mapurunga | qualquer ato em que conste o nome (tolera acento, hifenização e texto justificado) |
| Atos normativos | tipo do ato: ato normativo, resolução, instrução normativa, provimento, regulamento, regimento, súmula, orientação |
| Diárias | portarias com "pagamento de N diárias": pessoa, quantidade, destino, período, valor. Revogações/devoluções aparecem marcadas e ficam fora da soma |
| Respondências – Caucaia | atos que citam Caucaia com designação, respondência, substituição, representação, acúmulo, auxílio, remoção ou lotação; filtro "só Regional de Caucaia" |
| Colégio de Procuradores | atos do grupo "Colégio de Procuradores de Justiça" e tipos `/Cpj` |
| Editais de remoção e promoção | editais cujo cabeçalho trata de remoção ou promoção (exclui "promoção de arquivamento" e afins); selo "aberto" quando há abertura de inscrições |

## Como funciona

1. `src/coletar.py` consulta `/edicoes?data=` para cada dia dos últimos 7 (idempotente), baixa o PDF de cada edição nova, extrai o texto respeitando as duas colunas e segmenta pelos marcadores "Início/Final do ato".
2. `src/classifica.py` aplica as regras. Só os atos relevantes são gravados em `data/atos/AAAA-MM-DD-<edição>.json` (o PDF não é versionado); `data/estado.json` registra o que já foi processado.
3. `src/site.py` agrega tudo em `docs/dados.js`. O `docs/index.html` funciona abrindo o arquivo direto no navegador.
4. GitHub Actions (`.github/workflows/coleta.yml`) roda todo dia às 07h30 (Fortaleza) e faz commit se houver novidade.

## Uso manual

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python src/coletar.py --desde 2026-01-01      # carga histórica
.venv/bin/python src/site.py && open docs/index.html
```

Ajustar o que cada aba pega: editar `config/regras.json` e rodar `src/coletar.py --refazer --desde ...` (ou o workflow com "refazer").

## Limites

- A extração vem de PDF em duas colunas; ato que atravessa página pode sair com ruído. Cada item traz o link do PDF da edição e o texto completo para conferência.
- Diária com mais de um beneficiário no mesmo ato registra só o primeiro nome (o texto completo fica no item).
- "Aberto" nos editais indica que o texto trata de abertura/inscrição; o prazo deve ser conferido no edital.
