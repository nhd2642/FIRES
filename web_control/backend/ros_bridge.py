"""관제 전용 ROS 계층. 속도 명령 발행자는 만들지 않는다."""
import hashlib
import math
import os
import queue
import threading
import time
from concurrent.futures import Future
import cv2
import numpy as np
import rclpy
from rclpy.action import ActionClient
from rclpy.context import Context
from rclpy.executors import SingleThreadedExecutor
from rclpy.node import Node
from rclpy.qos import QoSProfile, ReliabilityPolicy, DurabilityPolicy
from rosidl_runtime_py.utilities import get_message
from rosidl_runtime_py.convert import message_to_ordereddict
from action_msgs.srv import CancelGoal
from mission_interfaces.action import RunMission
from mission_interfaces.srv import SetComm, GetSurvivors

ROBOTS = ('a1_1', 'a1_2')
SENSOR = QoSProfile(depth=5, reliability=ReliabilityPolicy.BEST_EFFORT)
LATCHED = QoSProfile(depth=1, reliability=ReliabilityPolicy.RELIABLE, durability=DurabilityPolicy.TRANSIENT_LOCAL)

class BridgeError(Exception):
    def __init__(self, status, message):
        self.status, self.message = status, message
        super().__init__(message)

def yaw(q):
    return math.atan2(2*(q.w*q.z+q.x*q.y), 1-2*(q.y*q.y+q.z*q.z))

def project_point(point, anchor):
    c, s = math.cos(anchor['theta']), math.sin(anchor['theta'])
    return dict(x=anchor['x']+c*point['x']-s*point['y'], y=anchor['y']+s*point['x']+c*point['y'])

def image_to_jpeg(msg):
    channels = {'rgb8':3, 'bgr8':3, 'rgba8':4, 'bgra8':4, 'mono8':1}
    count = channels.get(msg.encoding)
    if count is None:
        raise ValueError('지원하지 않는 영상 형식: '+msg.encoding)
    raw = np.frombuffer(bytes(msg.data), dtype=np.uint8)
    image = raw.reshape(msg.height, msg.step)[:, :msg.width*count]
    image = image.reshape(msg.height, msg.width, count) if count>1 else image.reshape(msg.height,msg.width)
    conversion = {'rgb8':cv2.COLOR_RGB2BGR, 'rgba8':cv2.COLOR_RGBA2BGR, 'bgra8':cv2.COLOR_BGRA2BGR}
    if msg.encoding in conversion:
        image = cv2.cvtColor(image, conversion[msg.encoding])
    ok, encoded = cv2.imencode('.jpg', image, [cv2.IMWRITE_JPEG_QUALITY, 78])
    if not ok:
        raise ValueError('JPEG 인코딩 실패')
    return encoded.tobytes()

class RosBridge(Node):
    def __init__(self, store):
        self.context_private = Context()
        rclpy.init(context=self.context_private)
        super().__init__('fires_web_control', context=self.context_private)
        self.store = store
        self.commands = queue.Queue(maxsize=32)
        self.guard = self.create_guard_condition(self.drain_commands)
        self.goal = None
        self.start_pending = False
        self.epoch = 0
        self.sim_time = None
        self.bindings = []
        self.subscriptions_kept = []
        self.run_client = ActionClient(self, RunMission, '/husky/run_mission')
        self.cancel_client = self.create_client(CancelGoal, '/husky/run_mission/_action/cancel_goal')
        self.comm_client = self.create_client(SetComm, '/husky/set_comm')
        self.survivors_client = self.create_client(GetSurvivors, '/husky/get_survivors')
        self.bind('/clock_slow', 'rosgraph_msgs/msg/Clock', self.on_clock, SENSOR)
        self.bind('/mission/state', 'mission_interfaces/msg/MissionState', self.on_message, LATCHED, 8)
        self.bind('/husky/pose', 'geometry_msgs/msg/PoseStamped', self.on_message)
        self.bind('/husky/survivors', 'mission_interfaces/msg/SurvivorList', self.on_message, LATCHED, 30)
        self.bind('/husky/survivor_report', 'mission_interfaces/msg/SurvivorReport', self.on_report)
        self.bind('/shared_map', 'nav_msgs/msg/OccupancyGrid', self.on_map, LATCHED, 30)
        self.bind('/frontier_candidates', 'geometry_msgs/msg/PoseArray', self.on_frontiers, SENSOR, 30)
        self.bind('/frontier_candidates_comm', 'geometry_msgs/msg/PoseArray', self.on_frontiers, SENSOR, 30)
        self.bind('/husky/imu', 'sensor_msgs/msg/Imu', self.on_imu)
        self.bind('/rosout', 'rcl_interfaces/msg/Log', self.on_log)
        for ns in ROBOTS:
            self.bind('/'+ns+'/map', 'nav_msgs/msg/OccupancyGrid', self.on_map, LATCHED, 30)
            self.bind('/'+ns+'/pose_shared', 'geometry_msgs/msg/PoseStamped', self.on_message)
            self.bind('/'+ns+'/map_anchor', 'geometry_msgs/msg/Pose2D', self.on_message, LATCHED, 30)
            self.bind('/'+ns+'/front_camera/image_raw', 'sensor_msgs/msg/Image', self.on_image, SENSOR, 8)
            self.bind('/'+ns+'/imu/data', 'sensor_msgs/msg/Imu', self.on_imu)
            self.bind('/'+ns+'/comm_status', 'std_msgs/msg/Bool', self.on_message, SENSOR, 2.5)
            self.bind('/'+ns+'/comm_mode', 'std_msgs/msg/String', self.on_message, LATCHED, 8)
            self.bind('/'+ns+'/nav_executor/state', 'std_msgs/msg/String', self.on_message, SENSOR, 8)
            self.bind('/'+ns+'/nav_executor/events', 'std_msgs/msg/String', self.on_event)
            self.bind('/'+ns+'/nav_executor/path', 'nav_msgs/msg/Path', self.on_path, LATCHED, 30)
            self.bind('/'+ns+'/exploration_goal', 'geometry_msgs/msg/PoseStamped', self.on_message, SENSOR, 30)
        self.create_timer(1, self.refresh_readiness)
        self.ros_executor = SingleThreadedExecutor(context=self.context_private)
        self.ros_executor.add_node(self)
        self.thread = threading.Thread(target=self.ros_executor.spin, name='fires-ros', daemon=True)

    def bind(self, topic, type_name, callback, qos=SENSOR, ttl=5):
        self.bindings.append(dict(topic=topic, type=type_name, reliability=qos.reliability.name,
                                  durability=qos.durability.name, stale_after_s=ttl))
        self.subscriptions_kept.append(self.create_subscription(get_message(type_name), topic,
            lambda msg: callback(topic, msg, ttl), qos))

    def start(self):
        self.thread.start()
        self.store.event('info', 'ROS 관제 연결을 시작했습니다. Domain '+os.environ.get('ROS_DOMAIN_ID','0'))

    def close(self):
        self.ros_executor.shutdown(timeout_sec=5)
        self.thread.join(timeout=5)
        self.destroy_node()
        self.context_private.shutdown()

    def refresh_readiness(self):
        with self.store.lock:
            self.store.readiness = dict(run_mission=self.run_client.server_is_ready(),
                set_comm=self.comm_client.service_is_ready(), get_survivors=self.survivors_client.service_is_ready(),
                ros_thread_alive=self.thread.is_alive(), ros_domain_id=os.environ.get('ROS_DOMAIN_ID','0'))

    def on_clock(self, topic, msg, ttl):
        seconds = msg.clock.sec+msg.clock.nanosec/1e9
        if self.sim_time is not None and seconds < self.sim_time-1:
            self.epoch += 1
            self.goal = None
            self.start_pending = False
            self.store.reset()
        self.sim_time = seconds
        self.store.put(topic, dict(seconds=seconds), 2.5)

    def on_message(self, topic, msg, ttl):
        value = dict(message_to_ordereddict(msg))
        if topic=='/mission/state':
            previous = self.store.snapshot()['topics'].get(topic,{}).get('data')
            if not previous or (previous['phase'],previous['set_index'],previous['comm'])!=(msg.phase,msg.set_index,msg.comm):
                self.store.event('info', msg.phase+' / '+msg.set_name+' / 통신 '+('연결' if msg.comm else '단절'), '임무')
        self.store.put(topic, value, ttl)

    def on_imu(self, topic, msg, ttl):
        q=msg.orientation
        if msg.orientation_covariance[0]==-1 or q.x*q.x+q.y*q.y+q.z*q.z+q.w*q.w<1e-12:
            self.store.put(topic,dict(orientation_available=False),ttl)
            return
        roll=math.atan2(2*(q.w*q.x+q.y*q.z),1-2*(q.x*q.x+q.y*q.y))
        pitch=math.asin(max(-1,min(1,2*(q.w*q.y-q.z*q.x))))
        self.store.put(topic, dict(roll_deg=math.degrees(roll),pitch_deg=math.degrees(pitch),yaw_deg=math.degrees(yaw(q))),ttl)

    def on_frontiers(self, topic, msg, ttl):
        self.store.put(topic, dict(frame=msg.header.frame_id, points=[[p.position.x,p.position.y] for p in msg.poses]),ttl)

    def on_path(self, topic, msg, ttl):
        self.store.put(topic,dict(frame=msg.header.frame_id,points=[[p.pose.position.x,p.pose.position.y] for p in msg.poses]),ttl)

    def on_map(self, topic, msg, ttl):
        raw=msg.data.tobytes()
        meta=dict(width=msg.info.width,height=msg.info.height,resolution=msg.info.resolution,
            origin=dict(x=msg.info.origin.position.x,y=msg.info.origin.position.y,yaw=yaw(msg.info.origin.orientation)),frame=msg.header.frame_id)
        digest=hashlib.sha256(raw+repr(meta).encode()).hexdigest()
        with self.store.lock:
            old=self.store.maps.get(topic)
            if old and old['digest']==digest:
                self.store.put(topic,old['meta'],ttl)
                return
        values=np.frombuffer(raw,dtype=np.int8).reshape(msg.info.height,msg.info.width)
        pixels=np.full(values.shape,41,dtype=np.uint8)
        pixels[values==0]=206
        pixels[values>0]=np.maximum(20,206-values[values>0].astype(np.int16)*185//100).astype(np.uint8)
        ok,png=cv2.imencode('.png',pixels)
        if not ok: return
        with self.store.lock:
            self.store.sequence+=1
            meta['version']=self.store.sequence
            self.store.maps[topic]=dict(png=png.tobytes(),meta=meta,digest=digest)
            self.store.put(topic,meta,ttl)

    def on_image(self, topic, msg, ttl):
        try:
            jpeg=image_to_jpeg(msg)
            ns=topic.split('/')[1]
            with self.store.lock:
                self.store.sequence+=1
                meta=dict(width=msg.width,height=msg.height,encoding=msg.encoding,version=self.store.sequence)
                self.store.cameras[ns]=dict(jpeg=jpeg,received=self.store.clock())
                self.store.put(topic,meta,ttl)
        except (ValueError,cv2.error) as exc:
            self.store.event('error',str(exc),topic)

    def on_report(self, topic, msg, ttl):
        report=dict(message_to_ordereddict(msg))
        anchor=self.store.snapshot()['topics'].get('/'+msg.robot+'/map_anchor',{}).get('data')
        report['shared_position']=project_point(report['position'],anchor) if anchor else None
        report['received_at']=time.time()
        with self.store.lock:self.store.reports.append(report)
        self.store.put(topic,report,ttl)
        self.store.event('info',msg.robot+' 생존자 보고 / 신뢰도 '+str(round(msg.score,3))+' / 지연 '+str(round(msg.delay,2))+'s','생존자')

    def on_event(self, topic, msg, ttl):
        self.store.event('info',msg.data,topic.split('/')[1])

    def on_log(self, topic, msg, ttl):
        if msg.level>=30:self.store.event('error' if msg.level>=40 else 'warn',msg.msg,msg.name)

    def submit(self, operation, payload=None):
        promise=Future()
        try:self.commands.put_nowait((operation,payload or {},promise))
        except queue.Full:
            promise.set_exception(BridgeError(429,'제어 요청이 많습니다. 잠시 후 상태를 확인하세요.'))
            return promise
        self.guard.trigger()
        return promise

    @staticmethod
    def resolve(promise, value=None, error=None):
        if not promise.done():
            if error:promise.set_exception(error)
            else:promise.set_result(value)

    def drain_commands(self):
        while not self.commands.empty():
            operation,payload,promise=self.commands.get_nowait()
            if promise.cancelled():continue
            try:self.command(operation,payload,promise)
            except Exception as exc:self.resolve(promise,error=exc)

    def command(self, operation, payload, promise):
        snapshot=self.store.snapshot()
        if not snapshot['ros_connected']:
            raise BridgeError(503,'ROS 상태 수신이 중단됐습니다. 시뮬레이션 연결을 확인하세요.')
        phase=snapshot['topics'].get('/mission/state',{}).get('data',{}).get('phase')
        if operation=='start':
            if self.start_pending or self.goal is not None or phase!='IDLE':
                raise BridgeError(409,'IDLE 상태에서만 임무를 시작할 수 있습니다.')
            if not self.run_client.server_is_ready():raise BridgeError(503,'임무 Action 서버가 없습니다.')
            self.start_pending=True
            epoch=self.epoch
            self.store.set_action(status='requesting',feedback=None,result=None)
            future=self.run_client.send_goal_async(RunMission.Goal(num_sets=payload['num_sets']),
                feedback_callback=lambda msg:self.feedback(msg,epoch))
            def accepted(f):
                if epoch!=self.epoch:return self.resolve(promise,error=BridgeError(409,'시뮬레이션이 재시작됐습니다.'))
                self.start_pending=False
                try:
                    handle=f.result()
                    if not handle.accepted:
                        self.store.set_action(status='rejected')
                        return self.resolve(promise,error=BridgeError(409,'로봇 시스템이 임무 요청을 거절했습니다.'))
                    self.goal=handle
                    uid=bytes(handle.goal_id.uuid).hex()
                    self.store.set_action(status='accepted',goal_id=uid)
                    handle.get_result_async().add_done_callback(lambda result:self.finished(result,epoch))
                    self.store.event('info','임무 시작 요청이 수락됐습니다.','제어')
                    self.resolve(promise,dict(accepted=True,goal_id=uid))
                except Exception as exc:self.resolve(promise,error=exc)
            future.add_done_callback(accepted)
        elif operation=='cancel':
            if self.goal is not None:
                future=self.goal.cancel_goal_async()
            elif phase in ('TRANSIT','EXPLORE','REGROUP') and self.cancel_client.service_is_ready():
                future=self.cancel_client.call_async(CancelGoal.Request())
            else:raise BridgeError(409,'취소할 진행 중 임무가 없습니다.')
            def canceled(f):
                try:
                    response=dict(message_to_ordereddict(f.result()))
                    accepted=bool(response['goals_canceling'])
                    self.store.event('info' if accepted else 'warn','임무 취소 '+('수락' if accepted else '거절'),'제어')
                    self.resolve(promise,dict(accepted=accepted,**response))
                except Exception as exc:self.resolve(promise,error=exc)
            future.add_done_callback(canceled)
        else:
            client=self.comm_client if operation=='comm' else self.survivors_client
            if not client.service_is_ready():raise BridgeError(503,'ROS 서비스가 없습니다.')
            request=SetComm.Request(enabled=payload['enabled']) if operation=='comm' else GetSurvivors.Request(set_name=payload.get('set_name',''))
            def completed(f):
                try:
                    response=dict(message_to_ordereddict(f.result()))
                    if not response['success']:return self.resolve(promise,error=BridgeError(400,response['message']))
                    if operation=='comm':self.store.event('warn' if not payload['enabled'] else 'info',response['message'],'통신 시험')
                    self.resolve(promise,response)
                except Exception as exc:self.resolve(promise,error=exc)
            client.call_async(request).add_done_callback(completed)

    def feedback(self, msg, epoch):
        if epoch==self.epoch:self.store.set_action(feedback=dict(message_to_ordereddict(msg.feedback)))

    def finished(self, future, epoch):
        if epoch!=self.epoch:return
        response=future.result()
        self.goal=None
        names={4:'succeeded',5:'canceled',6:'aborted'}
        self.store.set_action(status=names.get(response.status,'unknown'),result=dict(message_to_ordereddict(response.result)),ros_status=response.status)
        self.store.event('info','임무 결과: '+response.result.message,'임무')
