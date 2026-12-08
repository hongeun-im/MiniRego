#!/bin/sh
# ./run.sh --phase {lex|parse|sema|ir} SOURCE: run cli.py for one phase.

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
# The project's virtual environment if there is one, else python3 on PATH.

exec "python" "$script_dir/cli.py" --emit "$emit" -- "$3"
