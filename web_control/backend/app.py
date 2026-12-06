"""localhost 관제 API와 정적 웹을 제공한다. ROS executor는 프로세스당 하나다."""
import asyncio
import os
from contextlib import asynccontextmanager
from pathlib import Path
from urllib.parse import urlparse
from fastapi import FastAPI, HTTPException, Request, WebSocket, WebSocketDisconnect
from fastapi.responses import Response, FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, StrictBool, StrictInt
from starlette.middleware.trustedhost import TrustedHostMiddleware
from .state import StateStore
from .ros_bridge import RosBridge, BridgeError

class MissionRequest(BaseModel):
    num_sets: StrictInt = Field(default=0,ge=0,le=5)
class CommRequest(BaseModel):
    enabled: StrictBool

def valid_origin(origin):
    if not origin:return True
    try:
        value=urlparse(origin)
        return value.scheme=='http' and value.hostname in ('localhost','127.0.0.1','::1') and value.port in (int(os.environ.get('FIRES_WEB_PORT','8000')),5173)
    except ValueError:return False

def create_app(bridge_factory=RosBridge):
    store=StateStore()
    @asynccontextmanager
    async def lifespan(app):
        bridge=bridge_factory(store)
        app.state.bridge=bridge
        bridge.start()
        try:yield
        finally:bridge.close()
    app=FastAPI(title='FIRES 현장 관제',version='0.1.0',lifespan=lifespan)
    app.state.store=store
    app.add_middleware(TrustedHostMiddleware,allowed_hosts=['localhost','127.0.0.1','[::1]'])
    @app.middleware('http')
    async def local_controls(request:Request,call_next):
        if request.method not in ('GET','HEAD','OPTIONS') and not valid_origin(request.headers.get('origin')):
            return Response('허용되지 않은 요청 출처입니다.',status_code=403)
        return await call_next(request)
    async def execute(operation,payload=None):
        try:
            return await asyncio.wait_for(asyncio.wrap_future(app.state.bridge.submit(operation,payload)),timeout=12)
        except BridgeError as exc:raise HTTPException(exc.status,exc.message)
        except asyncio.TimeoutError:raise HTTPException(504,'응답 시간이 초과됐습니다. 재요청 전에 현재 임무 상태를 확인하세요.')
    @app.get('/api/health')
    async def health():
        snapshot=store.snapshot()
        return dict(backend='ok',ros_connected=snapshot['ros_connected'],readiness=snapshot['readiness'])
    @app.get('/api/state')
    async def state():return store.snapshot()
    @app.get('/api/topics')
    async def topics():return app.state.bridge.bindings
    @app.post('/api/mission/start',status_code=202)
    async def start(request:MissionRequest):return await execute('start',request.model_dump())
    @app.post('/api/mission/cancel')
    async def cancel():return await execute('cancel')
    @app.post('/api/comm')
    async def comm(request:CommRequest):return await execute('comm',request.model_dump())
    @app.get('/api/survivors')
    async def survivors(set_name:str=''):return await execute('survivors',dict(set_name=set_name))
    @app.get('/api/maps/{name}.png')
    async def map_image(name:str,v:int|None=None):
        topic={'shared_map':'/shared_map','a1_1':'/a1_1/map','a1_2':'/a1_2/map'}.get(name)
        with store.lock:value=store.maps.get(topic)
        if value is None:raise HTTPException(404,'지도 수신 대기 중입니다.')
        if v is not None and v!=value['meta']['version']:raise HTTPException(409,'지도 버전이 갱신됐습니다.')
        return Response(value['png'],media_type='image/png',headers={'Cache-Control':'no-store'})
    @app.get('/api/cameras/{robot}.jpg')
    async def camera(robot:str):
        with store.lock:value=store.cameras.get(robot)
        if not value or store.clock()-value['received']>8:
            raise HTTPException(503,'카메라 영상 수신이 중단됐습니다.')
        return Response(value['jpeg'],media_type='image/jpeg',headers={'Cache-Control':'no-store'})
    @app.websocket('/ws')
    async def websocket(ws:WebSocket):
        if not valid_origin(ws.headers.get('origin')):
            await ws.close(code=1008)
            return
        await ws.accept()
        try:
            while True:
                await asyncio.wait_for(ws.send_json(store.snapshot()),timeout=3)
                await asyncio.sleep(.5)
        except (WebSocketDisconnect,RuntimeError,asyncio.TimeoutError):pass
    dist=Path(__file__).resolve().parents[1]/'frontend/dist'
    if dist.exists():app.mount('/',StaticFiles(directory=dist,html=True),name='web')
    else:
        @app.get('/')
        async def missing_web():raise HTTPException(503,'프론트엔드를 먼저 빌드하세요.')
    return app

app=create_app()
