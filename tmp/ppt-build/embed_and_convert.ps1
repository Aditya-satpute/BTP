$ErrorActionPreference = 'Stop'
$source = 'D:\BTP_Project\outputs\BTP_end_term_presentation.pptx'
$mediaPptx = 'D:\BTP_Project\outputs\BTP_end_term_presentation_media.pptx'
$legacy = 'D:\BTP_Project\outputs\BTP_end_term_presentation_revised.ppt'
$render = 'D:\BTP_Project\tmp\ppt-build\final-render'
$original = 'D:\BTP_Project\Videos\1-s2.0-S0735193325003240-mmc1.mp4'
$annotated = 'D:\BTP_Project\artifacts\results\4a6d27d4db2e\annotated.mp4'

New-Item -ItemType Directory -Force -Path $render | Out-Null
$ppt = New-Object -ComObject PowerPoint.Application
$ppt.Visible = -1
try {
    $pres = $ppt.Presentations.Open($source, $false, $false, $false)
    $slide = $pres.Slides.Item(6)
    $null = $slide.Shapes.AddMediaObject2($original, $false, $true, 60, 146.25, 393.75, 232.5)
    $null = $slide.Shapes.AddMediaObject2($annotated, $false, $true, 506.25, 146.25, 393.75, 232.5)
    $pres.SaveAs($mediaPptx, 24)
    $pres.SaveAs($legacy, 1)
    $pres.Close()

    $check = $ppt.Presentations.Open($legacy, $true, $false, $false)
    $check.Export($render, 'PNG', 1280, 720)
    $check.Close()
}
finally {
    $ppt.Quit()
    [System.Runtime.InteropServices.Marshal]::ReleaseComObject($ppt) | Out-Null
}
Get-Item $mediaPptx,$legacy | Select-Object FullName,Length,LastWriteTime
