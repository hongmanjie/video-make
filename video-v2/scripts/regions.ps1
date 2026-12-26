$ErrorActionPreference="Stop"
[Console]::OutputEncoding=[Text.Encoding]::UTF8
Add-Type -AssemblyName System.Runtime.WindowsRuntime
$null=[Windows.Storage.StorageFile,Windows.Storage,ContentType=WindowsRuntime]
$null=[Windows.Graphics.Imaging.BitmapDecoder,Windows.Foundation,ContentType=WindowsRuntime]
$null=[Windows.Media.Ocr.OcrEngine,Windows.Foundation,ContentType=WindowsRuntime]
$null=[Windows.Globalization.Language,Windows.Globalization,ContentType=WindowsRuntime]
$async=([System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object {$_.Name -eq 'AsTask' -and $_.IsGenericMethod -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation' + [char]96 + '1'})[0]
function Resolve-WinTask($op,$type) {
 $task=$async.MakeGenericMethod($type).Invoke($null,@($op))
 $task.GetAwaiter().GetResult()
}
$engine=[Windows.Media.Ocr.OcrEngine]::TryCreateFromLanguage([Windows.Globalization.Language]::new('zh-Hans-CN'))
if(!$engine){$engine=[Windows.Media.Ocr.OcrEngine]::TryCreateFromUserProfileLanguages()}
$file=Resolve-WinTask ([Windows.Storage.StorageFile]::GetFileFromPathAsync($env:MOTION_OCR_FILE)) ([Windows.Storage.StorageFile])
$stream=Resolve-WinTask ($file.OpenReadAsync()) ([Windows.Storage.Streams.IRandomAccessStreamWithContentType])
try{
 $decoder=Resolve-WinTask ([Windows.Graphics.Imaging.BitmapDecoder]::CreateAsync($stream)) ([Windows.Graphics.Imaging.BitmapDecoder])
 $image=Resolve-WinTask ($decoder.GetSoftwareBitmapAsync()) ([Windows.Graphics.Imaging.SoftwareBitmap])
 $result=Resolve-WinTask ($engine.RecognizeAsync($image)) ([Windows.Media.Ocr.OcrResult])
 $lines=@(foreach($row in $result.Lines){
  $x=$y=1.;$r=$b=0.
  foreach($word in $row.Words){
   $q=$word.BoundingRect
   $x=[Math]::Min($x,$q.X/$image.PixelWidth)
   $r=[Math]::Max($r,($q.X+$q.Width)/$image.PixelWidth)
   $y=[Math]::Min($y,$q.Y/$image.PixelHeight)
   $b=[Math]::Max($b,($q.Y+$q.Height)/$image.PixelHeight)
  }
  [pscustomobject]@{text=$row.Text;rect=@($x,$y,($r-$x),($b-$y))}
 })
 ConvertTo-Json -InputObject $lines -Depth 4 -Compress
} finally {$stream.Dispose()}
