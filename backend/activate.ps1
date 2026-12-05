# Make a trained opponent-model version the one the game downloads, e.g.  .\backend\activate.ps1 v2-20261205-2158
# Asks for the Render ADMIN_API_KEY typed hidden; the key is never stored or printed.
param([Parameter(Mandatory = $true)][string]$Version)
$s = Read-Host "Paste ADMIN_API_KEY from Render (hidden)" -AsSecureString
$key = [Runtime.InteropServices.Marshal]::PtrToStringBSTR([Runtime.InteropServices.Marshal]::SecureStringToBSTR($s))
try {
    Invoke-RestMethod -Method Post -Uri "https://night-hunter-api.onrender.com/v1/models/$Version/activate" -Headers @{ "X-Api-Key" = $key } -TimeoutSec 120 |
        ConvertTo-Json
} finally { $key = $null }
