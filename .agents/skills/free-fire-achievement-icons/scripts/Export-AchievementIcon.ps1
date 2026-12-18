[CmdletBinding()]
param(
    [Parameter(Mandatory)] [string] $InputPath,
    [Parameter(Mandatory)] [string] $OutputPath,
    [ValidateRange(16, 2048)] [int] $CanvasSize = 256,
    [ValidateRange(8, 2046)] [int] $ArtworkSize = 218
)

$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Drawing

if ($ArtworkSize -gt ($CanvasSize - 2)) {
    throw 'Leave at least one pixel of transparent padding on each side.'
}

$sourcePath = (Resolve-Path -LiteralPath $InputPath).ProviderPath
$targetPath = [System.IO.Path]::GetFullPath($OutputPath, $PWD.Path)
if ([System.IO.Path]::GetExtension($targetPath) -ine '.png') {
    throw 'Use a .png output path.'
}
if (Test-Path -LiteralPath $targetPath) {
    throw "Output already exists: $targetPath"
}

function Get-VisibleBounds([System.Drawing.Bitmap] $Image) {
    $left, $top, $right, $bottom = $Image.Width, $Image.Height, -1, -1
    for ($y = 0; $y -lt $Image.Height; $y++) {
        for ($x = 0; $x -lt $Image.Width; $x++) {
            if ($Image.GetPixel($x, $y).A -lt 100) { continue }
            if ($x -lt $left) { $left = $x }
            if ($y -lt $top) { $top = $y }
            if ($x -gt $right) { $right = $x }
            if ($y -gt $bottom) { $bottom = $y }
        }
    }
    if ($right -lt 0) { throw 'The image has no visible artwork.' }
    [System.Drawing.Rectangle]::new($left, $top, ($right - $left + 1), ($bottom - $top + 1))
}

$source = [System.Drawing.Bitmap]::new($sourcePath)
$sprite = [System.Drawing.Bitmap]::new($CanvasSize, $CanvasSize, [System.Drawing.Imaging.PixelFormat]::Format32bppArgb)
$attributes = [System.Drawing.Imaging.ImageAttributes]::new()
$graphics = [System.Drawing.Graphics]::FromImage($sprite)
try {
    $bounds = Get-VisibleBounds $source
    if ($bounds.Left -eq 0 -or $bounds.Top -eq 0 -or $bounds.Right -eq $source.Width -or $bounds.Bottom -eq $source.Height) {
        throw 'The source artwork must have transparent margins on every side.'
    }

    $attributes.SetWrapMode([System.Drawing.Drawing2D.WrapMode]::TileFlipXY)
    $graphics.InterpolationMode = [System.Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
    $graphics.PixelOffsetMode = [System.Drawing.Drawing2D.PixelOffsetMode]::HighQuality
    $width = $height = $ArtworkSize
    for ($attempt = 0; $attempt -lt 3; $attempt++) {
        $graphics.Clear([System.Drawing.Color]::Transparent)
        $left = [int][Math]::Floor(($CanvasSize - $width) / 2)
        $top = [int][Math]::Floor(($CanvasSize - $height) / 2)
        $rect = [System.Drawing.Rectangle]::new($left, $top, $width, $height)
        $graphics.DrawImage($source, $rect, $bounds.X, $bounds.Y, $bounds.Width, $bounds.Height, [System.Drawing.GraphicsUnit]::Pixel, $attributes)
        $visible = Get-VisibleBounds $sprite
        if ($visible.Width -eq $ArtworkSize -and $visible.Height -eq $ArtworkSize) { break }

        # A soft tip can fall below the visible alpha threshold after resampling.
        $width += $ArtworkSize - $visible.Width
        $height += $ArtworkSize - $visible.Height
    }
    if ($visible.Width -ne $ArtworkSize -or $visible.Height -ne $ArtworkSize -or
        $visible.Left -eq 0 -or $visible.Top -eq 0 -or $visible.Right -eq $CanvasSize -or $visible.Bottom -eq $CanvasSize) {
        throw "Could not fit the artwork to $ArtworkSize x $ArtworkSize with transparent padding."
    }

    for ($y = 0; $y -lt $sprite.Height; $y++) {
        for ($x = 0; $x -lt $sprite.Width; $x++) {
            $alpha = $sprite.GetPixel($x, $y).A
            if ($alpha -gt 0) {
                $sprite.SetPixel($x, $y, [System.Drawing.Color]::FromArgb($alpha, 255, 255, 255))
            }
        }
    }

    $null = [System.IO.Directory]::CreateDirectory([System.IO.Path]::GetDirectoryName($targetPath))
    $stream = [System.IO.File]::Open($targetPath, [System.IO.FileMode]::CreateNew)
    try {
        $sprite.Save($stream, [System.Drawing.Imaging.ImageFormat]::Png)
    } finally { $stream.Dispose() }
    'Saved {0} ({1} x {1} canvas, {2} x {2} visible artwork)' -f $targetPath, $CanvasSize, $ArtworkSize
} finally {
    $graphics.Dispose()
    $attributes.Dispose()
    $sprite.Dispose()
    $source.Dispose()
}
