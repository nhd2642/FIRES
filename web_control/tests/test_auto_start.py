"""실제 /proc 탐색 규칙과 안전한 실행 환경 선택을 검사한다."""
import importlib.util
from pathlib import Path
from unittest.mock import Mock
import pytest

SCRIPT = Path(__file__).resolve().parents[1] / 'scripts/auto_start_control.py'
spec = importlib.util.spec_from_file_location('auto_control', SCRIPT)
auto = importlib.util.module_from_spec(spec)
spec.loader.exec_module(auto)


def workspace(tmp_path, name='robot'):
    install = tmp_path / name / 'install'
    prefix = install / 'mission_interfaces'
    marker = prefix / 'share/ament_index/resource_index/packages/mission_interfaces'
    marker.parent.mkdir(parents=True)
    marker.write_text('')
    (install / 'setup.bash').write_text('# ROS workspace\n')
    return prefix


def process(root, pid, prefix, domain='71', extra=None, start='123', executable='husky_mission'):
    folder = root / str(pid)
    folder.mkdir(parents=True, exist_ok=True)
    (folder / 'cmdline').write_bytes(b'/usr/bin/python3\0' + ('/robot/' + executable).encode() + b'\0')
    fields = ['S', '1'] + ['0'] * 17 + [start]
    (folder / 'stat').write_text(str(pid) + ' (python3) ' + ' '.join(fields))
    env = dict(ROS_DISTRO='humble', AMENT_PREFIX_PATH=str(prefix), PATH='/usr/bin:/bin')
    if domain is not None:
        env['ROS_DOMAIN_ID'] = domain
    env.update(extra or {})
    (folder / 'environ').write_bytes(b'\0'.join((k + '=' + v).encode() for k, v in env.items()))
    return folder


def test_discovers_real_workspace_and_default_domain(tmp_path):
    prefix = workspace(tmp_path)
    root = tmp_path / 'proc'
    process(root, 10, prefix, domain=None)
    selected = auto.choose(auto.discover(root), interactive=False)
    assert selected['setup'] == str(prefix.parent / 'setup.bash')
    assert selected['domain'] == 0
    assert auto.still_running(selected, root)


def test_groups_duplicate_wrappers_but_not_other_domains(tmp_path):
    prefix = workspace(tmp_path)
    root = tmp_path / 'proc'
    process(root, 10, prefix)
    process(root, 11, prefix)
    process(root, 12, prefix, domain='72')
    candidates = auto.discover(root)
    assert len(candidates) == 2
    assert len(candidates[0]['processes']) == 2
    with pytest.raises(auto.LaunchError, match='--pid'):
        auto.choose(candidates, interactive=False)
    assert auto.choose(candidates, pid=12)['domain'] == 72


def test_reused_pid_is_not_accepted(tmp_path):
    prefix = workspace(tmp_path)
    root = tmp_path / 'proc'
    process(root, 10, prefix, start='1')
    selected = auto.discover(root)[0]
    process(root, 10, prefix, start='2')
    assert not auto.still_running(selected, root)


def test_missing_and_similar_names_are_not_guessed(tmp_path):
    prefix = workspace(tmp_path)
    root = tmp_path / 'proc'
    process(root, 10, prefix, executable='unrelated_husky_mission')
    assert auto.discover(root) == []
    with pytest.raises(auto.LaunchError, match='먼저 실행'):
        auto.choose([], interactive=False)


def test_environment_replaces_other_ros_settings_without_changing_parent():
    parent = {'ROS_DISTRO': 'iron', 'ROS_DOMAIN_ID': '9', 'RMW_IMPLEMENTATION': 'other', 'HOME': '/home/test'}
    selected = {'domain': 71, 'env': {'ROS_DISTRO': 'humble', 'PATH': '/usr/bin', 'ROS_LOCALHOST_ONLY': '0'}}
    result = auto.child_environment(selected, 8011, parent)
    assert result['ROS_DOMAIN_ID'] == '71' and result['ROS_DISTRO'] == 'humble'
    assert 'RMW_IMPLEMENTATION' not in result
    assert result['HOME'] == parent['HOME'] and parent['ROS_DISTRO'] == 'iron'
    assert result['FIRES_WEB_PORT'] == '8011'


def test_windows_browser_uses_hidden_helper_not_a_shell_string(monkeypatch):
    monkeypatch.setattr(auto.shutil, 'which', lambda name: 'powershell.exe' if name == 'powershell.exe' else None)
    runner = Mock()
    monkeypatch.setattr(auto.subprocess, 'run', runner)
    auto.open_browser('http://localhost:8011')
    args = runner.call_args[0][0]
    assert args[:5] == ['powershell.exe', '-NoProfile', '-NonInteractive', '-WindowStyle', 'Hidden']
    assert 'Chrome' in args[-1] and 'http://localhost:8011' in args[-1]
    assert not runner.call_args[1].get('shell', False)


def test_ready_wait_does_not_accept_another_domain(monkeypatch):
    import io
    process = Mock()
    process.poll.return_value = None
    responses = [dict(backend='ok', readiness={'ros_domain_id': '9'}),
                 dict(backend='ok', readiness={'ros_domain_id': '71'}, ros_connected=False)]
    opener = Mock()
    opener.open.side_effect = [io.BytesIO(auto.json.dumps(x).encode()) for x in responses]
    monkeypatch.setattr(auto.urllib.request, 'build_opener', lambda *args: opener)
    monkeypatch.setattr(auto.time, 'sleep', lambda duration: None)
    result = auto.wait_ready(process, 8011, 71)
    assert result['readiness']['ros_domain_id'] == '71'
    assert opener.open.call_count == 2
