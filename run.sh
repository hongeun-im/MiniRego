
usage() {
    printf 'Usage: %s --phase {lex|parse|sema|ir} SOURCE\n' "$0" >&2
    exit 2
}

if [ "$#" -ne 3 ] || [ "$1" != "--phase" ]; then
    usage
fi

case "$2" in
    lex)   emit=tokens ;;
    parse) emit=ast ;;
    sema)  emit=types ;;
    ir)    emit=ir ;;
    *)     usage ;;
esac

script_dir=$(dirname -- "$0")
exec python "$script_dir/cli.py" --emit "$emit" -- "$3"