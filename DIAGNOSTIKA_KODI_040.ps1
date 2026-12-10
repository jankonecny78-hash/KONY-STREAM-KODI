$ErrorActionPreference = 'Stop'
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$report = Join-Path $here 'KONY_VYPIS_KODI_040.txt'
$log = New-Object System.Collections.Generic.List[string]
function Say([string]$txt,[string]$color='Cyan') {
    Write-Host $txt -ForegroundColor $color
    $log.Add($txt)
}
try {
    Say '━━━━━━━━━━ KONY STREAM KODI 0.4.0 – DIAGNOSTIKA ━━━━━━━━━━'
    $addon = Join-Path $env:APPDATA 'Kodi\addons\plugin.video.konystream'
    $repo = Join-Path $env:APPDATA 'Kodi\addons\repository.konystream'
    Say ('[INFO] Profil Kodi: '+(Join-Path $env:APPDATA 'Kodi'))
    if (Test-Path (Join-Path $addon 'addon.xml')) {
        [xml]$xml=Get-Content (Join-Path $addon 'addon.xml') -Encoding UTF8
        Say ('[OK] Kodi KONY STREAM: '+$xml.addon.version) 'Green'
    } else { Say '[CHYBA] Doplněk není fyzicky v profilu.' 'Red' }
    if (Test-Path (Join-Path $repo 'addon.xml')) { Say '[OK] Kodi repozitář nalezen.' 'Green' }
    else { Say '[VAROVÁNÍ] Repozitář nebyl nalezen.' 'Yellow' }
    if (Test-Path (Join-Path $addon 'resources\skins\Default\1080i\KonyStreamHome.xml')) {
        Say '[OK] Televizní XML obrazovka je nainstalovaná.' 'Green'
    } else { Say '[VAROVÁNÍ] Televizní XML obrazovka chybí.' 'Yellow' }
    if (Test-Path (Join-Path $addon 'resources\lib\tv_ui.py')) {
        Say '[OK] Grafický Python modul je nainstalovaný.' 'Green'
    } else { Say '[VAROVÁNÍ] Grafický Python modul chybí.' 'Yellow' }
    try {
        $url='https://jankonecny78-hash.github.io/KONY-STREAM-KODI/version.json'
        $m=Invoke-RestMethod -Uri $url -TimeoutSec 12
        Say ('[OK] GitHub Pages latest_version: '+$m.latest_version) 'Green'
        Say ('[INFO] Vydáno: '+$m.released_at)
    } catch { Say ('[VAROVÁNÍ] GitHub Pages nedostupný: '+$_.Exception.GetType().Name) 'Yellow' }
    Say '[INFO] Diagnostika nečte a nevypisuje hesla ani uživatelská data.'
} catch { Say ('[CHYBA] '+$_.Exception.Message) 'Red' }
finally {
    Say '━━━━━━━━━━ KONEC VÝPISU PRO CHATGPT – KODI 040 ━━━━━━━━━━'
    $log | Set-Content -Path $report -Encoding UTF8
    Write-Host ('[INFO] Výpis: '+$report) -ForegroundColor Yellow
}
