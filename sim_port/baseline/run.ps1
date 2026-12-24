# Builds the baseline harness against one source tree and runs it there.
#   .\run.ps1                                        the frozen copy of 2026-12-24 (repeats the stored results)
#   .\run.ps1 -Root C:\Github\SXS -Out <folder>      the live engines and live data, into your own folder
#   -Sections speed                                  only those sections (grid dungeon first timeline pets sets planner progression arena speed)
# Nothing is written into the source tree: the build goes to -Work.
param(
    [string]$Root = "$PSScriptRoot\2026-12-24\snapshot",
    [string]$Out = "$env:TEMP\sxs-baseline\results",
    [string]$Work = "$env:TEMP\sxs-baseline\build",
    [string[]]$Sections = @()
)
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path $Root).Path
$lib = "$root\sim_port\rust" -replace '\\', '/'
$main = "$PSScriptRoot\harness\main.rs" -replace '\\', '/'
New-Item -ItemType Directory -Force $Work, $Out | Out-Null
$out = (Resolve-Path $Out).Path
@"
[package]
name = "sxs_baseline"
version = "0.1.0"
edition = "2021"

[[bin]]
name = "baseline"
path = "$main"

[dependencies]
sxs_sim = { path = "$lib" }

[profile.release]
opt-level = 3
lto = true
codegen-units = 1

[workspace]
"@ | Set-Content -Encoding ascii "$Work\Cargo.toml"
cargo build --release --manifest-path "$Work\Cargo.toml" --target-dir "$Work\target"
if ($LASTEXITCODE -ne 0) { throw "build failed" }
Push-Location $root
try { & "$Work\target\release\baseline.exe" $out @Sections } finally { Pop-Location }
