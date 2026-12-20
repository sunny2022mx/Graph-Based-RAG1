param(
    [switch]$Push,
    [switch]$Offline,
    [switch]$SkipFetch
)

$ErrorActionPreference = "Stop"
$Repo = Split-Path -Parent $PSScriptRoot
$Python = (Get-Command python.exe -ErrorAction Stop).Source
$Publisher = Join-Path $Repo "scripts\publish_graphrag_site.py"

$Arguments = @($Publisher)
if ($Push) { $Arguments += "--push" }
if ($Offline) { $Arguments += "--offline" }
if ($SkipFetch) { $Arguments += "--skip-fetch" }

& $Python @Arguments
if ($LASTEXITCODE -ne 0) {
    throw "GraphRAG digest update failed with exit code $LASTEXITCODE"
}
