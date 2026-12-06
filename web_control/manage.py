"""이 관제 프로젝트가 시작한 프로세스만 시작·종료한다."""
import fcntl
import json
import os
from pathlib import Path
import signal
import socket
import subprocess
import sys
import time

WEB=Path(__file__).resolve().parent
ROOT=WEB.parent
RUN=WEB/'run'
RUN.mkdir(exist_ok=True)
LOGS=WEB/'logs'
LOGS.mkdir(exist_ok=True)
PIDFILE=RUN/'services.json'


def identity(pid):
    try:
        proc=Path('/proc')/str(pid)
        stat=(proc/'stat').read_text().rsplit(')',1)[1].split()
        if stat[0]=='Z':return None
        return dict(start=stat[19],cwd=str((proc/'cwd').resolve()),cmd=(proc/'cmdline').read_bytes().replace(b'\0',b' ').decode())
    except (OSError,ValueError):return None


def owned(name,record):
    actual=identity(record['pid'])
    expected_cwd=str(WEB if name=='backend' else ROOT)
    marker='backend.app:app' if name=='backend' else 'code/ros2_hw_gz_src/comm_relay/tools/run_mission.sh'
    return actual and actual['start']==record['start'] and actual['cwd']==expected_cwd and marker in actual['cmd']


def read():
    return json.loads(PIDFILE.read_text()) if PIDFILE.exists() else {}


def save(services):
    temporary=PIDFILE.with_suffix('.tmp')
    temporary.write_text(json.dumps(services,indent=2))
    temporary.replace(PIDFILE)


def start_one(name,services):
    if name in services and owned(name,services[name]):return
    if name=='backend':
        with socket.socket() as sock:
            sock.settimeout(.5)
            if sock.connect_ex(('127.0.0.1',8000))==0:
                raise RuntimeError('8000 포트가 이미 사용 중입니다. 기존 프로세스를 임의로 종료하지 않습니다.')
    else:
        for proc in Path('/proc').iterdir():
            if proc.name.isdigit():
                current=identity(int(proc.name))
                if current and current['cwd']==str(ROOT) and 'bash code/ros2_hw_gz_src/comm_relay/tools/run_mission.sh' in current['cmd']:
                    raise RuntimeError('이 저장소의 시뮬레이션이 이미 실행 중입니다.')
    with (LOGS/(name+'.log')).open('ab') as output:
        process=subprocess.Popen(['bash',str(WEB/'scripts'/('start_backend.sh' if name=='backend' else 'start_sim.sh'))],
            cwd=WEB if name=='backend' else ROOT,stdin=subprocess.DEVNULL,stdout=output,stderr=subprocess.STDOUT,start_new_session=True)
    for _ in range(50):
        actual=identity(process.pid)
        if actual and ('backend.app:app' if name=='backend' else 'run_mission.sh') in actual['cmd']:break
        time.sleep(.1)
    if not actual or process.poll() is not None:raise RuntimeError(name+' 시작 실패. logs/'+name+'.log를 확인하세요.')
    services[name]=dict(pid=process.pid,start=actual['start'])
    save(services)


def stop_one(name,services):
    record=services.get(name)
    if not record:return
    if owned(name,record):
        os.kill(record['pid'],signal.SIGINT)
        for _ in range(150):
            if not owned(name,record):break
            time.sleep(.1)
        if owned(name,record):
            # 각 서비스는 별도 세션에서 시작한다. 확인한 세션에만 종료 신호를 보낸다.
            if os.getpgid(record['pid'])!=record['pid']:raise RuntimeError('프로세스 세션이 달라 강제 종료하지 않았습니다.')
            os.killpg(record['pid'],signal.SIGTERM)
            time.sleep(2)
    services.pop(name,None)
    save(services)


def main():
    command=sys.argv[1] if len(sys.argv)>1 else 'status'
    with (RUN/'manager.lock').open('w') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        services=read()
        if command=='start':
            for name in ['backend','sim']:start_one(name,services)
            print('관제 실행: http://localhost:8000 (시뮬레이션 준비까지 약 1분, IDLE 대기)')
        elif command=='stop':
            for name in ['sim','backend']:stop_one(name,services)
            print('이 관리자가 시작한 관제·시뮬레이션을 종료했습니다.')
        elif command=='restart-sim':
            stop_one('sim',services)
            start_one('sim',services)
            print('시뮬레이션 재시작: IDLE 대기. 백엔드와 웹은 유지됩니다.')
        elif command=='status':
            print(json.dumps({name:dict(**record,running=bool(owned(name,record))) for name,record in services.items()},indent=2))
        else:raise SystemExit('사용법: python3 manage.py start | stop | status | restart-sim')

if __name__=='__main__':main()
