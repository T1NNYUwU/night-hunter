# Train the player model from real-player nights on the live backend.
# Asks for the Render ADMIN_API_KEY typed hidden; the key is never stored or printed.
# Run after a playtest. Needs at least 200 player steps, otherwise it answers "trained: false" and why.
$s = Read-Host "Paste ADMIN_API_KEY from Render (hidden)" -AsSecureString
$key = [Runtime.InteropServices.Marshal]::PtrToStringBSTR([Runtime.InteropServices.Marshal]::SecureStringToBSTR($s))
try {
    Invoke-RestMethod -Method Post -Uri "https://night-hunter-api.onrender.com/v1/train" -Headers @{ "X-Api-Key" = $key } -TimeoutSec 180 |
        ConvertTo-Json -Depth 5
} finally { $key = $null }
