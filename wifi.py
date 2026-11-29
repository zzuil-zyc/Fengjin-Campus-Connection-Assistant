"""Connect to an existing Windows Wi-Fi profile and verify its SSID."""
import re
import subprocess
import time

SSID = 'zzuli-student'

class WifiError(Exception):
    pass

def parse_ssid(output):
    match = re.search(r'^\s*SSID\s*:\s*(.*?)\s*$', output, re.MULTILINE | re.IGNORECASE)
    return match.group(1).strip() if match else None

def _run_netsh(*args):
    try:
        result = subprocess.run(['netsh', 'wlan', *args], capture_output=True, text=True, errors='replace', timeout=15, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        return result.returncode, result.stdout + result.stderr
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise WifiError('无法运行 Windows Wi-Fi 命令，请确认无线网卡和 WLAN 服务可用。') from exc

def ensure_connected(log):
    log('检查当前 Wi-Fi…')
    code, output = _run_netsh('show', 'interfaces')
    if code:
        raise WifiError('无法读取 Wi-Fi 状态。请检查 Windows 位置权限和无线服务，然后重试。')
    if parse_ssid(output) == SSID:
        log('已连接校园 Wi-Fi，正在准备认证。')
        return True
    log('正在连接校园 Wi-Fi…')
    code, _ = _run_netsh('connect', 'name=' + SSID, 'ssid=' + SSID)
    if code:
        raise WifiError('无法请求连接校园 Wi-Fi，请先在 Windows 中手动连接一次并保存配置。')
    for _ in range(15):
        time.sleep(1)
        code, output = _run_netsh('show', 'interfaces')
        if code:
            raise WifiError('无法读取连接结果，请检查 Windows 位置权限后重试。')
        if parse_ssid(output) == SSID:
            log('已连接校园 Wi-Fi，正在准备认证。')
            return True
    raise WifiError('等待连接校园 Wi-Fi 超时，请检查无线信号，并先手动连接一次。')
