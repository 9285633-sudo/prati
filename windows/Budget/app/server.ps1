# Home budget - local launcher. Works offline. Listens on this computer only.
param([string]$Browser = '', [switch]$NoBrowser)
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$inv = [Globalization.CultureInfo]::InvariantCulture
$utf8 = New-Object Text.UTF8Encoding($false)

function Show-Error([string]$text) {
  try { Add-Type -AssemblyName System.Windows.Forms; [void][Windows.Forms.MessageBox]::Show($text, 'Budget') } catch { Write-Host $text }
}

try {
  # Data lives beside the program. If that folder is read-only, use the user profile.
  $dir = Join-Path $root 'data'
  try {
    [void][IO.Directory]::CreateDirectory($dir)
    $probe = Join-Path $dir 'probe.tmp'
    [IO.File]::WriteAllText($probe, 'x'); [IO.File]::Delete($probe)
  } catch {
    $dir = Join-Path ([Environment]::GetFolderPath('LocalApplicationData')) 'BudgetHome'
    [void][IO.Directory]::CreateDirectory($dir)
  }
  $file = Join-Path $dir 'budget-data.json'
  $session = Join-Path $dir 'session.txt'

  if (-not $Browser -and -not $NoBrowser) {
    $list = @()
    foreach ($base in @(${env:ProgramFiles(x86)}, $env:ProgramFiles, $env:LOCALAPPDATA)) {
      if ($base) { $list += (Join-Path $base 'Microsoft\Edge\Application\msedge.exe'); $list += (Join-Path $base 'Google\Chrome\Application\chrome.exe') }
    }
    $Browser = $list | Where-Object { Test-Path -LiteralPath $_ } | Sort-Object { $_ -notlike '*msedge.exe' } | Select-Object -First 1
  }
  $profileDir = Join-Path ([Environment]::GetFolderPath('LocalApplicationData')) 'BudgetHomeWindow'
  function Open-Window([string]$url) {
    if ($Browser) {
      return Start-Process -FilePath $Browser -PassThru -ArgumentList @("--app=$url", "--user-data-dir=`"$profileDir`"", '--no-first-run', '--no-default-browser-check', '--window-size=1280,900')
    }
    if (-not $NoBrowser) { [void](Start-Process $url) }
    return $null
  }

  # One server per data folder: a second start only opens another window.
  $lock = $null
  try { $lock = [IO.File]::Open((Join-Path $dir 'running.lock'), 'OpenOrCreate', 'ReadWrite', 'None') } catch { }
  if (-not $lock) {
    if (Test-Path -LiteralPath $session) { [void](Open-Window ([IO.File]::ReadAllText($session).Trim())) }
    exit
  }

  $token = [Guid]::NewGuid().ToString('N') + [Guid]::NewGuid().ToString('N')
  $http = $null
  foreach ($port in 47810..47840) {
    $try = New-Object Net.HttpListener
    $try.Prefixes.Add("http://localhost:$port/")
    try { $try.Start(); $http = $try; break } catch { try { $try.Close() } catch { } }
  }
  if (-not $http) { throw 'No free local port was found.' }
  $url = "http://localhost:$port/?t=$token"
  [IO.File]::WriteAllText($session, $url)
  $html = [IO.File]::ReadAllBytes((Join-Path $PSScriptRoot 'budget.html'))
  $window = Open-Window $url
  $last = [DateTime]::UtcNow

  function Send($res, [int]$code, [string]$type, [byte[]]$body) {
    $res.StatusCode = $code
    $res.ContentType = $type
    $res.Headers['Cache-Control'] = 'no-store'
    $res.Headers['Referrer-Policy'] = 'no-referrer'
    $res.ContentLength64 = $body.Length
    if ($body.Length) { $res.OutputStream.Write($body, 0, $body.Length) }
    $res.Close()
  }
  function Save-Data([string]$text) {
    $tmp = $file + '.tmp'
    [IO.File]::WriteAllText($tmp, $text, $utf8)
    if (Test-Path -LiteralPath $file) {
      # Keep the state from the start of each day, for the last 30 days used.
      $daily = Join-Path $dir ('backup-' + [DateTime]::Now.ToString('yyyy-MM-dd', $inv) + '.json')
      if (-not (Test-Path -LiteralPath $daily)) {
        [IO.File]::Copy($file, $daily)
        Get-ChildItem -LiteralPath $dir -Filter 'backup-*.json' | Sort-Object Name -Descending | Select-Object -Skip 30 | Remove-Item
      }
      [IO.File]::Replace($tmp, $file, $file + '.bak')
    } else { [IO.File]::Move($tmp, $file) }
  }

  $pending = $http.BeginGetContext($null, $null)
  while ($true) {
    if (-not $pending.AsyncWaitHandle.WaitOne(1000)) {
      $open = $false
      if ($window) { try { $open = -not $window.HasExited } catch { } }
      if (-not $open -and ([DateTime]::UtcNow - $last).TotalSeconds -gt 150) { break }
      continue
    }
    $ctx = $http.EndGetContext($pending)
    $pending = $http.BeginGetContext($null, $null)
    $last = [DateTime]::UtcNow
    try {
      $path = $ctx.Request.Url.AbsolutePath
      if ($path -eq '/' -and $ctx.Request.QueryString['t'] -ceq $token) { Send $ctx.Response 200 'text/html; charset=utf-8' $html }
      elseif ($path -eq '/vendor/pdf.min.js' -or $path -eq '/vendor/pdf.worker.min.js') { Send $ctx.Response 200 'text/javascript; charset=utf-8' ([IO.File]::ReadAllBytes((Join-Path (Join-Path $PSScriptRoot 'vendor') ([IO.Path]::GetFileName($path))))) }
      elseif ($path -eq '/ping') { Send $ctx.Response 204 'text/plain' ([byte[]]@()) }
      elseif ($path -eq '/file' -and $ctx.Request.Headers['X-Token'] -ceq $token -and $ctx.Request.QueryString['id'] -cmatch '^[A-Za-z0-9_-]{8,60}\.(jpg|png|webp|pdf)$') {
        $folder = Join-Path $dir 'files'
        $one = Join-Path $folder $ctx.Request.QueryString['id']
        if ($ctx.Request.HttpMethod -eq 'POST') {
          if ($ctx.Request.ContentLength64 -lt 1 -or $ctx.Request.ContentLength64 -gt 12000000) { throw 'Bad size' }
          [void][IO.Directory]::CreateDirectory($folder)
          $mem = New-Object IO.MemoryStream
          $ctx.Request.InputStream.CopyTo($mem)
          if ($mem.Length -ne $ctx.Request.ContentLength64) { throw 'Incomplete file' }
          [IO.File]::WriteAllBytes($one, $mem.ToArray()); $mem.Dispose()
          Send $ctx.Response 200 'text/plain' ([byte[]]@())
        }
        elseif (-not (Test-Path -LiteralPath $one)) { Send $ctx.Response 404 'text/plain' ([byte[]]@()) }
        elseif ($ctx.Request.HttpMethod -eq 'DELETE') { [IO.File]::Delete($one); Send $ctx.Response 200 'text/plain' ([byte[]]@()) }
        else { Send $ctx.Response 200 'application/octet-stream' ([IO.File]::ReadAllBytes($one)) }
      }
      elseif ($path -eq '/data' -and $ctx.Request.Headers['X-Token'] -ceq $token) {
        if ($ctx.Request.HttpMethod -eq 'POST') {
          $reader = New-Object IO.StreamReader($ctx.Request.InputStream, $utf8)
          $text = $reader.ReadToEnd(); $reader.Close()
          if ($ctx.Request.ContentLength64 -ne $utf8.GetByteCount($text) -or -not ($text.StartsWith('{') -and $text.EndsWith('}'))) { throw 'Incomplete data' }
          Save-Data $text
          Send $ctx.Response 200 'text/plain' ([byte[]]@())
        } else {
          $body = $utf8.GetBytes('{}')
          if (Test-Path -LiteralPath $file) { $body = [IO.File]::ReadAllBytes($file) }
          Send $ctx.Response 200 'application/json; charset=utf-8' $body
        }
      }
      else { Send $ctx.Response 404 'text/plain' ([byte[]]@()) }
    } catch { try { $ctx.Response.StatusCode = 500; $ctx.Response.Close() } catch { } }
  }
  $http.Close()
  $lock.Close()
} catch {
  Show-Error ("The program could not start:`r`n" + $_.Exception.Message)
}
