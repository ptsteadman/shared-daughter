#!/bin/sh
set -eu
cd "$(dirname "$0")"
curl -fsSL 'https://cdn.openai.com/ctf-cdn/daughter-poetry-sampler/ee89db84-2c67-4b71-8e74-06f09fb077b5/index.html' -o index.html
node extract.cjs
node verify.cjs
