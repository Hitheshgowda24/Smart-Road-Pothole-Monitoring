$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot

function Invoke-Checked {
    param([scriptblock]$Command)
    & $Command
    if ($LASTEXITCODE -ne 0) {
        throw "Command failed with exit code $LASTEXITCODE"
    }
}

Push-Location $Root
try {
    Invoke-Checked { python -m compileall -q backend ai_service scripts }
    Invoke-Checked { python -m pytest backend\tests ai_service\tests -q }
    Invoke-Checked { python scripts\validate_project.py }
    Invoke-Checked { python scripts\e2e_smoke.py }
    Push-Location frontend
    try {
        Invoke-Checked { npm run typecheck }
        Invoke-Checked { npm run build }
    }
    finally {
        Pop-Location
    }
}
finally {
    Pop-Location
}
