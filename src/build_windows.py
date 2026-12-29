import re,base64
s=open('src/budget.html',encoding='utf8').read()
def r(a,b):
    global s
    assert s.count(a)==1,(s.count(a),a); s=s.replace(a,b)
s=re.sub(r'<link href="https://fonts[^>]*>\n','',s);s=re.sub(r'<meta name="claude:[^>]*>\n','',s)
ff=''.join("@font-face{font-family:Heebo;font-weight:100 900;src:url(data:font/woff2;base64,%s) format('woff2');unicode-range:%s}\n"%(base64.b64encode(open(f'src/heebo-{n}-wght-normal.woff2','rb').read()).decode(),u) for n,u in(('hebrew','U+0307-0308,U+0590-05FF,U+200C-2010,U+20AA,U+25CC,U+FB1D-FB4F'),('latin','U+0000-00FF,U+2000-206F,U+20AC,U+2212')))
r('<style>\n','<style>\nhtml{scroll-padding-top:0}body{margin:0}[hidden]{display:none!important}\n'+ff)
# storage: a data file through the launcher, otherwise this browser
r("function keep(){try{localStorage.setItem('budget-app',JSON.stringify(local))}catch{toast('הדפדפן אינו מאפשר שמירה')}listen()}",
"""const tok=new URLSearchParams(location.search).get('t');
const bc='BroadcastChannel' in window?new BroadcastChannel('budget'):null;if(bc)bc.onmessage=e=>{if(local){local=e.data;listen()}};
let chain=Promise.resolve();
function persist(){const t=JSON.stringify(local);
 chain=chain.catch(()=>{}).then(async()=>{if(tok){const r=await fetch('/data',{method:'POST',headers:{'X-Token':tok},body:t}).catch(()=>null);if(!r?.ok)throw{code:'file'}}else try{localStorage.setItem('budget-app',t)}catch{throw{code:'file'}}bc?.postMessage(JSON.parse(t))});
 return chain}
function keep(){const p=persist();listen();gh.later();return p}""")
r("(local[c]??={})[id]=v;keep();return}","(local[c]??={})[id]=v;return keep()}")
r("delete local[c]?.[id];keep();return}","delete local[c]?.[id];return keep()}")
r("toast(e?.code=='invalid_argument'?","toast(e?.code=='file'?'הנתונים לא נשמרו במחשב. יש לסגור ולהפעיל מחדש את התוכנה':e?.code=='invalid_argument'?")
r("try{local=JSON.parse(localStorage.getItem('budget-app'))||{}}catch{local={}}return listen()","""if(tok){try{const x=await fetch('/data',{headers:{'X-Token':tok}});if(!x.ok)throw 0;local=await x.json()}catch{return note('קובץ הנתונים לא נטען. יש לסגור את החלון ולהפעיל את התוכנה מחדש. אם זה חוזר, יש קובצי גיבוי בתיקייה data.')}setInterval(()=>fetch('/ping').catch(()=>{}),30000)}
  else{try{const x=localStorage.getItem('budget-app');local=x?JSON.parse(x):{}}catch{return note('הדפדפן אינו מאפשר גישה לנתונים השמורים.')}}listen();return gh.start()""")
r('</nav></header>','</nav><button id="syb" class="t" style="color:#fff;font-size:14px;margin-inline-start:auto" hidden></button></header>')
r(' <section><div class="sh"><h2>גיבוי וייצוא',''' <section id="ghs" hidden><div class="sh"><h2>סנכרון בין המחשבים שלי</h2></div><div id="gh"></div></section>
 <section><div class="sh"><h2>גיבוי וייצוא''')
r("const route=()=>",open('src/sync.js',encoding='utf8').read()+"const route=()=>")
open('windows/Budget/app/budget.html','w',encoding='utf8').write('<!doctype html><html lang="he"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"></head><body>\n'+s+'\n</body></html>')
cmd='''@echo off
if not exist "%~dp0app\\server.ps1" goto missing
start "" powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File "%~dp0app\\server.ps1"
exit /b 0
:missing
chcp 65001 >nul
echo Please extract the whole ZIP folder first, then run Budget.cmd again.
echo יש לחלץ קודם את כל התיקייה מקובץ ה-ZIP, ואז להפעיל שוב.
pause
'''
open('windows/Budget/Budget.cmd','w',encoding='utf8',newline='\r\n').write(cmd)
ps=r'''# Home budget - local launcher. Works offline. Listens on this computer only.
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
'''
assert ps.isascii()
open('windows/Budget/app/server.ps1','w',newline='\r\n').write(ps)
open('windows/Budget/קרא אותי.txt','w',encoding='utf-8-sig',newline='\r\n').write('''ניהול תקציב הבית

הפעלה
1. לחלץ את כל התיקייה מקובץ ה-ZIP למקום קבוע, למשל לתיקיית המסמכים.
2. לחיצה כפולה על Budget.cmd.
אם Windows מציג אזהרה על קובץ לא מוכר: "מידע נוסף" ואז "הפעל בכל זאת".
לקיצור דרך: לחיצה ימנית על Budget.cmd, "שלח אל", "שולחן העבודה".

הנתונים
הנתונים נשמרים במחשב בלבד, בתיקייה data, בקובץ budget-data.json.
קבצים שצורפו לרישומים נשמרים בתיקייה data בתת-תיקייה files.
בכל יום שמשתמשים בתוכנה נשמר שם גם גיבוי מתחילת היום (30 האחרונים).
להעברה למחשב אחר: לסגור את התוכנה ולהעתיק את כל התיקייה Budget.

מחשב שאינו Windows
אפשר לפתוח את app/budget.html בדפדפן. במצב זה הנתונים נשמרים בדפדפן עצמו
ולא בקובץ, ולכן כדאי לשמור גיבוי מדי פעם מתוך ההגדרות.
''')
import shutil
shutil.copytree('vendor','windows/Budget/app/vendor',dirs_exist_ok=True)
