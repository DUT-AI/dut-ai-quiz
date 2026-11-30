param([ValidateSet("hackathon", "lesson-index", "evaluate-homework")][string]$Worker = "hackathon")
$ErrorActionPreference = "Stop"
$RepoRoot = Split-Path -Parent $PSScriptRoot
$Python = Join-Path $RepoRoot ".worker-venv\Scripts\python.exe"

if (-not (Test-Path -LiteralPath $Python)) {
    throw "Worker environment not found: $Python. Follow docs/hackathon-minio-worker-guide.md first."
}

Set-Location -LiteralPath $RepoRoot
$env:PYTHONPATH = "$RepoRoot"
$Entrypoints = @{
    "hackathon" = "apps.worker.hackathon.arq_tasks.WorkerSettings"
    "lesson-index" = "apps.worker.lesson_index.arq_tasks.WorkerSettings"
    "evaluate-homework" = "apps.worker.evaluate_homework.arq_tasks.WorkerSettings"
    "pdf-import" = "apps.worker.pdf_import.arq_tasks.WorkerSettings"
}
Write-Host "Starting $Worker worker. Keep this window open." -ForegroundColor Green
Write-Host "Press Ctrl+C to stop the worker." -ForegroundColor Yellow
& $Python -m arq $Entrypoints[$Worker]
