from pathlib import Path
import importlib.util,json,os,signal,subprocess,time,urllib.request
work=Path('/mnt/c/Users/USER/Documents/Codex/2026-11-30/ros2-1-windows-pc-wsl-ubuntu/work')
stage=Path((work/'auto_presentation_stage_path.txt').read_text())
spec=importlib.util.spec_from_file_location('auto_probe',stage/'scripts/auto_start_control.py');auto=importlib.util.module_from_spec(spec);spec.loader.exec_module(auto)
selected=auto.choose(auto.discover(),interactive=False)
parent=dict(os.environ)
for key in list(parent):
    if auto.robotics_key(key):del parent[key]
parent['PATH']='/usr/local/bin:/usr/bin:/bin'
assert not (stage/'.venv').exists()
logpath=stage.parent/'auto_integration.log'
result={'checks':{},'detected_domain':selected['domain'],'live_ros_connected':None}
opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
with logpath.open('w') as output:
    process=subprocess.Popen(['bash',str(stage/'start.sh'),'--port','8011','--no-browser'],env=parent,stdout=output,stderr=subprocess.STDOUT,start_new_session=True)
    try:
        deadline=time.monotonic()+100
        while True:
            if process.poll() is not None:raise RuntimeError('자동 실행 조기 종료: '+logpath.read_text()[-2000:])
            try:
                health=json.load(opener.open('http://127.0.0.1:8011/api/health',timeout=1))
                if str(health.get('readiness',{}).get('ros_domain_id'))==str(selected['domain']):break
            except (OSError,ValueError):pass
            if time.monotonic()>deadline:raise TimeoutError('자동 관제 기동 시간 초과')
            time.sleep(.25)
        # 브라우저 실행/안내까지 완료됐는지 런처 출력으로 확인한다.
        end=time.monotonic()+5
        while '관제 준비 완료:' not in logpath.read_text() and time.monotonic()<end:time.sleep(.1)
        page=opener.open('http://127.0.0.1:8011/',timeout=3)
        state=json.load(opener.open('http://127.0.0.1:8011/api/state',timeout=3))
        result['checks']['path_and_domain_discovered_without_parent_ros_environment']='자동 확인한 로봇 작업 공간: '+selected['setup'] in logpath.read_text()
        result['checks']['first_run_installed_offline_dependencies']=(stage/'.venv/bin/python').is_file() and '최초 관제 설치 중' in logpath.read_text()
        result['checks']['web_served_without_manual_source']=page.status==200 and 'FIRES' in page.read().decode()
        result['checks']['selected_domain_matches_backend']=state['readiness']['ros_domain_id']==str(selected['domain'])
        result['checks']['robot_mission_process_remains_alive']=auto.still_running(selected)
        result['live_ros_connected']=state['ros_connected']
        blocked=subprocess.run(['bash',str(stage/'start.sh'),'--port','8011','--no-browser'],env=parent,capture_output=True,text=True,timeout=5)
        result['checks']['occupied_port_refused_without_terminating_server']=blocked.returncode!=0 and '이미 사용 중' in blocked.stderr and process.poll() is None
        result['checks']['ready_url_printed']='관제 준비 완료: http://localhost:8011' in logpath.read_text()
    finally:
        if process.poll() is None:
            process.send_signal(signal.SIGINT)
            process.wait(timeout=20)
        result['launcher_exit']=process.returncode
        result['checks']['owned_backend_port_closed']=not auto.port_busy(8011)
        result['checks']['robot_process_preserved_after_exit']=auto.still_running(selected)
result['passed']=all(result['checks'].values())
(work/'auto_presentation_validation.json').write_text(json.dumps(result,ensure_ascii=False,indent=2))
print(json.dumps(result,ensure_ascii=False,indent=2))
assert result['passed']
