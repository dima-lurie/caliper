#!/bin/sh
# Claude Code runs this at the start of a session. It checks what caliper needs and, when something is missing,
# shows the user one note and tells Claude the same, each line with its fix; when all is well it prints nothing.
# It never fails the session: every exit is 0. It needs only the shell and POSIX tools, and reaches the network only
# inside a repo that uses caliper, for the gh token's scopes, at most once a day.
problems=
add() { problems="$problems
- $1"; }

# Claude Code sends the session's folder as "cwd" on standard input; without it, the hook's own.
cwd=$(sed -n 's/.*"cwd"[[:space:]]*:[[:space:]]*"\([^"\\]*\)".*/\1/p' | head -n 1)
[ -n "$cwd" ] && [ -d "$cwd" ] || cwd=$(pwd)
case ${XDG_CACHE_HOME-} in
  /*) cache=$XDG_CACHE_HOME/caliper ;;
  *) cache=${HOME:-/tmp}/.cache/caliper ;;
esac

case $(uname -s) in
  Darwin | Linux) ;;
  *) add "this system is $(uname -s); caliper runs on macOS and Linux only." ;;
esac
command -v uvx >/dev/null 2>&1 || add "uv is not installed, so caliper cannot run: install it from https://docs.astral.sh/uv/."
git=
if command -v git >/dev/null 2>&1; then
  git=yes
  # git var asks git itself, which reads its config, includeIf among it, and GIT_AUTHOR_* and GIT_COMMITTER_*.
  (cd "$cwd" && git var GIT_AUTHOR_IDENT && git var GIT_COMMITTER_IDENT) >/dev/null 2>&1 ||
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
  if [ -n "$git" ] && [ "$(git -C "$root" config core.hooksPath)" != .githooks ]; then
    add "git does not run the repo's hooks, so commits go unchecked: run git config core.hooksPath .githooks in $root."
  fi
  # A caliper ahead of the plugin's on the PATH runs whatever version it is: only one at another version than the
  # repo pins makes a command refuse. The pin is read as the plugin's caliper reads it.
  found=$(command -v caliper 2>/dev/null)
  case $found in
    "" | "${CLAUDE_PLUGIN_ROOT:-/nonexistent}"/bin/caliper) ;;
    *)
      pin=$(tr -d '\r' <"$root/.caliper.toml" | awk '
        /^[ \t]*\[/ { inside = ($0 ~ /^[ \t]*\[[ \t]*"?caliper"?[ \t]*\][ \t]*(#.*)?$/); next }
        inside && /^[ \t]*version[ \t]*=/ {
          if (match($0, /["\047][0-9]+\.[0-9]+\.[0-9]+["\047]/)) { print substr($0, RSTART + 1, RLENGTH - 2); exit }
        }')
      have=$(cd "$root" && "$found" 2>/dev/null | sed -n 's/^ *"version": "\([^"]*\)".*/\1/p' | head -n 1)
      if [ -n "$pin" ] && [ "$have" != "$pin" ]; then
        add "the caliper first on the PATH ($found) is ${have:-of unknown version}, and this repo pins $pin, so its commands refuse to run: remove it (uv tool uninstall caliper) and let the plugin's run the pin."
      fi ;;
  esac
  # A classic token lists its scopes; a fine-grained one lists none, and is not judged. Asked at most once a day.
  if [ -n "$gh" ] && [ -z "$(find "$cache/scope-ok" -mtime -1 2>/dev/null)" ]; then
    scopes=$(gh api -i user 2>/dev/null | tr -d '\r' | sed -n 's/^[Xx]-[Oo][Aa]uth-[Ss]copes: *//p')
    case ", $scopes," in
      ", ," | *", project,"* | *" project,"*) mkdir -p "$cache" 2>/dev/null && : >"$cache/scope-ok" 2>/dev/null ;;
      *) add "the gh token lacks the project scope, so the board cannot be read or moved: run gh auth refresh -s project." ;;
    esac
  fi
fi

[ -n "$problems" ] || exit 0
# Into JSON: escape backslashes, quotes and tabs, and join the lines with \n.
text=$(printf 'caliper: some of what it needs is missing.%s' "$problems" |
  sed 's/\\/\\\\/g; s/"/\\"/g; s/	/\\t/g' | awk 'NR > 1 { printf "\\n" } { printf "%s", $0 }')
printf '{"systemMessage": "%s", "hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": "%s The user was shown this note when the session started; help them fix it before work that needs caliper."}}\n' \
  "$text" "$text"
exit 0
