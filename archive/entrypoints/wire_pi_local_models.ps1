param(
  [string]$LlamaServerExe = "C:\Users\arahe\dev\llama.cpp\build\bin\Release\llama-server.exe",
  [string]$QwenModelPath = "C:\bread_v2\gguf\Qwen3.6-35B-A3B-UD-Q4_K_M.gguf",
  [string]$LlamaModelPath = "",
  [int]$QwenPort = 8141,
  [int]$LlamaPort = 8142,
  [int]$Threads = 14,
  [int]$GpuLayers = 50,
  [int]$CpuMoe = 32,
  [switch]$WritePiModelsConfig
)

$ErrorActionPreference = "Stop"

function Start-Server {
  param(
    [string]$Name,
    [string]$Model,
    [int]$Port
  )

  if (-not (Test-Path -LiteralPath $Model)) {
    Write-Warning "$Name model not found: $Model"
    return
  }

  $existing = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue
  if ($existing) {
    Write-Host "$Name server already listening on $Port"
    return
  }

  $args = @(
    "-m", $Model,
    "--host", "127.0.0.1",
    "--port", "$Port",
    "-np", "1",
    "--no-webui",
    "--threads", "$Threads",
    "--threads-batch", "$Threads",
    "--n-gpu-layers", "$GpuLayers",
    "--n-cpu-moe", "$CpuMoe",
    "--flash-attn", "on",
    "--cache-type-k", "q4_0",
    "--cache-type-v", "q4_0",
    "--reasoning", "off",
    "--reasoning-budget", "0",
    "--cache-prompt"
  )

  $logDir = "C:\ivy\runs\live_tps"
  New-Item -ItemType Directory -Force -Path $logDir | Out-Null
  $stdoutPath = Join-Path $logDir ("llama_{0}_out.log" -f $Port)
  $stderrPath = Join-Path $logDir ("llama_{0}_err.log" -f $Port)
  New-Item -ItemType File -Force -Path $stdoutPath | Out-Null
  New-Item -ItemType File -Force -Path $stderrPath | Out-Null
  Start-Process -FilePath $LlamaServerExe -ArgumentList $args -WindowStyle Hidden -RedirectStandardOutput $stdoutPath -RedirectStandardError $stderrPath | Out-Null
  Write-Host "Started $Name server on :$Port"
}

if (-not (Test-Path -LiteralPath $LlamaServerExe)) {
  throw "llama-server.exe not found at $LlamaServerExe"
}

Start-Server -Name "Qwen3.6-35B-A3B-Q4_K_M" -Model $QwenModelPath -Port $QwenPort

if ($LlamaModelPath) {
  Start-Server -Name "Llama-fast" -Model $LlamaModelPath -Port $LlamaPort
}

if ($WritePiModelsConfig) {
  $piDir = Join-Path $HOME ".pi\agent"
  New-Item -ItemType Directory -Force -Path $piDir | Out-Null
  $modelsPath = Join-Path $piDir "models.json"

  $models = @{
    providers = @{
      local_qwen = @{
        api = "openai"
        baseURL = "http://127.0.0.1:$QwenPort/v1"
        envKey = "OPENAI_API_KEY"
        models = @(
          @{ id = "qwen3.6-35b-a3b-q4km"; name = "Qwen3.6-35B-A3B Q4_K_M (local)" }
        )
      }
    }
  }

  if ($LlamaModelPath) {
    $models.providers.local_llama = @{
      api = "openai"
      baseURL = "http://127.0.0.1:$LlamaPort/v1"
      envKey = "OPENAI_API_KEY"
      models = @(
        @{ id = "llama-fast-local"; name = "Llama Fast (local)" }
      )
    }
  }

  $models | ConvertTo-Json -Depth 8 | Set-Content -Path $modelsPath -Encoding UTF8
  Write-Host "Wrote pi models config: $modelsPath"
}
