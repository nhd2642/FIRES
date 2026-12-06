from pathlib import Path
import asyncio,json,os,signal,subprocess,time,urllib.request
import httpx,websockets
work=Path('/mnt/c/Users/USER/Documents/Codex/2026-11-30/ros2-1-windows-pc-wsl-ubuntu/work')
stage=Path((work/'presentation_stage_path.txt').read_text())
def sims():
    result=[]
    for p in Path('/proc').iterdir():
        if not p.name.isdigit():continue
        try:
            if (p/'cmdline').read_bytes().split(b'\0')[0]==b'gz sim server':result.append(int(p.name))
        except OSError:pass
    return sorted(result)
async def check():
    before=sims();log=(stage.parent/'portable_validation.log').open('w')
    process=subprocess.Popen(['bash',str(stage/'scripts/start_control_only.sh'),'/home/USER/ros2_hw_web_20261130/ws/install/setup.bash','71'],env={**os.environ,'FIRES_WEB_PORT':'8011'},stdout=log,stderr=subprocess.STDOUT)
    result={'stage':str(stage),'simulator_pids_before':before,'checks':{}}
    try:
        async with httpx.AsyncClient(base_url='http://127.0.0.1:8011',timeout=8) as client:
            deadline=time.monotonic()+25
            while True:
                if process.poll() is not None:raise RuntimeError('관제 전용 실행 실패. portable_validation.log 확인')
                try:
                    health=(await client.get('/api/health')).json()
                    if health.get('readiness',{}).get('run_mission'):break
                except (httpx.TransportError,ValueError):pass
                if time.monotonic()>deadline:raise TimeoutError('실제 ROS 연결 대기 시간 초과')
                await asyncio.sleep(.5)
            result['checks']['standalone_backend_and_existing_action_discovered']=True
            result['live_ros_connected']=health['ros_connected']
            page=await client.get('/');assert page.status_code==200 and 'FIRES' in page.text
            result['checks']['prebuilt_frontend_served_without_node']=True
            async with websockets.connect('ws://127.0.0.1:8011/ws',origin='http://localhost:8011',max_size=8*1024*1024) as ws:
                snapshots=[json.loads(await ws.recv()) for _ in range(3)]
                assert all(s['type']=='snapshot' for s in snapshots)
                result['checks']['websocket_allowed_at_selected_local_port']=True
                result['phase']=snapshots[-1]['topics']['/mission/state']['data']['phase']
            deadline=time.monotonic()+35
            while True:
                replies=[await client.get('/api/maps/'+name+'.png') for name in ['shared_map','a1_1','a1_2']]
                if all(r.status_code==200 for r in replies):break
                if time.monotonic()>deadline:raise TimeoutError('지도 수신 시간 초과')
                await asyncio.sleep(.5)
            result['checks']['all_three_latched_ros_maps_received']=True
            response=await client.post('/api/mission/start',json={'num_sets':0})
            assert response.status_code==503
            result['checks']['stale_ros_clock_blocks_mission_start']=True
            response=await client.post('/api/comm',json={'enabled':'false'},headers={'Origin':'http://localhost:8011'})
            assert response.status_code==422
            result['checks']['invalid_control_rejected_without_robot_command']=True
        result['simulator_pids_after']=sims()
        result['checks']['no_simulator_started_or_stopped']=before==result['simulator_pids_after']
        assert all(result['checks'].values())
        result['passed']=True
    finally:
        if process.poll() is None:
            process.send_signal(signal.SIGINT)
            process.wait(timeout=15)
        log.close()
        result['backend_stopped_after_validation']=process.poll() is not None
        (work/'presentation_validation.json').write_text(json.dumps(result,ensure_ascii=False,indent=2))
    print(json.dumps(result,ensure_ascii=False,indent=2))
asyncio.run(check())

