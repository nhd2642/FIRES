"""실제 대상 ROS 인터페이스와 관제 런타임을 확인한다. 시뮬레이션은 실행하지 않는다."""
import importlib
import json
from pathlib import Path
import os
import sys

MODULES = ('rclpy', 'cv2', 'numpy', 'fastapi', 'uvicorn', 'websockets')
for name in MODULES:
    try:
        importlib.import_module(name)
    except ImportError as exc:
        raise SystemExit(f'{name}을 불러올 수 없습니다: {exc}\n기존 ROS 환경을 source하고 관제 설치 스크립트를 확인하세요.')
try:
    from mission_interfaces.action import RunMission
    from mission_interfaces.msg import MissionState, SurvivorList, SurvivorReport, Zone
    from mission_interfaces.srv import SetComm, GetSurvivors
except ImportError as exc:
    raise SystemExit(f'mission_interfaces를 불러올 수 없습니다: {exc}\n로봇 작업 공간의 install/setup.bash를 source하거나 실행 인자로 지정하세요.')

EXPECTED = [
    (RunMission.Goal, {'num_sets'}),
    (RunMission.Result, {'success','message','survivors','found','expected','duration'}),
    (RunMission.Feedback, {'state','found','expected'}),
    (MissionState, {'phase','set_index','set_name','zones','comm'}),
    (SurvivorList, {'header','people'}),
    (SurvivorReport, {'header','robot','id','position','score','delay'}),
    (Zone, {'robot','x_min','x_max','y_min','y_max'}),
    (SetComm.Request, {'enabled'}),
    (SetComm.Response, {'success','message'}),
    (GetSurvivors.Request, {'set_name'}),
    (GetSurvivors.Response, {'success','message','survivors','expected'}),
]
schema_path = Path(__file__).resolve().parents[1] / 'interface_schema.json'
schema = json.loads(schema_path.read_text()) if schema_path.exists() else {}
for cls, required in EXPECTED:
    missing = required - set(cls.get_fields_and_field_types())
    if schema.get(cls.__name__) and schema[cls.__name__] != cls.get_fields_and_field_types():
        raise SystemExit(f'대상 ROS 메시지 필드 또는 타입이 패키지 기준과 다릅니다: {cls.__name__}')
    if missing:
        raise SystemExit(f'대상 ROS 인터페이스가 다릅니다: {cls.__name__}, 누락={sorted(missing)}')
print(f'환경 확인 통과: Python {sys.version_info.major}.{sys.version_info.minor}, ROS {os.environ.get("ROS_DISTRO", "미지정")}, ROS_DOMAIN_ID={os.environ.get("ROS_DOMAIN_ID", "0")}')
print('메시지/Action/Service 필드 11종 확인. 관제는 기존 로봇 토픽과 서비스가 준비되면 연결됩니다.')
