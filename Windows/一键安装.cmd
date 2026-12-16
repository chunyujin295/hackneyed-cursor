@echo off
setlocal DisableDelayedExpansion
chcp 65001 >nul
set "HACKNEYED_SOURCE=%~dp0"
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
  "Add-Type -AssemblyName System.IO.Compression.FileSystem;" ^
  "$src=Join-Path $env:HACKNEYED_SOURCE 'Original';" ^
  "$hashes=@{Light='43980eb1660e1d9da5d20d755d2cf0d3ff120c2615cd9c17f00d7e8e467a4b6d';Dark='55b755f27e2411ffdbc3a8c87400024f7fc8c269abd8d4debd9ba2aee647c529'};" ^
  "$bytes=@{};" ^
  "foreach ($color in 'Light','Dark'){" ^
  "$stem=if ($color -eq 'Light'){'Hackneyed-Windows-0.9.3'}else{'Hackneyed-Dark-Windows-0.9.3'};" ^
  "$zip=Join-Path $src ($stem+'.zip');" ^
  "if ([BitConverter]::ToString([Security.Cryptography.SHA256]::Create().ComputeHash([IO.File]::ReadAllBytes($zip))).Replace('-','') -ne $hashes[$color]){throw ('压缩包校验失败 '+$zip)};" ^
  "$z=[IO.Compression.ZipFile]::OpenRead($zip);" ^
  "try{" ^
  "foreach ($path in $files.Keys){" ^
  "$rel=$files[$path];" ^
  "if ($rel.StartsWith($color+'/')){" ^
  "$entry=$z.GetEntry($stem+$rel.Substring($color.Length));" ^
  "$ms=New-Object IO.MemoryStream;" ^
  "$stream=$entry.Open();" ^
  "try{$stream.CopyTo($ms);$bytes[$path]=$ms.ToArray()}finally{$stream.Dispose();$ms.Dispose()};" ^
  "};" ^
  "};" ^
  "}finally{$z.Dispose()};" ^
  "};" ^
  "if ($bytes.Count -ne 80){throw '光标文件数量异常'};" ^
  "foreach ($path in $bytes.Keys){" ^
  "if ([IO.File]::Exists($path) -and [Convert]::ToBase64String([IO.File]::ReadAllBytes($path)) -ne [Convert]::ToBase64String($bytes[$path])){throw ('目标文件已被修改，已停止安装 '+$path)};" ^
  "};" ^
  "foreach ($dir in $dirs){[void][IO.Directory]::CreateDirectory($dir)};" ^
  "foreach ($path in $bytes.Keys){if (![IO.File]::Exists($path)){[IO.File]::WriteAllBytes($path,$bytes[$path])}};" ^
  "foreach ($name in $schemes.Keys){$key.SetValue($name,$schemes[$name],[Microsoft.Win32.RegistryValueKind]::ExpandString)};" ^
  "Write-Host '已添加 8 套 Hackneyed 方案。请在「指针」页选择方案并点击「应用」。';" ^
  "$key.Close();" ^
  "}catch{Write-Host $_.Exception.Message -ForegroundColor Red;exit 1};" ^
  "exit 0"
if errorlevel 1 (
  echo 操作未完成，请检查上方提示。
  pause
  exit /b 1
)
start "" "%SystemRoot%\System32\control.exe" main.cpl,,1
exit /b 0
