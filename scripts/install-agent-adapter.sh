#!/usr/bin/env bash
set -euo pipefail

usage() {
  echo "Usage: $0 <codex|claude-code|claude-rules|gemini-cli|antigravity|cursor|windsurf|cline|github-copilot|generic> [target-path] [--force] [--discard-project-rules] [--sync-project-rules]" >&2
}

if [[ $# -lt 1 ]]; then
  usage
  exit 1
fi

adapter="$1"
shift
target_root="."
force=""
discard_project_rules=""
sync_project_rules=""

if [[ $# -gt 0 && "$1" != --* ]]; then
  target_root="$1"
  shift
fi
while [[ $# -gt 0 ]]; do
  case "$1" in
    --force)
      force="--force"
      shift
      ;;
    --discard-project-rules)
      discard_project_rules="1"
      shift
      ;;
    --sync-project-rules)
      sync_project_rules="1"
      shift
      ;;
    *)
      usage
      exit 1
      ;;
  esac
done

script_dir="$(cd -- "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
repo_root="$(cd -- "${script_dir}/.." && pwd -P)"
target_root="$(cd -- "${target_root}" && pwd -P)"

case "${adapter}" in
  codex)
    source_rel="adapters/codex/AGENTS.md"
    target_rel="AGENTS.md"
    ;;
  claude-code)
    source_rel="adapters/claude-code/CLAUDE.md"
    target_rel="CLAUDE.md"
    ;;
  claude-rules)
    source_rel="adapters/claude-code/CLAUDE.md"
    target_rel=".claude/rules/sdad.md"
    ;;
  gemini-cli)
    source_rel="adapters/gemini-cli/GEMINI.md"
    target_rel="GEMINI.md"
    ;;
  antigravity)
    source_rel="adapters/generic/AI-SESSION-INSTRUCTIONS.md"
    target_rel=".agents/rules/sdad.md"
    ;;
  cursor)
    source_rel="adapters/cursor/.cursor/rules/spec-driven-ai-development.mdc"
    target_rel=".cursor/rules/spec-driven-ai-development.mdc"
    ;;
  windsurf)
    source_rel="adapters/generic/AI-SESSION-INSTRUCTIONS.md"
    target_rel=".windsurf/rules/sdad.md"
    ;;
  cline)
    source_rel="adapters/generic/AI-SESSION-INSTRUCTIONS.md"
    target_rel=".clinerules/sdad.md"
    ;;
  github-copilot)
    source_rel="adapters/github-copilot/.github/copilot-instructions.md"
    target_rel=".github/copilot-instructions.md"
    ;;
  generic)
    source_rel="adapters/generic/AI-SESSION-INSTRUCTIONS.md"
    target_rel="AI-SESSION-INSTRUCTIONS.md"
    ;;
  *)
    usage
    exit 1
    ;;
esac

source_path="${repo_root}/${source_rel}"

if [[ ! -f "${source_path}" ]]; then
  echo "Adapter source not found: ${source_path}" >&2
  exit 1
fi

target_parent_rel="$(dirname "${target_rel}")"
current_parent="${target_root}"
if [[ "${target_parent_rel}" != "." ]]; then
  IFS='/' read -r -a parent_parts <<< "${target_parent_rel}"
  for part in "${parent_parts[@]}"; do
    next_parent="${current_parent}/${part}"
    if [[ -L "${next_parent}" ]]; then
      echo "Refusing to install through linked path: ${next_parent}" >&2
      exit 1
    fi
    if [[ -e "${next_parent}" && ! -d "${next_parent}" ]]; then
      echo "Adapter target parent is not a directory: ${next_parent}" >&2
      exit 1
    fi
    if [[ ! -e "${next_parent}" ]]; then
      mkdir -- "${next_parent}"
    fi
    current_parent="${next_parent}"
  done
fi

target_path="${current_parent}/$(basename "${target_rel}")"
if [[ -L "${target_path}" ]]; then
  echo "Refusing to install through linked path: ${target_path}" >&2
  exit 1
fi
if [[ -d "${target_path}" ]]; then
  echo "Adapter target is a directory, not a file: ${target_path}" >&2
  exit 1
fi

if [[ -e "${target_path}" && "${force}" != "--force" ]]; then
  echo "Target exists: ${target_path}. Re-run with --force to overwrite." >&2
  exit 1
fi

stage_dir="$(mktemp -d "${current_parent}/.sdad-adapter.stage.XXXXXX")"
stage_path="${stage_dir}/$(basename "${target_rel}")"
expected_path="${stage_dir}/expected.$(basename "${target_rel}")"
rules_path="${stage_dir}/project-rules.block"
cleanup() {
  rm -rf -- "${stage_dir}"
}
trap cleanup EXIT

cp -- "${source_path}" "${stage_path}"
extract_rules_source=""
if [[ -z "${discard_project_rules}" ]]; then
  if [[ -e "${target_path}" && "${force}" == "--force" ]]; then
    marker_state="$(awk '
      { sub(/\r$/, "", $0) }
      $0 == "<!-- project-rules:start -->" { starts++; start_line = NR }
      $0 == "<!-- project-rules:end -->" { ends++; end_line = NR }
      END {
        if (starts == 0 && ends == 0) print "none";
        else if (starts == 1 && ends == 1 && start_line < end_line) print "valid";
        else print "malformed";
      }
    ' "${target_path}")"
    if [[ "${marker_state}" == "malformed" ]]; then
      echo "Malformed project-rules markers in ${target_path}. Repair the markers or pass --discard-project-rules." >&2
      exit 1
    fi
    if [[ "${marker_state}" == "valid" ]]; then
      has_inner="$(awk '
        { sub(/\r$/, "", $0) }
        $0 == "<!-- project-rules:start -->" { capture = 1; next }
        $0 == "<!-- project-rules:end -->" { capture = 0; next }
        capture && $0 ~ /[^[:space:]]/ { found = 1 }
        END { print (found ? "1" : "0") }
      ' "${target_path}")"
      if [[ "${has_inner}" == "1" ]]; then
        extract_rules_source="${target_path}"
      fi
    fi
  fi
  if [[ -z "${extract_rules_source}" && -n "${sync_project_rules}" ]]; then
    for cand_rel in "AGENTS.md" "CLAUDE.md" ".claude/rules/sdad.md" "GEMINI.md" ".agents/rules/sdad.md" ".cursor/rules/spec-driven-ai-development.mdc" ".windsurf/rules/sdad.md" ".clinerules/sdad.md" ".github/copilot-instructions.md" "AI-SESSION-INSTRUCTIONS.md"; do
      cand_path="${target_root}/${cand_rel}"
      if [[ "${cand_path}" == "${target_path}" || ! -f "${cand_path}" || -L "${cand_path}" ]]; then
        continue
      fi
      cand_valid="$(awk '
        { sub(/\r$/, "", $0) }
        $0 == "<!-- project-rules:start -->" { starts++; start_line = NR; capture = 1; next }
        $0 == "<!-- project-rules:end -->" { ends++; end_line = NR; capture = 0; next }
        capture && $0 ~ /[^[:space:]]/ { found = 1 }
        END {
          if (starts == 1 && ends == 1 && start_line < end_line && found) print "1";
          else print "0";
        }
      ' "${cand_path}")"
      if [[ "${cand_valid}" == "1" ]]; then
        extract_rules_source="${cand_path}"
        break
      fi
    done
  fi
  if [[ -n "${extract_rules_source}" ]]; then
    awk '
      { sub(/\r$/, "", $0) }
      $0 == "<!-- project-rules:start -->" { capture = 1 }
      capture { print $0 }
      $0 == "<!-- project-rules:end -->" { capture = 0 }
    ' "${extract_rules_source}" > "${rules_path}"
    awk -v rules_file="${rules_path}" '
      $0 == "<!-- project-rules:start -->" {
        while ((getline line < rules_file) > 0) print line
        close(rules_file)
        skip = 1
        next
      }
      skip && $0 == "<!-- project-rules:end -->" {
        skip = 0
        next
      }
      !skip { print $0 }
    ' "${source_path}" > "${stage_path}"
  fi
fi
cp -- "${stage_path}" "${expected_path}"
if [[ "${force}" == "--force" ]]; then
  mv -f -- "${stage_path}" "${target_path}"
else
  if ! ln -- "${stage_path}" "${target_path}"; then
    echo "Target appeared during installation: ${target_path}. Nothing was overwritten." >&2
    exit 1
  fi
fi

if [[ ! -f "${target_path}" ]] || ! cmp -s -- "${expected_path}" "${target_path}"; then
  nested_stage="${target_path}/$(basename "${stage_path}")"
  if [[ -f "${nested_stage}" ]] && cmp -s -- "${expected_path}" "${nested_stage}"; then
    rm -- "${nested_stage}"
  fi
  echo "Adapter publication did not create the exact target file: ${target_path}" >&2
  exit 1
fi
rm -f -- "${expected_path}" "${rules_path}"
if [[ -e "${stage_path}" ]]; then
  rm -- "${stage_path}"
fi
rmdir -- "${stage_dir}"
trap - EXIT

echo "Installed ${adapter} adapter file: ${target_path}"
agy_count=0
for rel in "AGENTS.md" "GEMINI.md" ".agents/rules/sdad.md"; do
  if [[ -f "${target_root}/${rel}" ]]; then
    agy_count=$((agy_count + 1))
  fi
done
if [[ "${agy_count}" -gt 1 ]]; then
  echo "Note: Antigravity loads AGENTS.md, GEMINI.md, and .agents/rules/sdad.md simultaneously; share a single file (for example AGENTS.md + CLAUDE.md) to avoid duplicate context."
fi
if [[ -f "${target_root}/CLAUDE.md" && -f "${target_root}/.claude/rules/sdad.md" ]]; then
  echo "Note: Claude Code loads CLAUDE.md and .claude/rules/sdad.md simultaneously; keep only one Claude instruction file to avoid duplicate context."
fi
echo "Done. Review the installed file and adapt project-specific paths if needed."
