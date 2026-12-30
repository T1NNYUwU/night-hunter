# After new simulator runs: send the results in out/ to the live website, then train the player model.
# Asks once for the Render ADMIN_API_KEY typed hidden; the key is never stored or printed.
$here = Split-Path $PSScriptRoot
$s = Read-Host "Paste ADMIN_API_KEY from Render (hidden)" -AsSecureString
$env:NIGHTHUNTER_ADMIN_KEY = [Runtime.InteropServices.Marshal]::PtrToStringBSTR([Runtime.InteropServices.Marshal]::SecureStringToBSTR($s))
$url = "https://night-hunter-api.onrender.com"
try {
    & "$PSScriptRoot\.venv\Scripts\python.exe" "$PSScriptRoot\post_sim.py" $url "$here\out\main" "$here\out\heldout" "$here\out\game-n4" "$here\out\game-n1"
    if ($LASTEXITCODE -ne 0) { throw "The results were not all sent; the model was not trained." }
    Invoke-RestMethod -Method Post -Uri "$url/v1/train" -Headers @{ "X-Api-Key" = $env:NIGHTHUNTER_ADMIN_KEY } -TimeoutSec 180 | ConvertTo-Json -Depth 5
} finally { $env:NIGHTHUNTER_ADMIN_KEY = $null }
