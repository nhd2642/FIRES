# P1 (A1 끼리 접촉 대책) 판정: python3 p1_judge.py <결과폴더>...
# motion.csv (2 Hz, 시뮬 시간, 정답 자세) 로 센다. 발자국 = Nav2 설정 0.6 x 0.32 m.
import csv, math, os, sys


def corners(x, y, th, l=0.6, w=0.32):
    c, s = math.cos(th), math.sin(th)
    return [(x + c * a - s * b, y + s * a + c * b) for a, b in ((l/2, w/2), (l/2, -w/2), (-l/2, -w/2), (-l/2, w/2))]


def overlap(A, B):
    for P in (A, B):
        for i in range(4):
            (x1, y1), (x2, y2) = P[i], P[(i+1) % 4]
            nx, ny = y2 - y1, x1 - x2
            a = [nx*x + ny*y for x, y in A]
            b = [nx*x + ny*y for x, y in B]
            if max(a) < min(b) or max(b) < min(a):
                return False
    return True


def ang(a):
    return math.atan2(math.sin(a), math.cos(a))


def episodes(ts, gap=5.0):
    n, last = 0, None
    for t in ts:
        if last is None or t - last > gap:
            n += 1
        last = t
    return n


for d in sys.argv[1:]:
    R = []
    for r in csv.DictReader(open(os.path.join(d, 'motion.csv'))):
        try:
            v = {n: tuple(float(r[f'{n}_{k}']) for k in ('gt_x', 'gt_y', 'gt_yaw', 'vx', 'wz'))
                 + (float(r.get(f'{n}_vy') or 0), r[f'{n}_state']) for n in ('a1_1', 'a1_2')}
        except ValueError:
            continue
        a, b = v['a1_1'], v['a1_2']
        R.append((float(r['t']), r['phase'], v, math.hypot(a[0]-b[0], a[1]-b[1]),
                  overlap(corners(*a[:3]), corners(*b[:3]))))
    ov = [t for t, p, v, dist, o in R if o]
    window = [t for t, p, v, dist, o in R if dist < 1.8]                     # 상대가 국소 지도 창 안
    pushed, far_max = {'a1_1': [], 'a1_2': []}, 0.0
    for n in pushed:
        for i in range(6, len(R)):
            w = R[i-6:i+1]                                                   # 3 s: 앞 1 s 도 명령 0 이어야 함
            if w[-1][0] - w[0][0] > 3.6 or any(abs(x[2][n][k]) > 1e-3 for x in w for k in (3, 4, 5)):
                continue
            rot = abs(math.degrees(ang(w[-1][2][n][2] - w[2][2][n][2])))     # 뒤 2 s 회전
            if min(x[3] for x in w) > 1.5:
                far_max = max(far_max, rot)
            elif rot > 2.0:
                pushed[n].append(w[-1][0])
    turn = [t for t, p, v, dist, o in R if dist < 0.8 and any(v[n][6] == 'TURNING' for n in v)]
    block, run = [], {'a1_1': None, 'a1_2': None}                            # FOLLOWING 인데 명령 0 이 5 s, 상대 1.5 m 안
    for t, p, v, dist, o in R:
        for n in run:
            z = v[n][6] == 'FOLLOWING' and dist < 1.5 and all(abs(v[n][k]) < 1e-3 for k in (3, 4, 5))
            if not z:
                run[n] = None
                continue
            run[n] = t if run[n] is None else run[n]
            if t - run[n] >= 5.0:
                block.append(t)
    log = open(os.path.join(d, 'mission.log'), errors='replace').read()
    summ = open(os.path.join(d, 'summary.txt'), errors='replace').read()
    res = next((l for l in summ.splitlines() if l.startswith('RESULT')), 'RESULT 없음')
    end = R[-1][0] if R else 0
    print(f'== {os.path.basename(d.rstrip("/"))}')
    print(f'  상대가 1.8 m 안: {len(window)*0.5:.0f} s ({episodes(window)} 번) | 최소 중심 거리 {min(x[3] for x in R):.2f} m')
    print(f'  발자국 겹침: {episodes(ov)} 번, {len(ov)*0.5:.1f} s')
    print(f'  선 로봇 밀림(2 s 에 2° 넘게): a1_1 {episodes(pushed["a1_1"])}, a1_2 {episodes(pushed["a1_2"])} 번 (멀 때 최대 {far_max:.1f}°)')
    print(f'  TURNING + 상대 0.8 m 안: {episodes(turn)} 번 | FOLLOWING 명령 0 5 s + 상대 1.5 m 안: {episodes(block)} 번')
    print(f'  0 명령 감시 {log.count("0 명령 감시: FOLLOWING")}, 목표 실패 {log.count("목표 실패:")} | 시뮬 끝 {end:.0f} s | {res}')
