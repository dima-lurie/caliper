#!/bin/sh
# Claude Code runs this at the start of a session. It checks what caliper needs and, when something is missing,
# shows the user one note and tells Claude the same, each line with its fix; when all is well it prints nothing.
# It never fails the session: every exit is 0. It needs only the shell and POSIX tools, and reaches the network only
# inside a repo that uses caliper, for the gh token's scopes.
MIN_CLAUDE=2.1.316  # the Claude Code whose session files `caliper issue` reads (caliper.issues.issue)

problems=
add() { problems="$problems
- $1"; }

# Claude Code sends the session's folder as "cwd" on standard input; without it, the hook's own.
cwd=$(sed -n 's/.*"cwd"[[:space:]]*:[[:space:]]*"\([^"]*\)".*/\1/p' | head -n 1)
[ -n "$cwd" ] && [ -d "$cwd" ] || cwd=$(pwd)

case $(uname -s) in
  Darwin | Linux) ;;
  *) add "this system is $(uname -s); caliper runs on macOS and Linux only." ;;
esac
command -v uvx >/dev/null 2>&1 || add "uv is not installed, so caliper cannot run: install it from https://docs.astral.sh/uv/."
if command -v git >/dev/null 2>&1; then
  { [ -n "$(git -C "$cwd" config user.name)" ] && [ -n "$(git -C "$cwd" config user.email)" ]; } ||
    add "git has no user.name or user.email, so commits fail: set them with git config --global user.name and user.email."
else
  add "git is not installed: install it."
fi
gh=
if command -v gh >/dev/null 2>&1; then
  if gh auth token >/dev/null 2>&1; then gh=yes; else add "gh is not logged in, so issues, PRs and the board cannot be reached: run gh auth login."; fi
else
  add "the GitHub CLI, gh, is not installed: install it from https://cli.github.com, then run gh auth login."
fi

# In a repo that uses caliper: the first .caliper.toml from the session's folder up.
root=$cwd
while [ ! -f "$root/.caliper.toml" ] && [ "$root" != / ]; do root=$(dirname -- "$root"); done
if [ -f "$root/.caliper.toml" ]; then
  [ "$(git -C "$root" config core.hooksPath)" = .githooks ] ||
    add "git does not run the repo's hooks, so commits go unchecked: run git config core.hooksPath .githooks in $root."
  found=$(command -v caliper 2>/dev/null)
  case $found in
    "" | "${CLAUDE_PLUGIN_ROOT:-/nonexistent}"/bin/caliper) ;;
    *) add "a caliper outside the plugin comes first on the PATH ($found), so a repo pinned to another version refuses to run: remove it (uv tool uninstall caliper)." ;;
  esac
  if [ -n "$gh" ]; then
    # A classic token lists its scopes; a fine-grained one lists none, and is not judged.
    scopes=$(gh api -i user 2>/dev/null | tr -d '\r' | sed -n 's/^[Xx]-[Oo][Aa]uth-[Ss]copes: *//p')
    case ", $scopes," in
      ", ," | *", project,"* | *" project,"*) ;;
      *) add "the gh token lacks the project scope, so the board cannot be read or moved: run gh auth refresh -s project." ;;
    esac
  fi
  if command -v claude >/dev/null 2>&1; then
    have=$(claude --version 2>/dev/null | sed -n 's/^\([0-9][0-9]*\.[0-9][0-9]*\.[0-9][0-9]*\).*/\1/p')
    if [ -n "$have" ] && [ "$(printf '%s\n%s\n' "$MIN_CLAUDE" "$have" | sort -t. -k1,1n -k2,2n -k3,3n | head -n 1)" != "$MIN_CLAUDE" ]; then
      add "this is Claude Code $have; caliper issue reads the session files of $MIN_CLAUDE and later: update Claude Code."
    fi
  fi
fi

[ -n "$problems" ] || exit 0
# Into JSON: escape backslashes and quotes, and join the lines with \n.
text=$(printf 'caliper: some of what it needs is missing.%s' "$problems" |
  sed 's/\\/\\\\/g; s/"/\\"/g' | awk 'NR > 1 { printf "\\n" } { printf "%s", $0 }')
printf '{"systemMessage": "%s", "hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": "%s The user was shown this note when the session started; help them fix it before work that needs caliper."}}\n' \
  "$text" "$text"
exit 0
