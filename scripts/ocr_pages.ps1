# Batch OCR for page images. Writes .txt and .tsv per page.

param(
    [Parameter(Mandatory = $true)][string]$PagesDir,
    [string]$OutDir = ".\ocr",
    [string]$Lang = "rus",
    [int]$Psm = 3
)

$ErrorActionPreference = "Stop"

$tess = Get-Command tesseract -ErrorAction SilentlyContinue
if (-not $tess) {
    throw "Tesseract not found in PATH. Install Tesseract 5 (UB Mannheim build)."
}
if (-not (Test-Path $PagesDir)) {
    throw "Directory not found: $PagesDir"
}

New-Item -ItemType Directory -Force -Path $OutDir | Out-Null

$images = Get-ChildItem -Path $PagesDir -File |
    Where-Object { $_.Extension -in ".tif", ".tiff", ".png" } |
    Sort-Object Name

if (-not $images) {
    throw "No .tif/.tiff/.png files in $PagesDir"
}

$total = $images.Count
$index = 0

foreach ($img in $images) {
    $index++
    $base = Join-Path $OutDir $img.BaseName
    & $tess.Source $img.FullName $base -l $Lang --psm $Psm txt tsv
    if ($LASTEXITCODE -ne 0) {
        Write-Warning "OCR failed: $($img.Name)"
        continue
    }
    Write-Host ("  {0}/{1} {2}" -f $index, $total, $img.Name)
}

Write-Host "Done: $OutDir"
