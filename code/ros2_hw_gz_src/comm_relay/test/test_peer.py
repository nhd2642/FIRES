"""a1_exploration/scripts/scan_ready_relay.py: 상대 A1 장애물 점 (P1)."""
import math
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', 'a1_exploration', 'scripts'))
from scan_ready_relay import CLEAR_R, box_points, fresh_peers, peer_cloud_points  # noqa: E402


def test_box_points_follow_yaw():
    pts = box_points(1.0, 2.0, math.pi / 2)                  # 북쪽을 봄 -> 긴 쪽이 y
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    assert math.isclose(max(xs) - min(xs), 0.42) and math.isclose(max(ys) - min(ys), 0.70)
    assert math.isclose((max(xs) + min(xs)) / 2, 1.0) and math.isclose((max(ys) + min(ys)) / 2, 2.0)


def test_peer_cloud_uses_world_difference_from_odom():
    me_odom, me_world = (5.0, -1.0), (40.0, 3.0)
    pts = peer_cloud_points(me_odom, me_world, [(41.0, 2.5, 0.0)])     # 상대는 동 1.0, 남 0.5
    box = [p for p in pts if math.dist(p[:2], me_odom) < CLEAR_R - 0.1]
    assert math.isclose(sum(p[0] for p in box) / len(box), 6.0) and math.isclose(sum(p[1] for p in box) / len(box), -1.5)
    assert len(pts) == len(box) + 720


def test_peer_cloud_without_peers_only_clears():
    pts = peer_cloud_points((0.0, 0.0), (0.0, 0.0), [])
    assert len(pts) == 720 and all(math.isclose(math.hypot(p[0], p[1]), CLEAR_R) for p in pts)


def test_fresh_peers_drops_old_poses():
    peers = {'a1_2': (1.0, 2.0, 0.5, 10.0)}
    assert fresh_peers(10.2, peers, 10.5) == [(1.0, 2.0, 0.5)]
    assert fresh_peers(11.4, peers, 11.5) == []          # 상대 자세가 1 s 넘게 옛것
    assert fresh_peers(9.0, peers, 10.5) == []           # 내 자세가 옛것
    assert fresh_peers(None, peers, 10.5) == []
