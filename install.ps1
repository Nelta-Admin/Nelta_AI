$ErrorActionPreference = 'Stop'
$sourceDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$localAppData = if ($env:LOCALAPPDATA) { $env:LOCALAPPDATA } else { [Environment]::GetFolderPath('LocalApplicationData') }
if (-not $localAppData) { throw 'LOCALAPPDATA path could not be resolved.' }
$installDir = Join-Path $localAppData 'Programs\ORBIT AI Studio'
$desktopDir = [Environment]::GetFolderPath('DesktopDirectory')
$programsDir = [Environment]::GetFolderPath('Programs')
$startMenuDir = if ($programsDir) { Join-Path $programsDir 'ORBIT AI Studio' } else { '' }

foreach ($requiredFile in @('run.bat', 'run-dev.bat', 'server.py', 'websearch.py', 'imagegen.py', 'index.html', 'styles.css', 'i18n.js', 'app-chat.js', 'app-dev.js')) {
  if (-not (Test-Path -LiteralPath (Join-Path $sourceDir $requiredFile))) {
    throw "Required install file was not found in the source folder: $requiredFile"
  }
}

if ([IO.Path]::GetFullPath($sourceDir).TrimEnd('\') -ne [IO.Path]::GetFullPath($installDir).TrimEnd('\')) {
  New-Item -ItemType Directory -Path $installDir -Force | Out-Null
  $skipNames = @('__pycache__', '.git', '.venv', 'venv', 'node_modules', '.env', '.env.local', '.env.development', '.env.production')
  Get-ChildItem -LiteralPath $sourceDir -Force | Where-Object {
    $skipNames -notcontains $_.Name -and -not $_.Name.StartsWith('.env.') -and $_.Extension -ne '.pyc'
  } | ForEach-Object {
    Copy-Item -LiteralPath $_.FullName -Destination $installDir -Recurse -Force
  }
  Get-ChildItem -LiteralPath $installDir -Directory -Recurse -Force -ErrorAction SilentlyContinue | Where-Object { $_.Name -eq '__pycache__' } | Remove-Item -Recurse -Force -ErrorAction SilentlyContinue
  Get-ChildItem -LiteralPath $installDir -File -Recurse -Force -ErrorAction SilentlyContinue | Where-Object { $_.Extension -eq '.pyc' } | Remove-Item -Force -ErrorAction SilentlyContinue
}

foreach ($requiredFile in @('run.bat', 'run-dev.bat', 'server.py', 'websearch.py', 'imagegen.py', 'index.html', 'styles.css', 'i18n.js', 'app-chat.js', 'app-dev.js')) {
  if (-not (Test-Path -LiteralPath (Join-Path $installDir $requiredFile))) {
    throw "$requiredFile was not copied to the install folder."
  }
}

$shortcutDirs = @()
if ($desktopDir) { $shortcutDirs += $desktopDir }
if ($startMenuDir) {
  New-Item -ItemType Directory -Path $startMenuDir -Force | Out-Null
  $shortcutDirs += $startMenuDir
}

$shell = New-Object -ComObject WScript.Shell
$iconPath = Join-Path $installDir 'nelta-icon.ico'
if (-not (Test-Path -LiteralPath $iconPath)) { $iconPath = Join-Path $installDir 'nelta.ico' }
if (-not (Test-Path -LiteralPath $iconPath)) { $iconPath = Join-Path $installDir 'orbit.ico' }

foreach ($dir in $shortcutDirs) {
  foreach ($oldName in @('ORBIT AI Studio.lnk', 'PRISM Studio.lnk')) {
    $oldShortcut = Join-Path $dir $oldName
    if (Test-Path -LiteralPath $oldShortcut) { Remove-Item -LiteralPath $oldShortcut -Force -ErrorAction SilentlyContinue }
  }
}

foreach ($shortcutPath in ($shortcutDirs | ForEach-Object { Join-Path $_ 'Nelta.lnk' })) {
  $shortcut = $shell.CreateShortcut($shortcutPath)
  $shortcut.TargetPath = Join-Path $installDir 'run.bat'
  $shortcut.WorkingDirectory = $installDir
  $shortcut.Description = 'Nelta - Multi-AI Workspace'
  if (Test-Path -LiteralPath $iconPath) { $shortcut.IconLocation = "$iconPath,0" }
  $shortcut.Save()
}

if ($startMenuDir) {
  $devShortcut = $shell.CreateShortcut((Join-Path $startMenuDir 'Nelta (Dev Mode).lnk'))
  $devShortcut.TargetPath = Join-Path $installDir 'run-dev.bat'
  $devShortcut.WorkingDirectory = $installDir
  $devShortcut.Description = 'Nelta - Developer Mode (--dev-mode)'
  if (Test-Path -LiteralPath $iconPath) { $devShortcut.IconLocation = "$iconPath,0" }
  $devShortcut.Save()
}

Write-Output "Installed to: $installDir"
