@echo off
setlocal DisableDelayedExpansion
chcp 65001 >nul
set "HACKNEYED_SOURCE=%~dp0"
"%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe" -NoLogo -NoProfile -NonInteractive -Command ^
  "$ErrorActionPreference='Stop';" ^
  "try {" ^
  "$root=Join-Path $env:LOCALAPPDATA 'Hackneyed\HD-Default-0.9.3';" ^
  "if ($root.Contains(',')) {throw '安装路径含有逗号，Windows 无法正确识别方案。'};" ^
  "$key=[Microsoft.Win32.Registry]::CurrentUser.CreateSubKey('Control Panel\Cursors\Schemes');" ^
  "$active=Get-ItemProperty -LiteralPath 'HKCU:\Control Panel\Cursors';" ^
  "$schemes=@{};" ^
  "$files=@{};" ^
  "$dirs=@();" ^
  "foreach ($color in 'Light','Dark') {" ^
  "foreach ($size in 'HD Default') {" ^
  "$folder=Join-Path $root ($color+'\'+$size);" ^
  "$dirs+=$folder;" ^
  "$suffix='';" ^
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
  "$src=Join-Path $env:HACKNEYED_SOURCE 'Data';" ^
  "$hashes=@{Light='dbdb157b5366ceb27ea9c25e332820d0986a36a3813ba0575145f838af2e1b3c';Dark='dc7455e1edb911b920c63ab205dfd40a60588b2e5fadd8a62d95913b999f00d2'};" ^
  "$bytes=@{};$upgrade=@{};$prev=@{'Dark/HD Default/default.cur'='d6dbfa75badb180eec7cdfd2aa9685e585fc6a450a06b9fab21fe2100fe5b2e8';'Dark/HD Default/default_left.cur'='d3dd8673fb3773dcae4b30afb7b3fc5d98e74f90502f13bc3d9da7c153809781';'Dark/HD Default/help.cur'='414f2ee22ff9d103e0f7597efe771d20625b5a7869fb200b8f1552be90ae23b4';'Dark/HD Default/help_left.cur'='333a94049d6cf063f50aec0e097bb2d034706b9912fc575566001099dacdc657';'Dark/HD Default/progress.ani'='8b11ad3176d95bc05f5a6925588293f84d32a1624444616a44bd204b33bdea6a';'Dark/HD Default/progress_left.ani'='3b934deafa6a84793e612c2111bb4a576ea772bb14612a849b0d2dd59d120d0d';'Light/HD Default/default.cur'='7f7031a77f193d10d96ca55df9f910d0ba241de6acbbf1a8b0140594746b6e64';'Light/HD Default/default_left.cur'='d9c36ba78b9dae436ed33b352c09cb34c671e54ffef129904f96b2d909793c35';'Light/HD Default/help.cur'='6c677775b53284ae51c1b72110efa7b67578a5ad46384045d9f1c8aceabce8d3';'Light/HD Default/help_left.cur'='77a430376d4552f669be1d16d5a945f0907d76ed17781779206f075340c80ee0';'Light/HD Default/progress.ani'='c1baaea40b676b30d12dee76dbde55b421e15f1650c2f71960a2201b154ce7de';'Light/HD Default/progress_left.ani'='f0e0cd3ab2e68c7953699a4c28765f4b2fa5ae1992d87bff265a0bd9d711f64e'};" ^
  "foreach ($color in 'Light','Dark'){" ^
  "$stem=if ($color -eq 'Light'){'Hackneyed-HD-0.9.3'}else{'Hackneyed-Dark-HD-0.9.3'};" ^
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
  "if ($bytes.Count -ne 40){throw '光标文件数量异常'};" ^
  "foreach ($path in $bytes.Keys){" ^
  "if ([IO.File]::Exists($path) -and [Convert]::ToBase64String([IO.File]::ReadAllBytes($path)) -ne [Convert]::ToBase64String($bytes[$path])){$hash=[Security.Cryptography.SHA256]::Create().ComputeHash([IO.File]::ReadAllBytes($path));if ([BitConverter]::ToString($hash).Replace('-','') -ne $prev[$files[$path]]){throw ('目标文件已被修改，已停止安装 '+$path)};$upgrade[$path]=$true};" ^
  "};" ^
  "foreach ($dir in $dirs){[void][IO.Directory]::CreateDirectory($dir)};" ^
  "foreach ($path in $bytes.Keys){if ($upgrade[$path] -or ![IO.File]::Exists($path)){[IO.File]::WriteAllBytes($path,$bytes[$path])}};" ^
  "foreach ($name in $schemes.Keys){$key.SetValue($name,$schemes[$name],[Microsoft.Win32.RegistryValueKind]::ExpandString)};" ^
  "Write-Host '已添加 4 套 Hackneyed HD Default 方案。请在「指针」页选择方案并点击「应用」。';" ^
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
