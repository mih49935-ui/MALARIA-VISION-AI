<#
.SYNOPSIS
Automated local setup for MALARIA VISION AI on Windows (isolated MalariaAI_Package database).
Never touches MalariaAI_DB or MalariaAI_DB_DEMO.
#>
param(
    [string]$SqlServer = "",
    [string]$DatabaseName = "MalariaAI_Package",
    [string]$SqlLogin = "malaria_package_login",
    [switch]$SkipFrontendBuild
)

$ErrorActionPreference = "Stop"
$ProjectRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$BackendDir = Join-Path $ProjectRoot "backend"
$FrontendDir = Join-Path $ProjectRoot "frontend"
$DatabaseDir = Join-Path $ProjectRoot "database"

if ($DatabaseName -in @("MalariaAI_DB", "MalariaAI_DB_DEMO", "master", "model", "tempdb", "msdb")) {
    throw "Refusing protected database name: $DatabaseName"
}
if ($DatabaseName -ne "MalariaAI_Package" -and $DatabaseName -notlike "MalariaAI_Package_*") {
    throw "DatabaseName must be MalariaAI_Package or start with MalariaAI_Package_"
}

Write-Host "=== MALARIA VISION AI - Local Setup ===" -ForegroundColor Cyan
Write-Host "Project root: $ProjectRoot"

# 1. Locate Python 3.11+ venv or create backend\.venv
$VenvPython = Join-Path $BackendDir ".venv\Scripts\python.exe"
if (-not (Test-Path -LiteralPath $VenvPython)) {
    Write-Host "[1/5] Creating Python virtual environment in backend\.venv..."
    if (Get-Command py -ErrorAction SilentlyContinue) {
        & py -3.11 -m venv (Join-Path $BackendDir ".venv")
    } elseif (Get-Command python -ErrorAction SilentlyContinue) {
        & python -m venv (Join-Path $BackendDir ".venv")
    } else {
        throw "Python 3.11+ not found in PATH."
    }
    if ($LASTEXITCODE -ne 0) { throw "Failed to create Python virtual environment." }
}

Write-Host "[2/5] Installing/verifying Python dependencies..."
& $VenvPython -m pip install -r (Join-Path $BackendDir "requirements.txt")
if ($LASTEXITCODE -ne 0) { throw "pip install failed." }

# 2. Frontend dependencies & production build
if (-not $SkipFrontendBuild) {
    Write-Host "[3/5] Installing Frontend packages and building frontend\dist..."
    Push-Location $FrontendDir
    try {
        & npm.cmd ci
        if ($LASTEXITCODE -ne 0) { throw "npm ci failed." }
        & npm.cmd run build
        if ($LASTEXITCODE -ne 0) { throw "npm run build failed." }
    } finally {
        Pop-Location
    }
} else {
    Write-Host "[3/5] Skipping frontend build (-SkipFrontendBuild)."
}

# 3. Provision isolated SQL Server database & least-privilege login
Write-Host "[4/5] Provisioning SQL Server database '$DatabaseName'..."
$EnvPath = Join-Path $BackendDir ".env"

$ProvisionScript = @'
import os, re, secrets, sys
from pathlib import Path
import pyodbc

db_dir = Path(sys.argv[1])
db_name = sys.argv[2]
sql_login = sys.argv[3]
requested_server = sys.argv[4]
env_path = Path(sys.argv[5])

candidates = [requested_server] if requested_server else ["localhost", r"localhost\SQLEXPRESS", "."]
conn = None
used_server = None
for srv in candidates:
    try:
        conn = pyodbc.connect(
            f"DRIVER={{ODBC Driver 17 for SQL Server}};SERVER={srv};DATABASE=master;"
            "Trusted_Connection=yes;Encrypt=yes;TrustServerCertificate=yes;Connection Timeout=5;",
            autocommit=True,
        )
        used_server = srv
        break
    except pyodbc.Error:
        continue

if conn is None:
    raise RuntimeError(f"Could not connect to local SQL Server (tried: {', '.join(candidates)}). Pass -SqlServer explicitly.")

def run_batches(c, file_path):
    text = file_path.read_text(encoding="utf-8-sig")
    for batch in re.split(r"^GO\s*$", text, flags=re.M):
        if batch.strip():
            cur = c.execute(batch)
            while cur.nextset():
                pass

try:
    cur = conn.cursor()
    cur.execute("EXEC sys.sp_set_session_context @key=N'package_database', @value=?", db_name)
    run_batches(conn, db_dir / "init_local.sql")

    db_password = secrets.token_urlsafe(24)
    escaped_pw = db_password.replace("'", "''")
    if cur.execute("SELECT SUSER_ID(?)", sql_login).fetchval() is None:
        cur.execute(f"CREATE LOGIN [{sql_login}] WITH PASSWORD = '{escaped_pw}', CHECK_POLICY = ON")
        login_created = True
    else:
        login_created = False
        if not env_path.exists():
            cur.execute(f"ALTER LOGIN [{sql_login}] WITH PASSWORD = '{escaped_pw}'")
finally:
    conn.close()

with pyodbc.connect(
    f"DRIVER={{ODBC Driver 17 for SQL Server}};SERVER={used_server};DATABASE={db_name};"
    "Trusted_Connection=yes;Encrypt=yes;TrustServerCertificate=yes;",
    autocommit=False,
) as db_conn:
    run_batches(db_conn, db_dir / "schema.sql")
    c = db_conn.cursor()
    if c.execute("SELECT 1 FROM sys.database_principals WHERE name = N'malaria_backend_runtime'").fetchone() is None:
        c.execute(f"CREATE USER [malaria_backend_runtime] FOR LOGIN [{sql_login}]")
    run_batches(db_conn, db_dir / "runtime.sql")
    db_conn.commit()

if not env_path.exists():
    jwt_secret = secrets.token_urlsafe(48)
    env_content = "\n".join([
        "APP_ENV=local",
        f"DB_SERVER={used_server}",
        f"DB_NAME={db_name}",
        f"DB_USER={sql_login}",
        f"DB_PASSWORD={db_password}",
        f"JWT_SECRET_KEY={jwt_secret}",
        "GEMINI_API_KEY=",
        "GEMINI_MODEL=gemini-3.5-flash-lite",
        "PASSWORD_RESET_EMAIL_MODE=",
        "PASSWORD_RESET_HMAC_KEY=",
        "SMTP_HOST=",
        "SMTP_PORT=587",
        "SMTP_FROM=",
        "SMTP_USERNAME=",
        "SMTP_PASSWORD=",
        "SMTP_STARTTLS=true",
        "SMTP_USE_SSL=false",
        "",
    ])
    env_path.write_text(env_content, encoding="utf-8")
    print(f"Created {env_path} for {db_name} on {used_server}.")
else:
    print(f"Preserved existing {env_path} (not overwritten).")

print(f"SQL provisioning complete: server={used_server}, db={db_name}, login_created={login_created}")
'@

$ProvisionScript | & $VenvPython - $DatabaseDir $DatabaseName $SqlLogin $SqlServer $EnvPath
if ($LASTEXITCODE -ne 0) { throw "SQL Server setup failed." }

Write-Host "[5/5] Setup finished!" -ForegroundColor Green
Write-Host "Next steps:"
Write-Host "  1. (Optional) Seed synthetic sample accounts & data:"
Write-Host "     .\backend\.venv\Scripts\python.exe .\scripts\seed_sample_data.py --generate-passwords"
Write-Host "  2. (Optional for AI inference) Place authorized checkpoint at ai_training\models\malaria_mobilenetv2.keras"
Write-Host "  3. Start application: .\scripts\start_local.ps1"
