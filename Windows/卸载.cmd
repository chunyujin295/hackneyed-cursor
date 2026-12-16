@echo off
setlocal DisableDelayedExpansion
chcp 65001 >nul
set "HACKNEYED_SOURCE=%~dp0"
echo 请先切换到其他光标方案。
choice /C YN /M "确认卸载当前用户的 Hackneyed 0.9.3 [Y/N]" /N
if errorlevel 2 exit /b 0
"%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe" -NoLogo -NoProfile -NonInteractive -Command ^
  "$ErrorActionPreference='Stop';" ^
  "try {" ^
  "$root=Join-Path $env:LOCALAPPDATA 'Hackneyed\0.9.3';" ^
  "if ($root.Contains(',')) {throw '安装路径含有逗号，Windows 无法正确识别方案。'};" ^
  "$key=[Microsoft.Win32.Registry]::CurrentUser.CreateSubKey('Control Panel\Cursors\Schemes');" ^
  "$active=Get-ItemProperty -LiteralPath 'HKCU:\Control Panel\Cursors';" ^
  "$schemes=@{};" ^
  "$files=@{};" ^
  "$dirs=@();" ^
  "foreach ($color in 'Light','Dark') {" ^
  "foreach ($size in 'Standard','King-size') {" ^
  "$folder=Join-Path $root ($color+'\'+$size);" ^
  "$dirs+=$folder;" ^
  "$suffix=if ($size -eq 'Standard'){''}else{'_large'};" ^
  "foreach ($hand in 'Right','Left') {" ^
  "$items=@();" ^
  "foreach ($role in 'default','help','progress','wait','crosshair','text','pencil','not-allowed','ns-resize','ew-resize','nwse-resize','nesw-resize','move','sb_up_arrow','pointer') {" ^
  "$side=if ($hand -eq 'Left' -and $role -in 'default','help','progress','pencil','pointer'){'_left'}else{''};" ^
  "$ext=if ($role -in 'wait','progress'){'.ani'}else{'.cur'};" ^
  "$file=$role+$side+$suffix+$ext;" ^
  "$path=Join-Path $folder $file;" ^
  "$items+=$path;" ^
  "$files[$path]=$color+'/'+$size+'/'+$file;" ^
  "};" ^
  "foreach ($role in 'pin','person'){" ^
  "$f=Join-Path $env:SystemRoot ('Cursors\aero_'+$role+'.cur');" ^
  "if (Test-Path -LiteralPath $f){$items+=$f}else{$items+=$items[14]};" ^
  "};" ^
  "$name='Hackneyed '+$color+' - '+$size+' - '+$hand+' (0.9.3)';" ^
  "$schemes[$name]=$items -join ',';" ^
  "};" ^
  "};" ^
  "};" ^
  "foreach ($name in $schemes.Keys){" ^
  "$old=$key.GetValue($name);" ^
  "if ($null -ne $old -and $old -ne $schemes[$name]){throw ('同名方案已经被修改，请先另存并移除该方案 '+$name)};" ^
  "};" ^
  "foreach ($p in $active.PSObject.Properties){" ^
  "if ($p.Value -is [string] -and [Environment]::ExpandEnvironmentVariables($p.Value).StartsWith($root+'\',[StringComparison]::OrdinalIgnoreCase)){throw '请先在鼠标属性中应用其他光标方案，再卸载。'};" ^
  "};" ^
  "foreach ($name in $schemes.Keys){$key.DeleteValue($name,$false)};" ^
  "foreach ($path in $files.Keys){if ([IO.File]::Exists($path)){[IO.File]::Delete($path)}};" ^
  "foreach ($dir in ($dirs+@(($root+'\Light'),($root+'\Dark'),$root,(Split-Path $root)))){" ^
  "if ([IO.Directory]::Exists($dir) -and [IO.Directory]::GetFileSystemEntries($dir).Length -eq 0){[IO.Directory]::Delete($dir)};" ^
  "};" ^
  "Write-Host '已移除 Hackneyed 0.9.3 的方案和光标文件。';" ^
  "$key.Close();" ^
  "}catch{Write-Host $_.Exception.Message -ForegroundColor Red;exit 1};" ^
  "exit 0"
if errorlevel 1 (
  echo 操作未完成，请检查上方提示。
  pause
  exit /b 1
)
pause
exit /b 0
