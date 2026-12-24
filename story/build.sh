#!/bin/bash
# Пересборка blocks.bundle.js после правок blocks.js
set -e
D=$(cd "$(dirname "$0")" && pwd);W=${W3:-$D/../build/w3};mkdir -p "$W";cd "$W"
[ -d node_modules/three ] || { npm init -y >/dev/null; npm i --silent three@0.180.0 esbuild; }
NODE_PATH=$W/node_modules node_modules/.bin/esbuild "$D/blocks.js" --bundle --minify --legal-comments=eof --outfile="$D/blocks.bundle.js"
