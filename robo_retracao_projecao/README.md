# Robô de Retração e Projeção (Renko + 2MVA)

Automatiza a lógica do **Projeto Os 10%** (pivô → retração Fibonacci → projeção de alvos), com uma diferença operacional importante: **trabalhamos em Renko**, não em gráfico de minuto.

A foto de referência (NVDA / DOL / IND em 5m) mostra o desenho visual; neste robô a fonte OHLC só alimenta a construção dos tijolos.

## Pipeline

1. Converte closes → **tijolos Renko** (`--brick`)
2. Detecta **pivôs** objetivos (esquerda/direita configuráveis)
3. Mede o último impulso A→B e calcula **retração** 0 / 38.2 / 50 / 61.8 / 100
4. Calcula **projeção** de alvos 61.8 / 100 / 127.2 / 161.8
5. Filtra com **2MVA** (médias rápida/lenta nos closes Renko) — evita trança

### Sinais

| Motivo | Lado | Condição |
|--------|------|----------|
| `pullback_retracao_alta` | long | preço na zona 38.2–61.8 após impulso de alta + 2MVA bull |
| `pullback_retracao_baixa` | short | zona 38.2–61.8 após impulso de baixa + 2MVA bear |
| `pivot_baixa_acionado` | short | rompeu o topo do impulso + tijolo de baixa + 2MVA bear |
| `pivot_alta_acionado` | long | rompeu o fundo do impulso + tijolo de alta + 2MVA bull |

## Uso

```bash
cd robo_retracao_projecao
python3 -m src.cli --symbol BTC-USD --brick 150 --interval 5m --range 5d
# Posição aberta: 2MVA Renko manda (pode BRANCO no loss e reentrar)
python3 -m src.cli --symbol BTC-USD --brick 150 --side short --be 45720
python3 -m src.cli --symbol BTC-USD --brick 150 --json
```

Testes:

```bash
cd robo_retracao_projecao
python3 -m unittest discover -s tests -v
```

## Cores da mesa (acompanhamento)

| Cor | Ação |
|-----|------|
| **Vermelho** | Vende (short) |
| **Verde** | Compra (long) |
| **Branco** | Encerra operação |

## Mesa BTC / recuperar loss

O robô **não envia ordens**. Ele imprime zona de entrada, alvos e estado do 2MVA para o Nébula operar a mesa (incluindo decisão de flat da posição aberta e reentrada em Renko).

Parâmetros sugeridos BTC:

- `--brick 150` (mesa BTC; 100–200. Evite 50 — ruído demais)
- `--fast 5 --slow 21`
- Fonte `--interval 5m` apenas para construir Renko
