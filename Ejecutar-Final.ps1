param(
    [string[]] $Paginas,
    [ValidateSet('Limpieza', 'Typeo')] [string] $Etapa,
    [string] $Escaladas,
    [switch] $GuiasPSD,
    [switch] $PrepararScript
)

$ErrorActionPreference = 'Stop'
$elapsed = [System.Diagnostics.Stopwatch]::StartNew()
$jobFile = Join-Path $PSScriptRoot 'sesion.json'
$job = Get-Content -Raw -Encoding UTF8 -LiteralPath $jobFile | ConvertFrom-Json
$plan = Get-Content -LiteralPath $job.type -Raw -Encoding UTF8 | ConvertFrom-Json
if ($plan.ready -ne $true -or $plan.translation_complete -ne $true -or !$plan.pages.Count) {
    throw "Plan de rotulacion incompleto: $($job.type)"
}
if ($job.scale_after_cleaning -and !$Etapa) { $Etapa = 'Limpieza' }
if ($Etapa -and !$job.scale_after_cleaning) { throw 'Este lote usa el flujo completo en una sola ejecucion.' }
if (($Etapa -eq 'Typeo') -ne [bool]$Escaladas) { throw 'Usa -Escaladas CARPETA junto con -Etapa Typeo.' }
if ($Paginas.Count) {
    $selectedProjects = @{}
    foreach ($requested in $Paginas) {
        $pageKey = $requested.Replace('\', '/')
        $matchesForPage = @($plan.pages | Where-Object {
            $_.relative_project -eq $pageKey -or ($_.relative_project -split '/')[-2] -eq $pageKey
        })
        if ($matchesForPage.Count -ne 1) {
            throw "Indica el nombre exacto de una pagina del plan. Coincidencias para '$requested': $($matchesForPage.Count)."
        }
        $selectedProjects[$matchesForPage[0].relative_project] = $true
    }
    $plan.pages = @($plan.pages | Where-Object { $selectedProjects.ContainsKey($_.relative_project) })
}
if ($job.output_override) {
    $oldOutput = [IO.Path]::GetFullPath([string]$job.output).TrimEnd([IO.Path]::DirectorySeparatorChar) + [IO.Path]::DirectorySeparatorChar
    foreach ($page in $plan.pages) {
        $oldFile = [IO.Path]::GetFullPath([string]$page.final_psd)
        if (!$oldFile.StartsWith($oldOutput, [StringComparison]::OrdinalIgnoreCase)) {
            throw "PSD fuera de la salida original: $oldFile"
        }
        $page.final_psd = Join-Path $job.output_override $oldFile.Substring($oldOutput.Length)
    }
    $job.output = $job.output_override
}
$job | Add-Member -NotePropertyName resumeKey -NotePropertyValue (
    (Get-FileHash -LiteralPath $job.clean).Hash + (Get-FileHash -LiteralPath $job.type).Hash
)
$cleanResumeKey = $job.resumeKey
if ($job.clean_resume_key) { $cleanResumeKey = $job.clean_resume_key }
if ($Etapa) { $job | Add-Member -NotePropertyName stage -NotePropertyValue $Etapa.ToLowerInvariant() }
if ($Etapa -eq 'Limpieza') {
    $job.resumeKey = $cleanResumeKey
    foreach ($page in $plan.pages) { $page.final_psd = $page.clean_psd }
} elseif ($Etapa -eq 'Typeo') {
    $scaledDir = Get-Item -LiteralPath $Escaladas
    if (!$scaledDir.PSIsContainer) { throw 'Escaladas debe ser una carpeta.' }
    foreach ($page in $plan.pages) {
        if (!(Test-Path -LiteralPath $page.clean_psd -PathType Leaf) -or
            !(Test-Path -LiteralPath $page.clean_receipt -PathType Leaf) -or
            (Get-Content -LiteralPath $page.clean_receipt -Raw).Trim() -ne $cleanResumeKey) {
            throw "Falta completar la limpieza de $($page.scaled_stem)."
        }
        $stem = Join-Path $scaledDir.FullName $page.scaled_stem
        $sources = @('.psd', '.png', '.jpg', '.jpeg', '.tif', '.tiff' | ForEach-Object {
            $path = $stem + $_
            if (Test-Path -LiteralPath $path -PathType Leaf) { Get-Item -LiteralPath $path }
        })
        $janaiPath = $stem + '-mangajanai.png'
        if ($job.pre_typeo_gamma -and (Test-Path -LiteralPath $janaiPath -PathType Leaf)) {
            $sources = @(Get-Item -LiteralPath $janaiPath)
        }
        if ($sources.Count -ne 1) {
            throw "Se requiere un archivo escalado por pagina. Se encontraron $($sources.Count) para $stem."
        }
        if ($sources[0].FullName -eq [IO.Path]::GetFullPath($page.final_psd)) {
            throw "El archivo escalado coincide con el PSD de salida: $stem."
        }
        $page | Add-Member -NotePropertyName scaled_source -NotePropertyValue $sources[0].FullName
        $page | Add-Member -NotePropertyName scaled_hash -NotePropertyValue (Get-FileHash -LiteralPath $sources[0].FullName).Hash
    }
}
$unitFields = @(
    'id', 'kind', 'selected', 'reviewed', 'role', 'translation',
    'balloon_polygon', 'placement_bbox', 'typeo_polygon', 'typeo_bbox',
    'typeo_frame', 'typeo_frame_scale', 'typeo_style', 'typeo_reconstruction_pending',
    'typeo_collision_pending', 'typeo_rotation', 'manga_typography'
)
foreach ($page in $plan.pages) {
    if ($Etapa -and (Get-FileHash -LiteralPath $page.project).Hash -ne $page.project_sha256) {
        throw "La revision cambio. Vuelve a preparar el lote: $($page.project)"
    }
    $project = Get-Content -LiteralPath $page.project -Raw -Encoding UTF8 | ConvertFrom-Json
    if ($page.ready -ne $true -or $project.coverage_reviewed -ne $true) {
        throw "Revision visual pendiente: $($page.project)"
    }
    $units = @($project.units | Where-Object { $_.selected -and $_.role -ne 'editorial' } |
        Select-Object -Property $unitFields)
    foreach ($unit in $units) {
        if ($unit.reviewed -ne $true -or [string]::IsNullOrWhiteSpace($unit.translation)) {
            throw "Rotulacion pendiente en $($page.relative_project) / $($unit.id)"
        }
    }
    if ($Etapa -eq 'Typeo' -and $job.scaled_typeo_ppi -and !$plan.composition_version) {
        $stream = [IO.File]::OpenRead($page.scaled_source)
        try {
            $png = [byte[]]::new(24)
            if ($stream.Read($png, 0, $png.Length) -ne $png.Length -or
                [BitConverter]::ToString($png, 0, 8) -ne '89-50-4E-47-0D-0A-1A-0A' -or
                [Text.Encoding]::ASCII.GetString($png, 12, 4) -ne 'IHDR') {
                throw "El archivo escalado debe ser un PNG valido: $($page.scaled_source)"
            }
        } finally { $stream.Dispose() }
        $width = [Net.IPAddress]::NetworkToHostOrder([BitConverter]::ToInt32($png, 16))
        $height = [Net.IPAddress]::NetworkToHostOrder([BitConverter]::ToInt32($png, 20))
        $scale = [Math]::Min($width / $project.width, $height / $project.height)
        foreach ($unit in $units) {
            $prepared = $page.typeo_previo.PSObject.Properties[$unit.id].Value
            $points = [double]$prepared.size_px * $scale * 72 / [double]$job.scaled_typeo_ppi
            if (!($points -gt 0) -or [double]::IsInfinity($points)) {
                throw "Tamano preparado invalido en $($page.relative_project) / $($unit.id)."
            }
            $prepared | Add-Member -NotePropertyName size_pt -NotePropertyValue (
                $points.ToString('R', [Globalization.CultureInfo]::InvariantCulture)
            )
        }
    }
    $page | Add-Member -NotePropertyName reviewedProject -NotePropertyValue @{
        width = $project.width
        height = $project.height
        raw = $project.raw
        coverage_reviewed = $true
        units = $units
    }
}
if ($Etapa -eq 'Typeo' -and $plan.composition_version -eq 1) {
    $temporaryPlan = [IO.Path]::GetTempFileName()
    try {
        $transfer = @{ pages = @($plan.pages | Select-Object project, project_sha256, relative_project, scaled_source) }
        [IO.File]::WriteAllText($temporaryPlan, ($transfer | ConvertTo-Json -Compress -Depth 5))
        $composer = Join-Path (Split-Path -Parent $job.scripts) 'typeo_plan.py'
        $arguments = @($composer, $temporaryPlan, (Join-Path $PSScriptRoot 'typeo_escalado'))
        if ($job.scaled_typeo_ppi) {
            $arguments += @('--ppi', ([double]$job.scaled_typeo_ppi).ToString([Globalization.CultureInfo]::InvariantCulture))
        }
        $recomposed = & python @arguments
        if ($LASTEXITCODE -ne 0) { throw 'Corrige la composición a la resolución escalada antes de abrir Photoshop.' }
        $recomposed = $recomposed | ConvertFrom-Json
        for ($i = 0; $i -lt $plan.pages.Count; $i++) {
            $plan.pages[$i].typeo_previo = $recomposed.pages[$i]
            $plan.pages[$i] | Add-Member -NotePropertyName typeo_already_scaled -NotePropertyValue $true
        }
    } finally {
        Remove-Item -LiteralPath $temporaryPlan
    }
}
$job | Add-Member -NotePropertyName typePlan -NotePropertyValue $plan
if ($GuiasPSD) { $job | Add-Member -NotePropertyName psdGuides -NotePropertyValue $true }
$progressFile = if ($PrepararScript) {
    Join-Path $PSScriptRoot 'avance_photoshop.txt'
} else {
    $runName = 'avance_photoshop_{0:yyyyMMdd_HHmmss_fff}_{1}.txt' -f (Get-Date), $PID
    Join-Path $PSScriptRoot $runName
}
$job | Add-Member -NotePropertyName progress -NotePropertyValue $progressFile
$jobJSON = $job | ConvertTo-Json -Compress -Depth 16
$jobJSON = [regex]::Replace($jobJSON, '[^\x00-\x7F]', {
    param($match)
    '\u{0:x4}' -f [int][char]$match.Value
})
$js = "var j=$jobJSON; $.global.TRADUTOTAL_JOB=j; try { $.evalFile(File(j.scripts+'/ejecutar_lote.jsx')); } finally { delete $.global.TRADUTOTAL_JOB; }"

if ($PrepararScript) {
    $target = Join-Path $PSScriptRoot 'Ejecutar-en-Photoshop.jsx'
    $quoted = $progressFile.Replace('\', '/').Replace("'", "\'")
    $jsx = "#target photoshop`ntry { $js } catch (error) { var log = File('$quoted'); if (log.open('a')) { log.writeln('ERROR: ' + error.message); log.close(); } throw error; }"
    [IO.File]::WriteAllText($target, $jsx, [Text.UTF8Encoding]::new($false))
    Write-Output $target
    return
}

function Show-NewProgress([string] $Path, [int] $Displayed) {
    $content = Get-Content -LiteralPath $Path -Raw -Encoding UTF8 -ErrorAction SilentlyContinue
    if (!$content) { return $Displayed }
    $lines = $content -split '\r?\n'
    for ($i = $Displayed; $i -lt $lines.Count - 1; $i++) {
        Write-Host $lines[$i]
    }
    return $lines.Count - 1
}

$worker = $null
try {
    Write-Host "Iniciando Photoshop. Páginas: $($plan.pages.Count)."
    Write-Host "Registro de tiempos: $progressFile"
    $worker = Start-Job -ArgumentList $js -ScriptBlock {
        param([string] $PhotoshopScript)
        $ErrorActionPreference = 'Stop'
        $ids = Get-ChildItem -Path 'Registry::HKEY_CLASSES_ROOT\Photoshop.Application*' |
            Where-Object { $_.PSChildName -match '^Photoshop\.Application(\.\d+)?$' }
        $psApp = $null
        foreach ($id in $ids) {
            $cls = Get-Item -LiteralPath ($id.PSPath + '\CLSID') -ErrorAction SilentlyContinue
            if (!$cls) { continue }
            $server = Get-Item -LiteralPath (
                'Registry::HKEY_CLASSES_ROOT\CLSID\' + $cls.GetValue('') + '\LocalServer32'
            ) -ErrorAction SilentlyContinue
            if ($server -and $server.GetValue('') -match 'Photoshop 2025') {
                $psApp = New-Object -ComObject $id.PSChildName
                break
            }
        }
        if (!$psApp -or ([string]$psApp.Version).Split('.')[0] -ne '26') {
            throw 'Photoshop 2025 no está registrado para automatización.'
        }
        $null = $psApp.DoJavaScript($PhotoshopScript)
    }
    $displayed = 0
    while ($worker.State -in 'NotStarted', 'Running') {
        $displayed = Show-NewProgress $progressFile $displayed
        $null = Wait-Job -Job $worker -Timeout 1
    }
    $null = Show-NewProgress $progressFile $displayed
    $null = Receive-Job -Job $worker -ErrorAction Stop
    if ($worker.State -ne 'Completed') { throw 'Photoshop interrumpió el trabajo.' }
    foreach ($page in $plan.pages) {
        if (!(Test-Path -LiteralPath $page.final_psd -PathType Leaf)) { throw "PSD pendiente: $($page.final_psd)" }
    }
    if ($Etapa -eq 'Limpieza') {
        Write-Host 'Limpieza completa. Escala estos PSD manteniendo nombres, subcarpetas y proporcion. Guarda las copias en otra carpeta:'
        $plan.pages | ForEach-Object { Write-Host $_.final_psd }
    } else {
        Write-Host "PSD finales: $($job.output)"
    }
} finally {
    if ($worker) { Remove-Job -Job $worker -Force }
    Write-Host ('Tiempo total del lanzador: {0}' -f $elapsed.Elapsed.ToString('c'))
}
