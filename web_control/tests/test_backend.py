import math
from concurrent.futures import Future
from types import SimpleNamespace
import cv2
import numpy as np
from fastapi.testclient import TestClient
from backend.app import create_app
from backend.state import StateStore
from backend.ros_bridge import image_to_jpeg,project_point

def test_stale_state_and_sim_reset():
    now=[0.0]
    store=StateStore(clock=lambda:now[0])
    store.put('/clock_slow',{'seconds':1},2)
    store.put('/mission/state',{'phase':'IDLE'},8)
    assert store.snapshot()['ros_connected']
    now[0]=3
    assert not store.snapshot()['ros_connected']
    assert store.snapshot()['topics']['/clock_slow']['stale']
    old=store.session
    store.reset()
    assert store.session!=old and not store.topics

def test_anchor_rotation_translation():
    result=project_point({'x':1,'y':0},{'x':10,'y':20,'theta':math.pi/2})
    assert abs(result['x']-10)<1e-9 and abs(result['y']-21)<1e-9

def test_padded_rgb_jpeg():
    message=SimpleNamespace(height=8,width=8,step=28,encoding='rgb8',data=bytes(([255,0,0]*8+[0]*4)*8))
    decoded=cv2.imdecode(np.frombuffer(image_to_jpeg(message),np.uint8),cv2.IMREAD_COLOR)
    assert decoded.shape==(8,8,3) and decoded[4,4,2]>240 and decoded[4,4,0]<10

class TestBridge:
    __test__=False
    def __init__(self,store):
        self.store=store
        self.bindings=[]
        store.put('/clock_slow',{'seconds':1},100)
        store.put('/mission/state',{'phase':'IDLE'},100)
    def start(self):pass
    def close(self):pass
    def submit(self,operation,payload):
        future=Future();future.set_result({'accepted':True,'operation':operation});return future

def test_websocket_validation_and_origin():
    with TestClient(create_app(TestBridge),base_url='http://localhost') as client:
        assert client.get('/api/health').json()['ros_connected']
        assert client.post('/api/comm',json={'enabled':'false'}).status_code==422
        assert client.post('/api/mission/start',json={'num_sets':-1}).status_code==422
        assert client.post('/api/mission/start',json={'num_sets':True}).status_code==422
        assert client.post('/api/mission/start',json={'num_sets':0},headers={'origin':'https://example.com'}).status_code==403
        assert client.post('/api/mission/start',json={'num_sets':0}).status_code==202
        with client.websocket_connect('ws://localhost/ws') as ws:
            snapshot=ws.receive_json()
            assert snapshot['type']=='snapshot' and snapshot['topics']['/mission/state']['data']['phase']=='IDLE'


def test_map_version_and_stale_camera_contract():
    app=create_app(TestBridge)
    with TestClient(app,base_url='http://localhost') as client:
        store=app.state.store
        with store.lock:
            store.maps['/shared_map']={'png':b'png-test','meta':{'version':9}}
            store.cameras['a1_1']={'jpeg':b'jpeg-test','received':store.clock()-9}
        assert client.get('/api/maps/shared_map.png?v=8').status_code==409
        assert client.get('/api/maps/shared_map.png?v=9').status_code==200
        assert client.get('/api/cameras/a1_1.jpg').status_code==503


def test_manager_refuses_foreign_or_reused_pid(monkeypatch):
    import manage
    record={'pid':123,'start':'456'}
    valid={'start':'456','cwd':str(manage.WEB),'cmd':'python -m uvicorn backend.app:app'}
    monkeypatch.setattr(manage,'identity',lambda pid:valid.copy())
    assert manage.owned('backend',record)
    for key,value in [('start','999'),('cwd','/tmp/other-project'),('cmd','python unrelated.py')]:
        wrong={**valid,key:value}
        monkeypatch.setattr(manage,'identity',lambda pid,wrong=wrong:wrong)
        assert not manage.owned('backend',record)


def test_timed_out_queued_control_is_not_executed():
    import queue
    from unittest.mock import Mock
    from backend.ros_bridge import RosBridge
    bridge=RosBridge.__new__(RosBridge)
    bridge.commands=queue.Queue()
    bridge.command=Mock()
    canceled=Future();canceled.cancel()
    bridge.commands.put(('start',{'num_sets':0},canceled))
    bridge.drain_commands()
    bridge.command.assert_not_called()


def test_control_port_origin_follows_launch_setting(monkeypatch):
    from backend.app import valid_origin
    monkeypatch.setenv('FIRES_WEB_PORT','8011')
    assert valid_origin('http://localhost:8011')
    assert not valid_origin('http://localhost:8000')
    assert not valid_origin('http://untrusted.example:8011')
