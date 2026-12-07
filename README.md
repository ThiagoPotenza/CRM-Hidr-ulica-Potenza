# Robô Retração & Projeção

Ferramenta para automatizar o fluxo do print (pivô → retração → alvos → pullback), no estilo Projeto Os 10% / price action com Fibonacci.

## O que faz

1. Detecta estrutura de pivô (ombro → cabeça → retração)
2. Traça retrações `0% · 38,2% · 50% · 61,8% · 100%`
3. Quando a cabeça é rompida, projeta alvos `61,8% · 100% · 161,8%`
4. Sinaliza possível pullback no 1º alvo

## App web

```bash
cd robo-retracao-projecao
npm install
npm run dev
```

Abra `http://127.0.0.1:5173`. Use o cenário **Cenário pivô de baixa** para reproduzir o caso NVDA do print, ou carregue NVDA/BTC via Yahoo Finance.

## TradingView (Pine Script)

1. Abra o Pine Editor no TradingView
2. Cole o conteúdo de `robo-retracao-projecao/pine/robo_retracao_projecao.pine`
3. Adicione ao gráfico (NVDA, DOL1!, IND1!, etc.)
4. Opcional: ative alertas de pivô acionado

## Testes da lógica

```bash
cd robo-retracao-projecao
node --experimental-vm-modules src/lib/analysis.test.js
```

## Aviso

Conteúdo educacional. Não é recomendação de investimento.
