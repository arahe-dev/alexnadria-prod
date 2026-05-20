param(
    [ValidateSet(
        "help",
        "start",
        "stop",
        "restart",
        "status",
        "setup",
        "codex-config",
        "ngrok",
        "tunnel",
        "stop-tunnel",
        "url",
        "copy-url",
        "oauth-pin",
        "copy-oauth-pin",
        "bearer-token",
        "copy-bearer-token",
        "paths"
    )]
    [string]$Command = "help",
    [string]$RepoRoot = "C:\ivy-worktrees\d-acca-dd-acca-librarian-supercharge\MoME-MoCE-Exp",
    [string]$DataRoot = "C:\ivy-data\alexandria",
    [int]$HookPort = 8767,
    [int]$McpPort = 8790,
    [string]$Python = ""
)

$ErrorActionPreference = "Stop"

$Launcher = Join-Path $RepoRoot "scripts\run_alexandria_mcp.ps1"
$SecretsPath = Join-Path $DataRoot "secrets\alexandria.secrets.json"
$UrlPath = Join-Path $DataRoot "chatgpt_mcp_url.txt"

function Write-Help {
    Write-Host "Alexandria local MCP helper"
    Write-Host ""
    Write-Host "Usage:"
    Write-Host "  alexandria help"
    Write-Host "  alexandria status"
    Write-Host "  alexandria start"
    Write-Host "  alexandria stop"
    Write-Host "  alexandria restart"
    Write-Host "  alexandria ngrok"
    Write-Host "  alexandria url"
    Write-Host "  alexandria copy-url"
    Write-Host "  alexandria oauth-pin"
    Write-Host "  alexandria copy-oauth-pin"
    Write-Host "  alexandria bearer-token"
    Write-Host "  alexandria copy-bearer-token"
    Write-Host "  alexandria setup"
    Write-Host "  alexandria paths"
    Write-Host ""
    Write-Host "Common flows:"
    Write-Host "  Start local MCP:       alexandria start"
    Write-Host "  Restart local MCP:     alexandria restart"
    Write-Host "  Start ngrok tunnel:    alexandria ngrok"
    Write-Host "  Print MCP URL:         alexandria url"
    Write-Host "  Copy MCP URL:          alexandria copy-url"
    Write-Host "  Copy OAuth owner PIN:  alexandria copy-oauth-pin"
    Write-Host ""
    Write-Host "Sensitive commands:"
    Write-Host "  oauth-pin and bearer-token print secrets to the terminal."
    Write-Host "  Prefer copy-oauth-pin and copy-bearer-token when possible."
    Write-Host ""
    Write-Host "Defaults:"
    Write-Host "  RepoRoot: $RepoRoot"
    Write-Host "  DataRoot: $DataRoot"
    Write-Host "  Hooks:    http://127.0.0.1:$HookPort"
    Write-Host "  MCP:      http://127.0.0.1:$McpPort/mcp"
}

function Invoke-Launcher {
    param([string]$LauncherCommand)

    if (-not (Test-Path -LiteralPath $Launcher)) {
        throw "Alexandria launcher not found: $Launcher"
    }

    if ($Python) {
        & $Launcher $LauncherCommand $RepoRoot $DataRoot $HookPort $McpPort $Python
    }
    else {
        & $Launcher $LauncherCommand $RepoRoot $DataRoot $HookPort $McpPort
    }
}

function Get-Secrets {
    if (-not (Test-Path -LiteralPath $SecretsPath)) {
        throw "Secrets file not found: $SecretsPath. Run: alexandria setup"
    }
    return Get-Content -Raw -LiteralPath $SecretsPath | ConvertFrom-Json
}

function Get-Url {
    if (-not (Test-Path -LiteralPath $UrlPath)) {
        throw "MCP URL file not found: $UrlPath. Run: alexandria ngrok"
    }
    return (Get-Content -LiteralPath $UrlPath | Select-Object -First 1)
}

switch ($Command) {
    "help" {
        Write-Help
    }
    "start" {
        Invoke-Launcher "start"
    }
    "stop" {
        Invoke-Launcher "stop"
    }
    "restart" {
        Invoke-Launcher "stop"
        Invoke-Launcher "start"
    }
    "status" {
        Invoke-Launcher "status"
    }
    "setup" {
        Invoke-Launcher "setup"
    }
    "codex-config" {
        Invoke-Launcher "codex-config"
    }
    "ngrok" {
        Invoke-Launcher "ngrok"
    }
    "tunnel" {
        Invoke-Launcher "tunnel"
    }
    "stop-tunnel" {
        Invoke-Launcher "stop-tunnel"
    }
    "url" {
        Get-Url
    }
    "copy-url" {
        Get-Url | Set-Clipboard
        Write-Host "Copied Alexandria MCP URL to clipboard."
    }
    "oauth-pin" {
        $secrets = Get-Secrets
        [string]$secrets.mcp_oauth_owner_pin
    }
    "copy-oauth-pin" {
        $secrets = Get-Secrets
        [string]$secrets.mcp_oauth_owner_pin | Set-Clipboard
        Write-Host "Copied Alexandria OAuth owner PIN to clipboard."
    }
    "bearer-token" {
        $secrets = Get-Secrets
        [string]$secrets.mcp_bearer_token
    }
    "copy-bearer-token" {
        $secrets = Get-Secrets
        [string]$secrets.mcp_bearer_token | Set-Clipboard
        Write-Host "Copied Alexandria bearer token to clipboard."
    }
    "paths" {
        [pscustomobject]@{
            Launcher = $Launcher
            RepoRoot = $RepoRoot
            DataRoot = $DataRoot
            SecretsPath = $SecretsPath
            UrlPath = $UrlPath
            HooksUrl = "http://127.0.0.1:$HookPort"
            McpUrl = "http://127.0.0.1:$McpPort/mcp"
        } | Format-List
    }
}
