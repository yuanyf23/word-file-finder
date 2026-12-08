<#
.SYNOPSIS
    发布打包脚本：登记一次构建产物，生成可上传的发行目录与校验文件。

.DESCRIPTION
    把一个已构建好的 exe 登记进 manifest.json（版本 / 大小 / SHA256），
    并产出 dist/v<版本>/ 目录，内含：
        - 发行 exe
        - SHA256SUMS.txt（sha256sum 兼容格式）
        - RELEASE_NOTES.md（发版说明骨架，填完直接贴到 GitHub Release）

    这个脚本只处理"已构建产物"，不负责编译：Word 文件查找器以单文件 exe 分发，
    源码不公开，构建机负责产出 exe，本脚本负责把产物变成可校验、可追溯的发行包。

.EXAMPLE
    pwsh ./scripts/package_release.ps1 -Exe "D:\build\Word文件查找器.exe" -Version 1.1.0
#>
[CmdletBinding()]
param(
    [Parameter(Mandatory = $true, HelpMessage = "构建好的 exe 路径")]
    [string]$Exe,

    [Parameter(Mandatory = $true, HelpMessage = "版本号，不带 v 前缀，如 1.1.0")]
    [ValidatePattern('^\d+\.\d+\.\d+$')]
    [string]$Version,

    [string]$OutDir = "dist",
    [string]$Manifest = "manifest.json",
    [string]$Notes = ""
)

$ErrorActionPreference = "Stop"
$repoRoot = Split-Path -Parent $PSScriptRoot
Set-Location $repoRoot

if (-not (Test-Path -LiteralPath $Exe)) {
    throw "找不到构建产物：$Exe"
}

$exeItem = Get-Item -LiteralPath $Exe
$hash = (Get-FileHash -LiteralPath $exeItem.FullName -Algorithm SHA256).Hash.ToLower()
$size = $exeItem.Length
$fileName = $exeItem.Name

Write-Host "产物   : $fileName" -ForegroundColor Cyan
Write-Host "大小   : $([math]::Round($size / 1MB, 2)) MB ($size 字节)"
Write-Host "SHA256 : $hash"

# ---- 1. 更新 manifest.json ----
if (Test-Path -LiteralPath $Manifest) {
    $data = Get-Content -LiteralPath $Manifest -Raw -Encoding utf8 | ConvertFrom-Json
} else {
    $data = [pscustomobject]@{
        project  = "word-file-finder"
        updated  = (Get-Date -Format "yyyy-MM-dd")
        releases = @()
    }
}

$entry = [pscustomobject]@{
    version = $Version
    file    = $fileName
    size    = $size
    sha256  = $hash
    built   = (Get-Date -Format "yyyy-MM-dd")
    notes   = $Notes
}

$releases = @($data.releases | Where-Object { $_.version -ne $Version })
$releases += $entry
$data.releases = @($releases | Sort-Object { [version]$_.version } -Descending)
$data.updated = (Get-Date -Format "yyyy-MM-dd")

$json = $data | ConvertTo-Json -Depth 6
[System.IO.File]::WriteAllText((Join-Path $repoRoot $Manifest), $json + "`n", (New-Object System.Text.UTF8Encoding($false)))
Write-Host "已更新 $Manifest（v$Version）" -ForegroundColor Green

# ---- 2. 组织发行目录 ----
$targetDir = Join-Path $OutDir "v$Version"
New-Item -ItemType Directory -Force -Path $targetDir | Out-Null

$destExe = Join-Path $targetDir $fileName
Copy-Item -LiteralPath $exeItem.FullName -Destination $destExe -Force

# sha256sum 兼容格式：<hash>  <文件名>
"$hash  $fileName" | Set-Content -LiteralPath (Join-Path $targetDir "SHA256SUMS.txt") -Encoding utf8

# ---- 3. 发版说明骨架 ----
$notePath = Join-Path $targetDir "RELEASE_NOTES.md"
if (-not (Test-Path -LiteralPath $notePath)) {
    @"
## v$Version

$(if ($Notes) { $Notes } else { "（一句话说明这个版本解决了什么）" })

### 变更

- 

### 校验

| 文件 | 大小 | SHA256 |
| --- | --- | --- |
| `$fileName` | $size 字节 | `$hash` |

下载后校验：

``````
python tools/verify_release.py "$fileName"
``````
"@ | Set-Content -LiteralPath $notePath -Encoding utf8
}

Write-Host ""
Write-Host "发行目录已生成：$targetDir" -ForegroundColor Green
Get-ChildItem -LiteralPath $targetDir | ForEach-Object { Write-Host "  - $($_.Name)  ($([math]::Round($_.Length / 1KB, 1)) KB)" }
Write-Host ""
Write-Host "下一步：把 $destExe 拖到 GitHub Release v$Version 的 Assets，并把 RELEASE_NOTES.md 内容贴进说明。"
