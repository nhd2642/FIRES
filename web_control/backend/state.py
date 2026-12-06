"""ROS 콜백과 HTTP 사이의 최신 관측값 저장소. 시각과 유효 기간은 벽시계 기준이다."""
import copy
import threading
import time
import uuid
from collections import deque

class StateStore:
    def __init__(self, clock=time.monotonic):
        self.clock = clock
        self.lock = threading.RLock()
        self.topics = {}
        self.maps = {}
        self.cameras = {}
        self.events = deque(maxlen=200)
        self.reports = deque(maxlen=100)
        self.action = None
        self.readiness = {}
        self.sequence = 0
        self.session = uuid.uuid4().hex

    def put(self, topic, data, ttl=5.0):
        with self.lock:
            self.sequence += 1
            self.topics[topic] = dict(data=data, received=self.clock(), ttl=ttl, seq=self.sequence)

    def event(self, level, message, source='관제'):
        with self.lock:
            self.sequence += 1
            self.events.append(dict(id=self.sequence, time=time.time(), level=level, source=source, message=message))

    def set_action(self, **values):
        with self.lock:
            self.action = {**(self.action or {}), **values}

    def fresh(self, topic):
        with self.lock:
            v = self.topics.get(topic)
            return bool(v and self.clock() - v['received'] <= v['ttl'])

    def reset(self):
        with self.lock:
            self.topics.clear()
            self.maps.clear()
            self.cameras.clear()
            self.reports.clear()
            self.action = None
            self.session = uuid.uuid4().hex
        self.event('info', '시뮬레이션 시각이 초기화되어 새 관측을 기다립니다.')

    def snapshot(self):
        now = self.clock()
        with self.lock:
            topics = {k: dict(data=v['data'], seq=v['seq'], age_s=round(now-v['received'], 3),
                             stale=now-v['received'] > v['ttl']) for k,v in self.topics.items()}
            return copy.deepcopy(dict(type='snapshot', protocol=1, server_time=time.time(), session=self.session,
                ros_connected=self.fresh('/clock_slow') and self.fresh('/mission/state'), topics=topics,
                readiness=self.readiness, action=self.action, events=list(self.events), reports=list(self.reports)))
