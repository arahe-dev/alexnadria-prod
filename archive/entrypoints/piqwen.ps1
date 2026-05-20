param(
  [switch]$tps,
  [switch]$raw
)
$ErrorActionPreference = "Stop"

$llamaHealth = "http://127.0.0.1:8141/health"
$staticPrefix = "C:\ivy\ivy\prompts\static_prefix\ivy_agent_static_prefix.txt"
$wireScript = "C:\ivy\scripts\wire_pi_local_models.ps1"
$bridgeScript = "C:\ivy\scripts\start_pi_ivy_bridge.ps1"
$tailScript = "C:\ivy\scripts\tail_llama_tps.ps1"

if (-not $env:OPENAI_API_KEY) { $env:OPENAI_API_KEY = "local" }

$piDir = Join-Path $HOME ".pi\agent"
New-Item -ItemType Directory -Force -Path $piDir | Out-Null
$modelsPath = Join-Path $piDir "models.json"
if (Test-Path $modelsPath) {
  try { $models = Get-Content -Raw -Path $modelsPath | ConvertFrom-Json } catch { $models = $null }
}
if (-not $models) { $models = [pscustomobject]@{ providers = [pscustomobject]@{} } }
if (-not $models.providers) { $models | Add-Member -NotePropertyName providers -NotePropertyValue ([pscustomobject]@{}) -Force }
$models.providers | Add-Member -NotePropertyName local_qwen -NotePropertyValue @{
  baseUrl = "http://127.0.0.1:8141/v1"
  api = "openai-completions"
  apiKey = "OPENAI_API_KEY"
  compat = @{ supportsDeveloperRole = $false; supportsReasoningEffort = $false }
  models = @(@{ id = "qwen3.6-35b-a3b-q4km"; name = "Qwen3.6-35B-A3B Q4_K_M (local)" })
} -Force
[System.IO.File]::WriteAllText($modelsPath, ($models | ConvertTo-Json -Depth 12), (New-Object System.Text.UTF8Encoding($false)))

function Test-Health([string]$url) {
  try { $r = Invoke-WebRequest -UseBasicParsing -Uri $url -TimeoutSec 3; return ($r.StatusCode -eq 200) } catch { return $false }
}

if (-not (Test-Health $llamaHealth)) { powershell -ExecutionPolicy Bypass -File $wireScript | Out-Null }
$ok = $false
for ($i=0; $i -lt 60; $i++) { if (Test-Health $llamaHealth) { $ok = $true; break }; Start-Sleep -Milliseconds 1000 }
if (-not $ok) { throw "llama-server did not become healthy on 8141" }

powershell -ExecutionPolicy Bypass -File $bridgeScript | Out-Null

if ($tps) {
  Start-Process powershell -ArgumentList "-NoExit","-ExecutionPolicy","Bypass","-File",$tailScript | Out-Null
}

if ($raw) {
  pi --provider local_qwen --model qwen3.6-35b-a3b-q4km @args
} else {
  pi --provider local_qwen --model qwen3.6-35b-a3b-q4km --append-system-prompt $staticPrefix @args
}
