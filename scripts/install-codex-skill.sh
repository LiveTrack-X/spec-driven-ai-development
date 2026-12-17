#!/usr/bin/env bash
set -euo pipefail

usage() {
  echo "Usage: $0 [--target <codex|claude-code|antigravity|gemini-cli|agents|all-global|workspace>] [--workspace-path <dir>] [--include-claude-workspace] [--force]" >&2
}

target="codex"
workspace_path="."
include_claude_workspace=""
force=""

while [[ $# -gt 0 ]]; do
  case "$1" in
    --force)
      force="--force"
      shift
      ;;
    --target)
      if [[ $# -lt 2 ]]; then
        usage
        exit 1
      fi
      target="$2"
      shift 2
      ;;
    --workspace-path)
      if [[ $# -lt 2 ]]; then
        usage
        exit 1
      fi
      workspace_path="$2"
      shift 2
      ;;
    --include-claude-workspace)
      include_claude_workspace="1"
      shift
      ;;
    *)
      usage
      exit 1
      ;;
  esac
done

script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
repo_root="$(cd "${script_dir}/.." && pwd)"
source_dir="${repo_root}/skills/ai-spec-project-start"

if [[ ! -d "${source_dir}" ]]; then
  echo "Skill source not found: ${source_dir}" >&2
  exit 1
fi

declare -a skill_roots=()
codex_home="${CODEX_HOME:-${HOME}/.codex}"
claude_home="${CLAUDE_CONFIG_DIR:-${HOME}/.claude}"
agy_home="${ANTIGRAVITY_CONFIG_HOME:-${HOME}/.gemini/config}"
gemini_home="${GEMINI_CLI_HOME:-${HOME}/.gemini}"
agents_home="${AGENTS_HOME:-${HOME}/.agents}"

case "${target}" in
  codex)
    skill_roots=("${codex_home}/skills")
    ;;
  claude-code)
    skill_roots=("${claude_home}/skills")
    ;;
  antigravity)
    skill_roots=("${agy_home}/skills")
    ;;
  gemini-cli)
    skill_roots=("${gemini_home}/skills")
    ;;
  agents)
    skill_roots=("${agents_home}/skills")
    ;;
  all-global)
    skill_roots=(
      "${codex_home}/skills"
      "${claude_home}/skills"
      "${agy_home}/skills"
      "${agents_home}/skills"
    )
    ;;
  workspace)
    ws_root="$(cd -- "${workspace_path}" && pwd -P)"
    skill_roots=("${ws_root}/.agents/skills")
    if [[ -n "${include_claude_workspace}" ]]; then
      skill_roots+=("${ws_root}/.claude/skills")
    fi
    ;;
  *)
    usage
    exit 1
    ;;
esac

move_directory_exact() {
  local source_path="$1"
  local destination_path="$2"
  local nested_path

  if mv --help 2>&1 | grep -q -- '--no-target-directory'; then
    mv -T -n -- "${source_path}" "${destination_path}"
    if [[ -e "${source_path}" || -L "${source_path}" ]]; then
      return 1
    fi
    return 0
  fi

  if ! mv -n -- "${source_path}" "${destination_path}"; then
    return 1
  fi
  if [[ -e "${source_path}" || -L "${source_path}" ]]; then
    return 1
  fi
  nested_path="${destination_path}/$(basename "${source_path}")"
  if [[ -e "${nested_path}" || -L "${nested_path}" ]]; then
    if mv -- "${nested_path}" "${source_path}"; then
      return 1
    fi
    echo "Exact move failed; transaction data retained at ${nested_path}." >&2
    return 2
  fi
  return 0
}

install_one_root() {
  local target_root="$1"
  if [[ -L "${target_root}" ]]; then
    echo "Refusing to install through linked skills root: ${target_root}" >&2
    exit 1
  fi
  mkdir -p "${target_root}"
  target_root="$(cd "${target_root}" && pwd -P)"
  local target_dir="${target_root}/ai-spec-project-start"

  case "${target_dir}" in
    "${target_root}/"*) ;;
    *)
      echo "Refusing to install outside the skills directory: ${target_dir}" >&2
      exit 1
      ;;
  esac

  if [[ -L "${target_dir}" ]]; then
    echo "Refusing to replace linked skill target: ${target_dir}" >&2
    exit 1
  fi
  if [[ -e "${target_dir}" && ! -d "${target_dir}" ]]; then
    echo "Skill target is not a directory: ${target_dir}" >&2
    exit 1
  fi

  if [[ -e "${target_dir}" && "${force}" != "--force" ]]; then
    echo "Target exists: ${target_dir}. Re-run with --force to replace it." >&2
    exit 1
  fi

  local stage_dir
  local backup_dir=""
  stage_dir="$(mktemp -d "${target_root}/.ai-spec-project-start.stage.XXXXXX")"

  cp -R "${source_dir}/." "${stage_dir}/"
  if [[ ! -f "${stage_dir}/SKILL.md" ]]; then
    rm -rf -- "${stage_dir}"
    echo "Staged skill is incomplete: ${stage_dir}" >&2
    exit 1
  fi

  if [[ -e "${target_dir}" ]]; then
    backup_dir="$(mktemp -d "${target_root}/.ai-spec-project-start.backup.XXXXXX")"
    rmdir -- "${backup_dir}"
    move_directory_exact "${target_dir}" "${backup_dir}"
    if ! move_directory_exact "${stage_dir}" "${target_dir}"; then
      rm -rf -- "${stage_dir}"
      if move_directory_exact "${backup_dir}" "${target_dir}"; then
        echo "Skill replacement failed; the previous installation was restored." >&2
      else
        echo "Skill replacement and rollback failed. Previous installation retained at ${backup_dir}." >&2
      fi
      exit 1
    fi
    rm -rf -- "${backup_dir}"
  else
    if ! move_directory_exact "${stage_dir}" "${target_dir}"; then
      rm -rf -- "${stage_dir}"
      echo "Skill installation failed because the exact target path was not available." >&2
      exit 1
    fi
  fi

  echo "Installed ai-spec-project-start skill to ${target_dir}"
}

for root in "${skill_roots[@]}"; do
  install_one_root "${root}"
done

if [[ "${target}" == "codex" ]]; then
  echo 'Restart Codex or start a new session, then use: $ai-spec-project-start'
else
  echo "Start a new agent session so the installed ai-spec-project-start skill is discovered."
fi
