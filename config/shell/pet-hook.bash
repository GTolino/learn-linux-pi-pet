# pi-pet: how your pet hears you.
#
# Bash runs whatever is in $PROMPT_COMMAND right before it shows you a new prompt.
# We add a little function there. After each command, it writes ONE line to
#   ~/.local/state/pet/commands.log
# like this:
#   1733412000<TAB>0<TAB>p<TAB>ls grep
#   (time)       (exit code) (flags: p=pipe r=redirect s=sudo) (command names)
#
# Only command NAMES are saved, never the whole line, so passwords or file names
# you type stay private. Start a command with a space and it isn't saved at all
# (same as bash history).
#
# Installed in /etc/pi-pet/ and loaded from /etc/bash.bashrc and ~/.bashrc
# by scripts/50-shell-hook.sh. To stop it: remove those lines (see docs/07-how-it-works.md).

[[ $- == *i* ]] || return 0                  # only interactive shells (you, typing)
__pet_log="${PET_LOG:-$HOME/.local/state/pet/commands.log}"
if [[ -z ${__pet_last_num+set} ]]; then
  # Remember the current history number, so the first prompt doesn't count as a command.
  __pet_last_num=$(HISTTIMEFORMAT='' builtin history 1 | awk '{print $1}')
  __pet_last_num=${__pet_last_num:-0}
fi

__pet_hook() {
  local status=$? hist num line parsed flags names
  hist=$(HISTTIMEFORMAT='' builtin history 1)
  [[ $hist =~ ^[[:space:]]*([0-9]+)[*[:space:]]+(.*)$ ]] || return 0
  num=${BASH_REMATCH[1]}
  line=${BASH_REMATCH[2]}
  # Same history number as last time = no new command (empty Enter, Ctrl+C,
  # or a command starting with a space).
  [[ $num == "$__pet_last_num" ]] && return 0
  __pet_last_num=$num

  # awk prints "flags<TAB>names". It only looks at the first line (the rest of a
  # multi-line command can be the text of a heredoc), and it blanks out
  # everything inside quotes first, so `echo "a | b; secret"` is just `echo`.
  parsed=$(printf '%s\n' "${line%%$'\n'*}" | awk -v q="'" '{
      bare = ""; quote = ""
      for (k = 1; k <= length($0); k++) {
        ch = substr($0, k, 1)
        if (quote != "") { if (ch == quote) { quote = ""; bare = bare ch }; continue }
        if (ch == q || ch == "\"") quote = ch
        bare = bare ch
      }
      flags = ""
      if ((" " bare " ") ~ /[^|]\|[^|]/) flags = flags "p"   # a pipe |  (but not ||)
      if (index(bare, ">")) flags = flags "r"                 # a redirect > or >>
      gsub(/\|\||&&|\|&|;|\|/, "\n", bare)                   # split into the separate commands
      n = split(bare, parts, "\n"); out = ""; s = 0
      for (i = 1; i <= n; i++) {
        m = split(parts[i], w, /[ \t]+/); j = 1
        while (j <= m && (w[j] == "" || w[j] ~ /^[A-Za-z_][A-Za-z0-9_]*=/ || w[j] == "(" || w[j] == "{")) j++
        if (w[j] == "sudo") { s = 1; j++; while (j <= m && w[j] ~ /^-/) j++ }
        if (j > m) continue
        c = w[j]
        if (c ~ /^\.\//) { out = out (out == "" ? "" : " ") "./script"; continue }   # your own script
        sub(/^.*\//, "", c)                                                          # /usr/bin/ls -> ls
        gsub(/[^A-Za-z0-9._+-]/, "", c)
        if (c != "") out = out (out == "" ? "" : " ") c
      }
      printf "%s\t%s\n", flags (s ? "s" : ""), out
    }')
  flags=${parsed%%$'\t'*}
  names=${parsed#*$'\t'}
  [[ -z $names ]] && return 0
  [[ -d ${__pet_log%/*} ]] || mkdir -p "${__pet_log%/*}" 2>/dev/null || return 0
  printf '%s\t%s\t%s\t%s\n' "${EPOCHSECONDS:-$(date +%s)}" "$status" "$flags" "$names" >> "$__pet_log" 2>/dev/null
  return 0
}

# Add it to PROMPT_COMMAND unless it's already there. This file is loaded twice
# (/etc/bash.bashrc and the end of ~/.bashrc), in case something in between
# replaced PROMPT_COMMAND.
case ";${PROMPT_COMMAND:-};" in
  *__pet_hook*) ;;
  *) PROMPT_COMMAND="__pet_hook${PROMPT_COMMAND:+;$PROMPT_COMMAND}" ;;
esac
