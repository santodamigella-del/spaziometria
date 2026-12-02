#!/bin/bash
# Script di avvio rapido per Spaziometria Linux
DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$DIR/spaziometria_linux" || exit 1
python3 main.py "$@"
