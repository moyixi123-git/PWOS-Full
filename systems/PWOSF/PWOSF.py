# -*- coding: utf-8 -*-
# PWOSF - Embedded/Edge System v1.0
# PWOS-E 升级版：零第三方，MicroPython + PC Mock 单文件双模式。
# 六项能力：HW / NET / AUTH / STORE / SENSOR / REMOTE。

import sys
import os
import gc
import time
import json
import hashlib
import binascii

PWOSF_VERSION = 'PWOSF v1.0'
PWOSF_SCHEMA = 1

try:
    import secrets as _secrets
except ImportError:
    _secrets = None


def _pwosf_is_pc():
    impl = getattr(sys, 'implementation', None)
    name = getattr(impl, 'name', '') if impl is not None else ''
    return name != 'micropython'


PWOSF_PC_MODE = _pwosf_is_pc()


# ============================================================
# 基础工具
# ============================================================
def _pwosf_open(path, mode):
    try:
        return open(path, mode, encoding='utf-8')
    except (TypeError, ValueError):
        return open(path, mode)


def _pwosf_random_bytes(n):
    if _secrets is not None:
        try:
            return _secrets.token_bytes(n)
        except Exception:
            pass
    try:
        return os.urandom(n)
    except Exception:
        pass
    out = bytearray()
    x = (int(time.time() * 1000000) ^ id(object())) & 0x7FFFFFFF
    for _ in range(n):
        x = (1103515245 * x + 12345) & 0x7FFFFFFF
        out.append(x & 0xFF)
    return bytes(out)


def _pwosf_xor_bytes(data, value):
    out = bytearray()
    for b in data:
        out.append(b ^ value)
    return bytes(out)


def _pwosf_hmac_sha256(key, msg):
    block = 64
    if len(key) > block:
        key = hashlib.sha256(key).digest()
    key = key + b'\x00' * (block - len(key))
    inner = hashlib.sha256(_pwosf_xor_bytes(key, 0x36) + msg).digest()
    return hashlib.sha256(_pwosf_xor_bytes(key, 0x5c) + inner).digest()


def _pwosf_int_block(n):
    return b'\x00\x00\x00' + bytes(bytearray([n & 0xFF]))


def _pwosf_pbkdf2_sha256(password, salt, iterations, dklen=32):
    if hasattr(hashlib, 'pbkdf2_hmac'):
        try:
            return hashlib.pbkdf2_hmac('sha256', password, salt, iterations, dklen)
        except Exception:
            pass
    out = b''
    index = 1
    while len(out) < dklen:
        u = _pwosf_hmac_sha256(password, salt + _pwosf_int_block(index))
        acc = bytearray(u)
        for _ in range(iterations - 1):
            u = _pwosf_hmac_sha256(password, u)
            for j in range(len(acc)):
                acc[j] ^= u[j]
        out += bytes(acc)
        index += 1
    return out[:dklen]


def _pwosf_hex(data):
    return binascii.hexlify(data).decode('ascii')


def _pwosf_unhex(text):
    if isinstance(text, str):
        text = text.encode('ascii')
    return binascii.unhexlify(text)


def _pwosf_ct_equal(a, b):
    if not isinstance(a, (bytes, bytearray)) or not isinstance(b, (bytes, bytearray)):
        return False
    if len(a) != len(b):
        return False
    diff = 0
    for i in range(len(a)):
        diff |= a[i] ^ b[i]
    return diff == 0


def _pwosf_ct_equal_text(a, b):
    if not isinstance(a, str) or not isinstance(b, str):
        return False
    if len(a) != len(b):
        return False
    diff = 0
    for i in range(len(a)):
        diff |= ord(a[i]) ^ ord(b[i])
    return diff == 0


def _pwosf_exists(path):
    try:
        os.stat(path)
        return True
    except Exception:
        return False


def _pwosf_is_dir(path):
    try:
        st = os.stat(path)
    except Exception:
        return False
    try:
        return (st[0] & 0o170000) == 0o040000
    except Exception:
        return False


def _pwosf_remove(path):
    try:
        os.remove(path)
        return True
    except Exception:
        return False


def _pwosf_rename(src, dst):
    if hasattr(os, 'replace'):
        os.replace(src, dst)
        return
    try:
        os.remove(dst)
    except Exception:
        pass
    os.rename(src, dst)


def _pwosf_read_bytes(path):
    try:
        handle = open(path, 'rb')
    except Exception as exc:
        if 'FileNotFound' in type(exc).__name__:
            return (False, b'', 'missing')
        return (False, b'', 'io_error')
    try:
        data = handle.read()
    except Exception:
        return (False, b'', 'read_error')
    finally:
        try:
            handle.close()
        except Exception:
            pass
    return (True, data, 'ok')


def _pwosf_write_bytes(path, data):
    handle = open(path, 'wb')
    try:
        handle.write(data)
    finally:
        handle.close()


def _pwosf_copy_file(src, dst):
    ok, data, code = _pwosf_read_bytes(src)
    if not ok:
        return (False, code)
    try:
        _pwosf_write_bytes(dst, data)
        return (True, 'ok')
    except Exception:
        return (False, 'write_error')


def _pwosf_makedirs(path):
    if not path:
        return True
    if hasattr(os, 'makedirs'):
        try:
            os.makedirs(path, exist_ok=True)
            return True
        except Exception:
            pass
    if _pwosf_is_dir(path):
        return True
    text = path.replace('\\', '/')
    prefix = ''
    if text.startswith('/'):
        prefix = '/'
    elif len(text) > 1 and text[1] == ':':
        prefix = text[:3]
        text = text[3:]
    current = prefix
    for part in text.split('/'):
        if not part:
            continue
        if current == '' or current.endswith('/'):
            current = current + part
        else:
            current = current + '/' + part
        if not _pwosf_is_dir(current):
            try:
                os.mkdir(current)
            except Exception:
                if not _pwosf_is_dir(current):
                    return False
    return True


def _pwosf_now_iso(ts):
    try:
        return time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(ts))
    except Exception:
        return str(int(ts))


# ============================================================
# 时钟（可注入，供锁定/会话/采样测试）
# ============================================================
class PWOSFClock:
    _fn = None
    _boot = None

    @classmethod
    def now(cls):
        if cls._fn is not None:
            return cls._fn()
        return time.time()

    @classmethod
    def boot_ts(cls):
        if cls._boot is None:
            cls._boot = cls.now()
        return cls._boot

    @classmethod
    def set(cls, fn):
        cls._fn = fn

    @classmethod
    def reset(cls):
        cls._fn = None


# ============================================================
# 路径
# ============================================================
class PWOSFPaths:
    _base = None

    @classmethod
    def default_base(cls):
        if not PWOSF_PC_MODE:
            return ''
        try:
            here = os.path.dirname(os.path.abspath(__file__))
        except Exception:
            here = os.getcwd()
        return os.path.join(here, 'pwosf_data')

    @classmethod
    def base(cls):
        if cls._base is None:
            cls._base = cls.default_base()
            if cls._base:
                _pwosf_makedirs(cls._base)
        return cls._base

    @classmethod
    def set_base(cls, path):
        cls._base = path
        if path:
            _pwosf_makedirs(path)

    @classmethod
    def scripts(cls):
        if not PWOSF_PC_MODE:
            return '/scripts'
        return os.path.join(cls.base(), 'scripts')

    @classmethod
    def norm(cls, name):
        if not isinstance(name, str) or not name:
            return None
        text = name.replace('\\', '/')
        if text.startswith('/'):
            return None
        if len(text) > 1 and text[1] == ':':
            return None
        parts = []
        for part in text.split('/'):
            if part == '' or part == '.':
                continue
            if part == '..':
                return None
            parts.append(part)
        if not parts:
            return None
        return '/'.join(parts)

    @classmethod
    def resolve(cls, name):
        norm = cls.norm(name)
        if norm is None:
            return None
        base = cls.base()
        if not base:
            return norm if os.sep == '/' else norm.replace('/', os.sep)
        return base + os.sep + norm.replace('/', os.sep)


# ============================================================
# 语言
# ============================================================
class PWOSFLang:
    _cur = 'en'
    _index = {'en': 0, 'zh': 1}
    _T = {
        'name': ('PWOSF Embedded System', 'PWOSF 嵌入式系统'),
        'ver': (PWOSF_VERSION, PWOSF_VERSION),
        'main': ('Main Menu', '主菜单'),
        'user': ('User Management', '用户管理'),
        'wifi_m': ('Network / WiFi', '网络 / WiFi'),
        'sensor': ('Sensor Monitor', '传感器监控'),
        'remote': ('Remote Control', '远程控制'),
        'status': ('System Status', '系统状态'),
        'script': ('Script Engine', '脚本引擎'),
        'store': ('Storage Maintenance', '存储维护'),
        'lang': ('Switch Language', '切换语言'),
        'restart': ('Restart System', '重启系统'),
        'exit': ('Exit', '退出'),
        'back': ('Back', '返回'),
        'ok': ('OK', '成功'),
        'fail': ('Failed', '失败'),
        'invalid': ('Invalid choice', '无效选择'),
        'enter': ('Press Enter to continue', '按 Enter 继续'),
        'yes': ('Confirm', '确认'),
        'no': ('Cancel', '取消'),
        'wait': ('Please wait', '请稍候'),
        'platform': ('Platform', '平台'),
        'chip': ('Chip', '芯片'),
        'mcu': ('MCU', '主控'),
        'board': ('Board', '板型'),
        'board_id': ('Board ID', '板子 ID'),
        'ram': ('RAM', '内存'),
        'free_ram': ('Free RAM', '可用内存'),
        'heap': ('Heap', '堆内存'),
        'flash': ('Flash', '存储'),
        'flash_free': ('Free Flash', '可用存储'),
        'cpu_freq': ('CPU Freq', 'CPU 频率'),
        'reset_cause': ('Reset Cause', '复位原因'),
        'uptime': ('Uptime', '运行时长'),
        'temp': ('Temperature', '温度'),
        'wifi': ('WiFi', 'WiFi'),
        'conn': ('Connected', '已连接'),
        'disconn': ('Disconnected', '未连接'),
        'ip': ('IP Address', 'IP 地址'),
        'dns': ('DNS', 'DNS'),
        'rssi': ('RSSI', '信号强度'),
        'ssid': ('SSID', '网络名称'),
        'password': ('Password', '密码'),
        'username': ('Username', '用户名'),
        'login': ('Login', '登录'),
        'logout': ('Logout', '登出'),
        'register': ('Register', '注册'),
        'del_user': ('Delete User', '删除用户'),
        'chg_pwd': ('Change Password', '修改密码'),
        'user_list': ('User List', '用户列表'),
        'current': ('Current User', '当前用户'),
        'session': ('Session', '会话'),
        'user_exists': ('User exists', '用户已存在'),
        'user_not_found': ('User not found', '用户不存在'),
        'wrong_pwd': ('Wrong password', '密码错误'),
        'locked': ('Account locked', '账号已锁定'),
        'unlocked': ('Account unlocked', '账号已解锁'),
        'pwd_short': ('Password too short (min 8)', '密码太短（至少 8 位）'),
        'pwd_long': ('Password too long', '密码太长'),
        'pwd_weak': ('Need letters and digits', '需同时包含字母和数字'),
        'pwd_space': ('No spaces in password', '密码不能含空白'),
        'pwd_mismatch': ('Old password wrong', '旧密码错误'),
        'name_char': ('Invalid username characters', '用户名含非法字符'),
        'name_short': ('Username too short (min 2)', '用户名太短（至少 2 位）'),
        'name_long': ('Username too long', '用户名太长'),
        'scan': ('Scan', '扫描'),
        'connect': ('Connect', '连接'),
        'disconnect': ('Disconnect', '断开'),
        'saved': ('Saved Networks', '已保存网络'),
        'auto': ('Auto Connect', '自动连接'),
        'add_network': ('Save Network', '保存网络'),
        'remove_network': ('Remove Network', '删除网络'),
        'no_wifi': ('WiFi hardware not available', '硬件不支持 WiFi'),
        'need_wifi': ('WiFi connection required', '需要 WiFi 连接'),
        'timeout': ('Timeout', '超时'),
        'auth_fail': ('Authentication failed', '认证失败'),
        'net_error': ('Network error', '网络错误'),
        'start_log': ('Start Logging', '开始记录'),
        'stop_log': ('Stop Logging', '停止记录'),
        'read_now': ('Read Now', '立即读取'),
        'view_log': ('View Log', '查看日志'),
        'clear_log': ('Clear Log', '清空日志'),
        'set_int': ('Set Interval', '设置间隔'),
        'interval': ('Interval(sec)', '间隔（秒）'),
        'temp_c': ('Temp(C)', '温度（C）'),
        'humidity': ('Humidity(%)', '湿度（%）'),
        'pressure': ('Pressure(hPa)', '气压（hPa）'),
        'light': ('Light(lux)', '光照（lux）'),
        'missing': ('Missing', '缺失'),
        'range': ('Out of range', '超量程'),
        'log_running': ('Logging running', '记录运行中'),
        'log_stopped': ('Logging stopped', '已停止记录'),
        'log_count': ('Records', '记录数'),
        'start_svc': ('Start Service', '启动服务'),
        'stop_svc': ('Stop Service', '停止服务'),
        'svc_running': ('Service running', '服务运行中'),
        'svc_stopped': ('Service stopped', '服务已停止'),
        'enabled': ('Enabled', '已启用'),
        'disabled': ('Disabled', '已禁用'),
        'port': ('Port', '端口'),
        'whitelist': ('Command Whitelist', '命令白名单'),
        'allow': ('Allow Command', '放行命令'),
        'deny': ('Deny Command', '移除命令'),
        'denied': ('Denied by whitelist', '被白名单拒绝'),
        'unknown_cmd': ('Unknown command', '未知命令'),
        'reg_cmd': ('Register Command', '注册命令'),
        'test_local': ('Local Request Test', '本地请求测试'),
        'script_list': ('List Scripts', '列出脚本'),
        'run_script': ('Run Script', '运行脚本'),
        'create_script': ('Create Script', '创建脚本'),
        'view_script': ('View Script', '查看脚本'),
        'del_script': ('Delete Script', '删除脚本'),
        'script_name': ('Script Name', '脚本名称'),
        'script_content': ('Content (empty line to finish)', '内容（空行结束）'),
        'script_created': ('Script created', '脚本已创建'),
        'script_deleted': ('Script deleted', '脚本已删除'),
        'no_scripts': ('No scripts', '没有脚本'),
        'too_large': ('Script too large', '脚本过大'),
        'runtime_error': ('Script runtime error', '脚本运行错误'),
        'schema': ('Schema Version', 'Schema 版本'),
        'schema_ok': ('Schema OK', 'Schema 正常'),
        'backup': ('Backup', '备份'),
        'restore': ('Restore', '恢复'),
        'recovered': ('Recovered from .bak', '已从 .bak 恢复'),
        'recover_failed': ('Recovery failed', '恢复失败'),
        'bad_json': ('Bad JSON', 'JSON 损坏'),
        'decode_error': ('UTF-8 decode error', 'UTF-8 解码错误'),
        'file_list': ('Data Files', '数据文件'),
        'file_not_found': ('File not found', '文件不存在'),
        'check': ('Integrity Check', '完整性检查'),
        'files': ('Files', '文件'),
        'total': ('Total', '总计'),
        'free': ('Free', '可用'),
        'value': ('Value', '值'),
        'unit': ('Unit', '单位'),
        'error': ('Error', '错误'),
        'unknown': ('Unknown', '未知'),
        'yes_short': ('y', 'y'),
        'no_short': ('n', 'n'),
        'status_ok': ('All checks passed', '全部检查通过'),
        'selftest': ('Self Test', '自检'),
    }

    @classmethod
    def t(cls, key, fallback=None):
        row = cls._T.get(key)
        if row is None:
            return fallback if fallback is not None else key
        return row[cls._index.get(cls._cur, 0)]

    @classmethod
    def toggle(cls):
        cls._cur = 'zh' if cls._cur == 'en' else 'en'
        try:
            PWOSFStore.write('lang.json', {'lang': cls._cur})
        except Exception:
            pass
        return cls._cur

    @classmethod
    def load(cls):
        try:
            ok, data, code = PWOSFStore.read_checked('lang.json', {})
            if ok and isinstance(data, dict) and data.get('lang') in cls._index:
                cls._cur = data['lang']
        except Exception:
            pass


# ============================================================
# 硬件边界（设备 / PC Mock）
# ============================================================
class PWOSFBoard:
    """硬件边界：设备端走 machine/ADC，PC Mock 返回固定假值，永不联网。"""

    @classmethod
    def unique_id(cls):
        if PWOSF_PC_MODE:
            return b'PWOSFMOCK0001'
        try:
            import machine
            if hasattr(machine, 'unique_id'):
                return machine.unique_id()
        except Exception:
            pass
        return b''

    @classmethod
    def reset(cls):
        if PWOSF_PC_MODE:
            raise SystemExit(0)
        try:
            import machine
            machine.reset()
        except Exception:
            raise SystemExit(0)

    @classmethod
    def temp(cls):
        if PWOSF_PC_MODE:
            return 36.5
        try:
            import machine
            if hasattr(machine, 'temp'):
                return float(machine.temp())
        except Exception:
            pass
        return None

    @classmethod
    def adc_read(cls, pin):
        if PWOSF_PC_MODE:
            return 32768
        try:
            adc = ADC(pin)
            return int(adc.read_u16())
        except Exception:
            return None

    @classmethod
    def mem_free(cls):
        try:
            if hasattr(gc, 'mem_free'):
                return int(gc.mem_free())
        except Exception:
            pass
        return None

    @classmethod
    def mem_alloc(cls):
        try:
            if hasattr(gc, 'mem_alloc'):
                return int(gc.mem_alloc())
        except Exception:
            pass
        return None

    @classmethod
    def reset_cause(cls):
        if PWOSF_PC_MODE:
            return 'power_on'
        try:
            import machine
            raw = machine.reset_cause()
            table = {
                getattr(machine, 'PWRON_RESET', 1001): 'power_on',
                getattr(machine, 'HARD_RESET', 1002): 'hard',
                getattr(machine, 'WDT_RESET', 1003): 'watchdog',
                getattr(machine, 'DEEPSLEEP_RESET', 1004): 'deep_sleep',
                getattr(machine, 'SOFT_RESET', 1005): 'soft',
            }
            return table.get(raw, 'unknown')
        except Exception:
            return 'unknown'

    @classmethod
    def statvfs(cls):
        base = PWOSFPaths.base()
        target = base if base else '/'
        try:
            return os.statvfs(target)
        except Exception:
            pass
        if PWOSF_PC_MODE:
            try:
                import shutil
                usage = shutil.disk_usage(target if target else '.')
                return (4096, 4096, usage.total // 4096, usage.free // 4096, 0, 0, 0, 0, 0, 0)
            except Exception:
                pass
        return None


if PWOSF_PC_MODE:
    class PWOSFMockPin:
        IN = 0
        OUT = 1
        PULL_UP = 2
        PULL_DOWN = 3

        def __init__(self, *args, **kwargs):
            self._value = 0

        def value(self, *args):
            if args:
                self._value = args[0]
            return self._value

    class PWOSFMockADC:
        def __init__(self, *args, **kwargs):
            pass

        def read_u16(self):
            return 32768

    class PWOSFMockPWM:
        def __init__(self, *args, **kwargs):
            pass

        def freq(self, *args):
            return None

        def duty_u16(self, *args):
            return None

    class PWOSFMockI2C:
        def __init__(self, *args, **kwargs):
            pass

        def scan(self):
            return []

    class PWOSFMockSPI:
        def __init__(self, *args, **kwargs):
            pass

        def read(self, *args):
            return b''

    Pin = PWOSFMockPin
    ADC = PWOSFMockADC
    PWM = PWOSFMockPWM
    I2C = PWOSFMockI2C
    SPI = PWOSFMockSPI
else:
    try:
        from machine import Pin, ADC, PWM, I2C, SPI
    except ImportError:
        Pin = None
        ADC = None
        PWM = None
        I2C = None
        SPI = None


class PWOSFHardwareInfo:
    def __init__(self):
        self.platform = 'unknown'
        self.chip = 'unknown'
        self.mcu = 'unknown'
        self.board = 'unknown'
        self.board_id = 'unknown'
        self.cpu_freq_mhz = 0
        self.ram_kb = 0
        self.free_ram_kb = 0
        self.heap_total_kb = 0
        self.heap_free_kb = 0
        self.flash_kb = 0
        self.free_flash_kb = 0
        self.reset_cause = 'unknown'
        self.network = 'none'
        self.has_wifi = False
        self.has_ble = False
        self.has_eth = False
        self.has_i2c = True
        self.has_spi = True
        self.has_uart = True
        self.has_pwm = True
        self.has_adc = True
        self.micropython_version = ''
        self.temp_celsius = 0.0
        self.uptime_s = 0


class PWOSFHW:
    """PWOSF-HW：全键齐全、类型合法、未知字段降级，不抛异常。"""

    _detected = None
    _TYPE_MAP = {
        'platform': 'str', 'chip': 'str', 'mcu': 'str', 'board': 'str',
        'board_id': 'str', 'reset_cause': 'str', 'network': 'str',
        'micropython_version': 'str',
        'cpu_freq_mhz': 'int', 'ram_kb': 'int', 'free_ram_kb': 'int',
        'heap_total_kb': 'int', 'heap_free_kb': 'int',
        'flash_kb': 'int', 'free_flash_kb': 'int', 'uptime_s': 'int',
        'has_wifi': 'bool', 'has_ble': 'bool', 'has_eth': 'bool',
        'has_i2c': 'bool', 'has_spi': 'bool', 'has_uart': 'bool',
        'has_pwm': 'bool', 'has_adc': 'bool',
        'temp_celsius': 'num',
    }

    @classmethod
    def detect(cls):
        if cls._detected is not None:
            return cls._detected

        info = PWOSFHardwareInfo()
        try:
            platform = getattr(sys, 'platform', 'unknown')
            if PWOSF_PC_MODE:
                info.platform = 'pc'
                info.chip = 'CPython'
                info.mcu = 'PC Mock'
                info.board = 'PC Mock'
                info.cpu_freq_mhz = 0
                info.ram_kb = 256
                info.free_ram_kb = 184
                info.heap_total_kb = 256
                info.heap_free_kb = 184
                info.has_wifi = True
                info.has_ble = False
                info.has_eth = True
                info.network = 'wifi'
                info.micropython_version = 'mock'
            elif platform == 'rp2':
                info.platform = 'raspberry_pico'
                info.chip = 'RP2040'
                info.mcu = 'RP2040'
                info.board = 'Raspberry Pi Pico'
                info.cpu_freq_mhz = 133
                info.ram_kb = 264
                info.network = 'wifi'
                try:
                    import network
                    wlan = network.WLAN(network.STA_IF)
                    wlan.active(True)
                    info.has_wifi = True
                    info.board = 'Raspberry Pi Pico W'
                    wlan.active(False)
                except Exception:
                    info.network = 'none'
            elif 'esp32' in platform:
                info.platform = 'esp32'
                info.chip = 'ESP32'
                info.mcu = 'ESP32'
                info.board = 'ESP32 DevKit'
                info.cpu_freq_mhz = 240
                info.ram_kb = 520
                info.has_wifi = True
                info.has_ble = True
                info.network = 'wifi'
            elif 'esp8266' in platform:
                info.platform = 'esp8266'
                info.chip = 'ESP8266'
                info.mcu = 'ESP8266'
                info.board = 'NodeMCU'
                info.cpu_freq_mhz = 80
                info.ram_kb = 160
                info.has_wifi = True
                info.network = 'wifi'
            elif 'stm32' in platform:
                info.platform = 'stm32'
                info.chip = 'STM32'
                info.mcu = 'STM32'
                info.board = 'STM32 Board'
                info.cpu_freq_mhz = 72
                info.ram_kb = 128
                info.network = 'none'
            elif 'microbit' in platform:
                info.platform = 'microbit'
                info.chip = 'nRF52833'
                info.mcu = 'nRF52833'
                info.board = 'micro:bit'
                info.cpu_freq_mhz = 64
                info.ram_kb = 64
                info.has_ble = True
                info.network = 'ble'
            elif 'pyb' in platform:
                info.platform = 'pyboard'
                info.chip = 'STM32'
                info.mcu = 'STM32'
                info.board = 'PyBoard'
                info.cpu_freq_mhz = 168
                info.ram_kb = 192
                info.network = 'none'

            try:
                info.micropython_version = getattr(sys, 'version', '') if not PWOSF_PC_MODE else 'mock'
            except Exception:
                info.micropython_version = 'unknown'

            free = PWOSFBoard.mem_free()
            used = PWOSFBoard.mem_alloc()
            if free is not None:
                info.free_ram_kb = free // 1024
                info.heap_free_kb = free // 1024
                if used is not None:
                    info.heap_total_kb = (free + used) // 1024
                else:
                    info.heap_total_kb = info.heap_free_kb
                if info.ram_kb and info.heap_total_kb > info.ram_kb:
                    info.heap_total_kb = info.ram_kb

            raw_id = PWOSFBoard.unique_id()
            if raw_id:
                info.board_id = _pwosf_hex(raw_id) if isinstance(raw_id, (bytes, bytearray)) else str(raw_id)

            temp = PWOSFBoard.temp()
            if temp is not None:
                info.temp_celsius = float(temp)

            st = PWOSFBoard.statvfs()
            if st is not None:
                block = st[0] if len(st) > 0 else 0
                total = st[2] if len(st) > 2 else 0
                avail = st[3] if len(st) > 3 else 0
                info.flash_kb = block * total // 1024
                info.free_flash_kb = block * avail // 1024

            info.reset_cause = PWOSFBoard.reset_cause()
            info.uptime_s = int(max(0, PWOSFClock.now() - PWOSFClock.boot_ts()))
        except Exception:
            pass

        cls._detected = info
        return info

    @classmethod
    def refresh(cls):
        cls._detected = None
        return cls.detect()

    @classmethod
    def get_summary(cls):
        info = cls.detect()
        info.uptime_s = int(max(0, PWOSFClock.now() - PWOSFClock.boot_ts()))
        return {
            'platform': info.platform,
            'chip': info.chip,
            'mcu': info.mcu,
            'board': info.board,
            'board_id': info.board_id,
            'cpu_freq_mhz': int(info.cpu_freq_mhz),
            'ram_kb': int(info.ram_kb),
            'free_ram_kb': int(info.free_ram_kb),
            'heap_total_kb': int(info.heap_total_kb),
            'heap_free_kb': int(info.heap_free_kb),
            'flash_kb': int(info.flash_kb),
            'free_flash_kb': int(info.free_flash_kb),
            'reset_cause': info.reset_cause,
            'network': info.network,
            'has_wifi': bool(info.has_wifi),
            'has_ble': bool(info.has_ble),
            'has_eth': bool(info.has_eth),
            'has_i2c': bool(info.has_i2c),
            'has_spi': bool(info.has_spi),
            'has_uart': bool(info.has_uart),
            'has_pwm': bool(info.has_pwm),
            'has_adc': bool(info.has_adc),
            'micropython_version': info.micropython_version,
            'temp_celsius': float(info.temp_celsius),
            'uptime_s': int(info.uptime_s),
        }

    @classmethod
    def validate(cls):
        data = cls.get_summary()
        issues = []
        for key in cls._TYPE_MAP:
            if key not in data:
                issues.append(key + ':missing')
                continue
            kind = cls._TYPE_MAP[key]
            value = data[key]
            if kind == 'str':
                if not isinstance(value, str):
                    issues.append(key + ':not_str')
            elif kind == 'int':
                if isinstance(value, bool) or not isinstance(value, int):
                    issues.append(key + ':not_int')
            elif kind == 'bool':
                if not isinstance(value, bool):
                    issues.append(key + ':not_bool')
            elif kind == 'num':
                if isinstance(value, bool) or not isinstance(value, (int, float)):
                    issues.append(key + ':not_num')
        if data.get('ram_kb', 0) < 0:
            issues.append('ram_kb:negative')
        if data.get('flash_kb', 0) < 0:
            issues.append('flash_kb:negative')
        if data.get('temp_celsius', 0) < -40 or data.get('temp_celsius', 0) > 150:
            issues.append('temp_celsius:range')
        if not data.get('reset_cause'):
            issues.append('reset_cause:empty')
        for key in PWOSFHW._TYPE_MAP:
            if key not in data:
                continue
            if data[key] in ('', None) and PWOSFHW._TYPE_MAP[key] == 'str':
                data[key] = 'unknown'
        return issues


# ============================================================
# PWOSF-STORE
# ============================================================
class PWOSFStore:
    """schema 版本、原子写、.bak 恢复、坏 JSON 回退、UTF-8 错误可见。"""

    SCHEMA = PWOSF_SCHEMA
    META = '.pwosf_schema.json'
    _last_error = ''

    @classmethod
    def resolve(cls, name):
        return PWOSFPaths.resolve(name)

    @classmethod
    def read_text(cls, name, default=''):
        path = cls.resolve(name)
        if path is None:
            cls._last_error = 'bad_path'
            return default
        ok, data, code = _pwosf_read_bytes(path)
        if not ok:
            cls._last_error = code
            return default
        try:
            return data.decode('utf-8')
        except Exception:
            cls._last_error = 'decode_error'
            return default

    @classmethod
    def read_checked(cls, name, default=None):
        path = cls.resolve(name)
        if path is None:
            cls._last_error = 'bad_path'
            return (False, default, 'bad_path')
        ok, data, code = _pwosf_read_bytes(path)
        if not ok:
            cls._last_error = code
            return (False, default, code)
        try:
            text = data.decode('utf-8')
        except Exception:
            cls._last_error = 'decode_error'
            return (False, default, 'decode_error')
        try:
            parsed = json.loads(text)
            cls._last_error = ''
            return (True, parsed, 'ok')
        except Exception:
            bak_ok, bak_data, bak_code = _pwosf_read_bytes(path + '.bak')
            if bak_ok:
                try:
                    parsed = json.loads(bak_data.decode('utf-8'))
                    cls._last_error = 'json_recovered'
                    return (True, parsed, 'json_recovered')
                except Exception:
                    pass
            cls._last_error = 'json_error'
            return (False, default, 'json_error')

    @classmethod
    def read(cls, name, default=None):
        ok, data, code = cls.read_checked(name, default)
        return data if ok else default

    @classmethod
    def write_checked(cls, name, data):
        path = cls.resolve(name)
        if path is None:
            return (False, 'bad_path')
        if isinstance(data, (dict, list)):
            try:
                text = json.dumps(data, ensure_ascii=False)
            except Exception:
                return (False, 'encode_error')
        else:
            text = str(data)
        try:
            payload = text.encode('utf-8')
        except Exception:
            return (False, 'encode_error')

        try:
            info = cls.flash_info()
            if info.get('free', 0) > 0 and info['free'] * 1024 < len(payload) + 4096:
                return (False, 'no_space')
        except Exception:
            pass

        tmp = path + '.tmp'
        try:
            _pwosf_write_bytes(tmp, payload)
        except Exception:
            _pwosf_remove(tmp)
            return (False, 'write_error')

        if _pwosf_exists(path):
            _pwosf_copy_file(path, path + '.bak')
        try:
            _pwosf_rename(tmp, path)
        except Exception:
            _pwosf_remove(tmp)
            return (False, 'rename_error')
        cls._last_error = ''
        return (True, 'ok')

    @classmethod
    def write(cls, name, data):
        ok, code = cls.write_checked(name, data)
        return ok

    @classmethod
    def backup(cls, name):
        path = cls.resolve(name)
        if path is None or not _pwosf_exists(path):
            return (False, 'missing')
        return _pwosf_copy_file(path, path + '.bak')

    @classmethod
    def recover(cls, name):
        path = cls.resolve(name)
        if path is None:
            return (False, 'bad_path')
        ok, data, code = _pwosf_read_bytes(path + '.bak')
        if not ok:
            return (False, code)
        try:
            _pwosf_write_bytes(path + '.tmp', data)
            _pwosf_rename(path + '.tmp', path)
            return (True, 'ok')
        except Exception:
            _pwosf_remove(path + '.tmp')
            return (False, 'write_error')

    @classmethod
    def exists(cls, name):
        path = cls.resolve(name)
        return bool(path) and _pwosf_exists(path)

    @classmethod
    def delete(cls, name):
        path = cls.resolve(name)
        if path is None:
            return False
        return _pwosf_remove(path)

    @classmethod
    def listdir(cls):
        base = PWOSFPaths.base()
        target = base if base else '.'
        try:
            return sorted(os.listdir(target))
        except Exception:
            return []

    @classmethod
    def mkdir(cls, name):
        path = cls.resolve(name)
        if path is None:
            return False
        return _pwosf_makedirs(path)

    @classmethod
    def flash_info(cls):
        st = PWOSFBoard.statvfs()
        if st is None:
            return {'total': 0, 'free': 0}
        try:
            block = st[0]
            return {
                'total': block * st[2] // 1024,
                'free': block * st[3] // 1024,
            }
        except Exception:
            return {'total': 0, 'free': 0}

    @classmethod
    def schema_status(cls):
        ok, data, code = cls.read_checked(cls.META, {})
        current = data.get('schema') if isinstance(data, dict) else None
        return {
            'expected': cls.SCHEMA,
            'current': current,
            'ok': current == cls.SCHEMA,
            'code': code,
        }

    @classmethod
    def ensure_schema(cls):
        status = cls.schema_status()
        if status['ok']:
            return (True, 'ok')
        current = status['current']
        if current is None:
            ok = cls.write(cls.META, {'schema': cls.SCHEMA, 'created': int(PWOSFClock.now())})
            return (ok, 'created' if ok else 'write_error')
        try:
            current_int = int(current)
        except Exception:
            current_int = -1
        if current_int > cls.SCHEMA:
            return (False, 'newer_schema')
        ok = cls.write(cls.META, {'schema': cls.SCHEMA, 'upgraded_from': current})
        return (ok, 'upgraded' if ok else 'write_error')

    @classmethod
    def last_error(cls):
        return cls._last_error

    @classmethod
    def safe_write(cls, name, data):
        ok, code = cls.write_checked(name, data)
        return (ok, code)

    @classmethod
    def safe_read(cls, name, default=None):
        return cls.read(name, default)

    @classmethod
    def integrity_check(cls):
        report = []
        for name in cls.listdir():
            if not name.endswith('.json'):
                continue
            ok, data, code = cls.read_checked(name, None)
            report.append({'file': name, 'ok': ok, 'code': code})
        return report


# ============================================================
# PWOSF-NET
# ============================================================
class PWOSFNetMock:
    """PC Mock 网络：纯内存，不导入 socket，不真连网。"""

    mode = 'success'
    connected = False
    ip = '192.0.2.50'
    dns = '192.0.2.53'
    rssi = -52
    networks = [
        {'ssid': 'PWOSF-Lab', 'channel': 6, 'rssi': -45, 'security': 3},
        {'ssid': 'PWOSF-Office', 'channel': 11, 'rssi': -67, 'security': 3},
        {'ssid': 'PWOSF-Guest', 'channel': 1, 'rssi': -85, 'security': 0},
    ]

    @classmethod
    def reset(cls):
        cls.mode = 'success'
        cls.connected = False
        cls.rssi = -52

    @classmethod
    def configure(cls, mode=None):
        if mode in ('success', 'fail', 'timeout'):
            cls.mode = mode
            return (True, 'ok')
        return (False, 'bad_mode')

    @classmethod
    def scan(cls):
        if cls.mode == 'timeout':
            return []
        result = []
        for item in cls.networks:
            result.append({
                'ssid': item['ssid'],
                'channel': item['channel'],
                'rssi': item['rssi'],
                'security': item['security'],
                'strength': PWOSFNet.strength(item['rssi']),
            })
        result.sort(key=lambda x: x['rssi'], reverse=True)
        return result

    @classmethod
    def connect(cls, ssid, password, timeout=30):
        if cls.mode == 'fail':
            return (False, 'auth_fail', 'mock_fail')
        if cls.mode == 'timeout':
            return (False, 'timeout', 'timeout')
        if not ssid:
            return (False, 'net_error', 'bad_ssid')
        cls.connected = True
        cls.rssi = -52
        return (True, 'connected', 'ok')

    @classmethod
    def disconnect(cls):
        cls.connected = False
        return (True, 'ok')


class PWOSFNet:
    """PWOSF-NET：扫描/连接/断开/超时/错误码/IP/DNS。"""

    @classmethod
    def backend(cls):
        return 'mock' if PWOSF_PC_MODE else 'device'

    @classmethod
    def strength(cls, rssi):
        if rssi is None:
            return 0
        if rssi >= -50:
            return 100
        if rssi >= -60:
            return 80
        if rssi >= -70:
            return 60
        if rssi >= -80:
            return 40
        if rssi >= -90:
            return 20
        return 0

    @classmethod
    def scan(cls, timeout=10):
        if PWOSF_PC_MODE:
            nets = PWOSFNetMock.scan()
            if PWOSFNetMock.mode == 'timeout':
                return (False, [], 'timeout')
            return (True, nets, 'ok')
        info = PWOSFHW.detect()
        if not info.has_wifi:
            return (False, [], 'no_wifi')
        try:
            import network
            wlan = network.WLAN(network.STA_IF)
            if not wlan.active():
                wlan.active(True)
            results = wlan.scan()
            nets = []
            for item in results:
                ssid = item[0].decode() if isinstance(item[0], (bytes, bytearray)) else str(item[0])
                if not ssid:
                    continue
                rssi = item[3] if len(item) > 3 else -100
                nets.append({
                    'ssid': ssid,
                    'channel': item[2] if len(item) > 2 else 0,
                    'rssi': rssi,
                    'security': item[4] if len(item) > 4 else 0,
                    'strength': cls.strength(rssi),
                })
            nets.sort(key=lambda x: x['rssi'], reverse=True)
            return (True, nets, 'ok')
        except Exception:
            return (False, [], 'error')

    @classmethod
    def connect(cls, ssid, password, timeout=30):
        if PWOSF_PC_MODE:
            return PWOSFNetMock.connect(ssid, password, timeout)
        info = PWOSFHW.detect()
        if not info.has_wifi:
            return (False, 'no_wifi', 'no_wifi')
        try:
            import network
            wlan = network.WLAN(network.STA_IF)
            if not wlan.active():
                wlan.active(True)
            try:
                if wlan.isconnected():
                    ip = wlan.ifconfig()[0]
                    return (True, 'already ' + str(ip), 'ok')
            except Exception:
                pass
            wlan.connect(ssid, password)
            start = PWOSFClock.now()
            while (PWOSFClock.now() - start) < timeout:
                try:
                    if wlan.isconnected():
                        ip = wlan.ifconfig()[0]
                        return (True, 'connected ' + str(ip), 'ok')
                except Exception:
                    pass
                time.sleep(0.5)
            return (False, 'timeout', 'timeout')
        except Exception:
            return (False, 'net_error', 'error')

    @classmethod
    def disconnect(cls):
        if PWOSF_PC_MODE:
            return PWOSFNetMock.disconnect()
        try:
            import network
            wlan = network.WLAN(network.STA_IF)
            if wlan.active():
                wlan.active(False)
            return (True, 'ok')
        except Exception:
            return (False, 'error')

    @classmethod
    def is_connected(cls):
        if PWOSF_PC_MODE:
            return PWOSFNetMock.connected
        try:
            import network
            wlan = network.WLAN(network.STA_IF)
            return bool(wlan.active() and wlan.isconnected())
        except Exception:
            return False

    @classmethod
    def get_ip(cls):
        if PWOSF_PC_MODE:
            return PWOSFNetMock.ip if PWOSFNetMock.connected else None
        try:
            import network
            wlan = network.WLAN(network.STA_IF)
            if wlan.active() and wlan.isconnected():
                return wlan.ifconfig()[0]
        except Exception:
            pass
        return None

    @classmethod
    def get_dns(cls):
        if PWOSF_PC_MODE:
            return PWOSFNetMock.dns if PWOSFNetMock.connected else None
        try:
            import network
            wlan = network.WLAN(network.STA_IF)
            if wlan.active() and wlan.isconnected():
                cfg = wlan.ifconfig()
                if len(cfg) > 3:
                    return cfg[3]
        except Exception:
            pass
        return None

    @classmethod
    def get_rssi(cls):
        if PWOSF_PC_MODE:
            return PWOSFNetMock.rssi if PWOSFNetMock.connected else None
        try:
            import network
            wlan = network.WLAN(network.STA_IF)
            if wlan.active() and wlan.isconnected() and hasattr(wlan, 'rssi'):
                return wlan.rssi()
        except Exception:
            pass
        return None


class PWOSFWiFi:
    _cfg = None
    FILE = 'wifi_config.json'

    @classmethod
    def reset(cls):
        cls._cfg = None

    @classmethod
    def _load(cls):
        if cls._cfg is None:
            ok, data, code = PWOSFStore.read_checked(cls.FILE, {})
            if not isinstance(data, dict):
                data = {}
            if not isinstance(data.get('networks'), list):
                data['networks'] = []
            if not isinstance(data.get('auto_connect'), bool):
                data['auto_connect'] = False
            cls._cfg = data
        return cls._cfg

    @classmethod
    def _save(cls):
        return PWOSFStore.write(cls.FILE, cls._cfg)

    @classmethod
    def scan(cls, timeout=10):
        return PWOSFNet.scan(timeout)

    @classmethod
    def connect(cls, ssid, password, save=True, timeout=30):
        ok, msg, code = PWOSFNet.connect(ssid, password, timeout)
        if ok and save:
            cls.save_network(ssid, password)
        return (ok, msg, code)

    @classmethod
    def disconnect(cls):
        return PWOSFNet.disconnect()

    @classmethod
    def is_connected(cls):
        return PWOSFNet.is_connected()

    @classmethod
    def get_ip(cls):
        return PWOSFNet.get_ip()

    @classmethod
    def get_dns(cls):
        return PWOSFNet.get_dns()

    @classmethod
    def get_rssi(cls):
        return PWOSFNet.get_rssi()

    @classmethod
    def save_network(cls, ssid, password):
        config = cls._load()
        for item in config['networks']:
            if item.get('ssid') == ssid:
                item['password'] = password
                return cls._save()
        config['networks'].append({'ssid': ssid, 'password': password})
        return cls._save()

    @classmethod
    def remove_network(cls, ssid):
        config = cls._load()
        config['networks'] = [n for n in config['networks'] if n.get('ssid') != ssid]
        return cls._save()

    @classmethod
    def get_saved_networks(cls):
        return list(cls._load()['networks'])

    @classmethod
    def set_auto(cls, enabled):
        cls._load()['auto_connect'] = bool(enabled)
        return cls._save()

    @classmethod
    def auto_connect(cls):
        config = cls._load()
        if not config.get('auto_connect', False):
            return (False, 'off', 'disabled')
        if cls.is_connected():
            return (True, PWOSFNet.get_ip(), 'already')
        for item in config['networks']:
            ssid = item.get('ssid', '')
            if not ssid:
                continue
            ok, msg, code = cls.connect(ssid, item.get('password', ''), save=False)
            if ok:
                return (True, ssid, 'ok')
        return (False, 'no_network', 'failed')

    @classmethod
    def get_status(cls):
        connected = cls.is_connected()
        config = cls._load()
        rssi = cls.get_rssi() if connected else None
        return {
            'connected': connected,
            'ip': cls.get_ip() if connected else None,
            'dns': cls.get_dns() if connected else None,
            'rssi': rssi,
            'strength': PWOSFNet.strength(rssi) if rssi is not None else 0,
            'auto_connect': config.get('auto_connect', False),
            'saved_networks': len(config.get('networks', [])),
            'backend': PWOSFNet.backend(),
        }


# ============================================================
# PWOSF-AUTH
# ============================================================
class PWOSFAuth:
    """PWOSF-AUTH：PBKDF2-HMAC-SHA256 + 随机盐 + 失败锁定 + 会话超时，不落明文。"""

    FILE = 'users.json'
    PWD_MIN = 8
    PWD_MAX = 128
    NAME_MIN = 2
    NAME_MAX = 32
    MAX_FAILS = 5
    LOCK_SECONDS = 300
    SESSION_SECONDS = 900
    ITER_PC = 120000
    ITER_DEV = 4096

    _users = {}
    _loaded = False
    _current = None
    _session_started = 0.0
    _last_active = 0.0

    @classmethod
    def reset(cls):
        cls._users = {}
        cls._loaded = False
        cls._current = None
        cls._session_started = 0.0
        cls._last_active = 0.0

    @classmethod
    def iterations(cls):
        return cls.ITER_PC if PWOSF_PC_MODE else cls.ITER_DEV

    @classmethod
    def _now(cls):
        return float(PWOSFClock.now())

    @classmethod
    def _load(cls):
        if cls._loaded:
            return
        ok, data, code = PWOSFStore.read_checked(cls.FILE, {})
        cls._users = data if isinstance(data, dict) else {}
        cls._loaded = True

    @classmethod
    def _save(cls):
        return PWOSFStore.write(cls.FILE, cls._users)

    @classmethod
    def name_policy(cls, name):
        if not isinstance(name, str):
            return (False, 'name_char')
        if len(name) < cls.NAME_MIN:
            return (False, 'name_short')
        if len(name) > cls.NAME_MAX:
            return (False, 'name_long')
        for ch in name:
            if ord(ch) < 32 or ch in '/\\\'"':
                return (False, 'name_char')
        if name != name.strip():
            return (False, 'name_char')
        return (True, 'ok')

    @classmethod
    def policy(cls, password):
        if not isinstance(password, str):
            return (False, 'pwd_short')
        if len(password) < cls.PWD_MIN:
            return (False, 'pwd_short')
        if len(password) > cls.PWD_MAX:
            return (False, 'pwd_long')
        has_alpha = False
        has_digit = False
        for ch in password:
            if ch in ' \t\r\n':
                return (False, 'pwd_space')
            if ch.isalpha():
                has_alpha = True
            elif ch.isdigit():
                has_digit = True
        if not (has_alpha and has_digit):
            return (False, 'pwd_weak')
        return (True, 'ok')

    @classmethod
    def _hash(cls, password, salt, iterations):
        raw = password.encode('utf-8') if isinstance(password, str) else password
        return _pwosf_pbkdf2_sha256(raw, salt, iterations, 32)

    @classmethod
    def make_record(cls, password, salt=None, iterations=None):
        iters = int(iterations) if iterations else cls.iterations()
        salt_bytes = salt if salt is not None else _pwosf_random_bytes(16)
        digest = cls._hash(password, salt_bytes, iters)
        return {
            'algo': 'pbkdf2_sha256',
            'salt': _pwosf_hex(salt_bytes),
            'iter': iters,
            'hash': _pwosf_hex(digest),
            'created': int(cls._now()),
            'failed': 0,
            'locked_until': 0,
            'last_login': 0,
        }

    @classmethod
    def verify(cls, password, record):
        if not isinstance(record, dict):
            return False
        try:
            if record.get('algo') == 'pbkdf2_sha256':
                salt = _pwosf_unhex(record.get('salt', ''))
                iters = int(record.get('iter', 0))
                expected = _pwosf_unhex(record.get('hash', ''))
                if not salt or iters <= 0 or not expected:
                    return False
                return _pwosf_ct_equal(cls._hash(password, salt, iters), expected)
            if record.get('password_hash'):
                if not isinstance(password, str):
                    return False
                digest = hashlib.sha256(password.encode('utf-8')).hexdigest()
                return _pwosf_ct_equal_text(digest, str(record.get('password_hash')))
        except Exception:
            return False
        return False

    @classmethod
    def create_user(cls, name, password):
        ok, code = cls.name_policy(name)
        if not ok:
            return (False, PWOSFLang.t(code), code)
        ok, code = cls.policy(password)
        if not ok:
            return (False, PWOSFLang.t(code), code)
        cls._load()
        if name in cls._users:
            return (False, PWOSFLang.t('user_exists'), 'user_exists')
        record = cls.make_record(password)
        cls._users[name] = record
        if cls._save():
            return (True, PWOSFLang.t('ok'), 'ok')
        del cls._users[name]
        return (False, PWOSFLang.t('fail'), 'save_failed')

    @classmethod
    def is_locked(cls, name):
        cls._load()
        record = cls._users.get(name)
        if not isinstance(record, dict):
            return (False, 0)
        until = float(record.get('locked_until', 0) or 0)
        now = cls._now()
        if until > now:
            return (True, int(until - now + 0.999))
        return (False, 0)

    @classmethod
    def login(cls, name, password):
        cls._load()
        if name not in cls._users:
            return (False, PWOSFLang.t('user_not_found'), 'no_user')
        record = cls._users[name]
        locked, remaining = cls.is_locked(name)
        if locked:
            return (False, PWOSFLang.t('locked') + ' ' + str(remaining) + 's', 'locked')
        if cls.verify(password, record):
            if record.get('algo') != 'pbkdf2_sha256':
                fresh = cls.make_record(password)
                fresh['last_login'] = int(cls._now())
                fresh['created'] = record.get('created', fresh['created'])
                cls._users[name] = fresh
            else:
                record['failed'] = 0
                record['locked_until'] = 0
                record['last_login'] = int(cls._now())
            cls._current = name
            cls._session_started = cls._now()
            cls._last_active = cls._session_started
            cls._save()
            return (True, PWOSFLang.t('ok'), 'ok')
        failed = int(record.get('failed', 0) or 0) + 1
        record['failed'] = failed
        if failed >= cls.MAX_FAILS:
            record['failed'] = 0
            record['locked_until'] = cls._now() + cls.LOCK_SECONDS
            cls._save()
            return (False, PWOSFLang.t('locked'), 'locked')
        cls._save()
        left = cls.MAX_FAILS - failed
        return (False, PWOSFLang.t('wrong_pwd') + ' (' + str(left) + ')', 'wrong_pwd')

    @classmethod
    def logout(cls):
        cls._current = None
        cls._session_started = 0.0
        cls._last_active = 0.0

    @classmethod
    def get_current_user(cls):
        return cls._current

    @classmethod
    def list_users(cls):
        cls._load()
        return sorted(cls._users.keys())

    @classmethod
    def delete_user(cls, name):
        cls._load()
        if name not in cls._users:
            return (False, PWOSFLang.t('user_not_found'), 'no_user')
        if name == cls._current:
            cls.logout()
        del cls._users[name]
        if cls._save():
            return (True, PWOSFLang.t('ok'), 'ok')
        return (False, PWOSFLang.t('fail'), 'save_failed')

    @classmethod
    def change_password(cls, name, old_password, new_password):
        cls._load()
        if name not in cls._users:
            return (False, PWOSFLang.t('user_not_found'), 'no_user')
        record = cls._users[name]
        if not cls.verify(old_password, record):
            return (False, PWOSFLang.t('pwd_mismatch'), 'wrong_pwd')
        ok, code = cls.policy(new_password)
        if not ok:
            return (False, PWOSFLang.t(code), code)
        fresh = cls.make_record(new_password)
        fresh['last_login'] = record.get('last_login', 0)
        fresh['created'] = record.get('created', fresh['created'])
        cls._users[name] = fresh
        if cls._save():
            return (True, PWOSFLang.t('ok'), 'ok')
        return (False, PWOSFLang.t('fail'), 'save_failed')

    @classmethod
    def session_touch(cls):
        if cls._current is None:
            return (False, 'no_session')
        cls._last_active = cls._now()
        return (True, 'ok')

    @classmethod
    def session_valid(cls):
        if cls._current is None:
            return (False, 'no_session')
        if cls._now() - cls._last_active > cls.SESSION_SECONDS:
            cls.logout()
            return (False, 'expired')
        return (True, 'ok')

    @classmethod
    def session_remaining(cls):
        if cls._current is None:
            return 0
        left = cls.SESSION_SECONDS - (cls._now() - cls._last_active)
        return int(max(0, left))


# ============================================================
# PWOSF-SENSOR
# ============================================================
class PWOSFSensor:
    """PWOSF-SENSOR：统一读数、量程/单位/采样、缺失降级、确定性 Mock 序列。"""

    ORDER = ('temperature', 'humidity', 'pressure', 'light')
    RANGES = {
        'temperature': (-40.0, 125.0, 'C'),
        'humidity': (0.0, 100.0, '%'),
        'pressure': (300.0, 1100.0, 'hPa'),
        'light': (0.0, 100000.0, 'lux'),
    }
    _BASE = {'temperature': 22.0, 'humidity': 45.0, 'pressure': 1013.0, 'light': 300.0}
    _STEP = {'temperature': 0.2, 'humidity': 1.0, 'pressure': 0.5, 'light': 10.0}
    _missing = set()
    _override = {}
    _tick = 0

    @classmethod
    def reset(cls):
        cls._missing = set()
        cls._override = {}
        cls._tick = 0

    @classmethod
    def set_missing(cls, names):
        cls._missing = set(names or [])

    @classmethod
    def set_mock_value(cls, name, value):
        if value is None:
            cls._override.pop(name, None)
        else:
            cls._override[name] = value

    @classmethod
    def _device_raw(cls, name):
        if name == 'temperature':
            return PWOSFBoard.temp()
        if name == 'light':
            raw = PWOSFBoard.adc_read(26)
            if raw is None:
                return None
            return raw // 64
        return None

    @classmethod
    def _raw(cls, name):
        if name in cls._override:
            return cls._override[name]
        if PWOSF_PC_MODE:
            return cls._BASE[name] + cls._STEP[name] * (cls._tick % 50)
        return cls._device_raw(name)

    @classmethod
    def read(cls, name):
        if name not in cls.RANGES:
            return {'name': name, 'value': None, 'unit': '', 'ok': False, 'error': 'unknown'}
        low, high, unit = cls.RANGES[name]
        if name in cls._missing:
            return {'name': name, 'value': None, 'unit': unit, 'ok': False, 'error': 'missing'}
        raw = cls._raw(name)
        if raw is None:
            return {'name': name, 'value': None, 'unit': unit, 'ok': False, 'error': 'missing'}
        try:
            value = float(raw)
        except Exception:
            return {'name': name, 'value': None, 'unit': unit, 'ok': False, 'error': 'bad_value'}
        error = None
        if value < low:
            value = low
            error = 'range'
        elif value > high:
            value = high
            error = 'range'
        return {'name': name, 'value': round(value, 2), 'unit': unit, 'ok': error is None, 'error': error}

    @classmethod
    def read_all(cls):
        cls._tick += 1
        data = {
            'timestamp': PWOSFClock.now(),
            'units': {},
            'errors': {},
            'missing': [],
        }
        for name in cls.ORDER:
            row = cls.read(name)
            data[name] = row['value']
            data['units'][name] = row['unit']
            if row['error'] == 'missing':
                data['missing'].append(name)
            elif row['error']:
                data['errors'][name] = row['error']
        data['ok'] = not data['errors'] and not data['missing']
        return data


class PWOSFLogger:
    FILE_CFG = 'sensor_config.json'
    FILE_LOG = 'sensor_log.json'
    _cfg = {}
    _last = 0.0

    @classmethod
    def reset(cls):
        cls._cfg = {}
        cls._last = 0.0

    @classmethod
    def _load(cls):
        if not cls._cfg:
            ok, data, code = PWOSFStore.read_checked(cls.FILE_CFG, {})
            if not isinstance(data, dict):
                data = {}
            data.setdefault('enabled', False)
            data.setdefault('interval', 60)
            data.setdefault('max_entries', 100)
            cls._cfg = data
        return cls._cfg

    @classmethod
    def _save(cls):
        return PWOSFStore.write(cls.FILE_CFG, cls._cfg)

    @classmethod
    def start(cls, interval=60):
        try:
            interval = int(interval)
        except Exception:
            interval = 60
        if interval < 1:
            interval = 1
        config = cls._load()
        config['enabled'] = True
        config['interval'] = interval
        return cls._save()

    @classmethod
    def stop(cls):
        config = cls._load()
        config['enabled'] = False
        return cls._save()

    @classmethod
    def is_running(cls):
        return bool(cls._load().get('enabled', False))

    @classmethod
    def read_sensors(cls):
        return PWOSFSensor.read_all()

    @classmethod
    def log_data(cls, data=None):
        if not cls.is_running():
            return False
        if data is None:
            data = cls.read_sensors()
        config = cls._load()
        limit = int(config.get('max_entries', 100) or 100)
        ok, rows, code = PWOSFStore.read_checked(cls.FILE_LOG, [])
        if not isinstance(rows, list):
            rows = []
        rows.append(data)
        if len(rows) > limit:
            rows = rows[-limit:]
        return PWOSFStore.write(cls.FILE_LOG, rows)

    @classmethod
    def sample(cls):
        if not cls.is_running():
            return None
        config = cls._load()
        now = PWOSFClock.now()
        if (now - cls._last) < int(config.get('interval', 60) or 60):
            return None
        cls._last = now
        data = cls.read_sensors()
        cls.log_data(data)
        return data

    @classmethod
    def get_log(cls, limit=50):
        ok, rows, code = PWOSFStore.read_checked(cls.FILE_LOG, [])
        if not isinstance(rows, list):
            return []
        if limit and limit > 0:
            return rows[-limit:]
        return rows

    @classmethod
    def clear(cls):
        return PWOSFStore.write(cls.FILE_LOG, [])

    @classmethod
    def get_status(cls):
        config = cls._load()
        rows = cls.get_log(0)
        return {
            'enabled': bool(config.get('enabled', False)),
            'interval': int(config.get('interval', 60) or 60),
            'max_entries': int(config.get('max_entries', 100) or 100),
            'log_count': len(rows),
        }


# ============================================================
# PWOSF-SCRIPT
# ============================================================
class PWOSFScriptTimeout(Exception):
    pass


class PWOSFScript:
    MAX_BYTES = 4096
    MAX_LINES = 400
    MAX_BLOCKS = 8
    TIME_LIMIT = 2.0

    @classmethod
    def _dir(cls):
        return PWOSFPaths.scripts()

    @classmethod
    def _ensure(cls):
        return _pwosf_makedirs(cls._dir())

    @classmethod
    def _safe_name(cls, name):
        if not isinstance(name, str) or not name:
            return None
        text = name.replace('\\', '/').split('/')[-1].strip()
        if text in ('', '.', '..'):
            return None
        for ch in text:
            if ord(ch) < 32 or ch in '/\\':
                return None
        if not text.endswith('.pwos'):
            text += '.pwos'
        return text

    @classmethod
    def list(cls):
        cls._ensure()
        try:
            return sorted([f for f in os.listdir(cls._dir()) if f.endswith('.pwos')])
        except Exception:
            return []

    @classmethod
    def get(cls, name):
        safe = cls._safe_name(name)
        if safe is None:
            return ''
        try:
            ok, data, code = _pwosf_read_bytes(cls._dir() + '/' + safe)
        except Exception:
            return ''
        if not ok:
            return ''
        try:
            return data.decode('utf-8')
        except Exception:
            return ''

    @classmethod
    def create(cls, name, content):
        safe = cls._safe_name(name)
        if safe is None:
            return (False, 'bad_name', 'bad_name')
        if not isinstance(content, str):
            content = str(content)
        try:
            size = len(content.encode('utf-8'))
        except Exception:
            size = len(content)
        if size > cls.MAX_BYTES:
            return (False, 'too_large', 'too_large')
        cls._ensure()
        try:
            _pwosf_write_bytes(cls._dir() + '/' + safe, content.encode('utf-8'))
            return (True, 'ok', 'ok')
        except Exception:
            return (False, 'write_error', 'write_error')

    @classmethod
    def delete(cls, name):
        safe = cls._safe_name(name)
        if safe is None:
            return (False, 'bad_name')
        return (_pwosf_remove(cls._dir() + '/' + safe), 'ok')

    @classmethod
    def parse_script(cls, content):
        lines = content.split('\n')
        if len(lines) > cls.MAX_LINES:
            lines = lines[:cls.MAX_LINES]
        blocks = []
        index = 0
        while index < len(lines) and len(blocks) < cls.MAX_BLOCKS:
            line = lines[index].strip()
            if line.startswith('#main'):
                parts = line.split()
                block_id = parts[1] if len(parts) > 1 else '0'
                if block_id.endswith(':'):
                    block_id = block_id[:-1]
                code = []
                index += 1
                stop = '#main ' + block_id + ' stop'
                while index < len(lines) and not lines[index].strip().startswith(stop):
                    body = lines[index]
                    if body.strip() and not body.strip().startswith('#'):
                        code.append(body)
                    index += 1
                blocks.append((block_id, code))
            index += 1
        return blocks

    @classmethod
    def run(cls, name, block_id='0'):
        content = cls.get(name)
        if not content:
            return (False, 'file_not_found', 'file_not_found')
        try:
            if len(content.encode('utf-8')) > cls.MAX_BYTES:
                return (False, 'too_large', 'too_large')
        except Exception:
            pass
        blocks = cls.parse_script(content)
        target = None
        for bid, code in blocks:
            if bid == str(block_id):
                target = code
                break
        if target is None:
            return (False, 'block_not_found', 'block_not_found')
        code_str = '\n'.join(target)
        env = {
            '__name__': '__main__',
            'print': print,
            'len': len,
            'str': str,
            'int': int,
            'float': float,
            'bool': bool,
            'list': list,
            'dict': dict,
            'range': range,
            'abs': abs,
            'min': min,
            'max': max,
            'time': PWOSFClock.now,
            'sleep': lambda seconds: time.sleep(min(float(seconds), 0.5)),
            'read_file': lambda f: PWOSFStore.read_text(f, ''),
            'write_file': lambda f, d: PWOSFStore.write(f, d),
            'file_exists': PWOSFStore.exists,
            'Pin': Pin,
            'ADC': ADC,
            'PWM': PWM,
            'I2C': I2C,
            'SPI': SPI,
            'gc': gc,
            'os': os,
            'json': json,
        }
        started = time.time()
        old_trace = None
        has_trace = hasattr(sys, 'settrace')
        limit = cls.TIME_LIMIT

        def _guard(frame, event, arg):
            if (time.time() - started) > limit:
                raise PWOSFScriptTimeout()
            return _guard

        try:
            if has_trace:
                try:
                    old_trace = sys.gettrace()
                    sys.settrace(_guard)
                except Exception:
                    old_trace = None
            exec(code_str, env)
            elapsed = time.time() - started
            if elapsed > limit:
                return (False, 'timeout', 'timeout')
            return (True, 'ok', 'ok')
        except PWOSFScriptTimeout:
            return (False, 'timeout', 'timeout')
        except Exception as exc:
            return (False, str(exc), 'runtime_error')
        finally:
            if has_trace:
                try:
                    sys.settrace(old_trace)
                except Exception:
                    pass


# ============================================================
# PWOSF-REMOTE
# ============================================================
class PWOSFRemote:
    """PWOSF-REMOTE：白名单默认空集=拒一切；远程默认关闭；PC Mock 内存通道。"""

    PORT = 12345
    MAX_REQUEST = 256
    MAX_ARGS = 8
    TIMEOUT = 0.1

    _enabled = False
    _running = False
    _port = PORT
    _whitelist = []
    _handlers = {}
    _sock = None
    _mock_in = []
    _mock_out = []

    @classmethod
    def reset(cls):
        cls._enabled = False
        cls._running = False
        cls._port = cls.PORT
        cls._whitelist = []
        cls._handlers = {}
        if cls._sock is not None:
            try:
                cls._sock.close()
            except Exception:
                pass
        cls._sock = None
        cls._mock_in = []
        cls._mock_out = []

    @classmethod
    def enable(cls, enabled):
        cls._enabled = bool(enabled)
        if not cls._enabled:
            cls.stop()
        return cls._enabled

    @classmethod
    def is_enabled(cls):
        return cls._enabled

    @classmethod
    def allow(cls, command):
        cmd = (command or '').strip().lower()
        if not cmd:
            return False
        if cmd not in cls._whitelist:
            cls._whitelist.append(cmd)
        return True

    @classmethod
    def deny(cls, command):
        cmd = (command or '').strip().lower()
        if cmd in cls._whitelist:
            cls._whitelist.remove(cmd)
        return True

    @classmethod
    def set_whitelist(cls, commands):
        result = []
        for item in commands or []:
            cmd = str(item).strip().lower()
            if cmd and cmd not in result:
                result.append(cmd)
        cls._whitelist = result
        return list(cls._whitelist)

    @classmethod
    def whitelist(cls):
        return list(cls._whitelist)

    @classmethod
    def register_command(cls, command, handler):
        cmd = (command or '').strip().lower()
        if not cmd:
            return False
        if handler is None:
            cls._handlers.pop(cmd, None)
            return True
        cls._handlers[cmd] = handler
        return True

    @classmethod
    def parse(cls, text):
        if not isinstance(text, str):
            return (False, '', [], 'bad_type')
        try:
            size = len(text.encode('utf-8'))
        except Exception:
            size = len(text)
        if size > cls.MAX_REQUEST:
            return (False, '', [], 'too_long')
        body = text.strip()
        if not body:
            return (False, '', [], 'empty')
        for ch in body:
            if ord(ch) < 32:
                return (False, '', [], 'bad_char')
        parts = body.split()
        cmd = parts[0].lower()
        args = parts[1:]
        if len(args) > cls.MAX_ARGS:
            return (False, cmd, args, 'too_many_args')
        allowed = 'abcdefghijklmnopqrstuvwxyz0123456789_.-'
        for ch in cmd:
            if ch not in allowed:
                return (False, cmd, args, 'bad_cmd')
        return (True, cmd, args, 'ok')

    @classmethod
    def _status_payload(cls):
        return {
            'uptime_s': int(max(0, PWOSFClock.now() - PWOSFClock.boot_ts())),
            'connected': PWOSFWiFi.is_connected(),
            'ip': PWOSFWiFi.get_ip(),
            'remote_enabled': cls._enabled,
            'running': cls._running,
            'whitelist': list(cls._whitelist),
        }

    @classmethod
    def handle(cls, text):
        ok, cmd, args, code = cls.parse(text)
        if not ok:
            return (False, None, code)
        if not cls._enabled:
            return (False, None, 'disabled')
        if cmd not in cls._whitelist:
            return (False, None, 'denied')
        if cmd == 'ping':
            return (True, 'pong', 'ok')
        if cmd == 'status':
            return (True, json.dumps(cls._status_payload()), 'ok')
        if cmd == 'help':
            return (True, ' '.join(sorted(cls._whitelist)), 'ok')
        handler = cls._handlers.get(cmd)
        if handler is None:
            return (False, None, 'unknown_cmd')
        try:
            return (True, str(handler(*args)), 'ok')
        except Exception:
            return (False, None, 'handler_error')

    @classmethod
    def start(cls, port=None):
        if not cls._enabled:
            return (False, 'disabled')
        if cls._running:
            return (True, 'ok')
        if not PWOSFWiFi.is_connected():
            return (False, 'need_wifi')
        target = cls.PORT if port is None else int(port)
        if PWOSF_PC_MODE:
            cls._port = target
            cls._running = True
            return (True, 'ok')
        try:
            import socket
            sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            sock.bind(('0.0.0.0', target))
            try:
                sock.settimeout(cls.TIMEOUT)
            except Exception:
                pass
            cls._sock = sock
            cls._port = target
            cls._running = True
            return (True, 'ok')
        except Exception:
            return (False, 'socket_error')

    @classmethod
    def stop(cls):
        cls._running = False
        if cls._sock is not None:
            try:
                cls._sock.close()
            except Exception:
                pass
            cls._sock = None
        return True

    @classmethod
    def is_running(cls):
        return cls._running

    @classmethod
    def mock_push(cls, text):
        cls._mock_in.append(text)

    @classmethod
    def mock_pop(cls):
        if not cls._mock_out:
            return None
        return cls._mock_out.pop(0)

    @classmethod
    def mock_pending(cls):
        return len(cls._mock_in)

    @classmethod
    def process(cls):
        if not cls._running:
            return False
        if PWOSF_PC_MODE:
            if not cls._mock_in:
                return False
            request = cls._mock_in.pop(0)
            ok, response, code = cls.handle(request)
            cls._mock_out.append({'ok': ok, 'response': response, 'code': code})
            return True
        if cls._sock is None:
            return False
        try:
            data, addr = cls._sock.recvfrom(cls.MAX_REQUEST)
        except Exception:
            return False
        try:
            text = data.decode('utf-8')
        except Exception:
            return False
        ok, response, code = cls.handle(text)
        payload = json.dumps({'ok': ok, 'code': code, 'response': response})
        try:
            cls._sock.sendto(payload.encode('utf-8'), addr)
        except Exception:
            pass
        return True

    @classmethod
    def status(cls):
        return {
            'enabled': cls._enabled,
            'running': cls._running,
            'port': cls._port,
            'transport': 'mock' if PWOSF_PC_MODE else 'udp',
            'whitelist': list(cls._whitelist),
            'handlers': sorted(cls._handlers.keys()),
        }


# ============================================================
# 系统核心
# ============================================================
class PWOSFSystem:
    _instance = None
    _initialized = False

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        if not self._initialized:
            self.config = {}
            self._init()

    def _init(self):
        PWOSFStore.ensure_schema()
        defaults = {
            'system_name': 'PWOSF',
            'version': PWOSF_VERSION,
            'gc_interval': 60,
        }
        ok, data, code = PWOSFStore.read_checked('system_config.json', {})
        config = dict(defaults)
        if isinstance(data, dict):
            config.update(data)
        self.config = config
        gc.collect()
        PWOSFSystem._initialized = True

    def _gc(self):
        try:
            gc.collect()
        except Exception:
            pass

    def uptime(self):
        return int(max(0, PWOSFClock.now() - PWOSFClock.boot_ts()))

    def _format_uptime(self):
        seconds = self.uptime()
        days = seconds // 86400
        hours = (seconds % 86400) // 3600
        minutes = (seconds % 3600) // 60
        secs = seconds % 60
        if days > 0:
            return str(days) + 'd ' + str(hours) + 'h ' + str(minutes) + 'm ' + str(secs) + 's'
        if hours > 0:
            return str(hours) + 'h ' + str(minutes) + 'm ' + str(secs) + 's'
        if minutes > 0:
            return str(minutes) + 'm ' + str(secs) + 's'
        return str(secs) + 's'

    def get_status(self):
        hw = PWOSFHW.get_summary()
        return {
            'system_name': self.config.get('system_name', 'PWOSF'),
            'version': self.config.get('version', PWOSF_VERSION),
            'uptime_seconds': self.uptime(),
            'uptime_formatted': self._format_uptime(),
            'hardware': hw,
            'hardware_issues': PWOSFHW.validate(),
            'flash': PWOSFStore.flash_info(),
            'schema': PWOSFStore.schema_status(),
            'network': PWOSFWiFi.get_status(),
            'remote': PWOSFRemote.status(),
            'user': PWOSFAuth.get_current_user(),
            'session_remaining': PWOSFAuth.session_remaining(),
            'temperature': hw.get('temp_celsius', 0.0),
        }

    def restart(self):
        print(PWOSFLang.t('restart'))
        PWOSFBoard.reset()


# ============================================================
# UI
# ============================================================
def PWOSF_header(title):
    print('\n' + '=' * 52)
    print('  ' + str(title))
    print('=' * 52)


def PWOSF_line(label, value, ok=None):
    mark = ''
    if ok is True:
        mark = '[OK] '
    elif ok is False:
        mark = '[NG] '
    print(mark + str(label) + ': ' + str(value))


def PWOSF_ask(prompt):
    try:
        return input(prompt)
    except EOFError:
        return None


def PWOSF_confirm(prompt):
    value = PWOSF_ask(prompt + ' (' + PWOSFLang.t('yes_short') + '/' + PWOSFLang.t('no_short') + '): ')
    if value is None:
        return False
    return value.strip().lower() in ('y', 'yes')


def PWOSF_pause():
    PWOSF_ask(PWOSFLang.t('enter') + ': ')


def PWOSF_read_int(prompt, default):
    value = PWOSF_ask(prompt + ' [' + str(default) + ']: ')
    if value is None:
        return None
    value = value.strip()
    if not value:
        return default
    try:
        return int(value)
    except Exception:
        return default


def PWOSF_read_text(prompt, default=''):
    value = PWOSF_ask(prompt + ': ')
    if value is None:
        return None
    value = value.strip()
    return value if value else default


class PWOSFApp:
    @staticmethod
    def main():
        while True:
            status = PWOSFSystem().get_status()
            hw = status['hardware']
            PWOSF_header(PWOSFLang.t('main'))
            PWOSF_line(PWOSFLang.t('board'), hw['board'], True)
            PWOSF_line(PWOSFLang.t('chip'), hw['chip'], True)
            PWOSF_line(PWOSFLang.t('ram'), str(hw['free_ram_kb']) + '/' + str(hw['ram_kb']) + ' KB', True)
            PWOSF_line(PWOSFLang.t('wifi'), PWOSFLang.t('conn') if status['network']['connected'] else PWOSFLang.t('disconn'), status['network']['connected'])
            PWOSF_line(PWOSFLang.t('current'), status['user'] or PWOSFLang.t('disconn'), status['user'] is not None)
            print('-' * 52)
            items = ['user', 'wifi_m', 'sensor', 'remote', 'status', 'script', 'store', 'lang', 'restart', 'exit']
            for index, key in enumerate(items, 1):
                print('  ' + str(index) + '. ' + PWOSFLang.t(key))
            print('=' * 52)
            choice = PWOSF_ask('> ')
            if choice is None:
                return
            choice = choice.strip()
            if choice == '1':
                PWOSFApp.user_menu()
            elif choice == '2':
                PWOSFApp.net_menu()
            elif choice == '3':
                PWOSFApp.sensor_menu()
            elif choice == '4':
                PWOSFApp.remote_menu()
            elif choice == '5':
                PWOSFApp.status_menu()
            elif choice == '6':
                PWOSFApp.script_menu()
            elif choice == '7':
                PWOSFApp.store_menu()
            elif choice == '8':
                lang = PWOSFLang.toggle()
                print('Language: ' + ('English' if lang == 'en' else '中文'))
                PWOSF_pause()
            elif choice == '9':
                if PWOSF_confirm(PWOSFLang.t('restart')):
                    PWOSFSystem().restart()
                    return
            elif choice == '10':
                return
            else:
                print(PWOSFLang.t('invalid'))
                PWOSF_pause()

    @staticmethod
    def user_menu():
        while True:
            PWOSF_header(PWOSFLang.t('user'))
            current = PWOSFAuth.get_current_user()
            PWOSF_line(PWOSFLang.t('current'), current or PWOSFLang.t('disconn'), current is not None)
            if current:
                PWOSF_line(PWOSFLang.t('session'), str(PWOSFAuth.session_remaining()) + 's', True)
            print('-' * 52)
            items = ['register', 'login', 'logout', 'user_list', 'chg_pwd', 'del_user', 'back']
            for index, key in enumerate(items, 1):
                print('  ' + str(index) + '. ' + PWOSFLang.t(key))
            print('=' * 52)
            choice = PWOSF_ask('> ')
            if choice is None:
                return
            choice = choice.strip()
            if choice == '1':
                name = PWOSF_read_text(PWOSFLang.t('username'), '')
                password = PWOSF_read_text(PWOSFLang.t('password'), '')
                if name is None or password is None:
                    return
                ok, msg, code = PWOSFAuth.create_user(name, password)
                PWOSF_line('', msg, ok)
                PWOSF_pause()
            elif choice == '2':
                name = PWOSF_read_text(PWOSFLang.t('username'), '')
                password = PWOSF_read_text(PWOSFLang.t('password'), '')
                if name is None or password is None:
                    return
                ok, msg, code = PWOSFAuth.login(name, password)
                PWOSF_line('', msg, ok)
                PWOSF_pause()
            elif choice == '3':
                PWOSFAuth.logout()
                print(PWOSFLang.t('logout'))
                PWOSF_pause()
            elif choice == '4':
                users = PWOSFAuth.list_users()
                print(PWOSFLang.t('user_list') + ' (' + str(len(users)) + ')')
                for user in users:
                    locked, remaining = PWOSFAuth.is_locked(user)
                    suffix = ' [' + PWOSFLang.t('locked') + ' ' + str(remaining) + 's]' if locked else ''
                    print('  - ' + user + suffix)
                PWOSF_pause()
            elif choice == '5':
                name = PWOSF_read_text(PWOSFLang.t('username'), '')
                old = PWOSF_read_text(PWOSFLang.t('password'), '')
                new = PWOSF_read_text(PWOSFLang.t('password'), '')
                if name is None or old is None or new is None:
                    return
                ok, msg, code = PWOSFAuth.change_password(name, old, new)
                PWOSF_line('', msg, ok)
                PWOSF_pause()
            elif choice == '6':
                name = PWOSF_read_text(PWOSFLang.t('username'), '')
                if name is None:
                    return
                if PWOSF_confirm(PWOSFLang.t('del_user') + ' ' + name):
                    ok, msg, code = PWOSFAuth.delete_user(name)
                    PWOSF_line('', msg, ok)
                PWOSF_pause()
            elif choice == '7':
                return
            else:
                print(PWOSFLang.t('invalid'))
                PWOSF_pause()

    @staticmethod
    def net_menu():
        while True:
            PWOSF_header(PWOSFLang.t('wifi_m'))
            status = PWOSFWiFi.get_status()
            PWOSF_line(PWOSFLang.t('conn'), PWOSFLang.t('conn') if status['connected'] else PWOSFLang.t('disconn'), status['connected'])
            if status['connected']:
                PWOSF_line(PWOSFLang.t('ip'), status['ip'], True)
                PWOSF_line(PWOSFLang.t('dns'), status['dns'], True)
                PWOSF_line(PWOSFLang.t('rssi'), str(status['strength']) + '%', True)
            PWOSF_line(PWOSFLang.t('auto'), PWOSFLang.t('enabled') if status['auto_connect'] else PWOSFLang.t('disabled'), status['auto_connect'])
            PWOSF_line(PWOSFLang.t('saved'), status['saved_networks'], True)
            print('-' * 52)
            items = ['scan', 'connect', 'disconnect', 'saved', 'auto', 'remove_network', 'back']
            for index, key in enumerate(items, 1):
                print('  ' + str(index) + '. ' + PWOSFLang.t(key))
            print('=' * 52)
            choice = PWOSF_ask('> ')
            if choice is None:
                return
            choice = choice.strip()
            if choice == '1':
                ok, nets, code = PWOSFWiFi.scan()
                if not ok:
                    print(PWOSFLang.t(code, code))
                else:
                    print(PWOSFLang.t('scan') + ': ' + str(len(nets)))
                    for net in nets[:15]:
                        print('  ' + str(net['ssid'])[:24].ljust(24) + ' ' + str(net['strength']) + '%')
                PWOSF_pause()
            elif choice == '2':
                ssid = PWOSF_read_text(PWOSFLang.t('ssid'), '')
                password = PWOSF_read_text(PWOSFLang.t('password'), '')
                if ssid is None or password is None:
                    return
                ok, msg, code = PWOSFWiFi.connect(ssid, password)
                PWOSF_line('', msg, ok)
                PWOSF_pause()
            elif choice == '3':
                PWOSFWiFi.disconnect()
                print(PWOSFLang.t('disconnect'))
                PWOSF_pause()
            elif choice == '4':
                nets = PWOSFWiFi.get_saved_networks()
                print(PWOSFLang.t('saved') + ' (' + str(len(nets)) + ')')
                for net in nets:
                    print('  - ' + str(net.get('ssid', '')))
                PWOSF_pause()
            elif choice == '5':
                enabled = not status['auto_connect']
                PWOSFWiFi.set_auto(enabled)
                print(PWOSFLang.t('auto') + ': ' + (PWOSFLang.t('enabled') if enabled else PWOSFLang.t('disabled')))
                PWOSF_pause()
            elif choice == '6':
                ssid = PWOSF_read_text(PWOSFLang.t('ssid'), '')
                if ssid is None:
                    return
                if ssid and PWOSF_confirm(PWOSFLang.t('remove_network') + ' ' + ssid):
                    PWOSFWiFi.remove_network(ssid)
                    print(PWOSFLang.t('ok'))
                PWOSF_pause()
            elif choice == '7':
                return
            else:
                print(PWOSFLang.t('invalid'))
                PWOSF_pause()

    @staticmethod
    def sensor_menu():
        while True:
            PWOSF_header(PWOSFLang.t('sensor'))
            status = PWOSFLogger.get_status()
            PWOSF_line(PWOSFLang.t('log_running') if status['enabled'] else PWOSFLang.t('log_stopped'), '', status['enabled'])
            PWOSF_line(PWOSFLang.t('interval'), str(status['interval']) + 's', True)
            PWOSF_line(PWOSFLang.t('log_count'), status['log_count'], True)
            print('-' * 52)
            items = ['start_log', 'stop_log', 'read_now', 'view_log', 'clear_log', 'set_int', 'back']
            for index, key in enumerate(items, 1):
                print('  ' + str(index) + '. ' + PWOSFLang.t(key))
            print('=' * 52)
            choice = PWOSF_ask('> ')
            if choice is None:
                return
            choice = choice.strip()
            if choice == '1':
                interval = PWOSF_read_int(PWOSFLang.t('interval'), 60)
                if interval is None:
                    return
                ok = PWOSFLogger.start(interval)
                PWOSF_line('', PWOSFLang.t('start_log'), ok)
                PWOSF_pause()
            elif choice == '2':
                ok = PWOSFLogger.stop()
                PWOSF_line('', PWOSFLang.t('stop_log'), ok)
                PWOSF_pause()
            elif choice == '3':
                PWOSFApp.show_sensor_readings()
                PWOSF_pause()
            elif choice == '4':
                rows = PWOSFLogger.get_log(20)
                print(PWOSFLang.t('log_count') + ': ' + str(len(rows)))
                for row in rows:
                    print('  ' + _pwosf_now_iso(row.get('timestamp', 0)) + '  ' + str(row.get('temperature')))
                PWOSF_pause()
            elif choice == '5':
                if PWOSF_confirm(PWOSFLang.t('clear_log')):
                    ok = PWOSFLogger.clear()
                    PWOSF_line('', PWOSFLang.t('clear_log'), ok)
                PWOSF_pause()
            elif choice == '6':
                interval = PWOSF_read_int(PWOSFLang.t('interval'), status['interval'])
                if interval is None:
                    return
                if interval > 0:
                    config = PWOSFLogger._load()
                    config['interval'] = interval
                    PWOSFLogger._save()
                    print(PWOSFLang.t('set_int') + ': ' + str(interval) + 's')
                PWOSF_pause()
            elif choice == '7':
                return
            else:
                print(PWOSFLang.t('invalid'))
                PWOSF_pause()

    @staticmethod
    def show_sensor_readings():
        data = PWOSFSensor.read_all()
        for name in PWOSFSensor.ORDER:
            unit = data['units'].get(name, '')
            value = data.get(name)
            if value is None:
                print('  ' + name + ': ' + PWOSFLang.t('missing'))
            else:
                suffix = ''
                if name in data['errors']:
                    suffix = ' [' + PWOSFLang.t(data['errors'][name], data['errors'][name]) + ']'
                print('  ' + name + ': ' + str(value) + ' ' + unit + suffix)

    @staticmethod
    def remote_menu():
        while True:
            PWOSF_header(PWOSFLang.t('remote'))
            status = PWOSFRemote.status()
            PWOSF_line(PWOSFLang.t('enabled'), PWOSFLang.t('enabled') if status['enabled'] else PWOSFLang.t('disabled'), status['enabled'])
            PWOSF_line(PWOSFLang.t('svc_running') if status['running'] else PWOSFLang.t('svc_stopped'), PWOSFLang.t('port') + ': ' + str(status['port']), status['running'])
            PWOSF_line(PWOSFLang.t('whitelist'), len(status['whitelist']), True)
            PWOSF_line(PWOSFLang.t('wifi'), PWOSFLang.t('conn') if PWOSFWiFi.is_connected() else PWOSFLang.t('disconn'), PWOSFWiFi.is_connected())
            print('-' * 52)
            items = ['enabled', 'start_svc', 'stop_svc', 'whitelist', 'allow', 'deny', 'reg_cmd', 'test_local', 'back']
            for index, key in enumerate(items, 1):
                print('  ' + str(index) + '. ' + PWOSFLang.t(key))
            print('=' * 52)
            choice = PWOSF_ask('> ')
            if choice is None:
                return
            choice = choice.strip()
            if choice == '1':
                new_state = not status['enabled']
                if new_state and not PWOSF_confirm(PWOSFLang.t('enabled') + '?'):
                    PWOSF_pause()
                    continue
                PWOSFRemote.enable(new_state)
                print(PWOSFLang.t('enabled') if new_state else PWOSFLang.t('disabled'))
                PWOSF_pause()
            elif choice == '2':
                ok, code = PWOSFRemote.start()
                PWOSF_line('', code, ok)
                PWOSF_pause()
            elif choice == '3':
                PWOSFRemote.stop()
                print(PWOSFLang.t('svc_stopped'))
                PWOSF_pause()
            elif choice == '4':
                print(PWOSFLang.t('whitelist') + ': ' + (', '.join(status['whitelist']) or PWOSFLang.t('none', 'none')))
                print(PWOSFLang.t('reg_cmd') + ': ' + (', '.join(status['handlers']) or PWOSFLang.t('none', 'none')))
                PWOSF_pause()
            elif choice == '5':
                command = PWOSF_read_text(PWOSFLang.t('allow'), '')
                if command is None:
                    return
                if command:
                    PWOSFRemote.allow(command)
                    print(PWOSFLang.t('ok'))
                PWOSF_pause()
            elif choice == '6':
                command = PWOSF_read_text(PWOSFLang.t('deny'), '')
                if command is None:
                    return
                if command:
                    PWOSFRemote.deny(command)
                    print(PWOSFLang.t('ok'))
                PWOSF_pause()
            elif choice == '7':
                command = PWOSF_read_text(PWOSFLang.t('reg_cmd'), '')
                if command is None:
                    return
                if command:
                    PWOSFRemote.register_command(command, lambda *args: 'OK')
                    print(PWOSFLang.t('ok'))
                PWOSF_pause()
            elif choice == '8':
                request = PWOSF_read_text('request', '')
                if request is None:
                    return
                ok, response, code = PWOSFRemote.handle(request)
                PWOSF_line(code, response, ok)
                PWOSF_pause()
            elif choice == '9':
                return
            else:
                print(PWOSFLang.t('invalid'))
                PWOSF_pause()

    @staticmethod
    def script_menu():
        while True:
            PWOSF_header(PWOSFLang.t('script'))
            scripts = PWOSFScript.list()
            PWOSF_line(PWOSFLang.t('script'), len(scripts), True)
            print('-' * 52)
            items = ['script_list', 'run_script', 'create_script', 'view_script', 'del_script', 'back']
            for index, key in enumerate(items, 1):
                print('  ' + str(index) + '. ' + PWOSFLang.t(key))
            print('=' * 52)
            choice = PWOSF_ask('> ')
            if choice is None:
                return
            choice = choice.strip()
            if choice == '1':
                for name in scripts:
                    print('  - ' + name)
                if not scripts:
                    print(PWOSFLang.t('no_scripts'))
                PWOSF_pause()
            elif choice == '2':
                if not scripts:
                    print(PWOSFLang.t('no_scripts'))
                    PWOSF_pause()
                    continue
                for index, name in enumerate(scripts, 1):
                    print('  ' + str(index) + '. ' + name)
                index = PWOSF_read_int('select', 0)
                if index is None:
                    return
                if 1 <= index <= len(scripts):
                    block = PWOSF_read_text('block', '0')
                    if block is None:
                        return
                    ok, msg, code = PWOSFScript.run(scripts[index - 1], block or '0')
                    PWOSF_line(code, msg, ok)
                PWOSF_pause()
            elif choice == '3':
                name = PWOSF_read_text(PWOSFLang.t('script_name'), '')
                if name is None:
                    return
                if name:
                    print(PWOSFLang.t('script_content'))
                    lines = []
                    while True:
                        line = PWOSF_ask('')
                        if line is None:
                            return
                        if not line:
                            break
                        lines.append(line)
                        if len(lines) >= PWOSFScript.MAX_LINES:
                            break
                    ok, msg, code = PWOSFScript.create(name, '\n'.join(lines))
                    PWOSF_line(code, PWOSFLang.t('script_created') if ok else msg, ok)
                PWOSF_pause()
            elif choice == '4':
                if not scripts:
                    print(PWOSFLang.t('no_scripts'))
                    PWOSF_pause()
                    continue
                for index, name in enumerate(scripts, 1):
                    print('  ' + str(index) + '. ' + name)
                index = PWOSF_read_int('select', 0)
                if index is None:
                    return
                if 1 <= index <= len(scripts):
                    content = PWOSFScript.get(scripts[index - 1])
                    print('\n--- ' + scripts[index - 1] + ' ---')
                    print(content[:2000])
                PWOSF_pause()
            elif choice == '5':
                if not scripts:
                    print(PWOSFLang.t('no_scripts'))
                    PWOSF_pause()
                    continue
                for index, name in enumerate(scripts, 1):
                    print('  ' + str(index) + '. ' + name)
                index = PWOSF_read_int('select', 0)
                if index is None:
                    return
                if 1 <= index <= len(scripts) and PWOSF_confirm('delete?'):
                    ok, code = PWOSFScript.delete(scripts[index - 1])
                    PWOSF_line(code, PWOSFLang.t('script_deleted'), ok)
                PWOSF_pause()
            elif choice == '6':
                return
            else:
                print(PWOSFLang.t('invalid'))
                PWOSF_pause()

    @staticmethod
    def store_menu():
        while True:
            PWOSF_header(PWOSFLang.t('store'))
            schema = PWOSFStore.schema_status()
            flash = PWOSFStore.flash_info()
            PWOSF_line(PWOSFLang.t('schema'), str(schema['current']) + '/' + str(schema['expected']), schema['ok'])
            PWOSF_line(PWOSFLang.t('flash'), str(flash['free']) + '/' + str(flash['total']) + ' KB', True)
            print('-' * 52)
            items = ['file_list', 'backup', 'restore', 'check', 'schema', 'back']
            for index, key in enumerate(items, 1):
                print('  ' + str(index) + '. ' + PWOSFLang.t(key))
            print('=' * 52)
            choice = PWOSF_ask('> ')
            if choice is None:
                return
            choice = choice.strip()
            if choice == '1':
                for name in PWOSFStore.listdir():
                    print('  - ' + name)
                PWOSF_pause()
            elif choice == '2':
                name = PWOSF_read_text(PWOSFLang.t('backup'), '')
                if name is None:
                    return
                ok, code = PWOSFStore.backup(name)
                PWOSF_line(code, PWOSFLang.t('backup'), ok)
                PWOSF_pause()
            elif choice == '3':
                name = PWOSF_read_text(PWOSFLang.t('restore'), '')
                if name is None:
                    return
                ok, code = PWOSFStore.recover(name)
                PWOSF_line(code, PWOSFLang.t('restore'), ok)
                PWOSF_pause()
            elif choice == '4':
                report = PWOSFStore.integrity_check()
                bad = [row for row in report if not row['ok']]
                for row in report:
                    print('  ' + ('[OK] ' if row['ok'] else '[NG] ') + row['file'] + ' ' + row['code'])
                PWOSF_line('', str(len(report)) + ' files, ' + str(len(bad)) + ' bad', not bad)
                PWOSF_pause()
            elif choice == '5':
                ok, code = PWOSFStore.ensure_schema()
                PWOSF_line(code, PWOSFLang.t('schema'), ok)
                PWOSF_pause()
            elif choice == '6':
                return
            else:
                print(PWOSFLang.t('invalid'))
                PWOSF_pause()

    @staticmethod
    def status_menu():
        PWOSF_header(PWOSFLang.t('status'))
        status = PWOSFSystem().get_status()
        hw = status['hardware']
        net = status['network']
        PWOSF_line(PWOSFLang.t('board'), hw['board'], True)
        PWOSF_line(PWOSFLang.t('chip'), hw['chip'], True)
        PWOSF_line(PWOSFLang.t('mcu'), hw['mcu'], True)
        PWOSF_line(PWOSFLang.t('cpu_freq'), str(hw['cpu_freq_mhz']) + ' MHz', True)
        PWOSF_line(PWOSFLang.t('ram'), str(hw['free_ram_kb']) + '/' + str(hw['ram_kb']) + ' KB', True)
        PWOSF_line(PWOSFLang.t('heap'), str(hw['heap_free_kb']) + '/' + str(hw['heap_total_kb']) + ' KB', True)
        PWOSF_line(PWOSFLang.t('flash'), str(hw['free_flash_kb']) + '/' + str(hw['flash_kb']) + ' KB', True)
        PWOSF_line(PWOSFLang.t('temp'), str(hw['temp_celsius']) + ' C', True)
        PWOSF_line(PWOSFLang.t('reset_cause'), hw['reset_cause'], True)
        PWOSF_line(PWOSFLang.t('board_id'), hw['board_id'], True)
        PWOSF_line(PWOSFLang.t('uptime'), status['uptime_formatted'], True)
        PWOSF_line(PWOSFLang.t('wifi'), PWOSFLang.t('conn') if net['connected'] else PWOSFLang.t('disconn'), net['connected'])
        PWOSF_line(PWOSFLang.t('schema'), str(status['schema']['current']), status['schema']['ok'])
        PWOSF_line(PWOSFLang.t('remote'), PWOSFLang.t('enabled') if status['remote']['enabled'] else PWOSFLang.t('disabled'), status['remote']['enabled'])
        PWOSF_line(PWOSFLang.t('user'), status['user'] or PWOSFLang.t('disconn'), status['user'] is not None)
        issues = status['hardware_issues']
        PWOSF_line(PWOSFLang.t('check'), PWOSFLang.t('status_ok') if not issues else ', '.join(issues), not issues)
        PWOSF_pause()


# ============================================================
# 启动
# ============================================================
def PWOSF_auto_start():
    try:
        PWOSFWiFi.auto_connect()
    except Exception:
        pass
    try:
        if PWOSFLogger.is_running():
            PWOSFLogger.sample()
    except Exception:
        pass


def PWOSF_main():
    PWOSFLang.load()
    PWOSFStore.ensure_schema()
    hw = PWOSFHW.get_summary()
    print('\n' + '=' * 52)
    print('  ' + PWOSFLang.t('name') + ' ' + PWOSFLang.t('ver'))
    print('=' * 52)
    print(PWOSFLang.t('board') + ': ' + hw['board'])
    print(PWOSFLang.t('chip') + ': ' + hw['chip'])
    print(PWOSFLang.t('ram') + ': ' + str(hw['ram_kb']) + ' KB')
    print(PWOSFLang.t('wifi') + ': ' + ('[OK]' if hw['has_wifi'] else '[NG]'))
    print('=' * 52)
    PWOSF_auto_start()
    PWOSFApp.main()
    print('\nSystem stopped')


# ============================================================
# 自检
# ============================================================
_PWOSF_RESULTS = []


def _pwosf_check(name, condition, detail=''):
    ok = bool(condition)
    _PWOSF_RESULTS.append((name, ok))
    if ok:
        print('[PASS] ' + name)
    else:
        print('[FAIL] ' + name + ('' if detail == '' else ' <- ' + str(detail)))


class _PWOSFFakeClock:
    value = 1700000000.0

    @classmethod
    def now(cls):
        return cls.value


def PWOSF_selftest():
    if not PWOSF_PC_MODE:
        print('selftest requires PC mode')
        return 2

    import shutil

    base = os.path.join(os.environ.get('TEMP', '.'), 'pwosf_selftest_' + str(os.getpid()) + '_' + str(int(time.time())))
    PWOSFPaths.set_base(base)
    PWOSFClock.set(_PWOSFFakeClock.now)
    PWOSFAuth.reset()
    PWOSFWiFi.reset()
    PWOSFLogger.reset()
    PWOSFSensor.reset()
    PWOSFRemote.reset()
    PWOSFHW.refresh()
    PWOSFStore._last_error = ''

    print('PWOSF self test @ ' + base)

    # ---- STORE ----
    ok, code = PWOSFStore.write_checked('t_store.json', {'a': 1, 'cn': '中文'})
    _pwosf_check('STORE.write', ok and code == 'ok', code)
    ok, data, code = PWOSFStore.read_checked('t_store.json', None)
    _pwosf_check('STORE.roundtrip', ok and data == {'a': 1, 'cn': '中文'}, (ok, data, code))
    _pwosf_check('STORE.atomic_no_tmp', not _pwosf_exists(PWOSFStore.resolve('t_store.json') + '.tmp'))
    PWOSFStore.write('t_store.json', {'a': 2})
    bak_ok, bak_data, bak_code = _pwosf_read_bytes(PWOSFStore.resolve('t_store.json') + '.bak')
    _pwosf_check('STORE.bak_written', bak_ok and b'"a": 1' in bak_data, bak_data[:40])
    try:
        _pwosf_write_bytes(PWOSFStore.resolve('t_store.json'), b'{bad json')
    except Exception:
        pass
    ok, data, code = PWOSFStore.read_checked('t_store.json', None)
    _pwosf_check('STORE.bad_json_bak_recover', ok and code == 'json_recovered' and data == {'a': 1, 'cn': '中文'}, (ok, code, data))
    try:
        _pwosf_write_bytes(PWOSFStore.resolve('t_bad.json'), b'{oops')
    except Exception:
        pass
    ok, data, code = PWOSFStore.read_checked('t_bad.json', None)
    _pwosf_check('STORE.bad_json_default', (not ok) and code == 'json_error', (ok, code))
    try:
        _pwosf_write_bytes(PWOSFStore.resolve('t_utf8.json'), b'\xff\xfe\x00')
    except Exception:
        pass
    ok, data, code = PWOSFStore.read_checked('t_utf8.json', None)
    _pwosf_check('STORE.utf8_error_visible', (not ok) and code == 'decode_error', (ok, code))
    ok, code = PWOSFStore.ensure_schema()
    status = PWOSFStore.schema_status()
    _pwosf_check('STORE.schema', ok and status['ok'] and status['current'] == PWOSF_SCHEMA, status)
    _pwosf_check('STORE.path_traversal', PWOSFStore.resolve('../evil') is None and PWOSFStore.write('../evil', 1) is False)

    # ---- HW ----
    PWOSFHW.refresh()
    summary = PWOSFHW.get_summary()
    _pwosf_check('HW.keys_complete', set(summary.keys()) == set(PWOSFHW._TYPE_MAP.keys()), sorted(set(summary.keys()) ^ set(PWOSFHW._TYPE_MAP.keys())))
    issues = PWOSFHW.validate()
    _pwosf_check('HW.types_valid', issues == [], issues)
    _pwosf_check('HW.mock_fixed', summary['platform'] == 'pc' and summary['board'] == 'PC Mock' and summary['reset_cause'] == 'power_on', summary['platform'])
    _pwosf_check('HW.no_exception', True)

    # ---- NET ----
    PWOSFNetMock.reset()
    ok, nets, code = PWOSFNet.scan()
    _pwosf_check('NET.scan', ok and len(nets) == 3 and nets[0]['rssi'] >= nets[-1]['rssi'], (ok, len(nets), code))
    ok, msg, code = PWOSFNet.connect('PWOSF-Lab', 'secret', 5)
    _pwosf_check('NET.connect_ok', ok and code == 'ok' and PWOSFNet.get_ip() == '192.0.2.50', (ok, msg, code))
    _pwosf_check('NET.dns', PWOSFNet.get_dns() == '192.0.2.53', PWOSFNet.get_dns())
    PWOSFNetMock.configure('fail')
    ok, msg, code = PWOSFNet.connect('PWOSF-Lab', 'secret', 5)
    _pwosf_check('NET.connect_fail', (not ok) and code == 'mock_fail', (ok, code))
    PWOSFNetMock.configure('timeout')
    ok, msg, code = PWOSFNet.connect('PWOSF-Lab', 'secret', 5)
    _pwosf_check('NET.connect_timeout', (not ok) and code == 'timeout', (ok, code))
    PWOSFNetMock.configure('success')
    PWOSFNet.disconnect()
    _pwosf_check('NET.disconnect', not PWOSFNet.is_connected())
    PWOSFWiFi.save_network('PWOSF-Lab', 'secret')
    PWOSFWiFi.set_auto(True)
    ok, msg, code = PWOSFWiFi.auto_connect()
    _pwosf_check('NET.auto_reconnect', ok and code == 'ok', (ok, msg, code))
    _pwosf_check('NET.no_socket_import', 'socket' not in sys.modules)

    # ---- SENSOR ----
    PWOSFSensor.reset()
    data = PWOSFSensor.read_all()
    _pwosf_check('SENSOR.keys_complete', all(k in data for k in ('temperature', 'humidity', 'pressure', 'light', 'timestamp', 'units', 'errors', 'ok')), sorted(data.keys()))
    legal = True
    for _ in range(10):
        row = PWOSFSensor.read_all()
        for name in PWOSFSensor.ORDER:
            low, high, unit = PWOSFSensor.RANGES[name]
            value = row[name]
            if value is not None and not (low <= value <= high):
                legal = False
    _pwosf_check('SENSOR.ranges_legal', legal)
    PWOSFSensor.set_missing(['pressure'])
    row = PWOSFSensor.read_all()
    _pwosf_check('SENSOR.missing_degrade', row['pressure'] is None and 'pressure' in row['missing'] and row['ok'] is False, row['missing'])
    PWOSFSensor.set_missing([])
    PWOSFSensor.set_mock_value('temperature', 999.0)
    row = PWOSFSensor.read_all()
    _pwosf_check('SENSOR.out_of_range_clamped', row['temperature'] == 125.0 and row['errors'].get('temperature') == 'range', (row['temperature'], row['errors']))
    PWOSFSensor.set_mock_value('temperature', None)
    first = PWOSFSensor.read_all()
    second = PWOSFSensor.read_all()
    _pwosf_check('SENSOR.deterministic_sequence', second['temperature'] > first['temperature'], (first['temperature'], second['temperature']))
    _pwosf_check('SENSOR.units', PWOSFSensor.read_all()['units']['light'] == 'lux')

    # ---- AUTH ----
    PWOSFAuth.reset()
    ok, code = PWOSFAuth.policy('abc')
    _pwosf_check('AUTH.policy_weak_rejected', (not ok) and code == 'pwd_short', (ok, code))
    ok, code = PWOSFAuth.policy('Passw0rdX')
    _pwosf_check('AUTH.policy_ok', ok and code == 'ok', (ok, code))
    ok, msg, code = PWOSFAuth.create_user('alice', 'Passw0rdX')
    _pwosf_check('AUTH.create_user', ok and code == 'ok', (ok, code))
    ok, msg, code = PWOSFAuth.login('alice', 'Passw0rdX')
    _pwosf_check('AUTH.login_ok', ok and PWOSFAuth.get_current_user() == 'alice', (ok, code))
    ok, msg, code = PWOSFAuth.login('alice', 'Wrong0001')
    _pwosf_check('AUTH.wrong_password', (not ok) and code == 'wrong_pwd', (ok, code))
    _PWOSFFakeClock.value += 1
    locked_now = False
    for _ in range(4):
        ok, msg, code = PWOSFAuth.login('alice', 'Wrong0001')
        if code == 'locked':
            locked_now = True
    locked, remaining = PWOSFAuth.is_locked('alice')
    _pwosf_check('AUTH.lockout', locked_now and locked and remaining > 0, (locked_now, locked, remaining))
    _PWOSFFakeClock.value += PWOSFAuth.LOCK_SECONDS + 1
    locked, remaining = PWOSFAuth.is_locked('alice')
    _pwosf_check('AUTH.unlock_by_clock', not locked, (locked, remaining))
    ok, msg, code = PWOSFAuth.login('alice', 'Passw0rdX')
    _pwosf_check('AUTH.login_after_unlock', ok, (ok, code))
    ok, msg, code = PWOSFAuth.change_password('alice', 'Passw0rdX', 'NewPassw0rd9')
    _pwosf_check('AUTH.change_password', ok and PWOSFAuth.login('alice', 'NewPassw0rd9')[0] and not PWOSFAuth.login('alice', 'Passw0rdX')[0], (ok, code))
    raw_users = PWOSFStore.read_text('users.json', '')
    _pwosf_check('AUTH.no_plaintext', ('Passw0rdX' not in raw_users) and ('NewPassw0rd9' not in raw_users) and ('"algo"' in raw_users), raw_users[:80])
    legacy = {'bob': {'password_hash': hashlib.sha256(b'Legacy0001').hexdigest(), 'created': 1}}
    PWOSFStore.write('users.json', legacy)
    PWOSFAuth.reset()
    ok, msg, code = PWOSFAuth.login('bob', 'Legacy0001')
    rec = PWOSFAuth._users.get('bob', {})
    _pwosf_check('AUTH.legacy_migrated', ok and rec.get('algo') == 'pbkdf2_sha256' and 'password_hash' not in rec, (ok, code, sorted(rec.keys())))
    ok, msg, code = PWOSFAuth.delete_user('bob')
    _pwosf_check('AUTH.delete_user', ok and PWOSFAuth.login('bob', 'Legacy0001')[2] == 'no_user', (ok, code))
    PWOSFAuth.reset()
    PWOSFAuth.create_user('alice', 'SessionPass9')
    _pwosf_check('AUTH.session_timeout', PWOSFAuth.login('alice', 'SessionPass9')[0] and PWOSFAuth.session_remaining() > 0)
    _PWOSFFakeClock.value += PWOSFAuth.SESSION_SECONDS + 1
    ok, code = PWOSFAuth.session_valid()
    _pwosf_check('AUTH.session_expired', (not ok) and code == 'expired', (ok, code))

    # ---- SCRIPT ----
    PWOSFScript.create('ok', '#main\nprint("hello")\n#main 0 stop')
    ok, msg, code = PWOSFScript.run('ok')
    _pwosf_check('SCRIPT.run_ok', ok and code == 'ok', (ok, msg, code))
    PWOSFScript.create('bad', '#main\nraise ValueError("boom")\n#main 0 stop')
    ok, msg, code = PWOSFScript.run('bad')
    _pwosf_check('SCRIPT.exception_isolated', (not ok) and code == 'runtime_error', (ok, code))
    ok, msg, code = PWOSFScript.create('big', 'x' * (PWOSFScript.MAX_BYTES + 1))
    _pwosf_check('SCRIPT.size_limit', (not ok) and code == 'too_large', (ok, code))
    ok, msg, code = PWOSFScript.run('missing_file')
    _pwosf_check('SCRIPT.missing_file', (not ok) and code == 'file_not_found', (ok, code))

    # ---- REMOTE ----
    PWOSFRemote.reset()
    _pwosf_check('REMOTE.default_off', PWOSFRemote.is_enabled() is False and PWOSFRemote.whitelist() == [])
    ok, code = PWOSFRemote.start()
    _pwosf_check('REMOTE.start_denied_when_disabled', (not ok) and code == 'disabled', (ok, code))
    PWOSFRemote.enable(True)
    ok, response, code = PWOSFRemote.handle('ping')
    _pwosf_check('REMOTE.whitelist_empty_denies_all', (not ok) and code == 'denied', (ok, code))
    PWOSFRemote.allow('ping')
    ok, response, code = PWOSFRemote.handle('ping')
    _pwosf_check('REMOTE.allow_ping', ok and response == 'pong', (ok, response, code))
    ok, response, code = PWOSFRemote.handle('doesnotexist')
    _pwosf_check('REMOTE.unknown_denied', (not ok) and code == 'denied', (ok, code))
    PWOSFRemote.allow('doesnotexist')
    ok, response, code = PWOSFRemote.handle('doesnotexist')
    _pwosf_check('REMOTE.unknown_cmd', (not ok) and code == 'unknown_cmd', (ok, code))
    ok, response, code = PWOSFRemote.handle('x' * (PWOSFRemote.MAX_REQUEST + 1))
    _pwosf_check('REMOTE.oversized_rejected', (not ok) and code == 'too_long', (ok, code))
    ok, response, code = PWOSFRemote.handle('bad|cmd')
    _pwosf_check('REMOTE.bad_cmd', (not ok) and code == 'bad_cmd', (ok, code))
    def _boom(*args):
        raise RuntimeError('x')
    PWOSFRemote.register_command('boom', _boom)
    PWOSFRemote.allow('boom')
    ok, response, code = PWOSFRemote.handle('boom')
    _pwosf_check('REMOTE.handler_isolated', (not ok) and code == 'handler_error', (ok, code))
    if not PWOSFWiFi.is_connected():
        PWOSFNetMock.configure('success')
        PWOSFWiFi.connect('PWOSF-Lab', 'secret')
    ok, code = PWOSFRemote.start()
    _pwosf_check('REMOTE.start_ok', ok and code == 'ok', (ok, code))
    PWOSFRemote.mock_push('ping')
    processed = PWOSFRemote.process()
    reply = PWOSFRemote.mock_pop()
    _pwosf_check('REMOTE.mock_channel', processed and reply and reply.get('response') == 'pong', reply)
    PWOSFRemote.stop()

    total = len(_PWOSF_RESULTS)
    passed = len([row for row in _PWOSF_RESULTS if row[1]])
    print('\nSUMMARY total=' + str(total) + ' pass=' + str(passed) + ' fail=' + str(total - passed))

    try:
        shutil.rmtree(base, ignore_errors=True)
    except Exception:
        pass
    return 0 if passed == total else 1


if __name__ == '__main__':
    try:
        if '--selftest' in sys.argv:
            raise SystemExit(PWOSF_selftest())
        PWOSF_main()
    except KeyboardInterrupt:
        print('\nInterrupted')
    except SystemExit:
        raise
    except Exception as exc:
        print('Error: ' + str(exc))
