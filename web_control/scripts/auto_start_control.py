"""실행 중인 임무 노드의 환경으로 관제만 기동한다. 로봇 제어 요청은 보내지 않는다."""
import argparse
import json
import os
from pathlib import Path
import shutil
import signal
import socket
import subprocess
import sys
import time
import urllib.request

WEB = Path(__file__).resolve().parents[1]
PATH_KEYS = {'PATH', 'PYTHONPATH', 'LD_LIBRARY_PATH', 'AMENT_PREFIX_PATH',
             'COLCON_PREFIX_PATH', 'CMAKE_PREFIX_PATH'}
NETWORK_KEYS = ('ROS_LOCALHOST_ONLY', 'RMW_IMPLEMENTATION', 'ROS_DISCOVERY_SERVER',
                'FASTRTPS_DEFAULT_PROFILES_FILE', 'FASTDDS_DEFAULT_PROFILES_FILE',
                'CYCLONEDDS_URI')

class LaunchError(Exception):
    pass

def robotics_key(key):
    return key in PATH_KEYS or key.startswith(('ROS_', 'RMW_', 'FASTRTPS_', 'FASTDDS_', 'CYCLONEDDS_'))

def read_process(directory):
    try:
        if directory.stat().st_uid != os.getuid():
            return None
        args = (directory / 'cmdline').read_bytes().split(b'\0')
        names = {Path(arg.decode(errors='replace')).name for arg in args if arg}
        if not names.intersection({'husky_mission', 'husky_mission.py', 'comm_relay.husky_mission'}):
            return None
        fields = (directory / 'stat').read_text().rsplit(')', 1)[1].split()
        if fields[0] == 'Z':
            return None
        environment = dict(item.decode(errors='replace').split('=', 1)
                           for item in (directory / 'environ').read_bytes().split(b'\0') if b'=' in item)
        domain = int(environment.get('ROS_DOMAIN_ID') or '0')
        if domain < 0:
            return None
        return dict(pid=int(directory.name), start=fields[19], env=environment, domain=domain)
    except (OSError, ValueError, IndexError):
        return None

def find_setup(environment):
    for prefix in environment.get('AMENT_PREFIX_PATH', '').split(':'):
        if not prefix:
            continue
        base = Path(prefix)
        marker = base / 'share/ament_index/resource_index/packages/mission_interfaces'
        if not marker.is_file():
            continue
        for candidate in (base / 'setup.bash', base.parent / 'setup.bash'):
            if candidate.is_file():
                return str(candidate.resolve())
    return None

def candidate_key(candidate):
    env = candidate['env']
    return (candidate['setup'], candidate['domain'], env.get('ROS_DISTRO', ''),
            *(env.get(key, '') for key in NETWORK_KEYS))

def discover(proc_root=Path('/proc')):
    groups = {}
    for directory in proc_root.iterdir():
        if not directory.name.isdigit():
            continue
        process = read_process(directory)
        if not process:
            continue
        setup = find_setup(process['env'])
        if not setup:
            continue
        process['setup'] = setup
        key = candidate_key(process)
        if key not in groups:
            groups[key] = dict(process, processes=[])
        groups[key]['processes'].append(dict(pid=process['pid'], start=process['start']))
    return sorted(groups.values(), key=lambda item: (item['setup'], item['domain']))

def choose(candidates, pid=None, interactive=None):
    if pid is not None:
        candidates = [item for item in candidates if any(p['pid'] == pid for p in item['processes'])]
    if not candidates:
        raise LaunchError('실행 중인 husky_mission과 로봇 작업 공간을 찾지 못했습니다.\n'
                          '발표 PC에서 기존 시뮬레이션·SLAM·임무 노드를 먼저 실행하세요.\n'
                          '이 스크립트는 Gazebo나 임무 노드를 대신 실행하지 않습니다.')
    if len(candidates) == 1:
        return candidates[0]
    print('여러 로봇 환경이 실행 중입니다. 임의로 선택하지 않습니다.', flush=True)
    for index, item in enumerate(candidates, 1):
        print(f'[{index}] {item["setup"]} | Domain {item["domain"]} | PID '
              + ','.join(str(p['pid']) for p in item['processes']), flush=True)
    if interactive is None:
        interactive = sys.stdin.isatty()
    if not interactive:
        raise LaunchError('선택 입력을 받을 수 없습니다. --pid 번호로 연결할 임무 노드를 지정하세요.')
    while True:
        try:
            number = int(input('연결할 번호: '))
            if 1 <= number <= len(candidates):
                return candidates[number - 1]
        except ValueError:
            pass
        except EOFError:
            raise LaunchError('환경 선택이 취소됐습니다.')
        print('표시된 번호를 입력하세요.', flush=True)

def still_running(candidate, proc_root=Path('/proc')):
    for saved in candidate['processes']:
        current = read_process(proc_root / str(saved['pid']))
        if current and current['start'] == saved['start']:
            current['setup'] = find_setup(current['env'])
            if candidate_key(current) == candidate_key(candidate):
                return True
    return False

def child_environment(candidate, port, parent=None):
    environment = dict(os.environ if parent is None else parent)
    for key in list(environment):
        if robotics_key(key):
            del environment[key]
    environment.update({key: value for key, value in candidate['env'].items() if robotics_key(key)})
    environment['ROS_DOMAIN_ID'] = str(candidate['domain'])
    environment['FIRES_WEB_PORT'] = str(port)
    return environment

def port_busy(port):
    with socket.socket() as connection:
        connection.settimeout(.5)
        return connection.connect_ex(('127.0.0.1', port)) == 0

def open_browser(url):
    # URL의 포트는 argparse에서 정수로 검사한다. 외부 입력을 셸 명령으로 실행하지 않는다.
    powershell = shutil.which('powershell.exe')
    fallback = Path('/mnt/c/Windows/System32/WindowsPowerShell/v1.0/powershell.exe')
    if not powershell and fallback.is_file():
        powershell = str(fallback)
    if powershell:
        command = ("$u='" + url + "'; $paths=@("
                   "($env:ProgramFiles+'\\Google\\Chrome\\Application\\chrome.exe'),"
                   "(${env:ProgramFiles(x86)}+'\\Google\\Chrome\\Application\\chrome.exe'),"
                   "($env:LOCALAPPDATA+'\\Google\\Chrome\\Application\\chrome.exe')); "
                   "$c=$paths | Where-Object {Test-Path -LiteralPath $_} | Select-Object -First 1; "
                   "if($c){Start-Process -FilePath $c -ArgumentList $u}else{Start-Process $u}")
        subprocess.run([powershell, '-NoProfile', '-NonInteractive', '-WindowStyle', 'Hidden',
                        '-Command', command], check=True, timeout=15,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return
    for name in ('google-chrome', 'chromium', 'chromium-browser', 'xdg-open'):
        executable = shutil.which(name)
        if executable:
            subprocess.Popen([executable, url], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                             start_new_session=True)
            return
    raise LaunchError('자동으로 열 브라우저를 찾지 못했습니다.')

def wait_ready(process, port, domain, timeout=45):
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if process.poll() is not None:
            raise LaunchError('관제 실행이 종료됐습니다. 위의 오류 메시지를 확인하세요.')
        try:
            with opener.open(f'http://127.0.0.1:{port}/api/health', timeout=1) as response:
                value = json.load(response)
            if value.get('backend') == 'ok' and str(value.get('readiness', {}).get('ros_domain_id')) == str(domain):
                return value
        except (OSError, ValueError):
            pass
        time.sleep(.25)
    raise LaunchError('관제 준비 시간 45초를 초과했습니다.')

def stop_owned(process):
    if process.poll() is None:
        process.send_signal(signal.SIGINT)
        try:
            process.wait(timeout=12)
        except subprocess.TimeoutExpired:
            process.terminate()
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=5)

def main():
    parser = argparse.ArgumentParser(description='ROS 경로·도메인을 찾아 관제만 실행합니다.')
    parser.add_argument('--pid', type=int, help='여러 환경 중 선택할 husky_mission PID')
    parser.add_argument('--port', type=int, default=int(os.environ.get('FIRES_WEB_PORT', '8000')))
    parser.add_argument('--no-browser', action='store_true', help='브라우저 자동 열기를 생략합니다.')
    args = parser.parse_args()
    if not 1 <= args.port <= 65535:
        parser.error('포트는 1~65535 사이 숫자여야 합니다.')
    process = None
    def interrupted(signum, frame):
        raise KeyboardInterrupt
    signal.signal(signal.SIGTERM, interrupted)
    signal.signal(signal.SIGHUP, interrupted)
    try:
        selected = choose(discover(), args.pid)
        if not still_running(selected):
            raise LaunchError('선택한 임무 노드가 종료되거나 바뀌었습니다. 다시 실행하세요.')
        if port_busy(args.port):
            raise LaunchError(f'{args.port} 포트가 이미 사용 중입니다. 기존 서버를 종료하지 않습니다.\n'
                              f'기존 관제라면 http://localhost:{args.port}을 여세요. 다른 포트는 --port 8011로 지정할 수 있습니다.')
        environment = child_environment(selected, args.port)
        print('자동 확인한 로봇 작업 공간: ' + selected['setup'], flush=True)
        print('자동 확인한 ROS_DOMAIN_ID: ' + str(selected['domain']), flush=True)
        python = WEB / '.venv/bin/python'
        installed = python.is_file() and subprocess.run(
            [str(python), '-c', 'import fastapi,uvicorn,websockets'], env=environment,
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode == 0
        if not installed:
            print('최초 관제 설치 중입니다. ROS/Gazebo는 설치하지 않습니다.', flush=True)
            subprocess.run(['bash', str(WEB / 'scripts/install_control_only.sh')], env=environment, check=True)
        if not still_running(selected):
            raise LaunchError('설치 중 임무 노드가 종료됐습니다. 로봇 환경을 확인하세요.')
        process = subprocess.Popen(['bash', str(WEB / 'scripts/start_control_only.sh'),
                                   selected['setup'], str(selected['domain'])], env=environment,
                                  cwd=WEB, start_new_session=True)
        health = wait_ready(process, args.port, selected['domain'])
        url = f'http://localhost:{args.port}'
        print('관제 준비 완료: ' + url, flush=True)
        if not health.get('ros_connected'):
            print('ROS 서버 환경은 찾았지만 최신 데이터는 수신 대기 중입니다. Gazebo 일시정지·노드 상태를 확인하세요.', flush=True)
        if not args.no_browser:
            try:
                open_browser(url)
            except (OSError, subprocess.SubprocessError, LaunchError) as exc:
                print(f'브라우저 자동 열기 실패: {exc}\n크롬 주소창에 {url}을 입력하세요.', flush=True)
        print('이 터미널은 유지하세요. Ctrl+C는 관제만 종료합니다.', flush=True)
        return process.wait()
    except KeyboardInterrupt:
        print('관제를 종료합니다. 기존 로봇 시스템은 유지됩니다.', flush=True)
        return 130
    except (LaunchError, subprocess.CalledProcessError) as exc:
        print(str(exc), file=sys.stderr, flush=True)
        return 1
    finally:
        if process is not None:
            stop_owned(process)

if __name__ == '__main__':
    raise SystemExit(main())
