param(
    [ValidateSet("start", "stop", "restart", "status", "logs", "foreground")]
    [string]$Command = "start",
    [string]$RepoRoot = (Split-Path -Parent $PSScriptRoot),
    [string]$DataRoot = "C:\ivy-data\alexandria",
    [int]$HookPort = 8767,
    [int]$WebPort = 8789,
    [string]$Python = ""
)

$ErrorActionPreference = "Stop"

function Resolve-Python {
    if ($Python) {
        return $Python
    }
    $candidates = @(
        "C:\ivy\MoME-MoCE-Exp\.venv\Scripts\python.exe",
        (Join-Path $RepoRoot ".venv\Scripts\python.exe"),
        "python"
    )
    foreach ($candidate in $candidates) {
        if ($candidate -eq "python") {
            return $candidate
        }
        if (Test-Path $candidate) {
            return $candidate
        }
    }
    return "python"
}

function Get-Listener([int]$Port) {
    Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue | Select-Object -First 1
}

function Get-HookHealthRoot {
    try {
        $health = Invoke-RestMethod -Uri "http://127.0.0.1:$HookPort/health" -Method Get -TimeoutSec 2
        return [string]$health.root
    }
    catch {
        return ""
    }
}

function Wait-Http([string]$Url, [string]$Name) {
    for ($i = 0; $i -lt 40; $i++) {
        try {
            $response = Invoke-WebRequest -UseBasicParsing -Uri $Url -TimeoutSec 2
            if ($response.StatusCode -ge 200 -and $response.StatusCode -lt 500) {
                return
            }
        }
        catch {
            Start-Sleep -Milliseconds 500
        }
    }
    throw "Timed out waiting for $Name at $Url"
}

function Stop-PidFile([string]$Path) {
    if (-not (Test-Path $Path)) {
        return
    }
    $pidText = Get-Content -Path $Path -ErrorAction SilentlyContinue | Select-Object -First 1
    if ($pidText -match "^\d+$") {
        $proc = Get-Process -Id ([int]$pidText) -ErrorAction SilentlyContinue
        if ($proc) {
            Stop-Process -Id $proc.Id -Force
        }
    }
    Remove-Item -LiteralPath $Path -Force -ErrorAction SilentlyContinue
}

function Ensure-Layout {
    New-Item -ItemType Directory -Force -Path `
        (Join-Path $DataRoot "engine"), `
        (Join-Path $DataRoot "logs"), `
        (Join-Path $DataRoot "pids") | Out-Null
}

function Start-HooksIfNeeded {
    $engineRoot = Join-Path $DataRoot "engine"
    $liveRoot = Get-HookHealthRoot
    if ($liveRoot) {
        $liveResolved = (Resolve-Path -LiteralPath $liveRoot -ErrorAction SilentlyContinue).Path
        $wantedResolved = (Resolve-Path -LiteralPath $engineRoot -ErrorAction SilentlyContinue).Path
        if ($liveResolved -eq $wantedResolved) {
            Write-Host "Alexandria hooks already listening on http://127.0.0.1:$HookPort"
            return
        }
        throw "Port $HookPort is used by another hook root ($liveRoot)."
    }
    if ($null -ne (Get-Listener $HookPort)) {
        throw "Port $HookPort is already in use by a non-Alexandria service."
    }

    $pythonExe = Resolve-Python
    $stdout = Join-Path $DataRoot "logs\neuron_map_hooks.stdout.log"
    $stderr = Join-Path $DataRoot "logs\neuron_map_hooks.stderr.log"
    $pidPath = Join-Path $DataRoot "pids\neuron_map_hooks.pid"
    $args = @(
        "-m", "scripts.d_acca_dogfood_service",
        "serve",
        "--root", $engineRoot,
        "--host", "127.0.0.1",
        "--port", [string]$HookPort,
        "--candidate-backend", "indexed",
        "--top-k", "5"
    )
    $proc = Start-Process -FilePath $pythonExe -ArgumentList $args -WorkingDirectory $RepoRoot -WindowStyle Hidden -RedirectStandardOutput $stdout -RedirectStandardError $stderr -PassThru
    Set-Content -Path $pidPath -Value $proc.Id -Encoding ASCII
    Wait-Http "http://127.0.0.1:$HookPort/health" "Alexandria hooks"
}

function Start-WebIfNeeded {
    if ($null -ne (Get-Listener $WebPort)) {
        Write-Host "Neuron map web server already listening on http://127.0.0.1:$WebPort"
        return
    }
    $pythonExe = Resolve-Python
    $stdout = Join-Path $DataRoot "logs\neuron_map_web.stdout.log"
    $stderr = Join-Path $DataRoot "logs\neuron_map_web.stderr.log"
    $pidPath = Join-Path $DataRoot "pids\neuron_map_web.pid"
    $proc = Start-Process -FilePath $pythonExe -ArgumentList @("-m", "http.server", [string]$WebPort, "--bind", "127.0.0.1", "--directory", $RepoRoot) -WorkingDirectory $RepoRoot -WindowStyle Hidden -RedirectStandardOutput $stdout -RedirectStandardError $stderr -PassThru
    Set-Content -Path $pidPath -Value $proc.Id -Encoding ASCII
    Wait-Http "http://127.0.0.1:$WebPort/alexandria_neuron_map/index.html?api=http://127.0.0.1:$HookPort" "Alexandria neuron map"
}

function Start-NeuronMap {
    Ensure-Layout
    Start-HooksIfNeeded
    Start-WebIfNeeded
    Show-Status
}

function Stop-NeuronMap {
    Stop-PidFile (Join-Path $DataRoot "pids\neuron_map_web.pid")
    Stop-PidFile (Join-Path $DataRoot "pids\neuron_map_hooks.pid")
    Show-Status
}

function Show-Status {
    $hook = Get-Listener $HookPort
    $web = Get-Listener $WebPort
    Write-Host "Data root: $DataRoot"
    Write-Host "Hooks running: $([bool]$hook) http://127.0.0.1:$HookPort"
    Write-Host "Web running:   $([bool]$web) http://127.0.0.1:$WebPort/alexandria_neuron_map/index.html?api=http://127.0.0.1:$HookPort"
}

function Show-Logs {
    foreach ($name in @("neuron_map_hooks.stdout.log", "neuron_map_hooks.stderr.log", "neuron_map_web.stdout.log", "neuron_map_web.stderr.log")) {
        $path = Join-Path $DataRoot "logs\$name"
        Write-Host ""
        Write-Host $path
        if (Test-Path $path) {
            Get-Content -Path $path -Tail 80
        }
    }
}

switch ($Command) {
    "start" { Start-NeuronMap }
    "stop" { Stop-NeuronMap }
    "restart" {
        Stop-NeuronMap
        Start-Sleep -Milliseconds 500
        Start-NeuronMap
    }
    "status" { Show-Status }
    "logs" { Show-Logs }
    "foreground" {
        Write-Host "Serving neuron map from $RepoRoot on http://127.0.0.1:$WebPort"
        & (Resolve-Python) -m http.server $WebPort --bind 127.0.0.1 --directory $RepoRoot
    }
}
