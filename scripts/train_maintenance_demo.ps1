$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
Push-Location $Root
try {
    New-Item -ItemType Directory -Force -Path data\maintenance-demo | Out-Null
    New-Item -ItemType Directory -Force -Path models | Out-Null
    python -m ai_service.synthetic data\maintenance-demo\synthetic.csv --rows 500 --seed 42
    python -m ai_service.training.train_maintenance data\maintenance-demo\synthetic.csv models
    Write-Warning "Metrics above describe synthetic demonstration data only, not field performance."
}
finally {
    Pop-Location
}
