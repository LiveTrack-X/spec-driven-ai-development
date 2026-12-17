param(
    [Parameter(Mandatory = $true)]
    [ValidateSet("codex", "claude-code", "claude-rules", "gemini-cli", "antigravity", "cursor", "windsurf", "cline", "github-copilot", "generic")]
    [string]$Adapter,

    [Parameter(Mandatory = $false)]
    [string]$TargetPath = ".",

    [switch]$Force,

    [switch]$DiscardProjectRules,

    [switch]$SyncProjectRules
)

$ErrorActionPreference = "Stop"
$utf8NoBom = [System.Text.UTF8Encoding]::new($false)

function Get-ProjectRulesBlock {
    param([string]$Text, [string]$Label)
    $normalized = $Text.Replace("`r`n", "`n")
    $lines = $normalized.Split([string[]]@("`n"), [System.StringSplitOptions]::None)
    $starts = @()
    $ends = @()
    for ($i = 0; $i -lt $lines.Length; $i++) {
        if ($lines[$i] -eq "<!-- project-rules:start -->") { $starts += $i }
        elseif ($lines[$i] -eq "<!-- project-rules:end -->") { $ends += $i }
    }
    if ($starts.Count -eq 0 -and $ends.Count -eq 0) {
        return $null
    }
    if ($starts.Count -ne 1 -or $ends.Count -ne 1 -or $starts[0] -ge $ends[0]) {
        throw "Malformed project-rules markers in $Label. Repair the markers or pass -DiscardProjectRules."
    }
    return ($lines[$starts[0]..$ends[0]] -join "`n")
}

function Join-RelativeSegments {
    param([string]$Base, [string]$Relative)
    $current = $Base
    foreach ($part in ($Relative -split '[\\/]')) {
        if ($part) {
            $current = Join-Path $current $part
        }
    }
    return $current
}

$repoRoot = Split-Path -Parent $PSScriptRoot
$targetRoot = (Resolve-Path -LiteralPath $TargetPath).Path

$copies = @{
    "codex" = @(
        @{ Source = "adapters\codex\AGENTS.md"; Target = "AGENTS.md" }
    )
    "claude-code" = @(
        @{ Source = "adapters\claude-code\CLAUDE.md"; Target = "CLAUDE.md" }
    )
    "claude-rules" = @(
        @{ Source = "adapters\claude-code\CLAUDE.md"; Target = ".claude\rules\sdad.md" }
    )
    "gemini-cli" = @(
        @{ Source = "adapters\gemini-cli\GEMINI.md"; Target = "GEMINI.md" }
    )
    "antigravity" = @(
        @{ Source = "adapters\generic\AI-SESSION-INSTRUCTIONS.md"; Target = ".agents\rules\sdad.md" }
    )
    "cursor" = @(
        @{ Source = "adapters\cursor\.cursor\rules\spec-driven-ai-development.mdc"; Target = ".cursor\rules\spec-driven-ai-development.mdc" }
    )
    "windsurf" = @(
        @{ Source = "adapters\generic\AI-SESSION-INSTRUCTIONS.md"; Target = ".windsurf\rules\sdad.md" }
    )
    "cline" = @(
        @{ Source = "adapters\generic\AI-SESSION-INSTRUCTIONS.md"; Target = ".clinerules\sdad.md" }
    )
    "github-copilot" = @(
        @{ Source = "adapters\github-copilot\.github\copilot-instructions.md"; Target = ".github\copilot-instructions.md" }
    )
    "generic" = @(
        @{ Source = "adapters\generic\AI-SESSION-INSTRUCTIONS.md"; Target = "AI-SESSION-INSTRUCTIONS.md" }
    )
}

$siblingRuleCandidates = @(
    "AGENTS.md",
    "CLAUDE.md",
    ".claude\rules\sdad.md",
    "GEMINI.md",
    ".agents\rules\sdad.md",
    ".cursor\rules\spec-driven-ai-development.mdc",
    ".windsurf\rules\sdad.md",
    ".clinerules\sdad.md",
    ".github\copilot-instructions.md",
    "AI-SESSION-INSTRUCTIONS.md"
)

foreach ($copy in $copies[$Adapter]) {
    $source = Join-RelativeSegments -Base $repoRoot -Relative $copy.Source
    $target = Join-RelativeSegments -Base $targetRoot -Relative $copy.Target

    if (-not (Test-Path -LiteralPath $source)) {
        throw "Adapter source not found: $source"
    }

    $targetParts = $copy.Target -split '[\\/]'
    $targetDir = $targetRoot
    for ($index = 0; $index -lt $targetParts.Length - 1; $index++) {
        $targetDir = Join-Path $targetDir $targetParts[$index]
        if (Test-Path -LiteralPath $targetDir) {
            $targetDirItem = Get-Item -Force -LiteralPath $targetDir
            if (($targetDirItem.Attributes -band [System.IO.FileAttributes]::ReparsePoint) -ne 0) {
                throw "Refusing to install through linked path: $targetDir"
            }
            if (-not $targetDirItem.PSIsContainer) {
                throw "Adapter target parent is not a directory: $targetDir"
            }
        } else {
            New-Item -ItemType Directory -Path $targetDir | Out-Null
        }
    }

    $targetItem = Get-Item -Force -LiteralPath $target -ErrorAction SilentlyContinue
    if ($targetItem) {
        if (($targetItem.Attributes -band [System.IO.FileAttributes]::ReparsePoint) -ne 0) {
            throw "Refusing to install through linked path: $target"
        }
        if ($targetItem.PSIsContainer) {
            throw "Adapter target is a directory, not a file: $target"
        }
    }

    if ($targetItem -and -not $Force) {
        throw "Target exists: $target. Re-run with -Force to overwrite."
    }

    $stage = Join-Path $targetDir (".sdad-adapter.stage." + [guid]::NewGuid().ToString("N") + ".tmp")
    $backup = $null
    $preserveBackup = $false
    try {
        Copy-Item -LiteralPath $source -Destination $stage -Force
        $blockToApply = $null
        if (-not $DiscardProjectRules) {
            if ($targetItem -and $Force) {
                $existingText = [System.IO.File]::ReadAllText($target, $utf8NoBom)
                $blockToApply = Get-ProjectRulesBlock -Text $existingText -Label $target
            }
            if (($null -eq $blockToApply -or $blockToApply -eq "<!-- project-rules:start -->`n<!-- project-rules:end -->") -and $SyncProjectRules) {
                foreach ($relCandidate in $siblingRuleCandidates) {
                    $candidatePath = Join-RelativeSegments -Base $targetRoot -Relative $relCandidate
                    if ($candidatePath -eq $target -or -not (Test-Path -LiteralPath $candidatePath -PathType Leaf)) { continue }
                    $candItem = Get-Item -Force -LiteralPath $candidatePath
                    if (($candItem.Attributes -band [System.IO.FileAttributes]::ReparsePoint) -ne 0) { continue }
                    $candBlock = Get-ProjectRulesBlock -Text ([System.IO.File]::ReadAllText($candidatePath, $utf8NoBom)) -Label $candidatePath
                    if ($null -ne $candBlock -and $candBlock -ne "<!-- project-rules:start -->`n<!-- project-rules:end -->") {
                        $blockToApply = $candBlock
                        break
                    }
                }
            }
        }
        if ($null -ne $blockToApply -and $blockToApply -ne "<!-- project-rules:start -->`n<!-- project-rules:end -->") {
            $sourceText = [System.IO.File]::ReadAllText($stage, $utf8NoBom).Replace("`r`n", "`n")
            $emptySlot = "<!-- project-rules:start -->`n<!-- project-rules:end -->"
            if (-not $sourceText.Contains($emptySlot)) {
                throw "Adapter source is missing the project-rules slot: $source"
            }
            $merged = $sourceText.Replace($emptySlot, $blockToApply)
            [System.IO.File]::WriteAllBytes($stage, $utf8NoBom.GetBytes($merged))
        }
        if ($targetItem -and $targetItem.IsReadOnly) {
            $backup = $stage + ".previous"
            [System.IO.File]::Move($target, $backup)
            try {
                [System.IO.File]::Move($stage, $target)
                $stage = $null
            } catch {
                $replacementError = $_.Exception.Message
                if (-not (Test-Path -LiteralPath $target)) {
                    try {
                        [System.IO.File]::Move($backup, $target)
                        $backup = $null
                    } catch {
                        $preserveBackup = $true
                        throw "Adapter replacement and rollback failed. Previous file retained at $backup. $replacementError"
                    }
                    throw "Adapter replacement failed; the previous file was restored. $replacementError"
                }
                $preserveBackup = $true
                throw "Adapter replacement failed because the target reappeared. Previous file retained at $backup. $replacementError"
            }
            Remove-Item -LiteralPath $backup -Force
            $backup = $null
        } elseif ($targetItem) {
            $backup = $stage + ".previous"
            [System.IO.File]::Replace($stage, $target, $backup)
            $stage = $null
            Remove-Item -LiteralPath $backup -Force
            $backup = $null
        } else {
            [System.IO.File]::Move($stage, $target)
            $stage = $null
        }
    } finally {
        if ($stage -and (Test-Path -LiteralPath $stage)) {
            Remove-Item -LiteralPath $stage -Force
        }
        if (-not $preserveBackup -and $backup -and (Test-Path -LiteralPath $backup)) {
            Remove-Item -LiteralPath $backup -Force
        }
    }
    Write-Host "Installed $Adapter adapter file: $target"
}

$agyOverlap = @("AGENTS.md", "GEMINI.md", ".agents/rules/sdad.md") | Where-Object { Test-Path -LiteralPath (Join-RelativeSegments -Base $targetRoot -Relative $_) -PathType Leaf }
if ($agyOverlap.Count -gt 1) {
    Write-Host ("Note: Antigravity loads {0} simultaneously; share a single file (for example AGENTS.md + CLAUDE.md) to avoid duplicate context." -f ($agyOverlap -join ", "))
}
$claudeOverlap = @("CLAUDE.md", ".claude/rules/sdad.md") | Where-Object { Test-Path -LiteralPath (Join-RelativeSegments -Base $targetRoot -Relative $_) -PathType Leaf }
if ($claudeOverlap.Count -gt 1) {
    Write-Host ("Note: Claude Code loads {0} simultaneously; keep only one Claude instruction file to avoid duplicate context." -f ($claudeOverlap -join ", "))
}

Write-Host "Done. Review the installed file and adapt project-specific paths if needed."
