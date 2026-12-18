#!/usr/bin/env bash
# Monta sistema/index.html a partir de head.html + body.html + script.js
cd "$(dirname "$0")/sistema" && cat head.html body.html > index.html && printf '<script>' >> index.html && cat script.js >> index.html && printf '</script></body></html>' >> index.html && echo "sistema/index.html atualizado"
