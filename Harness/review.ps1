# Diagnostic contact sheets. Keep original PNGs as the evidence.
Add-Type -AssemblyName System.Drawing
$ErrorActionPreference='Stop'
$base = Join-Path $PSScriptRoot '../Alpha3Demo/.ai_godot/runs'
foreach($id in @('1797843912801399500','1797843919024890100','1797843929105787800')){
    $dir = Join-Path $base ($id+'_play_test')
    $r=Get-Content -Raw (Join-Path $dir 'native.json') | ConvertFrom-Json
    $isTrace=$id -ne '1797843929105787800'
    if ($isTrace) {
        $sheet=[Drawing.Bitmap]::new(8*138,5*128)
        $items=$r.steps | Where-Object type -eq trace | ForEach-Object { $_.samples }
    } else {
        $sheet=[Drawing.Bitmap]::new(960,1080)
        $items=$r.steps | Where-Object type -eq screenshot
    }
    $g=[Drawing.Graphics]::FromImage($sheet)
    $g.Clear([Drawing.Color]::Black)
    $i=0
    foreach($s in $items) {
        $src=[Drawing.Image]::FromFile((Join-Path $dir (Split-Path -Leaf $s.file)))
        if ($isTrace) {
            $scale=$src.Width/480
            $left=[int]($s.position[0]*$scale)-64
            $top=[int]($s.position[1]*$scale)-64
            $dest=[Drawing.Rectangle]::new(($i%8)*138,[math]::Floor($i/8)*128,128,126)
            $g.DrawImage($src,$dest,$left,$top,128,126,[Drawing.GraphicsUnit]::Pixel)
        } else {
            $g.DrawImage($src, [int](($i%2)*480), [int]([math]::Floor($i/2)*270), 480,270)
        }
        $src.Dispose()
        $i++
    }
    $g.Dispose()
    $sheet.Save((Join-Path $dir 'review.png'),[Drawing.Imaging.ImageFormat]::Png)
    $sheet.Dispose()
}

