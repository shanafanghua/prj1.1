param([int]$Port = 9224)
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
$chrome = 'C:\Program Files\Google\Chrome\Application\chrome.exe'
if (-not (Test-Path -LiteralPath $chrome)) { throw "Chrome not found: $chrome" }
$profile = Join-Path $env:TEMP ("day-news-chrome-" + [guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $profile | Out-Null
$fileUrl = ([uri](Join-Path $root 'index.html')).AbsoluteUri
$process = Start-Process -FilePath $chrome -WindowStyle Hidden -PassThru -ArgumentList @(
  '--headless=new', '--no-sandbox', '--disable-gpu', '--disable-software-rasterizer', '--no-first-run', '--remote-allow-origins=*', "--remote-debugging-port=$Port",
  "--user-data-dir=$profile", '--window-size=1440,1000', $fileUrl
)

function Receive-Message([System.Net.WebSockets.ClientWebSocket]$socket) {
  $memory = [System.IO.MemoryStream]::new()
  do {
    $buffer = [byte[]]::new(65536)
    $segment = [ArraySegment[byte]]::new($buffer)
    $result = $socket.ReceiveAsync($segment, [Threading.CancellationToken]::None).GetAwaiter().GetResult()
    $memory.Write($buffer, 0, $result.Count)
  } until ($result.EndOfMessage)
  return [Text.Encoding]::UTF8.GetString($memory.ToArray())
}

$script:messageId = 0
function Send-Cdp([System.Net.WebSockets.ClientWebSocket]$socket, [string]$method, [hashtable]$params = @{}) {
  $script:messageId++
  $payload = @{id=$script:messageId;method=$method;params=$params} | ConvertTo-Json -Compress -Depth 20
  $bytes = [Text.Encoding]::UTF8.GetBytes($payload)
  $socket.SendAsync([ArraySegment[byte]]::new($bytes), [Net.WebSockets.WebSocketMessageType]::Text, $true, [Threading.CancellationToken]::None).GetAwaiter().GetResult() | Out-Null
  while ($true) {
    $response = Receive-Message $socket | ConvertFrom-Json
    if ($response.id -eq $script:messageId) {
      if ($response.error) { throw ($response.error | ConvertTo-Json -Compress) }
      return $response.result
    }
  }
}

function Eval([System.Net.WebSockets.ClientWebSocket]$socket, [string]$expression) {
  $result = Send-Cdp $socket 'Runtime.evaluate' @{expression=$expression;returnByValue=$true;awaitPromise=$true}
  if ($result.exceptionDetails) { throw ($result.exceptionDetails | ConvertTo-Json -Compress -Depth 10) }
  return $result.result.value
}

try {
  $targets = $null
  for ($i=0; $i -lt 40 -and -not $targets; $i++) {
    Start-Sleep -Milliseconds 250
    try { $targets = Invoke-RestMethod "http://127.0.0.1:$Port/json/list" } catch {}
  }
  if (-not $targets) { throw 'Chrome DevTools endpoint did not start' }
  $target = $targets | Where-Object {$_.type -eq 'page'} | Select-Object -First 1
  $socket = [System.Net.WebSockets.ClientWebSocket]::new()
  $socket.Options.Proxy = $null
  $socket.ConnectAsync([uri]$target.webSocketDebuggerUrl, [Threading.CancellationToken]::None).GetAwaiter().GetResult() | Out-Null
  Send-Cdp $socket 'Page.enable' | Out-Null
  Send-Cdp $socket 'Runtime.enable' | Out-Null
  $ready = Eval $socket "new Promise(r=>{if(document.readyState==='complete')r(true);else addEventListener('load',()=>r(true),{once:true})})"
  $initial = Eval $socket "({titleOk:document.title.includes('2026-12-06'),regions:document.querySelectorAll('.region-group').length,stories:document.querySelectorAll('.story').length,canvas:!!document.querySelector('#globeCanvas'),data:!!window.DAY_NEWS_DATA,errors:window.__dayNewsErrors||[]})"
  $desktopShot = Send-Cdp $socket 'Page.captureScreenshot' @{format='png';fromSurface=$true}
  [IO.File]::WriteAllBytes((Join-Path $root 'output/browser-desktop.png'), [Convert]::FromBase64String($desktopShot.data))

  $beforeKey = Eval $socket "document.querySelector('#globeCanvas').toDataURL()"
  $null = Eval $socket "(()=>{const c=document.querySelector('#globeCanvas');c.dispatchEvent(new KeyboardEvent('keydown',{key:'ArrowRight',bubbles:true}));return true})()"
  $afterKey = Eval $socket "document.querySelector('#globeCanvas').toDataURL()"

  $rect = Eval $socket "(()=>{const r=document.querySelector('#globeCanvas').getBoundingClientRect();return {x:r.left+r.width/2,y:r.top+r.height/2}})()"
  Send-Cdp $socket 'Input.dispatchMouseEvent' @{type='mousePressed';x=$rect.x;y=$rect.y;button='left';clickCount=1} | Out-Null
  Send-Cdp $socket 'Input.dispatchMouseEvent' @{type='mouseMoved';x=$rect.x+90;y=$rect.y+15;button='left';buttons=1} | Out-Null
  Send-Cdp $socket 'Input.dispatchMouseEvent' @{type='mouseReleased';x=$rect.x+90;y=$rect.y+15;button='left';clickCount=1} | Out-Null
  $afterDrag = Eval $socket "document.querySelector('#globeCanvas').toDataURL()"

  $language = Eval $socket "(()=>{const s=document.querySelector('#languageSelect');s.value='en';s.dispatchEvent(new Event('change',{bubbles:true}));return {lang:document.documentElement.lang,label:document.querySelector('[data-ui=languageLabel]').textContent}})()"
  $pagination = Eval $socket "(()=>{document.querySelector('[data-region=middle-east] .pager button:last-child').click();const g=document.querySelector('[data-region=middle-east]');return {counter:g.querySelector('.pager span').textContent,transform:g.querySelector('.carousel-track').style.transform}})()"

  Send-Cdp $socket 'Emulation.setDeviceMetricsOverride' @{width=390;height=844;deviceScaleFactor=1;mobile=$true} | Out-Null
  $mobile = Eval $socket "(()=>{const globe=document.querySelector('.globe-stage').getBoundingClientRect();const card=document.querySelector('.region-group').getBoundingClientRect();return {width:innerWidth,globeBeforeCard:globe.top<card.top,connections:getComputedStyle(document.querySelector('.connections')).display,overflow:document.documentElement.scrollWidth<=innerWidth}})()"
  $shot = Send-Cdp $socket 'Page.captureScreenshot' @{format='png';fromSurface=$true}
  [IO.File]::WriteAllBytes((Join-Path $root 'output/browser-mobile.png'), [Convert]::FromBase64String($shot.data))

  $result = [ordered]@{
    result = if ($initial.titleOk -and $initial.regions -eq 7 -and $initial.stories -eq 9 -and $initial.canvas -and $initial.data -and $beforeKey -ne $afterKey -and $afterKey -ne $afterDrag -and $language.lang -eq 'en' -and $pagination.counter -eq '2/2' -and $mobile.globeBeforeCard -and $mobile.connections -eq 'none' -and $mobile.overflow) {'pass'} else {'fail'}
    mode = 'file:// direct open'
    initial = $initial
    keyboardRotated = $beforeKey -ne $afterKey
    pointerDragRotated = $afterKey -ne $afterDrag
    language = $language
    pagination = $pagination
    mobile = $mobile
    screenshot = 'output/browser-mobile.png'
  }
  $resultJson = $result | ConvertTo-Json -Depth 10
  [IO.File]::WriteAllText((Join-Path $root 'test-results.json'), $resultJson + "`n", [Text.UTF8Encoding]::new($false))
  $result | ConvertTo-Json -Depth 10
  if ($result.result -ne 'pass') { exit 1 }
} finally {
  if ($socket) { $socket.Dispose() }
  if ($process) { Stop-Process -Id $process.Id -Force -ErrorAction SilentlyContinue }
  Start-Sleep -Milliseconds 500
  if (Test-Path -LiteralPath $profile) {
    $resolvedProfile = (Resolve-Path -LiteralPath $profile).Path
    $resolvedTemp = (Resolve-Path -LiteralPath $env:TEMP).Path.TrimEnd('\') + '\'
    if (-not $resolvedProfile.StartsWith($resolvedTemp) -or (Split-Path -Leaf $resolvedProfile) -notlike 'day-news-chrome-*') {
      throw "Refusing to remove unexpected browser profile: $resolvedProfile"
    }
    Remove-Item -LiteralPath $resolvedProfile -Recurse -Force -ErrorAction SilentlyContinue
  }
}
