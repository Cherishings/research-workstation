# Standalone, optional DSH only. No WSL, registry edits or services.
$ErrorActionPreference = 'Stop'
if ($env:OS -ne 'Windows_NT') { throw 'Windows only' }
if ((Read-Host 'Install standalone DeepSeek Harness for this Windows user? [y/N]') -notmatch '^(y|yes)$') { return }
$node = (Get-Command node.exe -CommandType Application).Source
$npm = (Get-Command npm.cmd -CommandType Application).Source
$v = [version]((& $node --version).TrimStart('v'))
if (!(($v.Major -eq 24 -and $v -ge [version]'24.22.3') -or $v -ge [version]'26.13.1')) {
    throw 'Install a compatible Node.js release first (24.22.3+ on 24.x or 26.13.1+).'
}
$root = Join-Path $env:LOCALAPPDATA 'ResearchWorkstation-DSH'
$work = Join-Path $root 'playground'
New-Item -ItemType Directory -Path $work -Force | Out-Null
& $npm install --prefix $root --no-audit --no-fund --save-exact '@deepseek-ai/dsh@0.3.0-rc.3'
if ($LASTEXITCODE -ne 0) { throw 'DSH installation failed' }
$cli = Join-Path $root 'node_modules\@deepseek-ai\dsh\lib\bin.js'
if (!(Test-Path -LiteralPath $cli)) { throw 'Missing DSH executable' }
if ((Read-Host 'Create a desktop shortcut? [y/N]') -match '^(y|yes)$') {
    $file = Join-Path ([Environment]::GetFolderPath('DesktopDirectory')) 'DeepSeek Harness (RW).lnk'
    if (Test-Path -LiteralPath $file) { throw 'Shortcut already exists. No changes to shortcut.' }
    $shortcut = (New-Object -ComObject WScript.Shell).CreateShortcut($file)
    $shortcut.TargetPath = $node
    $shortcut.Arguments = '"'+$cli+'" web --host 127.0.0.1 --port 3080'
    $shortcut.WorkingDirectory = $work
    $shortcut.Save()
}
Write-Host 'Launching local DSH. Press Ctrl+C here to stop.'
Push-Location $work
try { & $node $cli web --host 127.0.0.1 --port 3080 } finally { Pop-Location }
