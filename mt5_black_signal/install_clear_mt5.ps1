#Requires -Version 5.1
<#
.SYNOPSIS
  Instala BLACK_SIGNAL_MT5.ex5 e o workspace "BLACK SIGNAL" no MT5 (Clear / MetaQuotes).

.DESCRIPTION
  Copia o indicador e o perfil de gráficos (CADJPY, NZDJPY, AUDCAD em M1)
  para a pasta de dados do terminal. Feche o MT5 antes de rodar.
#>

$ErrorActionPreference = "Stop"
$PackageRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$SourceMql5 = Join-Path $PackageRoot "MQL5"

function Get-TerminalCandidates {
    $found = @()
    $appData = Join-Path $env:APPDATA "MetaQuotes\Terminal"
    if (Test-Path $appData) {
        Get-ChildItem $appData -Directory | ForEach-Object {
            $mql5 = Join-Path $_.FullName "MQL5"
            if (Test-Path $mql5) {
                $label = $_.Name
                $origin = Join-Path $_.FullName "origin.txt"
                $common = Join-Path $_.FullName "common.ini"
                $hint = ""
                if (Test-Path $origin) { $hint = (Get-Content $origin -Raw -ErrorAction SilentlyContinue) }
                elseif (Test-Path $common) { $hint = (Get-Content $common -Raw -ErrorAction SilentlyContinue) }
                $found += [PSCustomObject]@{
                    Path  = $_.FullName
                    Label = $label
                    Hint  = ($hint -replace "\s+", " ").Trim().Substring(0, [Math]::Min(120, (($hint -replace "\s+", " ").Trim().Length)))
                }
            }
        }
    }

    $programRoots = @(
        "${env:ProgramFiles}\Clear MetaTrader 5",
        "${env:ProgramFiles}\MetaTrader 5 Clear",
        "${env:ProgramFiles}\MetaTrader 5",
        "${env:ProgramFiles(x86)}\Clear MetaTrader 5",
        "${env:ProgramFiles(x86)}\MetaTrader 5 Clear",
        "${env:ProgramFiles(x86)}\MetaTrader 5"
    )
    foreach ($root in $programRoots) {
        if (-not (Test-Path $root)) { continue }
        $portable = Join-Path $root "MQL5"
        if (Test-Path $portable) {
            $found += [PSCustomObject]@{
                Path  = $root
                Label = "Portable: $root"
                Hint  = "instalacao portatil"
            }
        }
    }
    return $found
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
    throw "Nenhuma pasta de dados do MT5 encontrada em %APPDATA%\MetaQuotes\Terminal. Abra o MT5 Clear uma vez e tente de novo."
}

Write-Host "Terminais encontrados:" -ForegroundColor Green
for ($i = 0; $i -lt $terminals.Count; $i++) {
    $t = $terminals[$i]
    Write-Host ("[{0}] {1}" -f ($i + 1), $t.Path)
    if ($t.Hint) { Write-Host ("     hint: {0}" -f $t.Hint) -ForegroundColor DarkGray }
}

$choice = Read-Host "Escolha o numero do terminal Clear (ou Enter = 1)"
if ([string]::IsNullOrWhiteSpace($choice)) { $choice = "1" }
$idx = [int]$choice - 1
if ($idx -lt 0 -or $idx -ge $terminals.Count) { throw "Opcao invalida." }

$targetRoot = $terminals[$idx].Path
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
