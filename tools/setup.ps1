# STIX Setup for Windows (PowerShell)
# Usage: .\tools\setup.ps1
#
# Creates data\ directory tree, copies templates, wires Claude Code hooks.
# Never overwrites existing files. Backs up settings.json before touching it.

$ErrorActionPreference = "Stop"
$RepoRoot = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
if (-not $RepoRoot) { $RepoRoot = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path) }
$ClaudeDir = Join-Path $env:USERPROFILE ".claude"
$Settings = Join-Path $ClaudeDir "settings.json"
$Today = Get-Date -Format "yyyy-MM-dd"

Write-Host "STIX Setup" -ForegroundColor Cyan
Write-Host "==========" -ForegroundColor Cyan
Write-Host ""

# --- 1. Create data\ tree ---
$dirs = @("data\projects", "data\session\archive", "data\extracted")
foreach ($d in $dirs) {
    $path = Join-Path $RepoRoot $d
    if (-not (Test-Path $path)) { New-Item -ItemType Directory -Path $path -Force | Out-Null }
}

# --- 2. Copy templates ---
function Copy-IfMissing($src, $dst, $label) {
    if (-not (Test-Path $dst)) {
        Copy-Item $src $dst
        (Get-Content $dst) -replace '\[YYYY-MM-DD\]', $Today | Set-Content $dst
        Write-Host "  Created: $label"
    } else {
        Write-Host "  Exists:  $label (skipped)"
    }
}

Copy-IfMissing (Join-Path $RepoRoot "templates\project_index.md") (Join-Path $RepoRoot "data\projects\INDEX.md") "data\projects\INDEX.md"

$unfinished = Join-Path $RepoRoot "data\session\unfinished.md"
if (-not (Test-Path $unfinished)) {
    "# Unfinished Work — Cross-Session Register`n" | Set-Content $unfinished
    Write-Host "  Created: data\session\unfinished.md"
} else {
    Write-Host "  Exists:  data\session\unfinished.md (skipped)"
}

$current = Join-Path $RepoRoot "data\session\current.md"
if (-not (Test-Path $current)) {
    "# Session State — Current`nInitialized: $Today" | Set-Content $current
    Write-Host "  Created: data\session\current.md"
} else {
    Write-Host "  Exists:  data\session\current.md (skipped)"
}

# --- 3. Wire hooks ---
Write-Host ""
Write-Host "Hooks:"

if (-not (Test-Path $ClaudeDir)) { New-Item -ItemType Directory -Path $ClaudeDir -Force | Out-Null }

$observePath = (Join-Path $RepoRoot "hooks\observe.sh") -replace '\\', '/'
$livelogPath = (Join-Path $RepoRoot "hooks\livelog.sh") -replace '\\', '/'
$validatePath = (Join-Path $RepoRoot "hooks\validate.sh") -replace '\\', '/'
$handoffPath = (Join-Path $RepoRoot "hooks\handoff.sh") -replace '\\', '/'

if ((Test-Path $Settings) -and (Get-Content $Settings -Raw) -match [regex]::Escape($observePath)) {
    Write-Host "  Hooks already wired (skipped)"
} else {
    if (Test-Path $Settings) {
        $backup = "$Settings.backup.$(Get-Date -Format 'yyyyMMdd_HHmmss')"
        Copy-Item $Settings $backup
        Write-Host "  Backed up: $Settings"
    }

    try {
        if (Test-Path $Settings) {
            $s = Get-Content $Settings -Raw | ConvertFrom-Json
        } else {
            $s = @{}
        }
    } catch { $s = @{} }

    if (-not $s.hooks) { $s | Add-Member -NotePropertyName hooks -NotePropertyValue @{} -Force }
    $h = $s.hooks

    if (-not $h.PreToolUse) { $h | Add-Member -NotePropertyName PreToolUse -NotePropertyValue @() -Force }
    $h.PreToolUse += @{ matcher = ""; hooks = @(@{ type = "command"; command = $observePath }) }

    if (-not $h.PostToolUse) { $h | Add-Member -NotePropertyName PostToolUse -NotePropertyValue @() -Force }
    $h.PostToolUse += @{ matcher = "Write|Edit"; hooks = @(@{ type = "command"; command = $livelogPath }) }

    if (-not $h.Stop) { $h | Add-Member -NotePropertyName Stop -NotePropertyValue @() -Force }
    $h.Stop += @{ matcher = ""; hooks = @(@{ type = "command"; command = $validatePath }) }
    $h.Stop += @{ matcher = ""; hooks = @(@{ type = "command"; command = $handoffPath }) }

    $s | ConvertTo-Json -Depth 10 | Set-Content $Settings
    Write-Host "  Wired 4 hooks into $Settings"
}

# --- 4. Check bash availability (hooks need it) ---
$bashPath = Get-Command bash -ErrorAction SilentlyContinue
if (-not $bashPath) {
    Write-Host ""
    Write-Host "  WARNING: bash not found on PATH." -ForegroundColor Yellow
    Write-Host "  STIX hooks are .sh scripts and need bash to run." -ForegroundColor Yellow
    Write-Host "  Install Git for Windows (https://gitforwindows.org) — it includes bash." -ForegroundColor Yellow
    Write-Host "  Or install WSL (wsl --install)." -ForegroundColor Yellow
}

# --- 5. Summary ---
Write-Host ""
Write-Host "Setup complete." -ForegroundColor Green
Write-Host ""
Write-Host "  Repo:     $RepoRoot"
Write-Host "  Data:     $RepoRoot\data\"
Write-Host "  Hooks:    $Settings"
Write-Host ""
Write-Host "Next: open this directory in Claude Code."
