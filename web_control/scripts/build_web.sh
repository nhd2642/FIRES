#!/usr/bin/env bash
set -e
WEB=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
export PATH="$WEB/.tools/node/bin:/usr/local/bin:/usr/bin:/bin"
cd "$WEB/frontend"
npm ci
npm run build
