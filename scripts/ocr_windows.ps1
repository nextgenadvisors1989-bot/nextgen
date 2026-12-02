param([Parameter(Mandatory = $true)][string]$Folder, [string]$Pattern = '*.png')
# OCR of every PNG in a folder with the Windows 10/11 built-in engine (Windows.Media.Ocr).
# Writes <name>.tsv next to each image: one row per recognised word  ->  x  y  width  height  text   (pixels of the image)
Add-Type -AssemblyName System.Runtime.WindowsRuntime
$null = [Windows.Media.Ocr.OcrEngine, Windows.Foundation, ContentType = WindowsRuntime]
$null = [Windows.Graphics.Imaging.BitmapDecoder, Windows.Foundation, ContentType = WindowsRuntime]
$null = [Windows.Storage.StorageFile, Windows.Storage, ContentType = WindowsRuntime]
$null = [Windows.Storage.Streams.RandomAccessStream, Windows.Storage.Streams, ContentType = WindowsRuntime]
$asTask = ([System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object { $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1' })[0]
function Await($op, $type) {
    $task = $asTask.MakeGenericMethod($type).Invoke($null, @($op))
    $task.Wait() | Out-Null
    $task.Result
}
$engine = [Windows.Media.Ocr.OcrEngine]::TryCreateFromUserProfileLanguages()
if (-not $engine) { Write-Error 'No OCR engine for the profile languages'; exit 1 }
$utf8 = New-Object System.Text.UTF8Encoding($false)
foreach ($file in Get-ChildItem -Path $Folder -Filter $Pattern | Sort-Object Name) {
    $target = [System.IO.Path]::ChangeExtension($file.FullName, '.tsv')
    if (Test-Path $target) { continue }
    $storage = Await ([Windows.Storage.StorageFile]::GetFileFromPathAsync($file.FullName)) ([Windows.Storage.StorageFile])
    $stream = Await ($storage.OpenAsync([Windows.Storage.FileAccessMode]::Read)) ([Windows.Storage.Streams.IRandomAccessStream])
    $decoder = Await ([Windows.Graphics.Imaging.BitmapDecoder]::CreateAsync($stream)) ([Windows.Graphics.Imaging.BitmapDecoder])
    $bitmap = Await ($decoder.GetSoftwareBitmapAsync()) ([Windows.Graphics.Imaging.SoftwareBitmap])
    $result = Await ($engine.RecognizeAsync($bitmap)) ([Windows.Media.Ocr.OcrResult])
    $sb = New-Object System.Text.StringBuilder
    foreach ($line in $result.Lines) {
        foreach ($word in $line.Words) {
            $r = $word.BoundingRect
            [void]$sb.Append(("{0}`t{1}`t{2}`t{3}`t{4}`n" -f [int]$r.X, [int]$r.Y, [int]$r.Width, [int]$r.Height, $word.Text))
        }
    }
    [System.IO.File]::WriteAllText($target, $sb.ToString(), $utf8)
    $stream.Dispose()
    Write-Output ("{0}: {1} lines" -f $file.Name, @($result.Lines).Count)
}
