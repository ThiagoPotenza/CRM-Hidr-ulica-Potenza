#Requires -Version 5.1
<#
.SYNOPSIS
  Instala BLACK_SIGNAL_MT5.ex5 e o workspace "BLACK SIGNAL" no MT5 (Clear / MetaQuotes).

.DESCRIPTION
  Copia o indicador e o perfil de gráficos (CADJPY, NZDJPY, AUDCAD em M1)
  para a pasta de DADOS do terminal (%APPDATA%\MetaQuotes\Terminal\<id>).
  Feche o MT5 antes de rodar.

  Nao usa a pasta de instalacao em Program Files: instalacoes normais leem
  AppData, salvo se o terminal foi iniciado com /portable.
#>

$ErrorActionPreference = "Stop"
$PackageRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$SourceMql5 = Join-Path $PackageRoot "MQL5"

function Get-HintText {
    param([string]$Raw)
    if ([string]::IsNullOrWhiteSpace($Raw)) { return "" }
    $clean = ($Raw -replace "\s+", " ").Trim()
    if ($clean.Length -gt 160) { return $clean.Substring(0, 160) }
    return $clean
}

function Get-TerminalCandidates {
    # Apenas pastas de dados reais do MT5 (AppData). origin.txt aponta para o .exe
    # da instalacao (ex.: Clear), permitindo escolher o terminal certo.
    $found = @()
    $appData = Join-Path $env:APPDATA "MetaQuotes\Terminal"
    if (-not (Test-Path $appData)) { return $found }

    Get-ChildItem $appData -Directory | ForEach-Object {
        $mql5 = Join-Path $_.FullName "MQL5"
        if (-not (Test-Path $mql5)) { return }

        $originPath = Join-Path $_.FullName "origin.txt"
        $commonPath = Join-Path $_.FullName "common.ini"
        $origin = ""
        $hint = ""
        if (Test-Path $originPath) {
            $origin = (Get-Content $originPath -Raw -ErrorAction SilentlyContinue)
            $hint = Get-HintText $origin
        }
        elseif (Test-Path $commonPath) {
            $hint = Get-HintText (Get-Content $commonPath -Raw -ErrorAction SilentlyContinue)
        }

        $isClear = $false
        if ($origin -match '(?i)clear|xpinvestimentos|xpi') { $isClear = $true }
        if ($hint -match '(?i)clear|xpinvestimentos|xpi') { $isClear = $true }

        $found += [PSCustomObject]@{
            Path    = $_.FullName
            Label   = $_.Name
            Hint    = $hint
            Origin  = $origin.Trim()
            IsClear = $isClear
        }
    }

    # Prefer Clear first when detectable via origin.txt
    return @($found | Sort-Object @{ Expression = "IsClear"; Descending = $true }, Path)
}

function Test-IsPortableDataFolder {
    param([string]$Root)
    # Portable real: dados e terminal na mesma arvore + marca tipica, ou
    # usuario confirmou explicitamente. MQL5 sozinho em Program Files NAO basta.
    $exe = Get-ChildItem $Root -Filter "terminal64.exe" -ErrorAction SilentlyContinue | Select-Object -First 1
    $portableIni = Join-Path $Root "portable.ini"
    return [bool](($null -ne $exe) -and ((Test-Path $portableIni) -or (Test-Path (Join-Path $Root "config"))))
}

Write-Host ""
Write-Host "=== BLACK SIGNAL -> MT5 Clear ===" -ForegroundColor Cyan
Write-Host "Feche o MetaTrader 5 antes de continuar." -ForegroundColor Yellow
Write-Host ""

if (-not (Test-Path (Join-Path $SourceMql5 "Indicators\BLACK_SIGNAL_MT5.ex5"))) {
    throw "Indicador nao encontrado em: $SourceMql5\Indicators\BLACK_SIGNAL_MT5.ex5"
}

$terminals = @(Get-TerminalCandidates)
if ($terminals.Count -eq 0) {
    throw "Nenhuma pasta de dados do MT5 em %APPDATA%\MetaQuotes\Terminal. Abra o MT5 Clear uma vez (Arquivo -> Abrir pasta de dados) e tente de novo."
}

Write-Host "Pastas de DADOS encontradas (AppData):" -ForegroundColor Green
for ($i = 0; $i -lt $terminals.Count; $i++) {
    $t = $terminals[$i]
    $tag = if ($t.IsClear) { " [Clear?]" } else { "" }
    Write-Host ("[{0}]{1} {2}" -f ($i + 1), $tag, $t.Path)
    if ($t.Hint) { Write-Host ("     origin: {0}" -f $t.Hint) -ForegroundColor DarkGray }
}

Write-Host ""
Write-Host "Dica: no MT5, use Arquivo -> Abrir pasta de dados e confira o caminho." -ForegroundColor DarkGray
$choice = Read-Host "Escolha o numero do terminal Clear (ou Enter = 1)"
if ([string]::IsNullOrWhiteSpace($choice)) { $choice = "1" }
$idx = [int]$choice - 1
if ($idx -lt 0 -or $idx -ge $terminals.Count) { throw "Opcao invalida." }

$targetRoot = $terminals[$idx].Path

# Caminho manual opcional (ex.: modo /portable confirmado pelo usuario)
$manual = Read-Host "Ou cole outro caminho de pasta de DADOS (Enter = usar a escolha acima)"
if (-not [string]::IsNullOrWhiteSpace($manual)) {
    $manual = $manual.Trim().Trim('"')
    if (-not (Test-Path (Join-Path $manual "MQL5"))) {
        throw "Caminho invalido: precisa conter a pasta MQL5 (pasta de dados do terminal)."
    }
    # Se o usuario apontou Program Files, so aceita se parecer portable de verdade
    $inProgramFiles = $manual -match '(?i)Program Files'
    if ($inProgramFiles -and -not (Test-IsPortableDataFolder $manual)) {
        $confirm = Read-Host "Esse caminho parece pasta de INSTALACAO, nao de dados. O terminal roda com /portable? (s/N)"
        if ($confirm -notmatch '^(s|S|y|Y)') {
            throw "Abortado. Use a pasta de dados do AppData (Arquivo -> Abrir pasta de dados no MT5)."
        }
    }
    $targetRoot = $manual
}

$targetMql5 = Join-Path $targetRoot "MQL5"

Write-Host ""
Write-Host "Instalando em: $targetMql5" -ForegroundColor Cyan

# Indicador
$destInd = Join-Path $targetMql5 "Indicators"
New-Item -ItemType Directory -Force -Path $destInd | Out-Null
Copy-Item -Force (Join-Path $SourceMql5 "Indicators\BLACK_SIGNAL_MT5.ex5") (Join-Path $destInd "BLACK_SIGNAL_MT5.ex5")

# Template
$destTpl = Join-Path $targetMql5 "Profiles\Templates"
New-Item -ItemType Directory -Force -Path $destTpl | Out-Null
Copy-Item -Force (Join-Path $SourceMql5 "Profiles\Templates\BLACK_SIGNAL.tpl") (Join-Path $destTpl "BLACK_SIGNAL.tpl")

# Workspace / perfil de graficos
$destProfile = Join-Path $targetMql5 "Profiles\Charts\BLACK SIGNAL"
New-Item -ItemType Directory -Force -Path $destProfile | Out-Null
Copy-Item -Force (Join-Path $SourceMql5 "Profiles\Charts\BLACK SIGNAL\*") $destProfile

Write-Host ""
Write-Host "OK. Instalado:" -ForegroundColor Green
Write-Host "  - Indicador: MQL5\Indicators\BLACK_SIGNAL_MT5.ex5"
Write-Host "  - Template:  MQL5\Profiles\Templates\BLACK_SIGNAL.tpl"
Write-Host "  - Workspace: MQL5\Profiles\Charts\BLACK SIGNAL"
Write-Host "               (CADJPY M1, NZDJPY M1, AUDCAD M1 + BLACK_SIGNAL_MT5)"
Write-Host ""
Write-Host "Proximos passos no MT5 Clear:" -ForegroundColor Yellow
Write-Host "  1. Abra o MT5 Clear"
Write-Host "  2. Menu Arquivo -> Perfis -> BLACK SIGNAL"
Write-Host "  3. Se algum simbolo nao abrir, confirme o nome exato na Observacao do Mercado"
Write-Host "     (a Clear pode usar sufixo, ex.: CADJPY. / CADJPYm)"
Write-Host "  4. Navegador -> Indicadores -> BLACK_SIGNAL_MT5 (se nao carregou sozinho)"
Write-Host ""
