# DjVu → страницы

param(
    [Parameter(Mandatory = $true)][string]$Djvu,
    [string]$OutDir = ".\pages",
    [int]$Dpi = 400
)

$ErrorActionPreference = "Stop"

$ddjvu = Get-Command ddjvu -ErrorAction SilentlyContinue
$djvused = Get-Command djvused -ErrorAction SilentlyContinue
if (-not $ddjvu -or -not $djvused) {
    throw "DjVuLibre not found in PATH. Install it and add its bin folder to PATH."
}
if (-not (Test-Path $Djvu)) {
    throw "File not found: $Djvu"
}

New-Item -ItemType Directory -Force -Path $OutDir | Out-Null
$base = [IO.Path]::GetFileNameWithoutExtension($Djvu)
$pages = [int](& $djvused.Source $Djvu -e "n")
Write-Host "Pages: $pages"
Write-Host "DPI: $Dpi, output: $OutDir"

for ($i = 1; $i -le $pages; $i++) {
    $out = Join-Path $OutDir ("{0}-{1:D4}.tif" -f $base, $i)
    & $ddjvu.Source -format=tiff -mode=gray -resolution=$Dpi -page=$i $Djvu $out
    if ($LASTEXITCODE -ne 0) {
        throw "ddjvu failed on page $i"
    }
    Write-Host ("  {0}/{1}" -f $i, $pages)
}

Write-Host "Done."
