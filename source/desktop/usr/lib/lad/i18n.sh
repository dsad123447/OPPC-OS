# Source in non-privileged OPPC shell tools. No external processes.
oppc_lang=${LANGUAGE:-${LC_ALL:-${LC_MESSAGES:-${LANG:-ru}}}}
if [ -f "${XDG_CONFIG_HOME:-$HOME/.config}/lad/language" ]; then
    oppc_saved=
    IFS= read -r oppc_saved < "${XDG_CONFIG_HOME:-$HOME/.config}/lad/language" || :
    case "$oppc_saved" in ru|en|zh) oppc_lang=$oppc_saved ;; esac
fi
tr_ui() {
    case "$oppc_lang" in
        zh*) printf '%s' "$3" ;;
        en*) printf '%s' "$2" ;;
        *) printf '%s' "$1" ;;
    esac
}
