#!/usr/bin/env bash
set -euo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
RULE_SRC="$REPO_DIR/rules/engineering-core.md"
SKILLS=(eng-bootstrap eng-refactor eng-audit)
METRICS_SRC="$REPO_DIR/scripts/eng-metrics"
METRICS_DST="$HOME/.local/bin/eng-metrics"

AGENTS_DIR="$HOME/.agents"
AGENTS_RULES_DIR="$AGENTS_DIR/rules"
AGENTS_SKILLS_DIR="$AGENTS_DIR/skills"

BEGIN_L1="<!-- BEGIN principles-and-best-practices:layer1 -->"
END_L1="<!-- END principles-and-best-practices:layer1 -->"

usage() {
  cat <<'EOF'
Usage:
  ./install.sh [global]                Install Layer 1 rule, Layer 3 skills, and eng-metrics
  ./install.sh init <dir> [preset]     Add Layer 2 profile to a project repo
                                       Presets: generic (default), backend-api,
                                                frontend-ui, cli-tool, fullstack
  ./install.sh uninstall               Remove installed symlinks and Layer 1 blocks
EOF
}

require_python() {
  if ! command -v python3 >/dev/null 2>&1; then
    echo "Error: python3 is required to safely update AGENTS.md/CLAUDE.md." >&2
    exit 1
  fi
}

upsert_block() {
  local target_file="$1"
  local source_file="$2"
  local begin_marker="$3"
  local end_marker="$4"

  require_python
  mkdir -p "$(dirname "$target_file")"
  touch "$target_file"

  python3 - "$target_file" "$source_file" "$begin_marker" "$end_marker" <<'PY'
import sys
from pathlib import Path

target_path, source_path, begin_m, end_m = sys.argv[1:5]
target = Path(target_path)
content = target.read_text(encoding="utf-8")
payload = Path(source_path).read_text(encoding="utf-8").strip()
block = f"{begin_m}\n{payload}\n{end_m}"

n_begin, n_end = content.count(begin_m), content.count(end_m)
start, end = content.find(begin_m), content.find(end_m)

if (n_begin, n_end) == (1, 1) and end > start:
    updated = content[:start] + block + content[end + len(end_m):]
elif (n_begin, n_end) != (0, 0):
    sys.exit(f"Error: malformed markers in {target_path}")
elif not content.strip():
    updated = block + "\n"
else:
    updated = content.rstrip() + "\n\n" + block + "\n"

target.write_text(updated, encoding="utf-8")
PY
}

remove_block() {
  local target_file="$1"
  local begin_marker="$2"
  local end_marker="$3"

  [ -f "$target_file" ] || return 0
  require_python

  python3 - "$target_file" "$begin_marker" "$end_marker" <<'PY'

import sys
from pathlib import Path

target_path, begin_m, end_m = sys.argv[1:4]
target = Path(target_path)
content = target.read_text(encoding="utf-8")

n_begin, n_end = content.count(begin_m), content.count(end_m)
start, end = content.find(begin_m), content.find(end_m)

if (n_begin, n_end) == (0, 0):
    sys.exit(0)
if (n_begin, n_end) != (1, 1) or end < start:
    sys.exit(f"Error: malformed markers in {target_path}")

before = content[:start].strip()
after = content[end + len(end_m):].strip()
parts = [p for p in (before, after) if p]
updated = ("\n\n".join(parts) + "\n") if parts else ""
target.write_text(updated, encoding="utf-8")
PY
}

append_line_if_missing() {
  local target_file="$1"
  local line="$2"
  local pattern="$3"

  mkdir -p "$(dirname "$target_file")"
  touch "$target_file"

  if ! grep -qE "$pattern" "$target_file"; then
    if [ -s "$target_file" ]; then
      printf '\n%s\n' "$line" >> "$target_file"
    else
      printf '%s\n' "$line" >> "$target_file"
    fi
  fi
}

link_skill_to_dir() {
  local skill_name="$1"
  local target_dir="$2"

  [ -d "$target_dir" ] || return 0

  local src_real dst_real
  src_real="$(realpath "$AGENTS_SKILLS_DIR")"
  dst_real="$(realpath "$target_dir")"

  if [ "$src_real" = "$dst_real" ]; then
    return 0
  fi

  if [ -e "$target_dir/$skill_name" ] && [ ! -L "$target_dir/$skill_name" ]; then
    echo "Warning: $target_dir/$skill_name is a real directory, not a link; left as is (move it away and rerun)" >&2
    return 0
  fi
  ln -sfn "$AGENTS_SKILLS_DIR/$skill_name" "$target_dir/$skill_name"
}

cmd_global() {
  if [ ! -f "$RULE_SRC" ]; then
    echo "Error: missing $RULE_SRC" >&2
    exit 1
  fi

  mkdir -p "$AGENTS_RULES_DIR" "$AGENTS_SKILLS_DIR"

  # Layer 1 rule symlink
  ln -sfn "$RULE_SRC" "$AGENTS_RULES_DIR/engineering-core.md"
  echo "[ok] Linked rule -> $AGENTS_RULES_DIR/engineering-core.md"

  # Layer 3 skill symlinks. Antigravity (agy >= 1.5.16) discovers $AGENTS_SKILLS_DIR by itself;
  # a second link in ~/.gemini/config/skills would load every skill twice.
  local agent_skill_dirs=(
    "$HOME/.claude/skills"
    "$HOME/.cursor/skills"
    "$HOME/.codex/skills"
  )

  for s in "${SKILLS[@]}"; do
    if [ ! -f "$REPO_DIR/skills/$s/SKILL.md" ]; then
      echo "Warning: missing $REPO_DIR/skills/$s/SKILL.md (skipped)" >&2
      continue
    fi
    if [ -e "$AGENTS_SKILLS_DIR/$s" ] && [ ! -L "$AGENTS_SKILLS_DIR/$s" ]; then
      echo "Warning: $AGENTS_SKILLS_DIR/$s is a real directory, not a link; skill $s not installed (move it away and rerun)" >&2
      continue
    fi
    ln -sfn "$REPO_DIR/skills/$s" "$AGENTS_SKILLS_DIR/$s"
    for dir in "${agent_skill_dirs[@]}"; do
      link_skill_to_dir "$s" "$dir"
    done
    echo "[ok] Linked skill -> $s"
  done

  # Metrics CLI
  mkdir -p "$(dirname "$METRICS_DST")"
  ln -sfn "$METRICS_SRC" "$METRICS_DST"
  echo "[ok] Linked eng-metrics -> $METRICS_DST"
  case ":$PATH:" in
    *":$(dirname "$METRICS_DST"):"*) ;;
    *) echo "Warning: $(dirname "$METRICS_DST") is not in PATH; agents will not find eng-metrics." >&2 ;;
  esac

  # Claude Code global import
  if [ -d "$HOME/.claude" ]; then
    append_line_if_missing \
      "$HOME/.claude/CLAUDE.md" \
      "@~/.agents/rules/engineering-core.md" \
      '^@.*engineering-core\.md$'
    echo "[ok] Ensured Layer 1 import in $HOME/.claude/CLAUDE.md"
  fi

  # Antigravity / Gemini AGENTS.md inline block
  if [ -d "$HOME/.gemini" ]; then
    upsert_block "$HOME/.gemini/AGENTS.md" "$RULE_SRC" "$BEGIN_L1" "$END_L1"
    echo "[ok] Synced Layer 1 block in $HOME/.gemini/AGENTS.md"
  fi

  # Codex global AGENTS.md inline block
  if [ -d "$HOME/.codex" ]; then
    upsert_block "$HOME/.codex/AGENTS.md" "$RULE_SRC" "$BEGIN_L1" "$END_L1"
    echo "[ok] Synced Layer 1 block in $HOME/.codex/AGENTS.md"
  fi
}

resolve_template() {
  local preset="${1:-generic}"
  if [ "$preset" = "generic" ]; then
    if [ -f "$REPO_DIR/templates/project-profile.md" ]; then
      echo "$REPO_DIR/templates/project-profile.md"
    else
      echo "Error: generic template not found in $REPO_DIR/templates/" >&2
      exit 1
    fi
  else
    local path="$REPO_DIR/templates/presets/${preset}.md"
    if [ ! -f "$path" ]; then
      echo "Error: unknown preset '$preset'. Available: generic, backend-api, frontend-ui, cli-tool, fullstack" >&2
      exit 1
    fi
    echo "$path"
  fi
}

cmd_init() {
  local target_dir="${1:-}"
  local preset="${2:-generic}"

  if [ -z "$target_dir" ] || [ ! -d "$target_dir" ]; then
    echo "Error: target directory '$target_dir' does not exist." >&2
    usage
    exit 1
  fi

  local tpl
  tpl="$(resolve_template "$preset")"
  local agents_md="$target_dir/AGENTS.md"
  local claude_md="$target_dir/CLAUDE.md"

  if [ -f "$agents_md" ] && grep -q "## Project Architecture Profile" "$agents_md"; then
    echo "[skip] $agents_md already contains a Project Architecture Profile."
  elif [ -f "$agents_md" ]; then
    printf '\n' >> "$agents_md"
    cat "$tpl" >> "$agents_md"
    echo "[ok] Appended '$preset' Layer 2 profile to $agents_md"
  else
    cp "$tpl" "$agents_md"
    echo "[ok] Created $agents_md from '$preset' preset"
  fi

  append_line_if_missing "$claude_md" "@./AGENTS.md" '^@\./AGENTS\.md$'
  echo "[ok] Ensured @./AGENTS.md import in $claude_md"
}

remove_managed_link() {
  local path="$1"
  [ -e "$path" ] || [ -L "$path" ] || return 0

  local resolved
  resolved="$(realpath -m "$path")"
  if [ -L "$path" ] && [[ "$resolved" == "$REPO_DIR"/* ]]; then
    rm -f "$path"
  else
    echo "[skip] $path (not managed by this repo)"
  fi
}

cmd_uninstall() {
  remove_managed_link "$AGENTS_RULES_DIR/engineering-core.md"
  remove_managed_link "$METRICS_DST"

  # Agent dirs link through $AGENTS_SKILLS_DIR, so it goes last. ~/.gemini/config/skills stays
  # here to remove links left by older installs.
  local skill_dirs=(
    "$HOME/.claude/skills"
    "$HOME/.gemini/config/skills"
    "$HOME/.cursor/skills"
    "$HOME/.codex/skills"
    "$AGENTS_SKILLS_DIR"
  )

  for dir in "${skill_dirs[@]}"; do
    for s in "${SKILLS[@]}"; do
      remove_managed_link "$dir/$s"
    done
  done

  if [ -f "$HOME/.claude/CLAUDE.md" ]; then
    require_python
    python3 - "$HOME/.claude/CLAUDE.md" <<'PY'
import re, sys
from pathlib import Path
p = Path(sys.argv[1])
lines = [l for l in p.read_text(encoding="utf-8").splitlines() if not re.match(r'^@.*engineering-core\.md$', l.strip())]
p.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")
PY
  fi

  remove_block "$HOME/.gemini/AGENTS.md" "$BEGIN_L1" "$END_L1"
  remove_block "$HOME/.codex/AGENTS.md" "$BEGIN_L1" "$END_L1"
  echo "[ok] Uninstalled Layer 1 rules, Layer 3 skills, and eng-metrics."
}

case "${1:-global}" in
  global)
    cmd_global
    ;;
  init)
    shift
    cmd_init "$@"
    ;;
  uninstall)
    cmd_uninstall
    ;;
  -h|--help)
    usage
    ;;
  *)
    usage
    exit 1
    ;;
esac