# Shows how far a new year plan is and when it should be done. Reads only the run's own messages; stop it with Ctrl+C any time.
#   powershell -File scripts\eta_watch.ps1 [-Plan sorcerer_base] [-Once]
param([string]$Plan = 'sorcerer_base', [switch]$Once)
$log = Join-Path $PSScriptRoot "..\plans\${Plan}_err.txt"
$ends = 46, 113, 214, 315, 416, 517, 618                   # last day of each season the run works out
$find = { Get-CimInstance Win32_Process -Filter "Name='python.exe'" | Where-Object { $_.CommandLine -like "*year.py*$Plan.json*" } | Select-Object -First 1 }
$proc = & $find
$start = if ($proc) { $proc.CreationDate } else { (Get-Item $log).CreationTime }
$span = { param($s) if ($s -ge 3600) { '{0} h {1:00} min' -f [math]::Floor($s / 3600), [math]::Floor($s % 3600 / 60) } else { '{0} min' -f [math]::Max(0, [math]::Round($s / 60)) } }
while ($true) {
    $text = @(Get-Content $log -ErrorAction SilentlyContinue)
    $now = ((Get-Date) - $start).TotalSeconds
    $alive = [bool](& $find)
    $done = @(); $begin = $null; $score = ''; $passes = @(); $seasons = $null; $missed = ''
    foreach ($l in $text) {
        if ($l -match '\[(\d+) s\] \[\d+ s\] whole plan to begin with: ([\d.]+)') { $begin = [double]$Matches[1]; $score = $Matches[2] }
        elseif ($l -match '^\[(\d+) s\].*days (\d+)-\d+(, with every fight won: [\d.]+$|: nothing better)') {
            $done += [double]$Matches[1]; $missed = ''
        }
        elseif ($l -match '^\[(\d+) s\].*days (\d+)-\d+, with every fight won: .*no better than') {
            # a season is tried twice; after the second time it stays as it was
            if ($missed -eq $Matches[2]) { $done += [double]$Matches[1]; $missed = '' } else { $missed = $Matches[2] }
        }
        elseif ($l -match '^\[(\d+) s\].*season by season: ([\d.]+)') { $seasons = [double]$Matches[1]; $score = $Matches[2] }
        elseif ($l -match '^\[(\d+) s\].*  with every fight won: ([\d.]+)') { $passes += [double]$Matches[1]; $score = [string][math]::Max([double]$score, [double]$Matches[2]) }
        if ($l -match 'with every fight won: ([\d.]+)$') { $score = [string][math]::Max([double]$score, [double]$Matches[1]) }
    }
    $n = [math]::Min($done.Count, $ends.Count)
    if (-not $Once) { Clear-Host }
    Write-Host "Full 618-day plan          $(Get-Date -Format 'HH:mm:ss')   running for $(& $span $now)"
    if ($begin -eq $null) { Write-Host 'Playing the starting plan; no estimate yet.' }
    else {
        $took = @(); $prev = $begin; foreach ($d in $done) { $took += $d - $prev; $prev = $d }
        for ($i = 0; $i -lt $ends.Count; $i++) {
            $state = if ($i -lt $n) { "done in $(& $span $took[$i])" } elseif ($i -eq $n -and $seasons -eq $null) { "working, $(& $span ($now - $prev)) so far" } else { 'waiting' }
            Write-Host ("  Season {0} (to day {1}): {2}" -f ($i + 1), $ends[$i], $state)
        }
        if ($seasons -eq $null) {
            # the last two finished seasons say most about the next ones; the first guess before any is done is ten minutes
            $each = if ($took.Count) { ($took | Select-Object -Last 2 | Measure-Object -Average).Average } else { 600 }
            $left = [math]::Max(60, $prev + $each - $now) + [math]::Max(0, $ends.Count - $n - 1) * $each
            Write-Host "  All days together: waiting"
            Write-Host ''
            Write-Host ("Seasons done around {0:HH:mm} (in {1})" -f (Get-Date).AddSeconds($left), (& $span $left))
            Write-Host ("Everything done roughly {0:HH:mm} to {1:HH:mm}; the last part is a guess until its first pass is in" -f (Get-Date).AddSeconds($left + 900), (Get-Date).AddSeconds($left + 3600))
        }
        else {
            $at = if ($passes.Count) { $passes[-1] } else { $seasons }
            Write-Host "  All days together: $($passes.Count) passes done, this one $(& $span ($now - $at)) so far"
            Write-Host ''
            if ($passes.Count) {
                $pass = ($passes[-1] - $seasons) / $passes.Count
                # it stops after two passes in a row without a gain
                Write-Host ("Everything done around {0:HH:mm} at the earliest, {1:HH:mm} if it keeps improving a while" -f (Get-Date).AddSeconds([math]::Max(60, $at + $pass - $now)), (Get-Date).AddSeconds([math]::Max(60, $at + 4 * $pass - $now)))
            }
            else { Write-Host 'Last part: an estimate follows after its first pass.' }
        }
        Write-Host "Best score so far $score"
    }
    Write-Host ("Free memory {0:n1} GB (the run stops itself under 2.5)" -f ((Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory / 1MB))
    if (-not $alive) { Write-Host ''; Write-Host 'THE RUN IS NO LONGER GOING: finished or stopped. Last message:'; $text | Select-Object -Last 1 | Write-Host; break }
    if ($Once) { break }
    Start-Sleep 15
}
