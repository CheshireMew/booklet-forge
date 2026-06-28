param(
    [string]$SkillName = "article-to-pdf-booklet",
    [string]$RepoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path,
    [string]$CodexSkillsRoot = "$env:USERPROFILE\.codex\skills"
)

$ErrorActionPreference = "Stop"

$target = Join-Path $RepoRoot "skills\$SkillName"
$link = Join-Path $CodexSkillsRoot $SkillName

if (-not (Test-Path -LiteralPath $target)) {
    throw "Skill target not found: $target"
}

New-Item -ItemType Directory -Force -Path $CodexSkillsRoot | Out-Null

if (Test-Path -LiteralPath $link) {
    $item = Get-Item -LiteralPath $link
    if ($item.LinkType -eq "Junction" -or $item.LinkType -eq "SymbolicLink") {
        Remove-Item -LiteralPath $link -Force
    } else {
        $backup = "$link.backup-$(Get-Date -Format yyyyMMddHHmmss)"
        Rename-Item -LiteralPath $link -NewName (Split-Path -Leaf $backup)
        Write-Host "Backed up existing skill to $backup"
    }
}

New-Item -ItemType Junction -Path $link -Target $target | Out-Null
Write-Host "Linked $link -> $target"
