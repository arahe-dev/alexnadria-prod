$ErrorActionPreference = "Stop"
$bridge = Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -like "*ivy_pi_bridge.py*" }
if (-not $bridge) {
  Start-Process -FilePath python -ArgumentList "C:\ivy\scripts\ivy_pi_bridge.py" -WindowStyle Hidden | Out-Null
  Start-Sleep -Seconds 1
}

$modelsPath = "C:\Users\arahe\.pi\agent\models.json"
$json = Get-Content -Raw -Path $modelsPath | ConvertFrom-Json
if (-not $json.providers.local_ivy_qwen) {
  $json.providers | Add-Member -NotePropertyName local_ivy_qwen -NotePropertyValue @{
    baseUrl = "http://127.0.0.1:8145/v1"
    api = "openai-completions"
    apiKey = "OPENAI_API_KEY"
    compat = @{
      supportsDeveloperRole = $false
      supportsReasoningEffort = $false
    }
    models = @(
      @{
        id = "ivy-qwen-hot"
        name = "IVY Qwen Hot-Session Bridge"
      }
    )
  }
}

[System.IO.File]::WriteAllText($modelsPath, ($json | ConvertTo-Json -Depth 10), (New-Object System.Text.UTF8Encoding($false)))
Write-Host "Bridge started (or already running) and models.json updated."
