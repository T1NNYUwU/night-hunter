# Runs simulator experiments and posts them to the live backend (POST /v1/sim).
# Asks for the Render ADMIN_API_KEY typed hidden; the key is never stored or printed.
#   powershell -File tools\post-sim.ps1 game-n1 game-n4
# Each experiment re-runs from experiments/<name>.json (~30 min for 6,400 nights) on the checked-out commit.
param([Parameter(Mandatory = $true, ValueFromRemainingArguments = $true)][string[]]$Names)
Set-Location (Split-Path $PSScriptRoot -Parent)
$s = Read-Host "Paste ADMIN_API_KEY from Render (hidden)" -AsSecureString
$env:NIGHTHUNTER_ADMIN_KEY = [Runtime.InteropServices.Marshal]::PtrToStringBSTR([Runtime.InteropServices.Marshal]::SecureStringToBSTR($s))
try {
    foreach ($n in $Names) { lune run sim/experiment "experiments/$n.json" --post https://night-hunter-api.onrender.com }
} finally { Remove-Item Env:NIGHTHUNTER_ADMIN_KEY -ErrorAction SilentlyContinue }
