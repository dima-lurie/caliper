#!/bin/sh
# caliper's contracts, loaded into the agent's context in slots (#75), as level's plugin/hooks/rules.sh loads its rules.
#
#   contracts.sh <event> <slot> <slots>
#
# Claude Code cuts one hook's text at about 10,000 characters, so the rules go out in parts: each hook entry runs this
# script with its own slot number, and slot k prints part k of the expanded rules, cut at a rule's boundary (a line
# starting "## ") and under BUDGET bytes. The parts arrive in no fixed order; the rules do not depend on order. When
# there are more parts than slots, the last slot says which were not loaded.
#
# The contracts are the repo's .caliper/CONTRACTS.md, with each "@<path>" line replaced by that file under .caliper/,
# and the mark line caliper writes on each file dropped. Outside a repo that has .caliper/CONTRACTS.md it prints nothing.
# It needs only sh, git and awk. A repo whose CLAUDE.md still imports the index gets nothing here, so the contracts
# never load twice while a repo moves off that line.
export LC_ALL=C
INDEX=.caliper/CONTRACTS.md
NAME="caliper's contracts"
MARK="wrote this file (caliper repo setup)"
BUDGET=9000

event=$1 slot=$2 slots=$3
cat >/dev/null  # the hook's input, not needed

dir=${CLAUDE_PROJECT_DIR:-$(pwd)}
root=$(git -C "$dir" rev-parse --show-toplevel 2>/dev/null) || exit 0
[ -f "$root/$INDEX" ] || exit 0
# A memory file that imports the index: an "@" path to it, outside a code block, read from the file's own folder.
imports() {
  [ -f "$1" ] && awk -v want="$2" '
    { sub(/\r$/, "") }
    /^[[:space:]]*(```|~~~)/ { fenced = !fenced; next }
    !fenced { for (i = 1; i <= NF; i++) if ($i == "@" want || $i == "@./" want) found = 1 }
    END { exit !found }
  ' "$1"
}
imports "$root/CLAUDE.md" "$INDEX" || imports "$root/CLAUDE.local.md" "$INDEX" ||
  imports "$root/.claude/CLAUDE.md" "../$INDEX" && exit 0
base=$(dirname -- "$root/$INDEX")

# The index, with each "@<path>" line replaced by that file under .caliper/ and caliper's mark lines dropped. A path
# that leaves .caliper/ or names no readable file is not loaded, and a line says so. Carriage returns and control characters
# other than tab and newline are dropped, so the text is always valid JSON once escaped.
body() {
  sed "1{/$MARK/d;}" "$1"
  echo
}

expand() {
  body "$root/$INDEX" | while IFS= read -r line || [ -n "$line" ]; do
    line=$(printf '%s' "$line" | tr -d '\r')
    case $line in
      @*)
        path=$(printf '%s' "${line#@}" | sed 's/^[[:space:]]*//; s/[[:space:]]*$//')
        case /$path/ in
          */../*) echo "(caliper: $path, named in $INDEX, leaves .caliper/ and was not loaded.)" ;;
          *) if [ -f "$base/$path" ] && [ -r "$base/$path" ]; then body "$base/$path"
             else echo "(caliper: $path, named in $INDEX, could not be read and was not loaded.)"; fi ;;
        esac ;;
      *) printf '%s\n' "$line" ;;
    esac
  done | tr -d '\000-\010\013-\037'
}

expand | awk -v want="$slot" -v slots="$slots" -v budget="$BUDGET" -v event="$event" -v name="$NAME" -v idx="$INDEX" '
  function flush() { if (cur != "") { parts[++n] = cur; cur = "" } }
  function add(block,   room) {
    # A rule goes whole into the next part when it fits one; a rule larger than a part fills parts as it goes.
    if (cur != "" && length(cur) + length(block) > budget && length(block) <= budget) flush()
    while (length(cur) + length(block) > budget) {
      room = budget - length(cur)
      # Never cut inside a UTF-8 character: back off while the next byte continues one.
      while (room > 1 && substr(block, room + 1, 1) >= "\200" && substr(block, room + 1, 1) < "\300") room--
      parts[++n] = cur substr(block, 1, room); cur = ""; block = substr(block, room + 1)
    }
    cur = cur block
  }
  function json(s) {
    gsub(/\\/, "\\\\", s); gsub(/"/, "\\\"", s); gsub(/\t/, "\\t", s); gsub(/\r/, "\\r", s); gsub(/\n/, "\\n", s)
    return s
  }
  /^## / { add(block); block = "" }
  { block = block $0 "\n" }
  END {
    add(block); flush()
    if (want > n) exit 0
    text = name ", part " want " of " n ":\n\n" parts[want]
    if (want == slots && n > slots)
      text = text "\nParts " (slots + 1) " to " n " of " name " did not fit the hook slots: read " idx " and the files it names."
    printf "{\"hookSpecificOutput\": {\"hookEventName\": \"%s\", \"additionalContext\": \"%s\"}}\n", event, json(text)
  }
'
