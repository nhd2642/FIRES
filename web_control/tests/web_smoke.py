"""브라우저에서 시작한 실제 임무를 HTTP/WS로 짧게 검사한다. 더미 ROS 발행자는 없다."""
import asyncio,json,time
from pathlib import Path
import httpx,websockets,cv2,numpy as np
OUT=Path('/home/USER/ros2_hw_web_20261130/results/web_backend_smoke_01')
async def main():
    snapshots=[];latest={};results={'start_source':'실제 웹 임무 시작 버튼','checks':{}}
    log=(OUT/'websocket_frames.jsonl').open('w',buffering=1)
    async with httpx.AsyncClient(base_url='http://127.0.0.1:8000',timeout=18) as client:
        async with websockets.connect('ws://127.0.0.1:8000/ws',max_size=8*1024*1024) as ws:
            async def reader():
                nonlocal latest
                async for raw in ws:
                    latest=json.loads(raw);snapshots.append(latest);log.write(json.dumps(latest,ensure_ascii=False)+'\n')
            task=asyncio.create_task(reader())
            async def wait(check,seconds=25):
                end=time.monotonic()+seconds
                while time.monotonic()<end:
                    if check(latest):return
                    await asyncio.sleep(.2)
                raise AssertionError('실제 ROS 상태 대기 시간 초과')
            def data(s,t):return s.get('topics',{}).get(t,{}).get('data',{})
            await wait(lambda s:s.get('ros_connected') and data(s,'/mission/state').get('phase')=='TRANSIT')
            results['checks']['browser_start_action_accepted']=latest['action']['status']=='accepted'
            topics=(await client.get('/api/topics')).json()
            results['topic_bindings']=topics
            results['checks']['ground_truth_not_subscribed']=all('ground_truth' not in t['topic'] for t in topics)
            initial=data(latest,'/husky/pose')['pose']['position']['x']
            await wait(lambda s:abs(data(s,'/husky/pose').get('pose',{}).get('position',{}).get('x',initial)-initial)>.4,30)
            results['husky_x_before']=initial;results['husky_x_after']=data(latest,'/husky/pose')['pose']['position']['x']
            results['checks']['live_motion_received']=True
            duplicate=await client.post('/api/mission/start',json={'num_sets':0})
            results['checks']['duplicate_start_rejected']=duplicate.status_code==409
            for name in ['shared_map','a1_1','a1_2']:
                response=await client.get('/api/maps/'+name+'.png');assert response.status_code==200
                assert cv2.imdecode(np.frombuffer(response.content,np.uint8),cv2.IMREAD_UNCHANGED) is not None
                (OUT/(name+'_map.png')).write_bytes(response.content)
            results['checks']['all_real_map_pngs']=True
            for ns in ['a1_1','a1_2']:
                response=await client.get('/api/cameras/'+ns+'.jpg')
                deadline=time.monotonic()+25
                while response.status_code==503 and time.monotonic()<deadline:
                    await asyncio.sleep(.3)
                    response=await client.get('/api/cameras/'+ns+'.jpg')
                assert response.status_code==200
                image=cv2.imdecode(np.frombuffer(response.content,np.uint8),cv2.IMREAD_COLOR)
                assert image.shape[:2]==(480,640);(OUT/(ns+'_web.jpg')).write_bytes(response.content)
            results['checks']['both_real_camera_jpegs']=True
            response=await client.post('/api/comm',json={'enabled':False});results['comm_off']=response.json();assert response.status_code==200
            await wait(lambda s:data(s,'/mission/state').get('comm') is False and all(data(s,'/'+ns+'/comm_mode').get('data') in ['RETURNING','HOLD'] for ns in ['a1_1','a1_2']))
            results['checks']['comm_loss_reaches_ros']=True
            await asyncio.sleep(3)
            response=await client.post('/api/comm',json={'enabled':True});results['comm_on']=response.json();assert response.status_code==200
            await wait(lambda s:data(s,'/mission/state').get('comm') is True and all(data(s,'/'+ns+'/comm_mode').get('data')=='NORMAL' for ns in ['a1_1','a1_2']))
            results['checks']['comm_recovery_reaches_ros']=True
            response=await client.post('/api/mission/cancel');results['cancel_ack']=response.json();assert response.status_code==200 and response.json()['accepted']
            await wait(lambda s:data(s,'/mission/state').get('phase')=='DONE' and s.get('action',{}).get('ros_status')==5)
            results['action_result']=latest['action'];results['checks']['cancel_actual_action_result']=True
            query=await client.get('/api/survivors',params={'set_name':'set1'});assert query.status_code==200 and query.json()['success'];results['survivor_service']=query.json()
            results['checks']['survivor_service_actual_response']=True
            results['checks']['ws_multiple_live_frames']=len(snapshots)>4 and snapshots[0]['server_time']<snapshots[-1]['server_time']
            task.cancel()
            try:await task
            except asyncio.CancelledError:pass
        async with websockets.connect('ws://127.0.0.1:8000/ws',max_size=8*1024*1024) as ws:
            reconnect=json.loads(await ws.recv());results['checks']['ws_reconnect_snapshot']=data(reconnect,'/mission/state').get('phase')=='DONE'
    log.close();results['passed']=all(results['checks'].values());(OUT/'backend_integration.json').write_text(json.dumps(results,ensure_ascii=False,indent=2));print(json.dumps(results['checks'],ensure_ascii=False,indent=2));assert results['passed']
asyncio.run(main())
