# BLACK SIGNAL — pacote MT5 Clear

Indicador compilado `BLACK_SIGNAL_MT5.ex5` + workspace **BLACK SIGNAL** com os ativos do print Telegram:

| Gráfico | Ativo   | Timeframe |
|---------|---------|-----------|
| 1       | CADJPY  | M1        |
| 2       | NZDJPY  | M1        |
| 3       | AUDCAD  | M1        |

## Instalação rápida (PC Windows)

1. **Feche** o MetaTrader 5 Clear.
2. Clique duas vezes em `INSTALAR.bat` (ou rode `install_clear_mt5.ps1`).
3. Escolha a pasta de **dados** do terminal Clear (AppData; o script lista `%APPDATA%\MetaQuotes\Terminal\...` e usa `origin.txt` para identificar a Clear).
4. Abra o MT5 → **Arquivo → Perfis → BLACK SIGNAL**.

O instalador **não** grava em `Program Files` por padrão — essa é a pasta de instalação, não a de dados (exceto modo `/portable` confirmado).

## Instalação manual

1. MT5 → **Arquivo → Abrir pasta de dados**.
2. Copie:
   - `MQL5/Indicators/BLACK_SIGNAL_MT5.ex5` → `MQL5\Indicators\`
   - `MQL5/Profiles/Templates/BLACK_SIGNAL.tpl` → `MQL5\Profiles\Templates\`
   - pasta `MQL5/Profiles/Charts/BLACK SIGNAL/` → `MQL5\Profiles\Charts\BLACK SIGNAL\`
3. Reinicie o MT5 e carregue o perfil **BLACK SIGNAL**.

## Símbolos na Clear

Se CADJPY / NZDJPY / AUDCAD não existirem com esse nome, abra a Observação do Mercado, busque o par e ajuste o nome no gráfico (a corretora pode usar sufixo). O indicador continua o mesmo.

## Conteúdo

```
mt5_black_signal/
  INSTALAR.bat
  install_clear_mt5.ps1
  MQL5/
    Indicators/BLACK_SIGNAL_MT5.ex5
    Profiles/
      Templates/BLACK_SIGNAL.tpl
      Charts/BLACK SIGNAL/
        order.wnd
        chart01.chr   # CADJPY M1
        chart02.chr   # NZDJPY M1
        chart03.chr   # AUDCAD M1
```
