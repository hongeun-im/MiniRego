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
venv="$script_dir/.venv"
py="$venv/bin/python"
if [ -x "$venv/Scripts/python.exe" ]; then
    py="$venv/Scripts/python.exe"
fi

fail() {
    printf '%s: %s\n' "$0" "$1" >&2
    exit 1
}

# The project's virtual environment. When it is missing or cannot import lark,
# create it and install requirements.txt first. Setup messages go to stderr,
# so stdout holds only the phase output.
if ! [ -x "$py" ] || ! "$py" -c 'import lark' >/dev/null 2>&1; then
    command -v python3 >/dev/null 2>&1 \
        || fail "python3 not found; install Python 3.10 or later"
    if ! [ -x "$py" ]; then
        printf '%s: creating %s\n' "$0" "$venv" >&2
        python3 -m venv "$venv" >&2 \
            || fail "cannot create $venv (python3 -m venv failed)"
    fi
    printf '%s: installing requirements.txt into %s\n' "$0" "$venv" >&2
    "$py" -m pip install --quiet --disable-pip-version-check \
        -r "$script_dir/requirements.txt" >&2 \
        || fail "cannot install requirements.txt into $venv"
    "$py" -c 'import lark' >/dev/null 2>&1 \
        || fail "$py still cannot import lark"
fi
exec "$py" "$script_dir/cli.py" --emit "$emit" -- "$3"
