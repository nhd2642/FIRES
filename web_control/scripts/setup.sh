#!/usr/bin/env bash
set -e
WEB=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
cd "$WEB"
python3 -m venv --system-site-packages .venv
.venv/bin/python -m pip install -r requirements.lock
# Node는 이 저장소 안에만 설치한다. 공식 배포본의 SHA256을 검사한다.
if [ ! -x "$WEB/.tools/node/bin/node" ]; then
python3 - <<'PY'
from pathlib import Path
import urllib.request,tarfile,hashlib
root=Path('.tools');root.mkdir(exist_ok=True)
name='node-v22.23.5-linux-x64.tar.xz'
blob=urllib.request.urlopen('https://nodejs.org/dist/v22.23.5/'+name,timeout=120).read()
assert hashlib.sha256(blob).hexdigest()=='cdeb8670a0c81f51b4dc4ac61919f9b1ad917b304bf8221eb939570663d240f8'
archive=root/name;archive.write_bytes(blob)
with tarfile.open(archive) as bundle:
    for member in bundle.getmembers():
        assert not member.name.startswith('/') and '..' not in Path(member.name).parts
    bundle.extractall(root)
(root/'node').symlink_to(name.removesuffix('.tar.xz'),target_is_directory=True)
PY
fi
bash "$WEB/scripts/build_web.sh"
