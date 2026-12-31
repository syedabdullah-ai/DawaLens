param([int]$Width,[int]$Height)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Runtime.WindowsRuntime
$engineType = [Windows.Media.Ocr.OcrEngine,Windows.Foundation,ContentType=WindowsRuntime]
$bitmapType = [Windows.Graphics.Imaging.SoftwareBitmap,Windows.Foundation,ContentType=WindowsRuntime]
$lang = [Windows.Globalization.Language,Windows.Foundation,ContentType=WindowsRuntime]::new('en-US')
$engine = $engineType::TryCreateFromLanguage($lang)
if (!$engine) { throw 'English OCR unavailable' }
$reader = [System.IO.BinaryReader]::new([Console]::OpenStandardInput())
$pixels = $reader.ReadBytes($Width*$Height)
$buffer = [System.Runtime.InteropServices.WindowsRuntime.WindowsRuntimeBufferExtensions]::AsBuffer($pixels)
$bitmap = $bitmapType::CreateCopyFromBuffer($buffer,[Windows.Graphics.Imaging.BitmapPixelFormat]::Gray8,$Width,$Height)
try {
    $operation = $engine.RecognizeAsync($bitmap)
    $method = [System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object { $_.Name -eq 'AsTask' -and $_.IsGenericMethod -and $_.GetParameters().Count -eq 1 -and $_.GetGenericArguments().Count -eq 1 } | Select-Object -First 1
    $task = $method.MakeGenericMethod([Windows.Media.Ocr.OcrResult,Windows.Foundation,ContentType=WindowsRuntime]).Invoke($null,@($operation))
    $task.Wait()
    [Console]::OutputEncoding = [Text.UTF8Encoding]::new($false)
    [Console]::Write(($task.Result.Lines.Text -join [Environment]::NewLine))
} finally { $bitmap.Dispose() }
