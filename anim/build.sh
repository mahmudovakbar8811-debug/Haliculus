#!/bin/bash
# Пересборка stage.bundle.js после правок stage.js или hair.js
set -e
D=$(cd "$(dirname "$0")" && pwd);W=${W3:-$D/../build/w3};mkdir -p "$W";cd "$W"
[ -d node_modules/three ] || { npm init -y >/dev/null; npm i --silent three@0.180.0 @pixiv/three-vrm@3 esbuild; }
NODE_PATH=$W/node_modules node_modules/.bin/esbuild "$D/stage.js" --bundle --minify --legal-comments=eof --outfile="$D/stage.bundle.js"
