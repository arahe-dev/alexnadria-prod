param(
  [string]$HostName = "127.0.0.1",
  [int]$Port = 8791,
  [string]$DataDir = "C:\ivy-data\alexandria\mermaid-board",
  [string]$AiBaseUrl = "http://127.0.0.1:14531/v1",
  [string]$AiModel = "deepseek-v4-flash",
  [string]$AiKeyEnv = "OPENCODE_GO_PROXY_KEY"
)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root

cargo run --manifest-path .\rust\mermaid_board_harness\Cargo.toml -- serve `
  --static-dir .\alexandria_mermaid_board `
  --data-dir $DataDir `
  --host $HostName `
  --port $Port `
  --ai-base-url $AiBaseUrl `
  --ai-model $AiModel `
  --ai-key-env $AiKeyEnv
