<#
.SYNOPSIS
    Lifecycle helper for Chicago Crime Analytics Three-Warehouse Platform.
.EXAMPLE
    .\scripts\manage_platform.ps1 -Target dashboard
    .\scripts\manage_platform.ps1 -Target citus -Action up
    .\scripts\manage_platform.ps1 -Target realtime -Action up
    .\scripts\manage_platform.ps1 -Target benchmark
#>
param(
    [Parameter(Mandatory=$true)]
    [ValidateSet("batch", "citus", "realtime", "benchmark", "dashboard", "all-down")]
    [string]$Target,

    [ValidateSet("up", "down", "load", "status")]
    [string]$Action = "up"
)

$DwDir = Split-Path -Parent $PSScriptRoot
$Root = Split-Path -Parent $DwDir
$Py = Join-Path $Root ".venv\Scripts\python.exe"
if (-not (Test-Path $Py)) { $Py = "python" }

switch ($Target) {
    "batch" {
        if ($Action -eq "up") {
            docker compose -f (Join-Path $DwDir "docker-compose.yml") up -d
        } elseif ($Action -eq "down") {
            docker compose -f (Join-Path $DwDir "docker-compose.yml") down
        } elseif ($Action -eq "load") {
            & $Py (Join-Path $DwDir "etl\load_initial.py")
            & $Py (Join-Path $DwDir "etl\load_incremental.py")
            & $Py (Join-Path $DwDir "etl\validate.py")
        }
    }
    "citus" {
        if ($Action -eq "up") {
            docker compose -f (Join-Path $DwDir "distributed\docker-compose.citus.yml") up -d
        } elseif ($Action -eq "down") {
            docker compose -f (Join-Path $DwDir "distributed\docker-compose.citus.yml") down
        } elseif ($Action -eq "load") {
            & $Py (Join-Path $DwDir "distributed\load_citus.py")
            & $Py (Join-Path $DwDir "distributed\verify_citus.py")
        }
    }
    "realtime" {
        if ($Action -eq "up") {
            docker compose -f (Join-Path $DwDir "streaming\docker-compose.realtime.yml") up -d
        } elseif ($Action -eq "down") {
            docker compose -f (Join-Path $DwDir "streaming\docker-compose.realtime.yml") down
        } elseif ($Action -eq "load") {
            & $Py (Join-Path $DwDir "streaming\kafka_producer.py") --speed 200 --limit 5000
        }
    }
    "benchmark" {
        & $Py (Join-Path $DwDir "benchmarks\run_benchmarks.py") --iterations 5
    }
    "dashboard" {
        & $Py -m streamlit run (Join-Path $DwDir "dashboard\app.py")
    }
    "all-down" {
        docker compose -f (Join-Path $DwDir "docker-compose.yml") down
        docker compose -f (Join-Path $DwDir "distributed\docker-compose.citus.yml") down
        docker compose -f (Join-Path $DwDir "streaming\docker-compose.realtime.yml") down
    }
}
