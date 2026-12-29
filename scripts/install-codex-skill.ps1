param(
    [Parameter(Mandatory = $false)]
    [ValidateSet("codex", "claude-code", "antigravity", "gemini-cli", "agents", "all-global", "workspace")]
    [string]$Target = "codex",

    [Parameter(Mandatory = $false)]
    [string]$WorkspacePath = ".",

    [switch]$IncludeClaudeWorkspace,

    [switch]$Force
)

$ErrorActionPreference = "Stop"

$repoRoot = Split-Path -Parent $PSScriptRoot
$source = Join-Path (Join-Path $repoRoot "skills") "ai-spec-project-start"

if (-not (Test-Path -LiteralPath $source)) {
    throw "Skill source not found: $source"
}

function Resolve-SkillRoots {
    param([string]$SelectedTarget)
    $codexHome = if ($env:CODEX_HOME) { $env:CODEX_HOME } else { Join-Path $HOME ".codex" }
    $claudeHome = if ($env:CLAUDE_CONFIG_DIR) { $env:CLAUDE_CONFIG_DIR } else { Join-Path $HOME ".claude" }
    $agyHome = if ($env:ANTIGRAVITY_CONFIG_HOME) { $env:ANTIGRAVITY_CONFIG_HOME } else { Join-Path (Join-Path $HOME ".gemini") "config" }
    $geminiHome = if ($env:GEMINI_CLI_HOME) { $env:GEMINI_CLI_HOME } else { Join-Path $HOME ".gemini" }
    $agentsHome = if ($env:AGENTS_HOME) { $env:AGENTS_HOME } else { Join-Path $HOME ".agents" }

    switch ($SelectedTarget) {
        "codex"       { return @( @{ Label = "Codex"; Root = (Join-Path $codexHome "skills") } ) }
        "claude-code" { return @( @{ Label = "Claude Code"; Root = (Join-Path $claudeHome "skills") } ) }
        "antigravity" { return @( @{ Label = "Antigravity"; Root = (Join-Path $agyHome "skills") } ) }
        "gemini-cli"  { return @( @{ Label = "Gemini CLI"; Root = (Join-Path $geminiHome "skills") } ) }
        "agents"      { return @( @{ Label = "Shared Agents (.agents)"; Root = (Join-Path $agentsHome "skills") } ) }
        "all-global"  {
            return @(
                @{ Label = "Codex"; Root = (Join-Path $codexHome "skills") },
                @{ Label = "Claude Code"; Root = (Join-Path $claudeHome "skills") },
                @{ Label = "Antigravity"; Root = (Join-Path $agyHome "skills") },
                @{ Label = "Shared Agents (.agents)"; Root = (Join-Path $agentsHome "skills") }
            )
        }
        "workspace"   {
            $wsRoot = (Resolve-Path -LiteralPath $WorkspacePath).Path
            $entries = @( @{ Label = "Workspace (.agents)"; Root = (Join-Path (Join-Path $wsRoot ".agents") "skills") } )
            if ($IncludeClaudeWorkspace) {
                $entries += @{ Label = "Workspace (.claude)"; Root = (Join-Path (Join-Path $wsRoot ".claude") "skills") }
            }
            return $entries
        }
    }
}

function Move-StagedSkill {
    param([string]$StagedDirectory, [string]$Destination)

    # Windows can briefly deny a directory rename just after its files are copied.
    # Retry only this no-replace move. A concurrent installation always wins.
    foreach ($delay in 0, 40, 80, 160, 320) {
        if ($delay) {
            Start-Sleep -Milliseconds $delay
            $stagedItem = Get-Item -LiteralPath $StagedDirectory -Force
            if (($stagedItem.Attributes -band [System.IO.FileAttributes]::ReparsePoint) -ne 0) {
                throw "Refusing to move a linked stage: $StagedDirectory"
            }
        }
        try {
            [System.IO.Directory]::Move($StagedDirectory, $Destination)
            return
        } catch {
            $code = $_.Exception.GetBaseException().HResult -band 0xffff
            if ($delay -eq 320 -or [Environment]::OSVersion.Platform -ne 'Win32NT' -or
                $code -notin 5, 32, 33 -or (Test-Path -LiteralPath $Destination)) {
                throw
            }
        }
    }
}

foreach ($entry in (Resolve-SkillRoots -SelectedTarget $Target)) {
    $label = $entry.Label
    $targetRoot = [System.IO.Path]::GetFullPath($entry.Root)
    $targetDir = [System.IO.Path]::GetFullPath((Join-Path $targetRoot "ai-spec-project-start"))
    $rootWithSeparator = $targetRoot.TrimEnd([System.IO.Path]::DirectorySeparatorChar, [System.IO.Path]::AltDirectorySeparatorChar) + [System.IO.Path]::DirectorySeparatorChar

    if (-not $targetDir.StartsWith($rootWithSeparator, [System.StringComparison]::OrdinalIgnoreCase)) {
        throw "Refusing to install outside the $label skills directory: $targetDir"
    }

    if (Test-Path -LiteralPath $targetRoot) {
        $rootItem = Get-Item -Force -LiteralPath $targetRoot
        if (($rootItem.Attributes -band [System.IO.FileAttributes]::ReparsePoint) -ne 0) {
            throw "Refusing to install through linked skills root: $targetRoot"
        }
    }
    New-Item -ItemType Directory -Force -Path $targetRoot | Out-Null

    if ((Test-Path -LiteralPath $targetDir) -and -not $Force) {
        throw "Target exists: $targetDir. Re-run with -Force to replace it."
    }

    $stage = Join-Path $targetRoot (".ai-spec-project-start.stage." + [guid]::NewGuid().ToString("N"))
    $backup = $null
    try {
        Copy-Item -LiteralPath $source -Destination $stage -Recurse -Force
        if (-not (Test-Path -LiteralPath (Join-Path $stage "SKILL.md") -PathType Leaf)) {
            throw "Staged skill is incomplete: $stage"
        }

        if (Test-Path -LiteralPath $targetDir) {
            if (-not $Force) {
                throw "Target exists: $targetDir. Re-run with -Force to replace it."
            }
            $targetItem = Get-Item -Force -LiteralPath $targetDir
            if (($targetItem.Attributes -band [System.IO.FileAttributes]::ReparsePoint) -ne 0) {
                throw "Refusing to replace linked skill target: $targetDir"
            }
            if (-not $targetItem.PSIsContainer) {
                throw "Skill target is not a directory: $targetDir"
            }

            $backup = Join-Path $targetRoot (".ai-spec-project-start.backup." + [guid]::NewGuid().ToString("N"))
            [System.IO.Directory]::Move($targetDir, $backup)
            try {
                Move-StagedSkill $stage $targetDir
                $stage = $null
            } catch {
                $replacementError = $_.Exception.Message
                if (-not (Test-Path -LiteralPath $targetDir)) {
                    try {
                        [System.IO.Directory]::Move($backup, $targetDir)
                        $backup = $null
                    } catch {
                        throw "Skill replacement and rollback failed. Previous installation retained at $backup. $replacementError"
                    }
                    throw "Skill replacement failed; the previous installation was restored. $replacementError"
                }
                throw "Skill replacement failed because the target reappeared. Previous installation retained at $backup. $replacementError"
            }
            Remove-Item -LiteralPath $backup -Recurse -Force
            $backup = $null
        } else {
            Move-StagedSkill $stage $targetDir
            $stage = $null
        }
    } finally {
        if ($stage -and (Test-Path -LiteralPath $stage)) {
            Remove-Item -LiteralPath $stage -Recurse -Force
        }
    }

    Write-Host "Installed ai-spec-project-start skill ($label) to $targetDir"
}

if ($Target -eq "codex") {
    Write-Host "Restart Codex or start a new session, then use: `$ai-spec-project-start"
} else {
    Write-Host "Start a new agent session so the installed ai-spec-project-start skill is discovered."
}
