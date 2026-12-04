# PWOS-E - Pico/Embedded System Operating System v2.0
# 完整功能版 - 基于精简版架构，集成完整版所有功能

import sys
import gc
import time
import os
import json
import hashlib
import binascii
# ===== PC 兼容模式 =====
import sys
if 'win' in sys.platform or 'linux' in sys.platform:
    class MockPin:
        IN = 0; OUT = 1; PULL_UP = 2; PULL_DOWN = 3
        def __init__(self, *a, **k): pass
        def value(self, *a): return 0
    Pin = MockPin
    ADC = type('ADC', (), {'__init__': lambda *a: None, 'read_u16': lambda s: 32768})()
    PWM = type('PWM', (), {'__init__': lambda *a: None, 'freq': lambda *a: None, 'duty_u16': lambda *a: None})
    I2C = type('I2C', (), {'__init__': lambda *a: None, 'scan': lambda s: []})
    SPI = type('SPI', (), {'__init__': lambda *a: None, 'read': lambda s,*a: b''})
else:
    from machine import Pin, ADC, PWM, I2C, SPI

# ============================================================
# 语言管理
# ============================================================
class LANG:
    _cur = 'en'
    _file = 'lang.json'
    _strings = {
        'en': {
            'name': 'PWOS-E Full System', 'ver': 'v2.0',
            'platform': 'Platform', 'chip': 'Chip', 'ram': 'RAM',
            'wifi': 'WiFi', 'uptime': 'Uptime', 'temp': 'Temperature',
            'main': 'Main Menu', 'user': 'User Management',
            'wifi_m': 'WiFi Management', 'sensor': 'Sensor Logger',
            'remote': 'Remote Control', 'status': 'System Status',
            'script': 'Script Engine', 'restart': 'Restart System',
            'exit': 'Exit', 'lang': 'Switch Language',
            'conn': 'Connected', 'disconn': 'Disconnected',
            'ok': 'OK', 'fail': 'Failed', 'wait': 'Please wait',
            'enter': 'Press Enter', 'invalid': 'Invalid choice',
            'back': 'Back', 'yes': 'Confirm', 'no': 'Cancel',
            'username': 'Username', 'password': 'Password',
            'login': 'Login', 'logout': 'Logout', 'register': 'Register',
            'del_user': 'Delete User', 'chg_pwd': 'Change Password',
            'user_list': 'User List', 'current': 'Current User',
            'user_exists': 'User exists', 'user_not_found': 'User not found',
            'wrong_pwd': 'Wrong password', 'pwd_short': 'Password too short',
            'user_short': 'Username too short', 'scan': 'Scan',
            'connect': 'Connect', 'disconnect': 'Disconnect',
            'ssid': 'SSID', 'signal': 'Signal', 'saved': 'Saved Networks',
            'auto': 'Auto Connect', 'auto_on': 'Auto connect ON',
            'auto_off': 'Auto connect OFF', 'saved_ok': 'Network saved',
            'removed_ok': 'Network removed', 'sensor_log': 'Sensor Logging',
            'start_log': 'Start Logging', 'stop_log': 'Stop Logging',
            'read_now': 'Read Now', 'view_log': 'View Log',
            'clear_log': 'Clear Log', 'set_int': 'Set Interval',
            'interval': 'Interval(sec)', 'temp_c': 'Temp(°C)',
            'humidity': 'Humidity(%)', 'pressure': 'Pressure(hPa)',
            'light': 'Light(lux)', 'log_running': 'Logging running',
            'log_stopped': 'Logging stopped', 'log_count': 'Records',
            'script_list': 'List Scripts', 'run_script': 'Run Script',
            'create_script': 'Create Script', 'view_script': 'View Script',
            'del_script': 'Delete Script', 'script_name': 'Script Name',
            'script_content': 'Content', 'script_created': 'Script created',
            'script_deleted': 'Script deleted', 'no_scripts': 'No scripts',
            'remote_svc': 'Remote Control', 'start_svc': 'Start Service',
            'stop_svc': 'Stop Service', 'reg_cmd': 'Register Command',
            'test_conn': 'Test Connection', 'port': 'Port',
            'svc_running': 'Service running', 'svc_stopped': 'Service stopped',
            'need_wifi': 'WiFi required', 'sys_info': 'System Info',
            'free_ram': 'Free RAM', 'total_ram': 'Total RAM',
            'flash_free': 'Free Flash', 'flash_total': 'Total Flash',
            'ip': 'IP Address', 'rssi': 'RSSI', 'error': 'Error',
            'warning': 'Warning', 'info': 'Info', 'not_supported': 'Not supported',
            'timeout': 'Timeout', 'file_not_found': 'File not found',
            'perm_denied': 'Permission denied', 'hw_error': 'Hardware error',
            'net_error': 'Network error', 'cpu_freq': 'CPU Freq',
            'uptime_sec': 'Uptime(sec)', 'board_id': 'Board ID',
            'config': 'Configuration', 'set': 'Set', 'value': 'Value',
            'reset': 'Reset', 'confirm': 'Confirm', 'cancel': 'Cancel',
            'backup': 'Backup', 'restore': 'Restore', 'export': 'Export',
            'import': 'Import', 'clear': 'Clear', 'all': 'All',
            'none': 'None', 'unknown': 'Unknown', 'enabled': 'Enabled',
            'disabled': 'Disabled', 'on': 'ON', 'off': 'OFF',
            'high': 'High', 'medium': 'Medium', 'low': 'Low',
            'auto_connect': 'Auto Connect', 'saved_networks': 'Saved Networks',
            'add_network': 'Add Network', 'remove_network': 'Remove Network'
        },
        'zh': {
            'name': 'PWOS-E 完整系统', 'ver': 'v2.0',
            'platform': '平台', 'chip': '芯片', 'ram': '内存',
            'wifi': 'WiFi', 'uptime': '运行时间', 'temp': '温度',
            'main': '主菜单', 'user': '用户管理',
            'wifi_m': 'WiFi管理', 'sensor': '传感器日志',
            'remote': '远程控制', 'status': '系统状态',
            'script': '脚本引擎', 'restart': '重启系统',
            'exit': '退出', 'lang': '切换语言',
            'conn': '已连接', 'disconn': '未连接',
            'ok': '成功', 'fail': '失败', 'wait': '请稍候',
            'enter': '按Enter继续', 'invalid': '无效选择',
            'back': '返回', 'yes': '确认', 'no': '取消',
            'username': '用户名', 'password': '密码',
            'login': '登录', 'logout': '登出', 'register': '注册',
            'del_user': '删除用户', 'chg_pwd': '修改密码',
            'user_list': '用户列表', 'current': '当前用户',
            'user_exists': '用户已存在', 'user_not_found': '用户不存在',
            'wrong_pwd': '密码错误', 'pwd_short': '密码至少4个字符',
            'user_short': '用户名至少2个字符', 'scan': '扫描',
            'connect': '连接', 'disconnect': '断开',
            'ssid': '网络名称', 'signal': '信号强度',
            'saved': '已保存网络', 'auto': '自动连接',
            'auto_on': '自动连接已开启', 'auto_off': '自动连接已关闭',
            'saved_ok': '网络已保存', 'removed_ok': '网络已删除',
            'sensor_log': '传感器记录', 'start_log': '开始记录',
            'stop_log': '停止记录', 'read_now': '立即读取',
            'view_log': '查看日志', 'clear_log': '清空日志',
            'set_int': '设置间隔', 'interval': '间隔(秒)',
            'temp_c': '温度(°C)', 'humidity': '湿度(%)',
            'pressure': '气压(hPa)', 'light': '光照(lux)',
            'log_running': '记录运行中', 'log_stopped': '已停止记录',
            'log_count': '记录数', 'script_list': '列出脚本',
            'run_script': '运行脚本', 'create_script': '创建脚本',
            'view_script': '查看脚本', 'del_script': '删除脚本',
            'script_name': '脚本名称', 'script_content': '脚本内容',
            'script_created': '脚本已创建', 'script_deleted': '脚本已删除',
            'no_scripts': '没有脚本', 'remote_svc': '远程控制服务',
            'start_svc': '启动服务', 'stop_svc': '停止服务',
            'reg_cmd': '注册命令', 'test_conn': '测试连接',
            'port': '端口', 'svc_running': '服务运行中',
            'svc_stopped': '服务已停止', 'need_wifi': '需要WiFi连接',
            'sys_info': '系统信息', 'free_ram': '可用内存',
            'total_ram': '总内存', 'flash_free': '可用存储',
            'flash_total': '总存储', 'ip': 'IP地址',
            'rssi': '信号强度', 'error': '错误', 'warning': '警告',
            'info': '信息', 'not_supported': '不支持',
            'timeout': '超时', 'file_not_found': '文件不存在',
            'perm_denied': '权限不足', 'hw_error': '硬件错误',
            'net_error': '网络错误', 'cpu_freq': 'CPU频率',
            'uptime_sec': '运行时间(秒)', 'board_id': '板子ID',
            'config': '配置', 'set': '设置', 'value': '值',
            'reset': '重置', 'confirm': '确认', 'cancel': '取消',
            'backup': '备份', 'restore': '恢复', 'export': '导出',
            'import': '导入', 'clear': '清空', 'all': '全部',
            'none': '无', 'unknown': '未知', 'enabled': '已启用',
            'disabled': '已禁用', 'on': '开', 'off': '关',
            'high': '高', 'medium': '中', 'low': '低',
            'auto_connect': '自动连接', 'saved_networks': '已保存网络',
            'add_network': '添加网络', 'remove_network': '删除网络'
        }
    }

    @classmethod
    def t(cls, key):
        return cls._strings[cls._cur].get(key, key)

    @classmethod
    def toggle(cls):
        cls._cur = 'zh' if cls._cur == 'en' else 'en'
        try:
            with open(cls._file, 'w') as f:
                json.dump({'lang': cls._cur}, f)
        except:
            pass
        return cls._cur

    @classmethod
    def load(cls):
        try:
            with open(cls._file) as f:
                d = json.load(f)
                if d.get('lang') in ['en', 'zh']:
                    cls._cur = d['lang']
        except:
            pass


# ============================================================
# 硬件检测 - 完整版功能
# ============================================================
class HardwareInfo:
    """硬件信息数据类"""
    def __init__(self):
        self.platform = 'unknown'
        self.chip = 'unknown'
        self.cpu_freq_mhz = 0
        self.ram_kb = 0
        self.flash_kb = 0
        self.has_wifi = False
        self.has_ble = False
        self.has_eth = False
        self.has_i2c = False
        self.has_spi = False
        self.has_uart = False
        self.has_pwm = False
        self.has_adc = False
        self.network = 'none'
        self.free_ram_kb = 0
        self.free_flash_kb = 0
        self.micropython_version = ''
        self.board_id = 'unknown'
        self.temp_celsius = 0.0


class HW:
    """硬件检测类 - 完整版功能"""
    _detected = None

    @classmethod
    def detect(cls):
        if cls._detected is not None:
            return cls._detected

        info = HardwareInfo()
        try:
            # 检测平台
            if sys.platform == 'rp2':
                info.platform = 'raspberry_pico'
                info.chip = 'RP2040'
                info.cpu_freq_mhz = 133
                info.ram_kb = 264
                # 检测Pico W
                try:
                    import network
                    w = network.WLAN(network.STA_IF)
                    w.active(True)
                    info.has_wifi = True
                    info.network = 'wifi'
                    info.platform = 'raspberry_pico_w'
                    w.active(False)
                except:
                    pass
            elif 'esp32' in sys.platform:
                info.platform = 'esp32'
                info.chip = 'ESP32'
                info.cpu_freq_mhz = 240
                info.ram_kb = 520
                info.has_wifi = True
                info.has_ble = True
                info.network = 'wifi'
            elif 'esp8266' in sys.platform:
                info.platform = 'esp8266'
                info.chip = 'ESP8266'
                info.cpu_freq_mhz = 80
                info.ram_kb = 160
                info.has_wifi = True
                info.network = 'wifi'
            elif 'stm32' in sys.platform:
                info.platform = 'stm32'
                info.chip = 'STM32'
                info.cpu_freq_mhz = 72
                info.ram_kb = 128
            elif 'microbit' in sys.platform:
                info.platform = 'microbit'
                info.chip = 'nRF52833'
                info.cpu_freq_mhz = 64
                info.ram_kb = 64
                info.has_ble = True
                info.network = 'ble'
            elif 'pyb' in sys.platform:
                info.platform = 'pyboard'
                info.chip = 'STM32'
                info.cpu_freq_mhz = 168
                info.ram_kb = 192

            # 获取内存信息
            try:
                if hasattr(gc, 'mem_free'):
                    info.free_ram_kb = gc.mem_free() // 1024
                elif hasattr(gc, 'get_free'):
                    info.free_ram_kb = gc.get_free() // 1024
            except:
                pass

            # 获取板子ID
            try:
                import machine
                if hasattr(machine, 'unique_id'):
                    info.board_id = binascii.hexlify(machine.unique_id()).decode()
            except:
                pass

            # 获取温度
            try:
                import machine
                if hasattr(machine, 'temp'):
                    info.temp_celsius = machine.temp()
                else:
                    try:
                        adc = ADC(4)
                        voltage = adc.read_u16() * 3.3 / 65535
                        info.temp_celsius = 27 - (voltage - 0.706) / 0.001721
                    except:
                        pass
            except:
                pass

            # Flash信息
            try:
                st = os.statvfs('/')
                info.flash_kb = st[0] * st[2] // 1024
                info.free_flash_kb = st[0] * st[3] // 1024
            except:
                pass

        except Exception as e:
            pass

        cls._detected = info
        return info

    @classmethod
    def get_summary(cls):
        info = cls.detect()
        return {
            'platform': info.platform,
            'chip': info.chip,
            'freq': info.cpu_freq_mhz,
            'ram': info.ram_kb,
            'free_ram': info.free_ram_kb,
            'flash': info.flash_kb,
            'free_flash': info.free_flash_kb,
            'wifi': info.has_wifi,
            'ble': info.has_ble,
            'temp': info.temp_celsius,
            'board_id': info.board_id,
            'network': info.network
        }


# ============================================================
# 存储管理器 - 完整版功能
# ============================================================
class Store:
    """存储管理器 - 安全读写Flash"""
    _cache = {}

    @staticmethod
    def read(f, default=None):
        try:
            with open(f) as fp:
                c = fp.read()
                try:
                    return json.loads(c)
                except:
                    return c
        except:
            return default

    @staticmethod
    def write(f, data):
        try:
            s = json.dumps(data) if isinstance(data, (dict, list)) else str(data)
            # 检查空间
            try:
                st = os.statvfs('/')
                if st[0] * st[3] < len(s) + 1024:
                    return False
            except:
                pass
            with open(f, 'w') as fp:
                fp.write(s)
            return True
        except:
            return False

    @staticmethod
    def exists(f):
        try:
            os.stat(f)
            return True
        except:
            return False

    @staticmethod
    def delete(f):
        try:
            os.remove(f)
            return True
        except:
            return False

    @staticmethod
    def listdir(p='/'):
        try:
            return os.listdir(p)
        except:
            return []

    @staticmethod
    def mkdir(p):
        try:
            os.mkdir(p)
            return True
        except:
            return False

    @staticmethod
    def flash_info():
        try:
            st = os.statvfs('/')
            return {'total': st[0] * st[2] // 1024, 'free': st[0] * st[3] // 1024}
        except:
            return {'total': 0, 'free': 0}

    @staticmethod
    def safe_write(filename, data, encoding='utf-8'):
        """安全写入 - 带空间检查"""
        try:
            data_size = len(str(data).encode('utf-8')) // 1024
            flash_info = Store.flash_info()
            if flash_info['free'] < data_size + 4:
                return False, "Flash空间不足"

            success = Store.write(filename, data)
            return success, "写入成功" if success else "写入失败"
        except Exception as e:
            return False, f"写入失败: {str(e)}"

    @staticmethod
    def safe_read(filename, default=None):
        return Store.read(filename, default)


# ============================================================
# 网络管理器 - 完整版功能
# ============================================================
class NetManager:
    """网络管理器 - 支持WiFi扫描、连接、重连"""
    _connected = False
    _network_type = 'none'
    _last_scan = []

    @classmethod
    def scan_wifi(cls, timeout=10):
        """扫描附近WiFi网络"""
        try:
            import network
            wlan = network.WLAN(network.STA_IF)
            if not wlan.active():
                try:
                    wlan.active(True)
                except:
                    return []

            try:
                results = wlan.scan()
                networks = []
                for net in results:
                    ssid = net[0].decode() if isinstance(net[0], bytes) else str(net[0])
                    if ssid:
                        rssi = net[3] if len(net) > 3 else -100
                        networks.append({
                            'ssid': ssid,
                            'channel': net[2] if len(net) > 2 else 0,
                            'rssi': rssi,
                            'security': net[4] if len(net) > 4 else 0,
                            'strength': cls._rssi_to_percent(rssi)
                        })
                networks.sort(key=lambda x: x['rssi'], reverse=True)
                cls._last_scan = networks
                return networks
            except:
                return []
        except:
            return []

    @classmethod
    def _rssi_to_percent(cls, rssi):
        if rssi >= -50:
            return 100
        elif rssi >= -60:
            return 80
        elif rssi >= -70:
            return 60
        elif rssi >= -80:
            return 40
        elif rssi >= -90:
            return 20
        else:
            return 0

    @classmethod
    def connect_wifi(cls, ssid, password, timeout=30):
        """连接WiFi"""
        info = HW.detect()
        if not info.has_wifi:
            return False, "硬件不支持WiFi"

        try:
            import network
            wlan = network.WLAN(network.STA_IF)
            try:
                if not wlan.active():
                    wlan.active(True)
            except:
                return False, "无法激活WiFi"

            try:
                if wlan.isconnected():
                    ip = wlan.ifconfig()[0] if hasattr(wlan, 'ifconfig') else "connected"
                    cls._connected = True
                    cls._network_type = 'wifi'
                    return True, f"已连接, IP: {ip}"
            except:
                pass

            try:
                wlan.connect(ssid, password)
            except Exception as e:
                return False, f"连接失败: {str(e)}"

            start = time.time()
            while (time.time() - start) < timeout:
                try:
                    if wlan.isconnected():
                        ip = wlan.ifconfig()[0] if hasattr(wlan, 'ifconfig') else "connected"
                        cls._connected = True
                        cls._network_type = 'wifi'
                        return True, f"连接成功, IP: {ip}"
                except:
                    pass
                time.sleep(0.5)

            return False, "连接超时"
        except Exception as e:
            return False, f"错误: {str(e)}"

    @classmethod
    def disconnect(cls):
        try:
            import network
            wlan = network.WLAN(network.STA_IF)
            if wlan.active():
                wlan.active(False)
            cls._connected = False
            return True
        except:
            return False

    @classmethod
    def is_connected(cls):
        if not cls._connected:
            try:
                import network
                wlan = network.WLAN(network.STA_IF)
                if wlan.active() and wlan.isconnected():
                    cls._connected = True
                    return True
            except:
                pass
        return cls._connected

    @classmethod
    def get_ip(cls):
        try:
            import network
            wlan = network.WLAN(network.STA_IF)
            if wlan.active() and wlan.isconnected():
                if hasattr(wlan, 'ifconfig'):
                    return wlan.ifconfig()[0]
        except:
            pass
        return None

    @classmethod
    def get_rssi(cls):
        try:
            import network
            wlan = network.WLAN(network.STA_IF)
            if wlan.active() and wlan.isconnected():
                if hasattr(wlan, 'rssi'):
                    return wlan.rssi()
            return None
        except:
            return None

    @classmethod
    def get_network_capability(cls):
        return HW.detect().network


# ============================================================
# WiFi管理器 - 完整版功能
# ============================================================
class WiFi:
    """WiFi管理器 - 完整版功能"""
    _cfg = None
    _config_file = 'wifi_config.json'

    @classmethod
    def _load(cls):
        if cls._cfg is None:
            cls._cfg = Store.read(cls._config_file, {})
            if not isinstance(cls._cfg, dict):
                cls._cfg = {}
            if 'networks' not in cls._cfg:
                cls._cfg['networks'] = []
            if 'auto_connect' not in cls._cfg:
                cls._cfg['auto_connect'] = False
        return cls._cfg

    @classmethod
    def _save(cls):
        return Store.write(cls._config_file, cls._cfg)

    @classmethod
    def scan(cls):
        return NetManager.scan_wifi()

    @classmethod
    def connect(cls, ssid, password, save=True, timeout=30):
        success, msg = NetManager.connect_wifi(ssid, password, timeout)

        if success and save:
            config = cls._load()
            networks = config.get('networks', [])
            for net in networks:
                if net['ssid'] == ssid:
                    net['password'] = password
                    break
            else:
                networks.append({'ssid': ssid, 'password': password})
            config['networks'] = networks
            cls._save()

        return success, msg

    @classmethod
    def disconnect(cls):
        return NetManager.disconnect()

    @classmethod
    def is_connected(cls):
        return NetManager.is_connected()

    @classmethod
    def get_ip(cls):
        return NetManager.get_ip()

    @classmethod
    def get_rssi(cls):
        return NetManager.get_rssi()

    @classmethod
    def auto_connect(cls):
        config = cls._load()
        if not config.get('auto_connect', False):
            return False

        if cls.is_connected():
            return True

        networks = config.get('networks', [])
        for net in networks:
            ssid = net.get('ssid', '')
            password = net.get('password', '')
            if ssid:
                success, _ = cls.connect(ssid, password, save=False)
                if success:
                    return True
        return False

    @classmethod
    def set_auto(cls, enabled):
        config = cls._load()
        config['auto_connect'] = enabled
        return cls._save()

    @classmethod
    def get_saved_networks(cls):
        config = cls._load()
        return config.get('networks', [])

    @classmethod
    def save_network(cls, ssid, password):
        config = cls._load()
        networks = config.get('networks', [])
        for net in networks:
            if net.get('ssid') == ssid:
                net['password'] = password
                return cls._save()
        networks.append({'ssid': ssid, 'password': password})
        return cls._save()

    @classmethod
    def remove_network(cls, ssid):
        config = cls._load()
        networks = config.get('networks', [])
        config['networks'] = [n for n in networks if n.get('ssid') != ssid]
        return cls._save()

    @classmethod
    def get_status(cls):
        connected = cls.is_connected()
        ip = cls.get_ip() if connected else None
        rssi = cls.get_rssi() if connected else None
        config = cls._load()

        return {
            'connected': connected,
            'ip': ip,
            'rssi': rssi,
            'strength': NetManager._rssi_to_percent(rssi) if rssi is not None else 0,
            'auto_connect': config.get('auto_connect', False),
            'saved_networks': len(config.get('networks', []))
        }


# ============================================================
# 用户管理 - 完整版功能
# ============================================================
class User:
    """用户管理 - 完整版功能"""
    _users = {}
    _current = None
    _loaded = False

    @classmethod
    def _load(cls):
        if cls._loaded:
            return
        d = Store.read('users.json', {})
        cls._users = d if isinstance(d, dict) else {}
        cls._loaded = True

    @classmethod
    def _save(cls):
        return Store.write('users.json', cls._users)

    @classmethod
    def _hash(cls, p):
        return hashlib.sha256(p.encode()).hexdigest()

    @classmethod
    def create_user(cls, username, password):
        cls._load()
        if len(username) < 2:
            return False, LANG.t('user_short')
        if len(password) < 4:
            return False, LANG.t('pwd_short')
        if username in cls._users:
            return False, LANG.t('user_exists')

        cls._users[username] = {
            'password_hash': cls._hash(password),
            'created': time.time()
        }
        if cls._save():
            return True, f"{LANG.t('ok')}: {username}"
        return False, LANG.t('fail')

    @classmethod
    def login(cls, username, password):
        cls._load()
        if username not in cls._users:
            return False, LANG.t('user_not_found')
        if cls._users[username]['password_hash'] == cls._hash(password):
            cls._current = username
            return True, f"{LANG.t('ok')}: {username}"
        return False, LANG.t('wrong_pwd')

    @classmethod
    def logout(cls):
        cls._current = None

    @classmethod
    def get_current_user(cls):
        return cls._current

    @classmethod
    def list_users(cls):
        cls._load()
        return list(cls._users.keys())

    @classmethod
    def delete_user(cls, username):
        cls._load()
        if username not in cls._users:
            return False, LANG.t('user_not_found')
        if username == cls._current:
            cls._current = None
        del cls._users[username]
        if cls._save():
            return True, f"{LANG.t('ok')}: {username}"
        return False, LANG.t('fail')

    @classmethod
    def change_password(cls, username, old_password, new_password):
        cls._load()
        if username not in cls._users:
            return False, LANG.t('user_not_found')
        if cls._users[username]['password_hash'] != cls._hash(old_password):
            return False, LANG.t('wrong_pwd')
        if len(new_password) < 4:
            return False, LANG.t('pwd_short')
        cls._users[username]['password_hash'] = cls._hash(new_password)
        if cls._save():
            return True, LANG.t('ok')
        return False, LANG.t('fail')


# ============================================================
# 传感器 - 完整版功能
# ============================================================
class Sensor:
    """传感器类 - 支持多种传感器"""
    @staticmethod
    def read_temperature():
        try:
            import machine
            if hasattr(machine, 'temp'):
                return machine.temp()
            try:
                adc = ADC(4)
                voltage = adc.read_u16() * 3.3 / 65535
                return 27 - (voltage - 0.706) / 0.001721
            except:
                import random
                return 20 + random.uniform(-5, 5)
        except:
            import random
            return 20 + random.uniform(-5, 5)

    @staticmethod
    def read_humidity():
        """模拟湿度"""
        import random
        return 50 + random.uniform(-20, 20)

    @staticmethod
    def read_pressure():
        """模拟气压"""
        import random
        return 1013 + random.uniform(-20, 20)

    @staticmethod
    def read_light(pin=26):
        try:
            adc = ADC(pin)
            return adc.read_u16() // 64
        except:
            import random
            return random.randint(0, 1000)

    @staticmethod
    def read_all():
        return {
            'temperature': Sensor.read_temperature(),
            'humidity': Sensor.read_humidity(),
            'pressure': Sensor.read_pressure(),
            'light': Sensor.read_light(),
            'timestamp': time.time()
        }


# ============================================================
# 传感器日志 - 完整版功能
# ============================================================
class Logger:
    """传感器日志管理器 - 完整版功能"""
    _cfg = {}
    _last = 0
    _config_file = 'sensor_config.json'
    _log_file = 'sensor_log.json'

    @classmethod
    def _load(cls):
        if not cls._cfg:
            d = Store.read(cls._config_file, {})
            cls._cfg = d if isinstance(d, dict) else {
                'enabled': False,
                'interval': 60,
                'max_entries': 100,
                'sensors': {
                    'temperature': True,
                    'humidity': False,
                    'pressure': False,
                    'light': False
                }
            }
        return cls._cfg

    @classmethod
    def _save(cls):
        return Store.write(cls._config_file, cls._cfg)

    @classmethod
    def start(cls, interval=60):
        config = cls._load()
        config['enabled'] = True
        config['interval'] = interval
        cls._cfg = config
        return cls._save()

    @classmethod
    def stop(cls):
        config = cls._load()
        config['enabled'] = False
        cls._cfg = config
        return cls._save()

    @classmethod
    def is_running(cls):
        return cls._load().get('enabled', False)

    @classmethod
    def read_sensors(cls):
        """读取传感器数据"""
        return Sensor.read_all()

    @classmethod
    def log_data(cls, data=None):
        if not cls.is_running():
            return False

        if data is None:
            data = cls.read_sensors()

        config = cls._load()
        max_entries = config.get('max_entries', 100)

        log_data = Store.read(cls._log_file, [])
        if not isinstance(log_data, list):
            log_data = []

        log_data.append(data)

        if len(log_data) > max_entries:
            log_data = log_data[-max_entries:]

        return Store.write(cls._log_file, log_data)

    @classmethod
    def read(cls):
        """读取并记录传感器数据"""
        if not cls.is_running():
            return None

        config = cls._load()
        now = time.time()
        if now - cls._last < config.get('interval', 60):
            return None

        cls._last = now
        data = cls.read_sensors()
        cls.log_data(data)
        return data

    @classmethod
    def get_log(cls, limit=50):
        log_data = Store.read(cls._log_file, [])
        if not isinstance(log_data, list):
            return []
        return log_data[-limit:] if limit > 0 else log_data

    @classmethod
    def clear(cls):
        return Store.write(cls._log_file, [])

    @classmethod
    def get_status(cls):
        config = cls._load()
        log_data = Store.read(cls._log_file, [])
        if not isinstance(log_data, list):
            log_data = []

        return {
            'enabled': config.get('enabled', False),
            'interval': config.get('interval', 60),
            'max_entries': config.get('max_entries', 100),
            'log_count': len(log_data),
            'sensors': config.get('sensors', {})
        }


# ============================================================
# 脚本引擎 - 完整版功能
# ============================================================
class Script:
    """脚本引擎 - 支持 #main 块"""
    _dir = '/scripts'

    @classmethod
    def _ensure(cls):
        if not Store.exists(cls._dir):
            Store.mkdir(cls._dir)

    @classmethod
    def list(cls):
        cls._ensure()
        try:
            return [f for f in os.listdir(cls._dir) if f.endswith('.pwos')]
        except:
            return []

    @classmethod
    def _safe_name(cls, name):
        if not isinstance(name, str) or not name:
            return None
        name = name.replace('\\', '/').split('/')[-1]
        if name in ('', '.', '..'):
            return None
        if not name.endswith('.pwos'):
            name += '.pwos'
        return name

    @classmethod
    def get(cls, name):
        name = cls._safe_name(name)
        if not name:
            return ''
        return Store.read(f'{cls._dir}/{name}', '')

    @classmethod
    def create(cls, name, content):
        name = cls._safe_name(name)
        if not name:
            return False
        cls._ensure()
        return Store.write(f'{cls._dir}/{name}', content)

    @classmethod
    def delete(cls, name):
        name = cls._safe_name(name)
        if not name:
            return False
        return Store.delete(f'{cls._dir}/{name}')

    @classmethod
    def parse_script(cls, script_content):
        """解析脚本，提取 #main 块"""
        lines = script_content.split('\n')
        blocks = []
        i = 0

        while i < len(lines):
            line = lines[i].strip()
            if line.startswith('#main'):
                parts = line.split()
                block_id = parts[1] if len(parts) > 1 else '0'
                if ':' in block_id:
                    block_id = block_id.rstrip(':')
                code = []
                i += 1
                while i < len(lines) and not lines[i].strip().startswith(f'#main {block_id} stop'):
                    if lines[i].strip() and not lines[i].strip().startswith('#'):
                        code.append(lines[i])
                    i += 1
                blocks.append((block_id, code))
            i += 1

        return blocks

    @classmethod
    def run(cls, name, block_id='0'):
        """运行脚本"""
        if not name.endswith('.pwos'):
            name += '.pwos'
        content = cls.get(name)
        if not content:
            print(f'{LANG.t("file_not_found")}: {name}')
            return False

        blocks = cls.parse_script(content)

        # 内置函数
        builtins = {
            'print': print,
            'input': input,
            'time': time.time,
            'sleep': time.sleep,
            'delay': lambda ms: time.sleep(ms / 1000),
            'len': len,
            'str': str,
            'int': int,
            'float': float,
            'bool': bool,
            'list': list,
            'dict': dict,
            'range': range,
            'read_file': lambda f: Store.read(f, ''),
            'write_file': Store.write,
            'file_exists': Store.exists,
        }

        for bid, code in blocks:
            if bid == block_id:
                code_str = '\n'.join(code)
                
                # ⚠️ 关键修复：不要用 **builtins，手动构建环境字典
                env = {}
                # 复制内置函数
                env.update(builtins)
                # 添加其他运行环境
                env['__name__'] = '__main__'
                try:
                    env['machine'] = __import__('machine')
                except ImportError:
                    env['machine'] = type('_MachineMock', (), {})()
                env['Pin'] = Pin
                env['ADC'] = ADC
                env['PWM'] = PWM
                env['I2C'] = I2C
                env['SPI'] = SPI
                env['gc'] = gc
                env['os'] = os
                env['json'] = json
                env['time'] = time
                
                try:
                    exec(code_str, env)
                    return True
                except Exception as e:
                    print(f'{LANG.t("error")}: {e}')
                    return False

        print(f'未找到 #main {block_id} 块')
        return False

# ============================================================
# 远程控制 - 完整版功能
# ============================================================
class Remote:
    """远程控制 - UDP服务"""
    _running = False
    _sock = None
    _port = 12345
    _handlers = {}

    @classmethod
    def start(cls, port=12345):
        if cls._running:
            return True

        if not WiFi.is_connected():
            return False

        try:
            import socket
            cls._sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            cls._sock.bind(('0.0.0.0', port))
            try:
                cls._sock.settimeout(0.1)
            except:
                pass
            cls._port = port
            cls._running = True
            return True
        except:
            return False

    @classmethod
    def stop(cls):
        cls._running = False
        if cls._sock:
            try:
                cls._sock.close()
            except:
                pass
            cls._sock = None

    @classmethod
    def is_running(cls):
        return cls._running

    @classmethod
    def register(cls, cmd, handler):
        cls._handlers[cmd] = handler

    @classmethod
    def process(cls):
        if not cls._running or not cls._sock:
            return False

        try:
            data, addr = cls._sock.recvfrom(512)
            msg = data.decode().strip().split()
            if not msg:
                return False

            cmd, args = msg[0].lower(), msg[1:]

            # 内置命令
            if cmd == 'ping':
                try:
                    cls._sock.sendto(b'pong', addr)
                except:
                    pass
                return True
            elif cmd == 'status':
                status = {
                    'connected': WiFi.is_connected(),
                    'ip': WiFi.get_ip(),
                    'uptime': int(time.time()),
                    'running': cls._running,
                    'handlers': list(cls._handlers.keys())
                }
                try:
                    cls._sock.sendto(json.dumps(status).encode(), addr)
                except:
                    pass
                return True

            # 自定义命令
            if cmd in cls._handlers:
                try:
                    r = cls._handlers[cmd](*args)
                    try:
                        cls._sock.sendto(str(r).encode(), addr)
                    except:
                        pass
                except:
                    pass
                return True

            return True
        except:
            return False


# ============================================================
# 系统核心 - 完整版功能
# ============================================================
class System:
    """PWOSE 系统核心类"""
    _instance = None
    _initialized = False
    _uptime = 0
    _last_gc = 0
    _gc_interval = 60

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        if not self._initialized:
            self._init()

    def _init(self):
        self.hardware = HW.detect()
        self._load_config()
        self._gc()
        self._initialized = True
        print("[PWOSE] 系统初始化完成")

    def _load_config(self):
        default_config = {
            'system_name': 'PWOS-E',
            'version': '2.0.0',
            'gc_interval': 60,
            'log_level': 'info',
            'timezone_offset': 0,
        }
        loaded = Store.read('system_config.json', {})
        if isinstance(loaded, dict):
            self.config = {}
            self.config.update(default_config)
            self.config.update(loaded)
        else:
            self.config = default_config
        self._gc_interval = self.config.get('gc_interval', 60)

    def _gc(self):
        try:
            gc.collect()
            self._last_gc = time.time()
        except:
            pass

    def update(self):
        self._uptime += 0.1
        if time.time() - self._last_gc > self._gc_interval:
            self._gc()

    def get_status(self):
        hw = HW.get_summary()
        flash = Store.flash_info()
        wifi = WiFi.get_status()

        return {
            'system_name': self.config.get('system_name', 'PWOS-E'),
            'version': self.config.get('version', '2.0.0'),
            'uptime_seconds': self._uptime,
            'uptime_formatted': self._format_uptime(),
            'hardware': hw,
            'flash': flash,
            'network': wifi,
            'temperature': hw.get('temp', 0)
        }

    def _format_uptime(self):
        seconds = int(self._uptime)
        days = seconds // 86400
        hours = (seconds % 86400) // 3600
        minutes = (seconds % 3600) // 60
        secs = seconds % 60

        if days > 0:
            return f"{days}d {hours}h {minutes}m {secs}s"
        elif hours > 0:
            return f"{hours}h {minutes}m {secs}s"
        elif minutes > 0:
            return f"{minutes}m {secs}s"
        else:
            return f"{secs}s"

    def restart(self):
        print("系统重启...")
        try:
            import machine
            machine.reset()
        except:
            sys.exit()


# ============================================================
# UI 辅助
# ============================================================
def header(t):
    print('\n' + '=' * 50 + f'\n  {t}\n' + '=' * 50)


def status(l, v, ok=True):
    print(f'{"✅" if ok else "❌"} {l}: {v}')


def inp_i(p, d=0):
    try:
        v = input(f'{p}: ').strip()
        return int(v) if v else d
    except:
        return d


def inp_s(p, d=''):
    v = input(f'{p}: ').strip()
    return v if v else d


def confirm(p):
    return input(f'{p} (y/n): ').strip().lower() in ['y', 'yes']


def wait():
    input(f'\n{LANG.t("enter")}')


# ============================================================
# 应用菜单 - 完整版
# ============================================================
class App:
    @staticmethod
    def main():
        system = System()
        while True:
            hw = HW.get_summary()
            header(LANG.t('main'))
            status(LANG.t('platform'), hw['platform'], True)
            status(LANG.t('chip'), hw['chip'], True)
            status(LANG.t('ram'), f"{hw.get('free_ram', hw['ram'])}/{hw['ram']} KB", True)
            c = WiFi.is_connected()
            status(LANG.t('wifi'), LANG.t('conn') if c else LANG.t('disconn'), c)
            print('-' * 50)
            items = ['user', 'wifi_m', 'sensor', 'remote', 'status', 'script', 'lang', 'restart', 'exit']
            for i, k in enumerate(items, 1):
                print(f'  {i}. {LANG.t(k)}')
            print('=' * 50)
            ch = input(f'{LANG.t("yes")}: ').strip()

            if ch == '1':
                App.user_menu()
            elif ch == '2':
                App.wifi_menu()
            elif ch == '3':
                App.sensor_menu()
            elif ch == '4':
                App.remote_menu()
            elif ch == '5':
                App.status_menu()
            elif ch == '6':
                App.script_menu()
            elif ch == '7':
                lang = LANG.toggle()
                print(f'Language: {"English" if lang == "en" else "中文"}')
                wait()
            elif ch == '8':
                if confirm(LANG.t('restart')):
                    system.restart()
            elif ch == '9':
                return
            else:
                print(LANG.t('invalid'))
                wait()

    @staticmethod
    def user_menu():
        while True:
            header(LANG.t('user'))
            u = User.get_current_user()
            status(LANG.t('current'), u or LANG.t('disconn'), u is not None)
            print('-' * 40)
            items = ['register', 'login', 'logout', 'user_list', 'chg_pwd', 'del_user', 'back']
            for i, k in enumerate(items, 1):
                print(f'  {i}. {LANG.t(k)}')
            print('=' * 40)
            ch = input(f'{LANG.t("yes")}: ').strip()

            if ch == '1':
                n = inp_s(LANG.t('username'))
                p = inp_s(LANG.t('password'))
                ok, m = User.create_user(n, p)
                status('', LANG.t('ok') if ok else LANG.t('fail'), ok)
                print(f'  {m}')
                wait()
            elif ch == '2':
                n = inp_s(LANG.t('username'))
                p = inp_s(LANG.t('password'))
                ok, m = User.login(n, p)
                status('', LANG.t('ok') if ok else LANG.t('fail'), ok)
                print(f'  {m}')
                wait()
            elif ch == '3':
                User.logout()
                print(f'✅ {LANG.t("logout")}')
                wait()
            elif ch == '4':
                users = User.list_users()
                print(f'{LANG.t("user_list")} ({len(users)}):')
                for u in users:
                    print(f'  - {u}')
                wait()
            elif ch == '5':
                n = inp_s(LANG.t('username'))
                o = inp_s('Old password')
                ne = inp_s('New password')
                ok, m = User.change_password(n, o, ne)
                status('', LANG.t('ok') if ok else LANG.t('fail'), ok)
                print(f'  {m}')
                wait()
            elif ch == '6':
                n = inp_s(LANG.t('username'))
                if confirm(f'Delete {n}?'):
                    ok, m = User.delete_user(n)
                    status('', LANG.t('ok') if ok else LANG.t('fail'), ok)
                    print(f'  {m}')
                wait()
            elif ch == '7':
                break
            else:
                print(LANG.t('invalid'))
                wait()

    @staticmethod
    def wifi_menu():
        while True:
            header(LANG.t('wifi_m'))
            s = WiFi.get_status()
            status(LANG.t('conn'), LANG.t('conn') if s['connected'] else LANG.t('disconn'), s['connected'])
            if s['connected']:
                print(f'  {LANG.t("ip")}: {s["ip"]}')
                print(f'  {LANG.t("signal")}: {s["strength"]}%')
            print(f'  {LANG.t("auto")}: {"✅" if s["auto_connect"] else "❌"}')
            print(f'  {LANG.t("saved")}: {s["saved_networks"]}')
            print('-' * 40)
            items = ['scan', 'connect', 'disconnect', 'saved', 'auto', 'remove_network', 'back']
            for i, k in enumerate(items, 1):
                print(f'  {i}. {LANG.t(k)}')
            print('=' * 40)
            ch = input(f'{LANG.t("yes")}: ').strip()

            if ch == '1':
                print(LANG.t('wait'))
                nets = WiFi.scan()
                print(f'Found {len(nets)}:')
                for n in nets[:15]:
                    bar = '█' * (n['strength'] // 10) + '░' * (10 - n['strength'] // 10)
                    print(f'  {n["ssid"][:25]:<25} {bar} {n["strength"]}%')
                wait()
            elif ch == '2':
                s_ssid = inp_s(LANG.t('ssid'))
                p = inp_s(LANG.t('password'))
                print(LANG.t('wait'))
                ok, m = WiFi.connect(s_ssid, p)
                status('', LANG.t('ok') if ok else LANG.t('fail'), ok)
                print(f'  {m}')
                wait()
            elif ch == '3':
                WiFi.disconnect()
                print(f'✅ {LANG.t("disconnect")}')
                wait()
            elif ch == '4':
                nets = WiFi.get_saved_networks()
                print(f'{LANG.t("saved")} ({len(nets)}):')
                for n in nets:
                    print(f'  - {n.get("ssid", "")}')
                wait()
            elif ch == '5':
                cur = s['auto_connect']
                WiFi.set_auto(not cur)
                print(f'✅ {LANG.t("auto_on") if not cur else LANG.t("auto_off")}')
                wait()
            elif ch == '6':
                ssid = inp_s(LANG.t('ssid'))
                if ssid and confirm(f'Delete {ssid}?'):
                    if WiFi.remove_network(ssid):
                        print(f'✅ {LANG.t("removed_ok")}')
                    else:
                        print(f'❌ {LANG.t("fail")}')
                wait()
            elif ch == '7':
                break
            else:
                print(LANG.t('invalid'))
                wait()

    @staticmethod
    def sensor_menu():
        while True:
            header(LANG.t('sensor'))
            s = Logger.get_status()
            status('', LANG.t('log_running') if s['enabled'] else LANG.t('log_stopped'), s['enabled'])
            print(f'  {LANG.t("interval")}: {s["interval"]}s')
            print(f'  {LANG.t("log_count")}: {s["log_count"]}')
            print('-' * 40)
            items = ['start_log', 'stop_log', 'read_now', 'view_log', 'clear_log', 'set_int', 'back']
            for i, k in enumerate(items, 1):
                print(f'  {i}. {LANG.t(k)}')
            print('=' * 40)
            ch = input(f'{LANG.t("yes")}: ').strip()

            if ch == '1':
                iv = inp_i(LANG.t('interval'), 60)
                ok = Logger.start(iv)
                print(f'✅ {LANG.t("start_log")}' if ok else f'❌ {LANG.t("fail")}')
                wait()
            elif ch == '2':
                ok = Logger.stop()
                print(f'✅ {LANG.t("stop_log")}' if ok else f'❌ {LANG.t("fail")}')
                wait()
            elif ch == '3':
                data = Logger.read_sensors()
                print(f'{LANG.t("temp_c")}: {data.get("temperature", 0):.1f}')
                print(f'{LANG.t("humidity")}: {data.get("humidity", 0):.1f}%')
                print(f'{LANG.t("pressure")}: {data.get("pressure", 0):.1f}hPa')
                print(f'{LANG.t("light")}: {data.get("light", 0)}lux')
                wait()
            elif ch == '4':
                log = Logger.get_log(20)
                print(f'Recent {len(log)}:')
                for e in log:
                    t = e.get('temperature', 'N/A')
                    if isinstance(t, float):
                        t = f'{t:.1f}°C'
                    ts = e.get('timestamp', '')
                    if isinstance(ts, float):
                        ts = f'{int(ts)}'
                    print(f'  {ts}: {t}')
                wait()
            elif ch == '5':
                if confirm(LANG.t('clear_log')):
                    ok = Logger.clear()
                    print(f'✅ {LANG.t("clear_log")}' if ok else f'❌ {LANG.t("fail")}')
                wait()
            elif ch == '6':
                iv = inp_i(LANG.t('interval'), 60)
                if iv > 0:
                    config = Logger._load()
                    config['interval'] = iv
                    Logger._save()
                    print(f'✅ {LANG.t("set_int")}: {iv}s')
                wait()
            elif ch == '7':
                break
            else:
                print(LANG.t('invalid'))
                wait()

    @staticmethod
    def remote_menu():
        while True:
            header(LANG.t('remote'))
            r = Remote.is_running()
            status(LANG.t('svc_running') if r else LANG.t('svc_stopped'), f'Port: {Remote._port}', r)
            c = WiFi.is_connected()
            status(LANG.t('wifi'), LANG.t('conn') if c else LANG.t('disconn'), c)
            print('-' * 40)
            items = ['start_svc', 'stop_svc', 'reg_cmd', 'test_conn', 'back']
            for i, k in enumerate(items, 1):
                print(f'  {i}. {LANG.t(k)}')
            print('=' * 40)
            ch = input(f'{LANG.t("yes")}: ').strip()

            if ch == '1':
                p = inp_i(LANG.t('port'), 12345)
                ok = Remote.start(p)
                print(f'✅ {LANG.t("svc_running")}' if ok else f'❌ {LANG.t("fail")}: {LANG.t("need_wifi")}')
                wait()
            elif ch == '2':
                Remote.stop()
                print(f'✅ {LANG.t("svc_stopped")}')
                wait()
            elif ch == '3':
                cmd = inp_s(LANG.t('reg_cmd'))
                if cmd:
                    Remote.register(cmd, lambda *a: f'OK: {cmd}')
                    print(f'✅ {LANG.t("reg_cmd")}: {cmd}')
                else:
                    print(f'❌ {LANG.t("fail")}')
                wait()
            elif ch == '4':
                ip = WiFi.get_ip()
                if ip:
                    print(f'{LANG.t("ip")}: {ip}')
                    print(f'{LANG.t("port")}: {Remote._port}')
                    print('Test: echo "ping" | nc -u -w1', ip, Remote._port)
                else:
                    print(f'❌ {LANG.t("need_wifi")}')
                wait()
            elif ch == '5':
                break
            else:
                print(LANG.t('invalid'))
                wait()

    @staticmethod
    def status_menu():
        header(LANG.t('status'))
        system = System()
        status = system.get_status()

        hw = status['hardware']
        flash = status['flash']
        net = status['network']

        print(f'{LANG.t("platform")}: {hw["platform"]}')
        print(f'{LANG.t("chip")}: {hw["chip"]}')
        print(f'{LANG.t("cpu_freq")}: {hw["freq"]} MHz')
        print(f'{LANG.t("total_ram")}: {hw["ram"]} KB')
        print(f'{LANG.t("free_ram")}: {hw.get("free_ram", hw["ram"])} KB')
        print(f'{LANG.t("flash_total")}: {flash["total"]} KB')
        print(f'{LANG.t("flash_free")}: {flash["free"]} KB')
        print(f'{LANG.t("temp")}: {hw["temp"]:.1f}°C')
        print(f'{LANG.t("board_id")}: {hw["board_id"]}')
        print(f'{LANG.t("wifi")}: {LANG.t("conn") if net["connected"] else LANG.t("disconn")}')
        if net['connected']:
            print(f'  {LANG.t("ip")}: {net["ip"]}')
            print(f'  {LANG.t("signal")}: {net["strength"]}%')
        print(f'{LANG.t("uptime")}: {status["uptime_formatted"]}')
        print(f'{LANG.t("version")}: {status["version"]}')
        wait()

    @staticmethod
    def script_menu():
        while True:
            header(LANG.t('script'))
            scripts = Script.list()
            print(f'{LANG.t("script")}: {len(scripts)}')
            print('-' * 40)
            items = ['script_list', 'run_script', 'create_script', 'view_script', 'del_script', 'back']
            for i, k in enumerate(items, 1):
                print(f'  {i}. {LANG.t(k)}')
            print('=' * 40)
            ch = input(f'{LANG.t("yes")}: ').strip()

            if ch == '1':
                scripts = Script.list()
                print(f'{LANG.t("script")} ({len(scripts)}):')
                for s in scripts:
                    print(f'  - {s}')
                wait()
            elif ch == '2':
                scripts = Script.list()
                if not scripts:
                    print(LANG.t('no_scripts'))
                    wait()
                    continue
                for i, s in enumerate(scripts, 1):
                    print(f'  {i}. {s}')
                idx = inp_i('Select', 0) - 1
                if 0 <= idx < len(scripts):
                    block = input('Block ID (default: 0): ').strip() or '0'
                    Script.run(scripts[idx], block)
                wait()
            elif ch == '3':
                name = inp_s(LANG.t('script_name'))
                if name:
                    print(f'{LANG.t("script_content")} (empty line to finish):')
                    lines = []
                    while True:
                        line = input()
                        if not line and not lines:
                            continue
                        if not line:
                            break
                        lines.append(line)
                    if lines:
                        ok = Script.create(name, '\n'.join(lines))
                        print(f'✅ {LANG.t("script_created")}' if ok else f'❌ {LANG.t("fail")}')
                wait()
            elif ch == '4':
                scripts = Script.list()
                if not scripts:
                    print(LANG.t('no_scripts'))
                    wait()
                    continue
                for i, s in enumerate(scripts, 1):
                    print(f'  {i}. {s}')
                idx = inp_i('Select', 0) - 1
                if 0 <= idx < len(scripts):
                    c = Script.get(scripts[idx])
                    print(f'\n--- {scripts[idx]} ---\n{c[:1000]}')
                    if len(c) > 1000:
                        print('... (truncated)')
                wait()
            elif ch == '5':
                scripts = Script.list()
                if not scripts:
                    print(LANG.t('no_scripts'))
                    wait()
                    continue
                for i, s in enumerate(scripts, 1):
                    print(f'  {i}. {s}')
                idx = inp_i('Select', 0) - 1
                if 0 <= idx < len(scripts) and confirm(f'Delete {scripts[idx]}?'):
                    ok = Script.delete(scripts[idx])
                    print(f'✅ {LANG.t("script_deleted")}' if ok else f'❌ {LANG.t("fail")}')
                wait()
            elif ch == '6':
                break
            else:
                print(LANG.t('invalid'))
                wait()


# ============================================================
# 启动
# ============================================================
def auto_start():
    try:
        WiFi.auto_connect()
        if Logger.is_running():
            Logger.read()
    except:
        pass


def main():
    LANG.load()
    hw = HW.get_summary()
    print('\n' + '=' * 50)
    print(f'  {LANG.t("name")} {LANG.t("ver")}')
    print('=' * 50)
    print(f'{LANG.t("platform")}: {hw["platform"]}')
    print(f'{LANG.t("chip")}: {hw["chip"]}')
    print(f'{LANG.t("ram")}: {hw["ram"]} KB')
    print(f'{LANG.t("wifi")}: {"✅" if hw["wifi"] else "❌"}')
    print('=' * 50)

    auto_start()
    App.main()
    print('\nSystem stopped')


if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        print('\nInterrupted')
    except Exception as e:
        print(f'Error: {e}')
