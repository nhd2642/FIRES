import math
import time
from collections import deque
import rclpy
from rclpy.node import Node
from rclpy.time import Time
from rclpy.duration import Duration
from rclpy.qos import qos_profile_sensor_data
from geometry_msgs.msg import PoseStamped
from sensor_msgs.msg import Imu, LaserScan, PointCloud2  # comm_relay scan_tilt_setup.sh: 몸 기울면 바닥 맞는 빔 지움
from sensor_msgs_py.point_cloud2 import create_cloud_xyz32
from std_msgs.msg import Header
from tf2_ros import Buffer, TransformListener

# 상대 A1 모양: Nav2 발자국 0.6 x 0.32 m + 둘레 5 cm, 비용지도 해상도 0.05 m
PEER_HALF = (0.35, 0.21)
CLEAR_R = 2.5          # 지우기 원 반경 (m): 국소 비용지도 3 x 3 m 의 모서리(2.12 m)보다 밖, nav2 obstacle_max_range(2.3)보다 밖

# 자세(나·상대)가 이보다 옛것이면 상대를 안 찍는다. 벽시계 초: 이 노드는 use_sim_time 없이 뜬다 (dual_slam.launch.py).
# pose_shared 는 시뮬 10 Hz 라 RTF 가 0.1 아래면 간격이 1 s 를 넘어 표시가 빠진다 (이 PC RTF 약 0.3). 통신 하트비트 판정(벽시계 1 s)과 같은 기준
PEER_MAX_AGE = 1.0


def fresh_peers(me_t, peers, now):
    """찍을 상대 (x, y, yaw) 목록. me_t = 내 자세를 받은 시각, peers = 이름 -> (x, y, yaw, 받은 시각). 내 자세가 옛것이면 전부 뺀다."""
    if me_t is None or now - me_t >= PEER_MAX_AGE:
        return []
    return [p[:3] for p in peers.values() if now - p[3] < PEER_MAX_AGE]


def box_points(x, y, yaw, step=0.05):
    """중심 (x, y), 방향 yaw 인 A1 직사각형을 채운 점들."""
    c, s = math.cos(yaw), math.sin(yaw)
    hl, hw = PEER_HALF
    nl, nw = math.ceil(2 * hl / step), math.ceil(2 * hw / step)
    return [(x + c * a - s * b, y + s * a + c * b)
            for a in (-hl + 2 * hl * i / nl for i in range(nl + 1))
            for b in (-hw + 2 * hw * j / nw for j in range(nw + 1))]


def peer_cloud_points(me_odom, me_world, peers):
    """odom 좌표 (x, y, z) 점들. 지우기 원 + 상대 직사각형. peers = 월드 (x, y, yaw), odom 방향 = 월드 방향."""
    mx, my = me_odom
    pts = [(mx + CLEAR_R * math.cos(math.radians(d / 2)), my + CLEAR_R * math.sin(math.radians(d / 2)), 0.2)
           for d in range(720)]
    for ox, oy, oyaw in peers:
        pts += [(x, y, 0.2) for x, y in box_points(mx + ox - me_world[0], my + oy - me_world[1], oyaw)]
    return pts


class ScanReadyRelay(Node):
    def __init__(self):
        super().__init__('scan_ready_relay')
        self.buffer = Buffer(cache_time=Duration(seconds=30))
        self.listener = TransformListener(self.buffer, self)
        self.queue = deque(maxlen=50)
        self.count = 0
        self.pub = self.create_publisher(
            LaserScan, '/a1_1/scan_ready', qos_profile_sensor_data)
        self.sub = self.create_subscription(
            LaserScan, '/a1_1/scan', self.scan_cb, qos_profile_sensor_data)
        self.timer = self.create_timer(0.05, self.process)
        # comm_relay scan_tilt_setup.sh: 리맵된 스캔 토픽(/<ns>/scan)에서 로봇 이름을 얻어 그 로봇 IMU 를 봄
        ns = self.sub.topic_name.strip('/').split('/')[0]
        self.lidar_h = float(self.declare_parameter('lidar_height', 0.28).value)
        self.imu = deque(maxlen=400)      # (시각 s, roll, pitch) rad
        self.clipped = 0
        self.create_subscription(Imu, f'/{ns}/imu/data', self.imu_cb, qos_profile_sensor_data)
        # 다른 로봇(Husky, 상대 A1)에 맞은 빔은 SLAM 에 넣지 않는다: 움직이는 로봇이 지도에 점 줄(자취)로 남아 전역 비용지도에서
        # 길을 막고 스캔 정합을 끌어당김 (2026-11-12 세트 1: Husky 를 따라가며 a1_2 지도가 번지고 위치가 2.3 m 어긋남).
        # 위치는 통신으로 받는 /husky/pose, /<상대>/pose_shared 와 자기 /<ns>/pose_shared (전부 월드). 국소 비용지도는 원래 스캔을 써서 Husky 를 피함 (상대 A1 은 아래 peer_obstacles)
        self.me = None                    # (x, y, yaw)
        self.me_t = None                  # 받은 시각 s
        self.others = {}                  # 이름 -> (x, y, 가릴 반경 m)
        self.create_subscription(PoseStamped, f'/{ns}/pose_shared', self.me_cb, 10)
        self.create_subscription(PoseStamped, '/husky/pose', lambda m: self.others.__setitem__(
            'husky', (m.pose.position.x, m.pose.position.y, 0.75)), 10)
        # P1 (2026-11-29): 라이다 평면이 상대 A1 몸통보다 위라 국소 비용지도에 상대가 거의 안 찍힘 -> 상대 자리를 점구름으로 줌
        self.peers = {}                   # 이름 -> (x, y, yaw, 받은 시각 s)
        self.peer_marked = 0              # 상대를 국소 지도 창(1.8 m) 안에 표시한 횟수
        self.peer_pub = self.create_publisher(PointCloud2, f'/{ns}/peer_obstacles', 10)
        for other in self.declare_parameter('robots', ['a1_1', 'a1_2']).value:
            if other != ns:
                self.create_subscription(PoseStamped, f'/{other}/pose_shared', lambda m, o=other: self.peer_cb(o, m), 10)

    def now_s(self):
        return self.get_clock().now().nanoseconds * 1e-9

    def peer_cb(self, name, m):
        p, q = m.pose.position, m.pose.orientation
        self.others[name] = (p.x, p.y, 0.5)
        self.peers[name] = (p.x, p.y, math.atan2(2 * (q.w * q.z + q.x * q.y), 1 - 2 * (q.y * q.y + q.z * q.z)),
                            self.now_s())

    def publish_peers(self, stamp):
        if self.me is None or not self.buffer.can_transform('odom', 'base_footprint', stamp):
            return
        t = self.buffer.lookup_transform('odom', 'base_footprint', stamp).transform.translation
        now = self.now_s()
        fresh = fresh_peers(self.me_t, self.peers, now)      # 옛 자세는 표시 안 함 (그래도 지우기 원은 냄)
        header = Header(stamp=stamp.to_msg(), frame_id='odom')
        self.peer_pub.publish(create_cloud_xyz32(header, peer_cloud_points((t.x, t.y), self.me[:2], fresh)))
        near = [math.hypot(x - self.me[0], y - self.me[1]) for x, y, _ in fresh]
        if near and min(near) < 1.8:
            self.peer_marked += 1
            if self.peer_marked % 100 == 1:
                self.get_logger().info(f'상대 표시: 거리 {min(near):.2f} m (누적 {self.peer_marked})')

    def me_cb(self, m):
        self.me_t = self.now_s()
        q = m.pose.orientation
        self.me = (m.pose.position.x, m.pose.position.y,
                   math.atan2(2 * (q.w * q.z + q.x * q.y), 1 - 2 * (q.y * q.y + q.z * q.z)))

    def mask_robots(self, msg):
        if self.me is None or not self.others:
            return msg
        x, y, yaw = self.me
        out, n = list(msg.ranges), 0
        for ox, oy, rad in self.others.values():
            d = math.hypot(ox - x, oy - y)
            if d > msg.range_max + rad or d < 1e-3:
                continue
            half = math.asin(min(1.0, rad / d)) if d > rad else math.pi      # 그 로봇이 차지하는 방위 폭
            center = math.atan2(oy - y, ox - x) - yaw
            for i, r in enumerate(out):
                if not math.isfinite(r) or abs(r - d) > rad:
                    continue
                a = msg.angle_min + i * msg.angle_increment - center
                if abs(math.atan2(math.sin(a), math.cos(a))) <= half:
                    out[i] = float('nan')
                    n += 1
        if n:
            msg.ranges = out
        return msg

    def imu_cb(self, m):
        q = m.orientation
        roll = math.atan2(2 * (q.w * q.x + q.y * q.z), 1 - 2 * (q.x * q.x + q.y * q.y))
        pitch = math.asin(max(-1.0, min(1.0, 2 * (q.w * q.y - q.z * q.x))))
        self.imu.append((m.header.stamp.sec + m.header.stamp.nanosec * 1e-9, roll, pitch))

    def clip_floor(self, msg):
        if not self.imu:
            return msg
        t = msg.header.stamp.sec + msg.header.stamp.nanosec * 1e-9
        _, roll, pitch = min(self.imu, key=lambda a: abs(a[0] - t))
        if abs(roll) < 0.02 and abs(pitch) < 0.02:
            return msg
        out = list(msg.ranges)
        n = 0
        for i, r in enumerate(out):
            if not math.isfinite(r):
                continue
            a = msg.angle_min + i * msg.angle_increment
            z = -math.sin(pitch) * math.cos(a) + math.sin(roll) * math.cos(pitch) * math.sin(a) - 0.0087
            if z < 0 and r > 0.9 * self.lidar_h / -z:
                out[i] = float('nan')
                n += 1
        if n:
            self.clipped += 1
            if self.clipped % 50 == 1:
                self.get_logger().info(f'몸 기울기(roll {math.degrees(roll):.1f}, pitch {math.degrees(pitch):.1f}°): '
                                       f'바닥 맞는 빔 {n} 개 지움 (지운 스캔 누적 {self.clipped})')
            msg.ranges = out
        return msg

    def scan_cb(self, msg):
        self.queue.append((time.monotonic(), msg))

    def process(self):
        while self.queue:
            received, msg = self.queue[0]
            stamp = Time.from_msg(msg.header.stamp)
            if self.buffer.can_transform('odom', msg.header.frame_id, stamp):
                self.pub.publish(self.clip_floor(self.mask_robots(msg)))
                self.publish_peers(stamp)
                self.queue.popleft()
                self.count += 1
                if self.count % 20 == 0:
                    self.get_logger().info(
                        f'Forwarded {self.count} scans, waiting={len(self.queue)}')
            elif time.monotonic() - received > 3.0:
                self.queue.popleft()
                self.get_logger().warn('Dropped scan: TF unavailable')
            else:
                break

def main():
    rclpy.init()
    node = ScanReadyRelay()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()

if __name__ == '__main__':
    main()
