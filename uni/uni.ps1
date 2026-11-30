# Uni tracker for the PhoneBox "Uni" page.
#   -Part week   current teaching week, dates, next class
#   -Part unit -Unit ICT743   one unit: class, tutorials owed, assessments, with alerts
#   -Mark ICT743 marks the next tutorial of a unit submitted (-Undo takes one back)
#   -Done ICT743 -Week 8  marks an assessment done
param([string]$Part = 'week', [string]$Unit, [string]$Mark, [string]$Done, [int]$Week, [switch]$Undo)

$path = Join-Path $PSScriptRoot 'uni.json'
if (-not $PSScriptRoot) { $path = "$env:USERPROFILE\Desktop\PhoneBox\uni\uni.json" }
$cfg = Get-Content $path -Raw | ConvertFrom-Json
$alert = [char]::ConvertFromUtf32(0x26A0) + [char]0xFE0F
$ok = [char]::ConvertFromUtf32(0x2705)

$today = (Get-Date).Date
$start = [datetime]$cfg.week1Monday
$breaks = @($cfg.breakWeeksStarting | ForEach-Object { [datetime]$_ })

# Monday of each teaching week, skipping the break weeks
$weeks = @(); $m = $start
while ($weeks.Count -lt $cfg.totalWeeks) {
    if ($breaks -notcontains $m) { $weeks += $m }
    $m = $m.AddDays(7)
}
function Get-WeekEnd([int]$n) { $weeks[$n - 1].AddDays(6) }

$thisMonday = $today.AddDays(-(([int]$today.DayOfWeek + 6) % 7))
$current = 0; $onBreak = $breaks -contains $thisMonday
for ($i = 0; $i -lt $weeks.Count; $i++) { if ($weeks[$i] -le $today) { $current = $i + 1 } }
$finished = $today -gt (Get-WeekEnd $cfg.totalWeeks)

function Save { $cfg | ConvertTo-Json -Depth 5 | Set-Content $path -Encoding utf8 }

if ($Mark) {
    $u = $cfg.units | Where-Object code -eq $Mark
    $u.tutorialsSubmittedThrough = [math]::Max(0, [math]::Min($cfg.totalWeeks, $u.tutorialsSubmittedThrough + ($(if ($Undo) { -1 } else { 1 }))))
    Save; return
}
if ($Done) {
    $a = $cfg.assessments | Where-Object { $_.unit -eq $Done -and $_.week -eq $Week }
    foreach ($x in $a) { $x.done = -not $Undo }
    Save; return
}

function Get-NextClass($u) {
    $now = Get-Date
    for ($d = 0; $d -lt 21; $d++) {
        $day = $today.AddDays($d)
        if ($day.DayOfWeek.ToString() -ne $u.classDay -or $breaks -contains $day.AddDays(-(([int]$day.DayOfWeek + 6) % 7))) { continue }
        $t = $day + [timespan]$u.classStart
        if ($t.AddHours(3) -le $now) { continue }
        if ($t -le $now) { return 'NOW' }
        if ($t.Date -eq $today) { return 'Today ' + $t.ToString('h:mmtt').ToLower() }
        if ($t.Date -eq $today.AddDays(1)) { return 'Tomorrow ' + $t.ToString('h:mmtt').ToLower() }
        return $t.ToString('ddd d MMM ') + $t.ToString('h:mmtt').ToLower()
    }
}

if ($Part -eq 'week') {
    if ($today -lt $start) { "Trimester starts $($start.ToString('ddd d MMM'))"; return }
    if ($finished) { "Trimester finished $ok"; return }
    if ($onBreak) { "Mid-trimester break  -  back for Week $($current + 1) on $($weeks[$current].ToString('ddd d MMM'))"; return }
    $end = Get-WeekEnd $current
    "WEEK $current / $($cfg.totalWeeks)   $($weeks[$current-1].ToString('d MMM')) - $($end.ToString('ddd d MMM'))   $((($end - $today).Days)) days left"
    return
}

# one unit
$u = $cfg.units | Where-Object code -eq $Unit
$cw = $current
"$($u.name)"
"Class: $($u.class)"
$nc = Get-NextClass $u
if ($nc) { "Next: $nc" }
""
"TUTORIALS (done to wk $($u.tutorialsSubmittedThrough))"
$next = $u.tutorialsSubmittedThrough + 1
if ($next -gt $cfg.totalWeeks) { "$ok All submitted" }
else {
    if ($next -lt $cw) { "$alert OVERDUE: week $next" + $(if ($cw - 1 -gt $next) { "-$($cw - 1)" } else { '' }) }
    if ($next -le $cw -and -not $onBreak) { "$alert Week $cw due Sun $((Get-WeekEnd $cw).ToString('d MMM'))" }
    elseif ($next -gt $cw) { "$ok Up to date" }
}
""
"ASSESSMENTS"
$any = $false
foreach ($a in ($cfg.assessments | Where-Object { $_.unit -eq $u.code -and -not $_.done } | Sort-Object week)) {
    $any = $true
    $last = if ($a.dueWeekEnd) { $a.dueWeekEnd } else { $a.week }
    $wk = if ($a.dueWeekEnd) { "Wk $($a.week)/$($a.dueWeekEnd)" } else { "Wk $($a.week)" }
    $daysLeft = ((Get-WeekEnd $last) - $today).Days
    $flag = if ($daysLeft -lt 0) { "$alert OVERDUE " } elseif ($cw -ge $a.week -and $cw -le $last) { "$alert " } else { '' }
    "$flag$wk  $($a.title)  ($daysLeft d)"
}
if (-not $any) { "$ok Nothing left" }
