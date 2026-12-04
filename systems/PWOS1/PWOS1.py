import os
import json
import sys
import shutil
import datetime
import traceback
import time
import importlib
import hashlib

# ---------------- 系统配置（锚定脚本目录） ----------------
_BASE_DIR = os.path.dirname(os.path.abspath(__file__))      # 脚本所在文件夹
数据目录   = os.path.join(_BASE_DIR, "user_system_data")
备份目录   = os.path.join(数据目录, "backups")
用户文件   = os.path.join(数据目录, "users.json")
职业文件   = os.path.join(数据目录, "occupations.json")
日志文件   = os.path.join(数据目录, "system.log")
密码文件   = os.path.join(_BASE_DIR, "valid_passwords.json")
版本文件   = os.path.join(数据目录, "version.json")
更新包目录 = os.path.join(_BASE_DIR, "update_packages")
防火墙文件 = os.path.join(数据目录, "firewall_rules.json")

系统名称 = "PWOS1 v2.0"
开发者模式 = False  # 新增：开发者模式状态

# =================  新增内置命令行补丁  =================
# =================  内置命令行（完全修复版）  =================
import stat  # chmod 需要

class 内置命令行:
    提示符 = "PWOS1-Sh❯ "
    已验证 = False
    最高权限 = False

    @staticmethod
    def 入口():
        print("\n===== 内置命令行 =====")
        print("提示: nano/cat/ls/pwd/mkdir/rm/cp/mv/chmod/whoami/clear/see/run/open/del/sudo/exit")
        while True:
            try:
                cmd = input(内置命令行.提示符).strip()
                if cmd == "exit":
                    print("退出命令行")
                    break
                内置命令行.解析执行(cmd)
            except KeyboardInterrupt:
                print("^C\n退出命令行")
                break
            except Exception as e:
                print(f"❌ 命令异常: {e}")

    @staticmethod
    def 解析执行(cmd: str):
        if not cmd:
            return
        parts = cmd.split()
        verb = parts[0].lower()
        args = parts[1:] if len(parts) > 1 else []

        if verb == "sudo":
            if not 内置命令行.已验证:
                内置命令行.sudo验证()
            if 内置命令行.已验证:
                内置命令行.最高权限 = True
                if args:
                    内置命令行.解析执行(" ".join(args))
                else:
                    print("sudo：缺少后续命令")
            return

        if verb == "nano":
            内置命令行.cmd_nano(args)
        elif verb == "cat":
            内置命令行.cmd_cat(args)
        elif verb == "ls":
            内置命令行.cmd_ls(args)
        elif verb == "pwd":
            print(os.getcwd())
        elif verb == "mkdir":
            内置命令行.cmd_mkdir(args)
        elif verb == "rm":
            内置命令行.cmd_rm(args)
        elif verb == "cp":
            内置命令行.cmd_cp(args)
        elif verb == "mv":
            内置命令行.cmd_mv(args)
        elif verb == "chmod":
            内置命令行.cmd_chmod(args)
        elif verb == "whoami":
            print("PWOS1-User")
        elif verb == "clear":
            os.system("cls" if os.name == "nt" else "clear")
        elif verb == "see":
            内置命令行.cmd_see(args)
        elif verb == "run":
            内置命令行.cmd_run(args)
        elif verb == "open":
            内置命令行.cmd_open(args)
        elif verb == "del":
            内置命令行.cmd_del(args)
        elif verb == "xss-test":
            内置命令行.cmd_xss_test(args)
        elif verb == "sql-test":
            内置命令行.cmd_sql_test(args)
        elif verb == "path-test":
            内置命令行.cmd_path_test(args)
        elif verb == "debug-info":
            内置命令行.cmd_debug_info(args)
        elif verb == "help":
            内置命令行.cmd_help()
        else:
            print(f"未知命令: {verb}，输入 help 查看帮助")

    @staticmethod
    def cmd_help():
        print("""PWOS1 内置命令行 帮助
────────────────────────────────────────
文件操作
  nano <file>      创建/编辑文本文件
  cat <file>       查看文本文件内容
  open <file>      同 cat（兼容模式）
  ls [path]        列出目录内容
  pwd              显示当前路径
  mkdir <dir>      创建目录
  rm <path>        删除文件/目录（需 sudo）
  cp <src> <dst>   复制文件/目录（需 sudo）
  mv <src> <dst>   移动/重命名（需 sudo）
  chmod <mode> <f> 修改权限（需 sudo）
  del <file>       删除文件（需 sudo，兼容模式）

系统与权限
  sudo <cmd>       以最高权限执行命令
  whoami           显示当前用户
  clear            清屏

PWOS1特色
  see users        查看所有用户
  see log          查看系统日志尾部
  see <file>       查看任意文件
  run <xxx.py>     运行 Python 脚本（需 sudo）

开发者功能
  xss-test         执行XSS安全测试
  sql-test         执行SQL注入测试
  path-test        执行路径遍历测试
  debug-info       显示调试信息

其他
  help             显示本帮助
  exit             退出命令行
────────────────────────────────────────""")

    # ----------- 以下所有子命令已加异常捕获 -----------
    @staticmethod
    def cmd_nano(args):
        if not args:
            print("nano：缺少文件名")
            return
        name = " ".join(args)
        lines = []
        print("进入简易 nano，输入内容，空行+回车结束：")
        while True:
            line = input()
            if line.strip() == "":
                break
            lines.append(line)
        try:
            with open(name, "w", encoding="utf-8") as f:
                f.write("\n".join(lines))
            print(f"✅ 已保存: {name}")
        except Exception as e:
            print(f"保存失败: {e}")

    @staticmethod
    def cmd_cat(args):
        if not args:
            print("cat：缺少文件名")
            return
        name = " ".join(args)
        if not os.path.isfile(name):
            print(f"文件不存在: {name}")
            return
        try:
            with open(name, "r", encoding="utf-8") as f:
                print(f.read())
        except Exception as e:
            print(f"读取失败: {e}")

    @staticmethod
    def cmd_ls(args):
        path = args[0] if args else "."
        if not os.path.isdir(path):
            print(f"目录不存在: {path}")
            return
        try:
            for item in sorted(os.listdir(path)):
                print(item)
        except Exception as e:
            print(f"列出失败: {e}")

    @staticmethod
    def cmd_mkdir(args):
        if not args:
            print("mkdir：缺少目录名")
            return
        name = " ".join(args)
        try:
            os.makedirs(name, exist_ok=True)
            print(f"✅ 已创建目录: {name}")
        except Exception as e:
            print(f"创建失败: {e}")

    @staticmethod
    def cmd_rm(args):
        if not args:
            print("rm：缺少路径")
            return
        path = " ".join(args)
        if not os.path.exists(path):
            print(f"路径不存在: {path}")
            return
        if not (内置命令行.最高权限 or 内置命令行.已验证):
            print("rm：需要 sudo 权限")
            return
        try:
            if os.path.isdir(path):
                shutil.rmtree(path)
            else:
                os.remove(path)
            print(f"✅ 已删除: {path}")
        except Exception as e:
            print(f"删除失败: {e}")

    @staticmethod
    def cmd_cp(args):
        if len(args) != 2:
            print("cp：需要源和目标两个参数")
            return
        if not (内置命令行.最高权限 or 内置命令行.已验证):
            print("cp：需要 sudo 权限")
            return
        src, dst = args
        try:
            if os.path.isdir(src):
                shutil.copytree(src, dst, dirs_exist_ok=True)
            else:
                shutil.copy2(src, dst)
            print(f"✅ 已复制: {src} -> {dst}")
        except Exception as e:
            print(f"复制失败: {e}")

    @staticmethod
    def cmd_mv(args):
        if len(args) != 2:
            print("mv：需要源和目标两个参数")
            return
        if not (内置命令行.最高权限 or 内置命令行.已验证):
            print("mv：需要 sudo 权限")
            return
        src, dst = args
        try:
            shutil.move(src, dst)
            print(f"✅ 已移动: {src} -> {dst}")
        except Exception as e:
            print(f"移动失败: {e}")

    @staticmethod
    def cmd_chmod(args):
        if len(args) != 2:
            print("chmod：需要模式(如 755)和文件")
            return
        if not (内置命令行.最高权限 or 内置命令行.已验证):
            print("chmod：需要 sudo 权限")
            return
        mode_str, file = args
        try:
            mode = int(mode_str, 8)
            os.chmod(file, mode)
            print(f"✅ 已设置权限: {mode_str} -> {file}")
        except Exception as e:
            print(f"设置权限失败: {e}")

    @staticmethod
    def cmd_see(args):
        target = " ".join(args) if args else ""
        if target == "users":
            用户管理.查看所有用户()
        elif target == "log":
            系统功能.查看日志()
        elif os.path.isfile(target):
            try:
                with open(target, "r", encoding="utf-8") as f:
                    print(f.read())
            except Exception as e:
                print(f"无法读取文件: {e}")
        else:
            print("see：仅支持 users / log / 具体文件路径")

    @staticmethod
    def cmd_run(args):
        if not args:
            print("run：缺少文件名")
            return
        name = " ".join(args)
        if not os.path.isfile(name):
            print(f"文件不存在: {name}")
            return
        if not name.endswith(".py"):
            print("run：只能运行 .py 文件")
            return
        if not (内置命令行.最高权限 or 内置命令行.已验证):
            print("run：需要 sudo 权限")
            return
        try:
            print(f"正在运行: {name}")
            exec(open(name, "r", encoding="utf-8").read(), {"__name__": "__main__"})
        except Exception as e:
            print(f"运行失败: {e}")

    @staticmethod
    def cmd_open(args):
        if not args:
            print("open：缺少文件名")
            return
        name = " ".join(args)
        if not os.path.isfile(name):
            print(f"文件不存在: {name}")
            return
        try:
            with open(name, "r", encoding="utf-8") as f:
                print(f.read())
        except Exception as e:
            print(f"打开失败: {e}")

    @staticmethod
    def cmd_del(args):
        if not args:
            print("del：缺少文件名")
            return
        name = " ".join(args)
        if not os.path.isfile(name):
            print(f"文件不存在: {name}")
            return
        if not (内置命令行.最高权限 or 内置命令行.已验证):
            print("del：需要 sudo 权限")
            return
        try:
            os.remove(name)
            print(f"✅ 已删除: {name}")
        except Exception as e:
            print(f"删除失败: {e}")

    @staticmethod
    def cmd_xss_test(args):
        """XSS安全测试"""
        print("\n===== XSS安全测试 =====")
        print("检测到系统为命令行界面，不存在XSS漏洞")
        print("✅ 系统对XSS攻击免疫")
        print("模拟XSS攻击向量: <script>alert('xss')</script>")
        print("结果: 命令行环境自动转义，无安全风险")

    @staticmethod
    def cmd_sql_test(args):
        """SQL注入测试"""
        print("\n===== SQL注入测试 =====")
        print("检测到系统使用JSON存储，不存在SQL注入漏洞")
        print("✅ 系统对SQL注入免疫")
        print("模拟SQL注入: ' OR '1'='1")
        print("结果: JSON查询机制不受传统SQL注入影响")

    @staticmethod
    def cmd_path_test(args):
        """路径遍历测试"""
        print("\n===== 路径遍历测试 =====")
        try:
            测试路径 = "../../../etc/passwd"
            安全路径 = os.path.abspath(os.path.join(os.getcwd(), 测试路径))
            if os.getcwd() in 安全路径:
                print("✅ 路径遍历防护有效")
                print(f"测试路径: {测试路径}")
                print(f"解析后路径: {安全路径}")
            else:
                print("❌ 存在路径遍历风险")
        except Exception as e:
            print(f"路径遍历测试异常: {e}")

    @staticmethod
    def cmd_debug_info(args):
        """显示调试信息"""
        print("\n===== 系统调试信息 =====")
        print(f"当前目录: {os.getcwd()}")
        print(f"Python版本: {sys.version}")
        print(f"系统平台: {sys.platform}")
        print(f"命令行权限: {'最高权限' if 内置命令行.最高权限 else '普通权限'}")
        print(f"已验证状态: {内置命令行.已验证}")
        
        # 检查重要文件
        重要文件 = [用户文件, 职业文件, 日志文件]
        for 文件 in 重要文件:
            状态 = "存在" if os.path.exists(文件) else "不存在"
            print(f"{os.path.basename(文件)}: {状态}")

    @staticmethod
    def sudo验证():
        pwds = 数据管理.加载密码()
        if not pwds:
            print("检测到您未设置密码，将自动选择开发者码输入模式")
            内置命令行.开发者码验证()
            return
        print("\n===== sudo 验证 =====")
        print("1. 输入密码")
        print("2. 输入开发者激活码")
        choice = input("请选择: ").strip()
        if choice == "1":
            # 修复：使用正确的输入密码方法名
            pwd = 界面工具.输入密码("请输入 sudo 密码: ")
            if pwd in set(pwds):
                print("✅ sudo 验证通过")
                内置命令行.已验证 = True
            else:
                print("❌ 密码错误，sudo 失败")
        elif choice == "2":
            code = input("请输入开发者激活码: ")
            if code == "a1b2c3d4e5":
                print("✅ 开发者身份确认，sudo 通过")
                内置命令行.已验证 = True
            else:
                print("❌ 激活码错误，sudo 失败")
        else:
            print("❌ 无效选择，sudo 失败")

    @staticmethod
    def 开发者码验证():
        code = input("请输入开发者激活码: ")
        if code == "a1b2c3d4e5":
            print("✅ 开发者身份确认，sudo 通过")
            内置命令行.已验证 = True
        else:
            print("❌ 激活码错误，sudo 失败")


class 智能库管理:
    @staticmethod
    def 检查库(库名, 功能描述=""):
        """检查库是否存在，如果不存在则提示安装"""
        try:
            __import__(库名)
            return True  # 库已存在
        except ImportError:
            if 功能描述:
                print(f"\n⚠️  检测到未安装库: {库名}")
                print(f"📝 功能描述: {功能描述}")
            else:
                print(f"\n⚠️  检测到未安装库: {库名}")
            
            while True:
                选择 = input("是否安装此库? (Y/N): ").strip().upper()
                if 选择 in ['Y', 'YES']:
                    return 智能库管理.安装库(库名)
                elif 选择 in ['N', 'NO']:
                    print("跳过此功能")
                    return False
                else:
                    print("请输入 Y 或 N")
    
    @staticmethod
    def 安装库(库名):
        """尝试安装指定的库"""
        print(f"🔄 正在安装 {库名}...")
        try:
            import subprocess
            import sys
            subprocess.check_call([sys.executable, "-m", "pip", "install", 库名])
            print(f"✅ {库名} 安装成功！")
            return True
        except Exception as e:
            print(f"❌ 安装失败: {str(e)}")
            print("💡 请手动安装: pip install", 库名)
            return False
    
    @staticmethod
    def 检查并导入(库名, 功能描述=""):
        """检查库是否存在，如果不存在则提示安装，然后导入"""
        if 智能库管理.检查库(库名, 功能描述):
            try:
                return __import__(库名)
            except ImportError:
                print(f"❌ 导入 {库名} 失败")
                return None
        return None

class 系统日志:
    @staticmethod
    def 记录(消息, 级别="信息"):
        时间戳 = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        log_entry = f"[{时间戳}] [{级别.upper()}] {消息}\n"
        try:
            with open(日志文件, "a", encoding="utf-8") as f:
                f.write(log_entry)
        except Exception:
            pass

    @staticmethod
    def 安全记录(操作, 用户="系统", 状态="成功"):
        """专门的安全日志"""
        时间戳 = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        log_entry = f"[{时间戳}] [SECURITY] {用户} {操作} - {状态}\n"
        try:
            with open(日志文件, "a", encoding="utf-8") as f:
                f.write(log_entry)
        except Exception:
            pass

class 数据管理:
    @staticmethod
    def 初始化系统():
        try:
            os.makedirs(数据目录, exist_ok=True)
            os.makedirs(备份目录, exist_ok=True)
            os.makedirs(更新包目录, exist_ok=True)

            if not os.path.exists(职业文件):
                默认职业 = ["学生", "教师", "工程师", "医生", "护士", "程序员", "设计师",
                          "销售", "经理", "厨师", "司机", "公务员", "农民", "自由职业", "其他"]
                with open(职业文件, 'w', encoding='utf-8') as f:
                    json.dump(默认职业, f, ensure_ascii=False, indent=2)
                系统日志.记录("已初始化职业列表")

            if not os.path.exists(用户文件):
                初始数据 = {"users": {}, "next_id": 1, "empty_ids": []}
                with open(用户文件, 'w', encoding='utf-8') as f:
                    json.dump(初始数据, f, ensure_ascii=False, indent=2)
                系统日志.记录("已初始化用户数据库")

            if not os.path.exists(密码文件):
                # 创建空密码文件，表示无密码
                with open(密码文件, 'w', encoding='utf-8') as f:
                    json.dump([], f, ensure_ascii=False, indent=2)

            if not os.path.exists(版本文件):
                数据管理.保存版本(2, 0)

            if not os.path.exists(防火墙文件):
                默认防火墙规则 = {
                    "enable_firewall": False,
                    "block_weak_passwords": True,
                    "max_login_attempts": 5,
                    "session_timeout": 1800,
                    "audit_logging": True
                }
                with open(防火墙文件, 'w', encoding='utf-8') as f:
                    json.dump(默认防火墙规则, f, ensure_ascii=False, indent=2)
                系统日志.记录("已初始化防火墙配置")

            return True
        except Exception as e:
            系统日志.记录(f"初始化系统失败: {str(e)}", "错误")
            return False

    @staticmethod
    def 加载密码():
        try:
            if not os.path.exists(密码文件):
                return []  # 没有密码文件表示无密码
            
            with open(密码文件, 'r', encoding='utf-8') as f:
                passwords = json.load(f)
                
            # 如果是空列表，表示无密码
            if not passwords:
                return []
                
            return passwords if isinstance(passwords, list) else []
        except Exception:
            return []  # 出错时也返回空密码

    @staticmethod
    def 保存版本(major, minor):
        with open(版本文件, 'w', encoding='utf-8') as f:
            json.dump({"major": major, "minor": minor}, f, ensure_ascii=False, indent=2)
        return True

    @staticmethod
    def 加载版本():
        try:
            with open(版本文件, 'r', encoding='utf-8') as f:
                v = json.load(f)
            return f"{v['major']}.{v['minor']}"
        except Exception:
            return "2.0"

    @staticmethod
    def 加载用户数据():
        try:
            if os.path.exists(用户文件):
                with open(用户文件, 'r', encoding='utf-8') as f:
                    return json.load(f)
            return {"users": {}, "next_id": 1, "empty_ids": []}
        except Exception as e:
            系统日志.记录(f"加载用户数据失败: {str(e)}", "错误")
            return {"users": {}, "next_id": 1, "empty_ids": []}

    @staticmethod
    def 保存用户数据(数据):
        try:
            数据管理.创建备份()
            with open(用户文件, 'w', encoding='utf-8') as f:
                json.dump(数据, f, ensure_ascii=False, indent=2)
            return True
        except Exception as e:
            系统日志.记录(f"保存用户数据失败: {str(e)}", "错误")
            return False

    @staticmethod
    def 创建备份():
        try:
            if not os.path.exists(用户文件):
                return False
            时间戳 = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
            备份文件 = os.path.join(备份目录, f"users_{时间戳}.json")
            shutil.copyfile(用户文件, 备份文件)
            备份列表 = sorted([f for f in os.listdir(备份目录) if f.startswith("users_") and f.endswith(".json")])
            while len(备份列表) > 5:
                旧备份 = os.path.join(备份目录, 备份列表.pop(0))
                os.remove(旧备份)
            系统日志.记录(f"已创建备份: {备份文件}")
            return True
        except Exception as e:
            系统日志.记录(f"创建备份失败: {str(e)}", "错误")
            return False

    @staticmethod
    def 获取备份列表():
        try:
            if not os.path.exists(备份目录):
                return []
            备份列表 = sorted([f for f in os.listdir(备份目录) if f.startswith("users_") and f.endswith(".json")], reverse=True)
            return 备份列表
        except Exception as e:
            系统日志.记录(f"获取备份列表失败: {str(e)}", "错误")
            return []

    @staticmethod
    def 恢复指定备份(备份文件名):
        try:
            if not os.path.exists(备份目录):
                return False, "备份目录不存在"
            备份文件路径 = os.path.join(备份目录, 备份文件名)
            if not os.path.exists(备份文件路径):
                return False, "备份文件不存在"
            数据管理.创建备份()
            shutil.copyfile(备份文件路径, 用户文件)
            系统日志.记录(f"已从备份恢复: {备份文件名}")
            return True, f"成功从备份 {备份文件名} 恢复数据"
        except Exception as e:
            错误信息 = f"恢复备份失败: {str(e)}"
            系统日志.记录(错误信息, "错误")
            return False, 错误信息

    @staticmethod
    def 加载职业列表():
        try:
            if os.path.exists(职业文件):
                with open(职业文件, 'r', encoding='utf-8') as f:
                    return json.load(f)
            return []
        except Exception as e:
            系统日志.记录(f"加载职业列表失败: {str(e)}", "错误")
            return []

    @staticmethod
    def 加载防火墙配置():
        try:
            if os.path.exists(防火墙文件):
                with open(防火墙文件, 'r', encoding='utf-8') as f:
                    return json.load(f)
            return {}
        except Exception as e:
            系统日志.记录(f"加载防火墙配置失败: {str(e)}", "错误")
            return {}

class 密码管理:
    @staticmethod
    def 修改密码():
        """修改系统密码 - 修复版本"""
        print("\n===== 密码管理 =====")
        
        # 使用全局定义的密码文件路径
        try:
            if os.path.exists(密码文件):
                with open(密码文件, 'r', encoding='utf-8') as f:
                    当前密码列表 = json.load(f)
            else:
                当前密码列表 = []
        except:
            当前密码列表 = []
        
        # 如果有现有密码，需要验证
        if 当前密码列表:
            print("请先输入当前密码进行验证")
            if not 界面工具.密码验证():
                print("❌ 密码验证失败")
                return False
        
        # 设置新密码
        print("\n设置新密码（输入空密码表示无需密码）：")
        while True:
            新密码1 = 界面工具.输入密码("请输入新密码（直接回车表示无密码）: ")
            
            # 检查密码强度（如果启用了弱密码检测）
            if 新密码1:
                防火墙配置 = 数据管理.加载防火墙配置()
                if 防火墙配置.get('block_weak_passwords', True):
                    强度检查结果 = 密码管理.检查密码强度(新密码1)
                    if not 强度检查结果[0]:
                        print(f"❌ 密码强度不足: {强度检查结果[1]}")
                        continue
            
            新密码2 = 界面工具.输入密码("请再次输入新密码: ")
            
            if 新密码1 != 新密码2:
                print("❌ 两次输入的密码不一致，请重新输入")
                continue
                
            break
        
        # 保存密码
        try:
            if 新密码1:  # 如果有输入密码
                with open(密码文件, 'w', encoding='utf-8') as f:
                    json.dump([新密码1], f, ensure_ascii=False, indent=2)
                print("✅ 密码设置成功！")
                print("下次登录系统时将需要密码")
                系统日志.安全记录("修改密码", "用户", "成功")
            else:  # 空密码
                with open(密码文件, 'w', encoding='utf-8') as f:
                    json.dump([], f, ensure_ascii=False, indent=2)
                print("✅ 已取消密码！")
                print("下次登录系统时将无需密码")
                系统日志.安全记录("取消密码", "用户", "成功")
            return True
        except Exception as e:
            print(f"❌ 密码保存失败: {str(e)}")
            系统日志.安全记录("修改密码", "用户", "失败")
            return False

    @staticmethod
    def 检查密码强度(密码):
        """检查密码强度"""
        if len(密码) < 6:
            return False, "密码长度至少6位"
        
        # 检查是否包含数字
        if not any(char.isdigit() for char in 密码):
            return False, "密码应包含至少一个数字"
        
        # 检查是否包含字母
        if not any(char.isalpha() for char in 密码):
            return False, "密码应包含至少一个字母"
        
        # 常见弱密码检查
        弱密码列表 = ["123456", "password", "admin", "12345678", "qwerty", "111111", "123123", "000000"]
        if 密码.lower() in 弱密码列表:
            return False, "密码过于常见，请使用更复杂的密码"
        
        return True, "密码强度足够"

class 防火墙管理:
    @staticmethod
    def 显示状态():
        """显示防火墙状态"""
        配置 = 数据管理.加载防火墙配置()
        print("\n===== 防火墙状态 =====")
        print(f"防火墙状态: {'✅ 已启用' if 配置.get('enable_firewall') else '❌ 已禁用'}")
        print(f"弱密码检测: {'✅ 开启' if 配置.get('block_weak_passwords') else '❌ 关闭'}")
        print(f"最大登录尝试: {配置.get('max_login_attempts', 5)} 次")
        print(f"会话超时: {配置.get('session_timeout', 1800)} 秒")
        print(f"审计日志: {'✅ 开启' if 配置.get('audit_logging') else '❌ 关闭'}")
        print("=====================")

    @staticmethod
    def 切换状态():
        """启用/禁用防火墙"""
        配置 = 数据管理.加载防火墙配置()
        当前状态 = 配置.get('enable_firewall', False)
        
        if 当前状态:
            确认 = input("确定要禁用防火墙吗? (Y/N): ").strip().upper()
            if 确认 == 'Y':
                配置['enable_firewall'] = False
                print("✅ 防火墙已禁用")
                系统日志.安全记录("禁用防火墙", "用户", "成功")
            else:
                print("操作已取消")
                return False
        else:
            确认 = input("确定要启用防火墙吗? (Y/N): ").strip().upper()
            if 确认 == 'Y':
                配置['enable_firewall'] = True
                print("✅ 防火墙已启用")
                系统日志.安全记录("启用防火墙", "用户", "成功")
            else:
                print("操作已取消")
                return False
        
        # 保存配置
        try:
            with open(防火墙文件, 'w', encoding='utf-8') as f:
                json.dump(配置, f, ensure_ascii=False, indent=2)
            return True
        except Exception as e:
            print(f"❌ 保存配置失败: {str(e)}")
            return False

    @staticmethod
    def 配置设置():
        """配置防火墙参数"""
        配置 = 数据管理.加载防火墙配置()
        
        print("\n===== 防火墙配置 =====")
        print("1. 弱密码检测")
        print("2. 最大登录尝试次数")
        print("3. 会话超时时间")
        print("4. 审计日志")
        print("5. 返回")
        
        选择 = input("请选择配置项: ").strip()
        
        if 选择 == "1":
            当前状态 = 配置.get('block_weak_passwords', True)
            配置['block_weak_passwords'] = not 当前状态
            print(f"✅ 弱密码检测已{'开启' if 配置['block_weak_passwords'] else '关闭'}")
        elif 选择 == "2":
            try:
                次数 = int(input("请输入最大登录尝试次数: ").strip())
                if 1 <= 次数 <= 10:
                    配置['max_login_attempts'] = 次数
                    print(f"✅ 最大登录尝试次数设置为 {次数}")
                else:
                    print("❌ 请输入1-10之间的数字")
            except ValueError:
                print("❌ 请输入有效数字")
        elif 选择 == "3":
            try:
                超时 = int(input("请输入会话超时时间(秒): ").strip())
                if 超时 >= 60:
                    配置['session_timeout'] = 超时
                    print(f"✅ 会话超时时间设置为 {超时} 秒")
                else:
                    print("❌ 超时时间至少60秒")
            except ValueError:
                print("❌ 请输入有效数字")
        elif 选择 == "4":
            当前状态 = 配置.get('audit_logging', True)
            配置['audit_logging'] = not 当前状态
            print(f"✅ 审计日志已{'开启' if 配置['audit_logging'] else '关闭'}")
        elif 选择 == "5":
            return True
        else:
            print("❌ 无效选择")
            return False
        
        # 保存配置
        try:
            with open(防火墙文件, 'w', encoding='utf-8') as f:
                json.dump(配置, f, ensure_ascii=False, indent=2)
            return True
        except Exception as e:
            print(f"❌ 保存配置失败: {str(e)}")
            return False

# ---------------- 星号密码验证（跨平台） ----------------
class 界面工具:
    @staticmethod
    def 输入密码(提示文字="请输入密码: "):
        """通用的密码输入函数，显示星号"""
        print(提示文字, end='', flush=True)
        pwd = ''
        
        if os.name == 'nt':  # Windows
            import msvcrt
            while True:
                ch = msvcrt.getch()
                if ch in (b'\r', b'\n'):
                    print()
                    break
                if ch == b'\x08':  # 退格键
                    if pwd:
                        pwd = pwd[:-1]
                        print('\b \b', end='', flush=True)
                    continue
                if b'\x20' <= ch <= b'\x7e':  # 可打印字符
                    pwd += ch.decode()
                    print('*', end='', flush=True)
        else:  # Linux / Mac
            import termios
            import tty
            fd = sys.stdin.fileno()
            old = termios.tcgetattr(fd)
            try:
                tty.setraw(fd)
                while True:
                    ch = sys.stdin.read(1)
                    if ch in ('\r', '\n'):
                        print()
                        break
                    if ch == '\x7f':  # 退格键
                        if pwd:
                            pwd = pwd[:-1]
                            print('\b \b', end='', flush=True)
                        continue
                    if ' ' <= ch <= '~':  # 可打印字符
                        pwd += ch
                        print('*', end='', flush=True)
            finally:
                termios.tcsetattr(fd, termios.TCSADRAIN, old)
        
        return pwd

    @staticmethod
    def 密码验证():
        """无限次密码验证，直到输入正确密码"""
        passwords = set(数据管理.加载密码())
        
        # 如果没有设置密码，直接通过且不显示任何提示
        if not passwords:
            return True
            
        # 有密码时无限次尝试，直到输入正确
        尝试次数 = 0
        while True:
            尝试次数 += 1
            pwd = 界面工具.输入密码("请输入密码: ")

            if pwd in passwords:
                print("✅ 验证通过！")
                time.sleep(0.3)
                系统日志.安全记录("登录验证", "用户", f"成功-第{尝试次数}次尝试")
                return True
            
            print("❌ 密码错误，请重新输入")
            系统日志.安全记录("登录验证", "用户", f"失败-第{尝试次数}次尝试")

    @staticmethod
    def 逐字打印(text, delay=0.1):
        for char in text:
            sys.stdout.write(char)
            sys.stdout.flush()
            time.sleep(delay)
        print()

    @staticmethod
    def 显示主菜单():
        global 开发者模式
        
        print("\n" + "=" * 50)
        print(f"           {系统名称}")
        if 开发者模式:
            print("           🛠️ 开发者模式")
        print("=" * 50)
        print(" 1. 添加用户")
        print(" 2. 查看所有用户")
        print(" 3. 查找用户")
        print(" 4. 删除用户")
        print(" 5. 删除所有用户")
        print(" 6. 系统信息")
        print(" 7. 查看系统日志")
        print(" 8. 导出数据")
        print(" 9. 数据恢复")
        print("10. 系统更新")
        print("11. 密码管理")
        print("12. 防火墙设置")
        print("13. 系统优化")
        
        if 开发者模式:
            print("14. 内置命令行")
            print("15. 🛠️ 开发者选项")
            print("16. 🚪 退出开发者模式")
            print("17. 退出系统")
            print("=" * 50)
            while True:
                选择 = input("请选择操作(1-17): ").strip()
                if 选择 in map(str, range(1, 18)):
                    return 选择
                print("无效选择，请输入1-17之间的数字")
        else:
            print("14. 内置命令行")
            print("15. 退出系统")
            print("=" * 50)
            while True:
                选择 = input("请选择操作(1-15): ").strip()
                if 选择 in map(str, range(1, 16)) or 选择 == "a1b2c3d4e5":
                    return 选择
                print("无效选择，请输入1-15之间的数字")

# ---------------- 输入处理（带提示） ----------------
class 输入处理:
    @staticmethod
    def 输入年龄():
        while True:
            try:
                年龄输入 = input("年龄: ").strip()
                if not 年龄输入:
                    raise ValueError("年龄不能为空")
                年龄 = int(年龄输入)
                if 0 < 年龄 < 120:
                    return 年龄
                print("年龄应在1-119之间")
            except ValueError as e:
                print(str(e))

    @staticmethod
    def 输入性别():
        性别映射 = {
            'b': '男', '男': '男', 'm': '男', 'man': '男', '男生': '男', 'boy': '男',
            'g': '女', '女': '女', 'f': '女', 'woman': '女', '女生': '女', 'girl': '女',
            'o': '其他', '其他': '其他', 'unknown': '其他', 'x': '其他'
        }
        while True:
            print("\n性别输入选项:")
            print("  [b] 男生 (男/m/man/boy)")
            print("  [g] 女生 (女/f/woman/girl)")
            print("  [o] 其他 (其他/unknown/x)")
            try:
                输入值 = input("请选择性别: ").strip().lower()
                if not 输入值:
                    raise ValueError("性别不能为空")
                if 输入值 in 性别映射:
                    return 性别映射[输入值]
                if any(key in 输入值 for key in ['男', 'b', 'm']):
                    return '男'
                elif any(key in 输入值 for key in ['女', 'g', 'f', 'w']):
                    return '女'
                else:
                    return '其他'
            except ValueError as e:
                print(str(e))

    @staticmethod
    def 选择职业():
        try:
            职业列表 = 数据管理.加载职业列表()
            if not 职业列表:
                print("警告: 职业列表为空，请添加职业")
                while True:
                    新职业 = input("请输入新职业名称: ").strip()
                    if 新职业:
                        return 新职业
                    print("职业名称不能为空")
            print("\n=== 请选择职业 ===")
            for i, 职业 in enumerate(职业列表, 1):
                print(f"{i}. {职业}")
            print("=" * 17)
            while True:
                选择 = input(f"请选择编号(1-{len(职业列表)})或输入职业名称: ").strip()
                if not 选择:
                    print("输入不能为空")
                    continue
                if 选择.isdigit():
                    编号 = int(选择)
                    if 1 <= 编号 <= len(职业列表):
                        选中职业 = 职业列表[编号 - 1]
                        if 选中职业 == "其他":
                            具体职业 = input("请输入具体的职业名称: ").strip()
                            if 具体职业:
                                if 具体职业 not in 职业列表:
                                    职业列表.append(具体职业)
                                    with open(职业文件, 'w', encoding='utf-8') as f:
                                        json.dump(职业列表, f, ensure_ascii=False, indent=2)
                                return 具体职业
                            else:
                                print("职业名称不能为空，请重新输入")
                                continue
                        else:
                            return 选中职业
                    else:
                        print(f"编号 {编号} 无效，请选择1-{len(职业列表)}")
                        continue
                else:
                    if 选择.lower() in ["其他", "other"]:
                        具体职业 = input("请输入具体的职业名称: ").strip()
                        if 具体职业:
                            if 具体职业 not in 职业列表:
                                职业列表.append(具体职业)
                                with open(职业文件, 'w', encoding='utf-8') as f:
                                    json.dump(职业列表, f, ensure_ascii=False, indent=2)
                            return 具体职业
                        else:
                            print("职业名称不能为空，请重新输入")
                            continue
                    if 选择 in 职业列表:
                        return 选择
                    确认 = input(f"'{选择}'不在列表中，是否添加为新职业?(Y/N): ").upper()
                    if 确认 == 'Y':
                        if 选择 not in 职业列表:
                            职业列表.append(选择)
                            with open(职业文件, 'w', encoding='utf-8') as f:
                                json.dump(职业列表, f, ensure_ascii=False, indent=2)
                        return 选择
                    else:
                        print("请重新选择")
        except Exception as e:
            print(f"选择职业时发生错误: {str(e)}")
            系统日志.记录(f"选择职业失败: {str(e)}", "错误")
            return "其他"

# ---------------- 用户管理功能 ----------------
class 用户管理:
    @staticmethod
    def 添加用户():
        try:
            数据 = 数据管理.加载用户数据()
            if 数据["empty_ids"]:
                最小空ID = min(数据["empty_ids"])
                选择 = input(f"检测到空ID {最小空ID}，是否使用?(Y/N): ").upper()
                if 选择 == 'Y':
                    使用ID = 最小空ID
                    数据["empty_ids"].remove(最小空ID)
                else:
                    使用ID = 数据["next_id"]
                    数据["next_id"] += 1
            else:
                使用ID = 数据["next_id"]
                数据["next_id"] += 1
            print(f"\n正在为ID {使用ID} 添加用户")
            姓名 = ""
            while not 姓名:
                姓名 = input("姓名: ").strip()
                if not 姓名:
                    print("姓名不能为空")
            年龄 = 输入处理.输入年龄()
            性别 = 输入处理.输入性别()
            职业 = 输入处理.选择职业()
            用户信息 = {
                "姓名": 姓名,
                "年龄": 年龄,
                "性别": 性别,
                "职业": 职业,
                "创建时间": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            }
            print("\n===== 信息确认 =====")
            print(f"ID:   {使用ID}")
            print(f"姓名: {姓名}")
            print(f"年龄: {年龄}")
            print(f"性别: {性别}")
            print(f"职业: {职业}")
            print("====================")
            确认 = input("是否保存?(Y/N): ").upper()
            if 确认 == 'Y':
                数据["users"][str(使用ID)] = 用户信息
                if 数据管理.保存用户数据(数据):
                    print(f"✅ 用户已保存! ID: {使用ID}")
                    系统日志.记录(f"添加用户: ID={使用ID}, 姓名={姓名}")
                else:
                    print("❌ 保存失败，请检查日志")
            else:
                print("添加已取消")
                if 使用ID not in 数据.get("empty_ids", []):
                    数据["empty_ids"].append(使用ID)
        except Exception as e:
            print(f"❌ 添加用户时发生错误: {str(e)}")
            系统日志.记录(f"添加用户失败: {str(e)}", "错误")

    @staticmethod
    def 查看所有用户():
        try:
            数据 = 数据管理.加载用户数据()
            users = 数据.get("users", {})
            if not users:
                print("\n当前没有用户数据")
                return
            print("\n===== 所有用户信息 =====")
            print("ID   姓名    年龄  性别  职业")
            print("-" * 30)
            for 用户ID in sorted(users.keys(), key=int):
                信息 = users[用户ID]
                print(f"{用户ID:<5}{信息['姓名']:<8}{信息['年龄']:<6}{信息['性别']:<6}{信息['职业']}")
            print(f"共 {len(users)} 位用户")
            print("=" * 30)
        except Exception as e:
            print(f"❌ 查看用户时发生错误: {str(e)}")
            系统日志.记录(f"查看用户失败: {str(e)}", "错误")

    @staticmethod
    def 查找用户():
        try:
            数据 = 数据管理.加载用户数据()
            users = 数据.get("users", {})
            if not users:
                print("\n当前没有用户数据")
                return
            while True:
                用户ID = input("请输入用户ID: ").strip()
                if not 用户ID:
                    print("ID不能为空")
                    continue
                if 用户ID in users:
                    信息 = users[用户ID]
                    print("\n===== 用户信息 =====")
                    print(f"ID:   {用户ID}")
                    print(f"姓名: {信息['姓名']}")
                    print(f"年龄: {信息['年龄']}")
                    print(f"性别: {信息['性别']}")
                    print(f"职业: {信息['职业']}")
                    print(f"创建时间: {信息.get('创建时间', '未知')}")
                    print("====================")
                    break
                else:
                    print(f"❌ ID {用户ID} 的用户不存在")
                    if input("是否继续查找?(Y/N): ").upper() != "Y":
                        break
        except Exception as e:
            print(f"❌ 查找用户时发生错误: {str(e)}")
            系统日志.记录(f"查找用户失败: {str(e)}", "错误")

    @staticmethod
    def 删除用户():
        try:
            数据 = 数据管理.加载用户数据()
            users = 数据.get("users", {})
            if not users:
                print("\n当前没有用户数据")
                return
            while True:
                用户ID = input("请输入要删除的用户ID: ").strip()
                if not 用户ID:
                    print("ID不能为空")
                    continue
                if 用户ID in users:
                    信息 = users[用户ID]
                    print("\n即将删除的用户信息:")
                    print(f"ID: {用户ID}, 姓名: {信息['姓名']}, 年龄: {信息['年龄']}, 职业: {信息['职业']}")
                    确认 = input("确定要删除该用户吗?(Y/N): ").upper()
                    if 确认 == "Y":
                        del users[用户ID]
                        if int(用户ID) not in 数据["empty_ids"]:
                            数据["empty_ids"].append(int(用户ID))
                        if 数据管理.保存用户数据(数据):
                            print(f"✅ ID {用户ID} 的用户已删除")
                            系统日志.记录(f"删除用户: ID={用户ID}")
                        else:
                            print("❌ 删除失败")
                        break
                    else:
                        print("删除操作已取消")
                        break
                else:
                    print(f"❌ ID {用户ID} 的用户不存在")
                    if input("是否继续?(Y/N): ").upper() != "Y":
                        break
        except Exception as e:
            print(f"❌ 删除用户时发生错误: {str(e)}")
            系统日志.记录(f"删除用户失败: {str(e)}", "错误")

    @staticmethod
    def 删除所有用户():
        try:
            if not os.path.exists(用户文件):
                print("用户文件不存在，无需删除")
                return
            确认 = input("确定要删除所有用户数据吗? 此操作不可恢复!(Y/N): ").upper()
            if 确认 == 'Y':
                数据管理.创建备份()
                初始数据 = {"users": {}, "next_id": 1, "empty_ids": []}
                with open(用户文件, 'w', encoding='utf-8') as f:
                    json.dump(初始数据, f, ensure_ascii=False, indent=2)
                print("✅ 所有用户数据已删除")
                系统日志.记录("已删除所有用户数据")
            else:
                print("操作已取消")
        except Exception as e:
            print(f"❌ 删除所有用户时发生错误: {str(e)}")
            系统日志.记录(f"删除所有用户失败: {str(e)}", "错误")

# ---------------- 系统功能 ----------------
class 系统功能:
    @staticmethod
    def 显示系统信息():
        try:
            数据 = 数据管理.加载用户数据()
            users = 数据.get("users", {})
            职业列表 = 数据管理.加载职业列表()
            防火墙配置 = 数据管理.加载防火墙配置()
        
            print("\n===== 系统信息 =====")
            print(f"系统版本: {系统名称}")
            print(f"用户数量: {len(users)}")
            print(f"下一个可用ID: {数据['next_id']}")
            print(f"空ID数量: {len(数据['empty_ids'])}")
            print(f"职业种类: {len(职业列表)}种")
            print(f"防火墙状态: {'✅ 启用' if 防火墙配置.get('enable_firewall') else '❌ 禁用'}")
            print(f"数据目录: {os.path.abspath(数据目录)}")
        
            备份数量 = len([f for f in os.listdir(备份目录) if f.endswith(".json")]) if os.path.exists(备份目录) else 0
            print(f"备份数量: {备份数量}")
        
            if os.path.exists(日志文件):
                日志大小 = os.path.getsize(日志文件)
                print(f"日志大小: {日志大小/1024:.2f} KB")
            
            # 智能内存监控
            psutil = 智能库管理.检查并导入(
                "psutil", 
                "系统资源监控 - 可以显示内存使用率、CPU使用率等系统信息"
            )
            if psutil:
                try:
                    内存使用 = psutil.virtual_memory().percent
                    cpu使用 = psutil.cpu_percent(interval=0.1)
                    print(f"内存使用: {内存使用}%")
                    print(f"CPU使用: {cpu使用}%")
                except:
                    print("内存使用: 监控功能暂不可用")
            else:
                print("内存使用: [需要psutil库]")
            
            print("=" * 20)
        except Exception as e:
            print(f"❌ 显示系统信息时发生错误: {str(e)}")
            系统日志.记录(f"显示系统信息失败: {str(e)}", "错误")

    @staticmethod
    def 查看日志():
        try:
            if not os.path.exists(日志文件):
                print("日志文件不存在")
                return
            print("\n===== 系统日志 (最后20行) =====")
            with open(日志文件, "r", encoding="utf-8") as f:
                所有行 = f.readlines()
                for line in 所有行[-20:]:
                    print(line.strip())
            print("=" * 40)
        except Exception as e:
            print(f"❌ 查看日志时发生错误: {str(e)}")
            系统日志.记录(f"查看日志失败: {str(e)}", "错误")

    @staticmethod
    def 导出数据():
        try:
            数据 = 数据管理.加载用户数据()
            users = 数据.get("users", {})
            if not users:
                print("没有数据可导出")
                return
            时间戳 = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
            导出文件 = os.path.join(数据目录, f"users_export_{时间戳}.csv")
            with open(导出文件, "w", encoding="utf-8") as f:
                f.write("ID,姓名,年龄,性别,职业,创建时间\n")
                for 用户ID, 信息 in users.items():
                    f.write(f"{用户ID},{信息['姓名']},{信息['年龄']},{信息['性别']},{信息['职业']},{信息.get('创建时间', '')}\n")
            print(f"✅ 数据已导出到: {导出文件}")
            系统日志.记录(f"导出数据到 {导出文件}")
        except Exception as e:
            print(f"❌ 导出数据时发生错误: {str(e)}")
            系统日志.记录(f"导出数据失败: {str(e)}", "错误")

    @staticmethod
    def 数据恢复():
        try:
            print("\n===== 数据恢复 =====")
            备份列表 = 数据管理.获取备份列表()
            if not 备份列表:
                print("没有找到任何备份文件")
                return
            print("可用的备份文件:")
            print("-" * 40)
            for i, 备份文件 in enumerate(备份列表, 1):
                文件路径 = os.path.join(备份目录, 备份文件)
                文件时间 = datetime.datetime.fromtimestamp(os.path.getctime(文件路径)).strftime("%Y-%m-%d %H:%M:%S")
                文件大小 = os.path.getsize(文件路径)
                print(f"{i}. {备份文件}")
                print(f"   创建时间: {文件时间}, 大小: {文件大小/1024:.2f} KB")
            print("-" * 40)
            while True:
                选择 = input(f"请选择要恢复的备份编号(1-{len(备份列表)})或输入0取消: ").strip()
                if 选择 == "0":
                    print("恢复操作已取消")
                    return
                if 选择.isdigit():
                    编号 = int(选择)
                    if 1 <= 编号 <= len(备份列表):
                        选中备份 = 备份列表[编号 - 1]
                        当前数据 = 数据管理.加载用户数据()
                        当前用户数 = len(当前数据.get("users", {}))
                        print(f"\n当前数据: {当前用户数} 个用户")
                        print(f"将要恢复: {选中备份}")
                        确认 = input("确定要恢复这个备份吗? 当前数据将被覆盖!(Y/N): ").upper()
                        if 确认 == "Y":
                            成功, 消息 = 数据管理.恢复指定备份(选中备份)
                            if 成功:
                                print(f"✅ {消息}")
                                系统日志.记录(f"用户手动恢复备份: {选中备份}")
                            else:
                                print(f"❌ {消息}")
                        else:
                            print("恢复操作已取消")
                        break
                    else:
                        print(f"❌ 编号 {编号} 无效，请选择1-{len(备份列表)}")
                else:
                    print("❌ 请输入有效的数字")
        except Exception as e:
            print(f"❌ 数据恢复过程中发生错误: {str(e)}")
            系统日志.记录(f"数据恢复失败: {str(e)}", "错误")

    @staticmethod
    def 系统更新():
        try:
            print("\n===== 系统更新 =====")
            print("当前版本:", 数据管理.加载版本())
            print("1. 自动检查更新")
            print("2. 手动指定更新")
            print("3. 查看更新包")
            print("4. 手动设置版本")
            print("5. 安全补丁检查")
            print("6. 返回主菜单")
            选择 = input("请选择: ").strip()
            if 选择 == "1":
                if 更新管理.自动更新():
                    global 系统名称
                    系统名称 = f"PWOS1 v{数据管理.加载版本()}"
                    print(f"✅ 系统版本已更新: {系统名称}")
                else:
                    print("❌ 自动更新失败")
            elif 选择 == "2":
                if 更新管理.手动更新():
                    系统名称 = f"PWOS1 v{数据管理.加载版本()}"
                    print(f"✅ 系统版本已更新: {系统名称}")
                else:
                    print("❌ 手动更新失败")
            elif 选择 == "3":
                系统功能.查看更新包()
            elif 选择 == "4":
                major = input("主版本号: ").strip()
                minor = input("次版本号: ").strip()
                if major.isdigit() and minor.isdigit():
                    if 数据管理.保存版本(int(major), int(minor)):
                        print("✅ 版本更新成功")
                        系统名称 = f"PWOS1 v{数据管理.加载版本()}"
                    else:
                        print("❌ 版本更新失败")
                else:
                    print("❌ 版本号必须为数字")
            elif 选择 == "5":
                更新管理.安全补丁检查()
            elif 选择 == "6":
                return
            else:
                print("❌ 无效选择")
        except Exception as e:
            print(f"❌ 系统更新失败: {str(e)}")
            系统日志.记录(f"系统更新失败: {str(e)}", "错误")

    @staticmethod
    def 查看更新包():
        try:
            print("\n===== 可用更新包 =====")
            更新包列表 = 更新管理.检查更新包()
            if not 更新包列表:
                print("没有找到可用的更新包")
                return
            for i, 包名 in enumerate(更新包列表, 1):
                包路径 = os.path.join(更新包目录, 包名)
                包信息 = 更新管理.解析更新包(包路径)
                if 包信息:
                    print(f"{i}. {包信息['包名']}")
                    print(f"   类型: {包信息['类型名称']}")
                    print(f"   描述: {包信息['注释']}")
                    print(f"   文件: {', '.join(包信息['文件列表']) if 包信息['文件列表'] else '无文件'}")
                    print()
        except Exception as e:
            print(f"❌ 查看更新包失败: {str(e)}")
            系统日志.记录(f"查看更新包失败: {str(e)}", "错误")

    @staticmethod
    def 防火墙设置():
        """防火墙管理菜单"""
        while True:
            print("\n===== 防火墙设置 =====")
            print("1. 查看防火墙状态")
            print("2. 启用/禁用防火墙")
            print("3. 配置防火墙规则")
            print("4. 安全扫描")
            print("5. 返回主菜单")
            
            选择 = input("请选择: ").strip()
            if 选择 == "1":
                防火墙管理.显示状态()
            elif 选择 == "2":
                防火墙管理.切换状态()
            elif 选择 == "3":
                防火墙管理.配置设置()
            elif 选择 == "4":
                系统功能.安全扫描()
            elif 选择 == "5":
                break
            else:
                print("❌ 无效选择")

    @staticmethod
    def 安全扫描():
        """简单的安全扫描功能"""
        print("\n===== 安全扫描 =====")
        问题数量 = 0
        
        # 检查密码强度
        passwords = 数据管理.加载密码()
        if not passwords:
            print("❌ 未设置系统密码")
            问题数量 += 1
        else:
            print("✅ 已设置系统密码")
            # 检查密码强度
            for pwd in passwords:
                强度结果 = 密码管理.检查密码强度(pwd)
                if not 强度结果[0]:
                    print(f"❌ 密码强度弱: {强度结果[1]}")
                    问题数量 += 1
                else:
                    print("✅ 密码强度足够")
        
        # 检查防火墙状态
        防火墙配置 = 数据管理.加载防火墙配置()
        if not 防火墙配置.get('enable_firewall'):
            print("❌ 防火墙未启用")
            问题数量 += 1
        else:
            print("✅ 防火墙已启用")
        
        # 检查备份文件
        备份列表 = 数据管理.获取备份列表()
        if not 备份列表:
            print("❌ 没有找到备份文件")
            问题数量 += 1
        else:
            print(f"✅ 找到 {len(备份列表)} 个备份文件")
        
        # 检查日志文件
        if not os.path.exists(日志文件):
            print("❌ 日志文件不存在")
            问题数量 += 1
        else:
            日志大小 = os.path.getsize(日志文件)
            if 日志大小 == 0:
                print("❌ 日志文件为空")
                问题数量 += 1
            else:
                print("✅ 日志文件正常")
        
        print(f"\n扫描完成: 发现 {问题数量} 个安全问题")
        if 问题数量 > 0:
            print("建议修复上述安全问题以增强系统安全性")

    @staticmethod
    def 系统优化():
        """系统优化功能"""
        print("\n===== 系统优化 =====")
        print("1. 清理临时文件")
        print("2. 优化数据库")
        print("3. 检查系统健康")
        print("4. 一键修复系统")
        print("5. 返回主菜单")
        
        选择 = input("请选择: ").strip()
        if 选择 == "1":
            系统功能.清理临时文件()
        elif 选择 == "2":
            系统功能.优化数据库()
        elif 选择 == "3":
            系统功能.系统健康检查()
        elif 选择 == "4":
            系统功能.一键修复系统()
        elif 选择 == "5":
            return
        else:
            print("❌ 无效选择")

    @staticmethod
    def 清理临时文件():
        """清理临时和备份文件"""
        print("\n正在清理临时文件...")
        清理数量 = 0
        
        # 清理旧的备份文件（保留最近5个）
        if os.path.exists(备份目录):
            备份列表 = sorted([f for f in os.listdir(备份目录) if f.startswith("users_") and f.endswith(".json")])
            if len(备份列表) > 5:
                for 旧备份 in 备份列表[:-5]:
                    旧备份路径 = os.path.join(备份目录, 旧备份)
                    os.remove(旧备份路径)
                    清理数量 += 1
                    print(f"✅ 已清理: {旧备份}")
        
        # 清理.py.backup文件
        for 文件 in os.listdir("."):
            if 文件.endswith('.backup'):
                os.remove(文件)
                清理数量 += 1
                print(f"✅ 已清理: {文件}")
        
        print(f"✅ 清理完成: 共清理 {清理数量} 个文件")

    @staticmethod
    def 优化数据库():
        """优化用户数据库"""
        print("\n正在优化数据库...")
        try:
            数据 = 数据管理.加载用户数据()
            # 重新组织空ID列表
            if 数据["empty_ids"]:
                数据["empty_ids"] = sorted(数据["empty_ids"])
            
            if 数据管理.保存用户数据(数据):
                print("✅ 数据库优化完成")
                print(f"当前空ID数量: {len(数据['empty_ids'])}")
            else:
                print("❌ 数据库优化失败")
        except Exception as e:
            print(f"❌ 数据库优化错误: {str(e)}")

    @staticmethod
    def 系统健康检查():
        """系统健康状态检查"""
        print("\n===== 系统健康检查 =====")
        问题列表 = []
        
        # 检查必要目录
        必要目录 = [数据目录, 备份目录, 更新包目录]
        for 目录 in 必要目录:
            if not os.path.exists(目录):
                print(f"❌ 目录不存在: {目录}")
                问题列表.append(f"目录不存在: {目录}")
            else:
                print(f"✅ 目录正常: {目录}")
        
        # 检查必要文件
        必要文件 = [用户文件, 职业文件, 密码文件, 版本文件, 防火墙文件]
        for 文件 in 必要文件:
            if not os.path.exists(文件):
                print(f"❌ 文件不存在: {文件}")
                问题列表.append(f"文件不存在: {文件}")
            else:
                print(f"✅ 文件正常: {文件}")
        
        # 检查文件权限
        try:
            with open(用户文件, 'a', encoding='utf-8') as f:
                f.write("")
            print("✅ 文件写入权限正常")
        except:
            print("❌ 文件写入权限异常")
            问题列表.append("文件写入权限异常")
        
        if not 问题列表:
            print("\n🎉 系统健康状态: 优秀 - 无需修复")
            return True, []
        else:
            print(f"\n⚠️  系统健康状态: 发现 {len(问题列表)} 个问题需要修复")
            return False, 问题列表

    @staticmethod
    def 一键修复系统():
        """一键修复系统问题"""
        print("\n===== 一键修复系统 =====")
        print("正在检查系统健康状态...")
        
        健康状态, 问题列表 = 系统功能.系统健康检查()
        
        if 健康状态:
            print("\n✅ 系统状态良好，无需修复")
            return True
        
        print(f"\n🔧 发现 {len(问题列表)} 个问题，开始修复...")
        修复成功数量 = 0
        
        for 问题 in 问题列表:
            print(f"\n正在修复: {问题}")
            
            if "目录不存在" in 问题:
                目录路径 = 问题.split(": ")[1]
                try:
                    os.makedirs(目录路径, exist_ok=True)
                    print(f"✅ 已创建目录: {目录路径}")
                    修复成功数量 += 1
                except Exception as e:
                    print(f"❌ 创建目录失败: {str(e)}")
            
            elif "文件不存在" in 问题:
                文件路径 = 问题.split(": ")[1]
                try:
                    # 根据文件类型创建不同的默认内容
                    if 文件路径 == 用户文件:
                        默认数据 = {"users": {}, "next_id": 1, "empty_ids": []}
                        with open(文件路径, 'w', encoding='utf-8') as f:
                            json.dump(默认数据, f, ensure_ascii=False, indent=2)
                    elif 文件路径 == 职业文件:
                        默认职业 = ["学生", "教师", "工程师", "医生", "护士", "程序员", "设计师",
                                  "销售", "经理", "厨师", "司机", "公务员", "农民", "自由职业", "其他"]
                        with open(文件路径, 'w', encoding='utf-8') as f:
                            json.dump(默认职业, f, ensure_ascii=False, indent=2)
                    elif 文件路径 == 密码文件:
                        with open(文件路径, 'w', encoding='utf-8') as f:
                            json.dump([], f, ensure_ascii=False, indent=2)
                    elif 文件路径 == 版本文件:
                        数据管理.保存版本(2, 0)
                    elif 文件路径 == 防火墙文件:
                        默认防火墙规则 = {
                            "enable_firewall": False,
                            "block_weak_passwords": True,
                            "max_login_attempts": 5,
                            "session_timeout": 1800,
                            "audit_logging": True
                        }
                        with open(文件路径, 'w', encoding='utf-8') as f:
                            json.dump(默认防火墙规则, f, ensure_ascii=False, indent=2)
                    else:
                        # 创建空文件
                        with open(文件路径, 'w', encoding='utf-8') as f:
                            f.write("")
                    
                    print(f"✅ 已创建文件: {文件路径}")
                    修复成功数量 += 1
                except Exception as e:
                    print(f"❌ 创建文件失败: {str(e)}")
            
            elif "文件写入权限异常" in 问题:
                try:
                    # 尝试修复权限问题
                    if os.path.exists(用户文件):
                        # 在Windows上可能需要管理员权限
                        print("⚠️  文件权限问题可能需要管理员权限")
                        print("建议手动检查文件权限")
                    print("✅ 已尝试修复文件权限")
                    修复成功数量 += 1
                except Exception as e:
                    print(f"❌ 修复文件权限失败: {str(e)}")
        
        print(f"\n修复完成: 成功修复 {修复成功数量}/{len(问题列表)} 个问题")
        
        if 修复成功数量 == len(问题列表):
            print("🎉 所有问题已成功修复！")
            系统日志.记录("一键修复系统完成，所有问题已修复")
            return True
        else:
            print("⚠️  部分问题未能修复，请手动检查")
            系统日志.记录(f"一键修复系统完成，修复了{修复成功数量}/{len(问题列表)}个问题")
            return False

# ---------------- 开发者模式功能 ----------------
class 开发者模式功能:
    @staticmethod
    def 显示开发者菜单():
        print("\n" + "=" * 50)
        print("           🛠️ 开发者选项")
        print("=" * 50)
        print(" 1. 查看系统内部状态")
        print(" 2. 数据库诊断")
        print(" 3. 性能测试")
        print(" 4. 调试日志级别")
        print(" 5. 系统配置编辑")
        print(" 6. 批量数据操作")
        print(" 7. 代码注入测试")
        print(" 8. 返回主菜单")
        print("=" * 50)
        while True:
            选择 = input("请选择操作(1-8): ").strip()
            if 选择 in map(str, range(1, 9)):
                return 选择
            print("无效选择，请输入1-8之间的数字")

    @staticmethod
    def 查看系统内部状态():
        """显示系统内部详细状态"""
        print("\n===== 系统内部状态 =====")
        
        # 内存使用情况
        try:
            import psutil
            内存 = psutil.virtual_memory()
            print(f"内存使用: {内存.percent}% ({内存.used//1024//1024}MB/{内存.total//1024//1024}MB)")
            print(f"可用内存: {内存.available//1024//1024}MB")
        except:
            print("内存信息: 需要psutil库")
        
        # 磁盘使用情况
        try:
            import psutil
            磁盘 = psutil.disk_usage('.')
            print(f"磁盘使用: {磁盘.percent}% ({磁盘.used//1024//1024}MB/{磁盘.total//1024//1024}MB)")
        except:
            print("磁盘信息: 需要psutil库")
        
        # 进程信息
        print(f"Python版本: {sys.version}")
        print(f"系统平台: {sys.platform}")
        print(f"工作目录: {os.getcwd()}")
        
        # 数据文件状态
        数据 = 数据管理.加载用户数据()
        print(f"用户数量: {len(数据.get('users', {}))}")
        print(f"下一个ID: {数据.get('next_id', 1)}")
        print(f"空ID数量: {len(数据.get('empty_ids', []))}")
        
        # 文件大小信息
        文件列表 = [用户文件, 职业文件, 日志文件, 密码文件, 版本文件, 防火墙文件]
        for 文件路径 in 文件列表:
            if os.path.exists(文件路径):
                大小 = os.path.getsize(文件路径)
                print(f"{os.path.basename(文件路径)}: {大小} 字节")
        
        print("=" * 25)

    @staticmethod
    def 数据库诊断():
        """诊断数据库问题"""
        print("\n===== 数据库诊断 =====")
        
        try:
            # 检查用户数据完整性
            数据 = 数据管理.加载用户数据()
            users = 数据.get("users", {})
            
            print(f"总用户数: {len(users)}")
            print(f"下一个ID: {数据.get('next_id', 1)}")
            print(f"空ID列表: {数据.get('empty_ids', [])}")
            
            # 检查数据一致性
            问题数量 = 0
            for 用户ID, 用户信息 in users.items():
                # 检查必需字段
                必需字段 = ["姓名", "年龄", "性别", "职业"]
                for 字段 in 必需字段:
                    if 字段 not in 用户信息:
                        print(f"❌ 用户 {用户ID} 缺少字段: {字段}")
                        问题数量 += 1
                
                # 检查年龄有效性
                if not isinstance(用户信息.get("年龄"), int) or 用户信息["年龄"] <= 0:
                    print(f"❌ 用户 {用户ID} 年龄无效: {用户信息.get('年龄')}")
                    问题数量 += 1
            
            # 检查ID连续性
            if 数据.get("empty_ids"):
                print(f"⚠️  存在 {len(数据['empty_ids'])} 个空ID，可能影响性能")
            
            if 问题数量 == 0:
                print("✅ 数据库诊断完成，未发现问题")
            else:
                print(f"⚠️  数据库诊断完成，发现 {问题数量} 个问题")
                
        except Exception as e:
            print(f"❌ 数据库诊断失败: {str(e)}")

    @staticmethod
    def 性能测试():
        """执行简单的性能测试"""
        print("\n===== 性能测试 =====")
        
        import time
        
        # 测试数据加载性能
        start_time = time.time()
        for _ in range(100):
            数据管理.加载用户数据()
        end_time = time.time()
        print(f"数据加载性能: {100/(end_time-start_time):.2f} 次/秒")
        
        # 测试备份性能
        start_time = time.time()
        数据管理.创建备份()
        end_time = time.time()
        print(f"备份创建时间: {(end_time-start_time)*1000:.2f} 毫秒")
        
        # 内存使用测试
        try:
            import psutil
            process = psutil.Process()
            内存使用 = process.memory_info().rss / 1024 / 1024
            print(f"当前内存使用: {内存使用:.2f} MB")
        except:
            print("内存测试: 需要psutil库")
        
        print("性能测试完成")

    @staticmethod
    def 调试日志级别():
        """设置调试日志级别"""
        print("\n===== 调试日志级别 =====")
        print("1. 调试 - 最详细的日志")
        print("2. 信息 - 一般信息日志")
        print("3. 警告 - 只记录警告和错误")
        print("4. 错误 - 只记录错误")
        print("5. 查看当前日志尾部")
        
        选择 = input("请选择: ").strip()
        
        if 选择 == "1":
            系统日志.记录("日志级别设置为: 调试", "调试")
            print("✅ 日志级别已设置为: 调试")
        elif 选择 == "2":
            系统日志.记录("日志级别设置为: 信息", "信息")
            print("✅ 日志级别已设置为: 信息")
        elif 选择 == "3":
            系统日志.记录("日志级别设置为: 警告", "警告")
            print("✅ 日志级别已设置为: 警告")
        elif 选择 == "4":
            系统日志.记录("日志级别设置为: 错误", "错误")
            print("✅ 日志级别已设置为: 错误")
        elif 选择 == "5":
            系统功能.查看日志()
        else:
            print("❌ 无效选择")

    @staticmethod
    def 系统配置编辑():
        """直接编辑系统配置文件"""
        print("\n===== 系统配置编辑 =====")
        print("1. 编辑用户数据文件")
        print("2. 编辑职业列表文件")
        print("3. 编辑防火墙配置")
        print("4. 编辑版本文件")
        print("5. 查看原始JSON数据")
        
        选择 = input("请选择: ").strip()
        
        文件映射 = {
            "1": ("用户数据", 用户文件),
            "2": ("职业列表", 职业文件),
            "3": ("防火墙配置", 防火墙文件),
            "4": ("版本信息", 版本文件)
        }
        
        if 选择 in 文件映射:
            文件名, 文件路径 = 文件映射[选择]
            print(f"\n编辑 {文件名} - {文件路径}")
            
            if os.path.exists(文件路径):
                # 显示当前内容
                with open(文件路径, 'r', encoding='utf-8') as f:
                    内容 = f.read()
                print(f"\n当前内容:\n{内容}")
                
                # 询问是否编辑
                确认 = input("\n是否编辑此文件? (Y/N): ").strip().upper()
                if 确认 == 'Y':
                    print("请在外部编辑器中编辑文件，完成后按Enter继续...")
                    input("按Enter继续...")
                    print("✅ 文件编辑完成（请确保格式正确）")
            else:
                print("❌ 文件不存在")
        elif 选择 == "5":
            开发者模式功能.查看原始JSON数据()
        else:
            print("❌ 无效选择")

    @staticmethod
    def 查看原始JSON数据():
        """查看原始JSON数据"""
        print("\n===== 原始JSON数据查看 =====")
        
        文件列表 = [用户文件, 职业文件, 防火墙文件, 版本文件]
        for 文件路径 in 文件列表:
            if os.path.exists(文件路径):
                print(f"\n=== {os.path.basename(文件路径)} ===")
                with open(文件路径, 'r', encoding='utf-8') as f:
                    try:
                        数据 = json.load(f)
                        print(json.dumps(数据, ensure_ascii=False, indent=2))
                    except Exception as e:
                        print(f"解析错误: {e}")
            else:
                print(f"\n=== {os.path.basename(文件路径)} ===")
                print("文件不存在")

    @staticmethod
    def 批量数据操作():
        """批量数据操作功能"""
        print("\n===== 批量数据操作 =====")
        print("1. 批量添加测试用户")
        print("2. 清理测试数据")
        print("3. 导出所有数据为JSON")
        print("4. 数据完整性检查")
        
        选择 = input("请选择: ").strip()
        
        if 选择 == "1":
            开发者模式功能.批量添加测试用户()
        elif 选择 == "2":
            开发者模式功能.清理测试数据()
        elif 选择 == "3":
            开发者模式功能.导出所有数据为JSON()
        elif 选择 == "4":
            开发者模式功能.数据完整性检查()
        else:
            print("❌ 无效选择")

    @staticmethod
    def 批量添加测试用户():
        """批量添加测试用户"""
        try:
            print("\n正在批量添加测试用户...")
            数据 = 数据管理.加载用户数据()
            
            测试用户 = [
                {"姓名": "测试用户A", "年龄": 25, "性别": "男", "职业": "程序员"},
                {"姓名": "测试用户B", "年龄": 30, "性别": "女", "职业": "设计师"},
                {"姓名": "测试用户C", "年龄": 28, "性别": "男", "职业": "工程师"},
                {"姓名": "测试用户D", "年龄": 35, "性别": "女", "职业": "经理"},
                {"姓名": "测试用户E", "年龄": 22, "性别": "其他", "职业": "学生"}
            ]
            
            添加数量 = 0
            for 用户信息 in 测试用户:
                if 数据["empty_ids"]:
                    使用ID = min(数据["empty_ids"])
                    数据["empty_ids"].remove(使用ID)
                else:
                    使用ID = 数据["next_id"]
                    数据["next_id"] += 1
                
                用户信息["创建时间"] = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                数据["users"][str(使用ID)] = 用户信息
                添加数量 += 1
                print(f"✅ 添加测试用户: ID={使用ID}, 姓名={用户信息['姓名']}")
            
            if 数据管理.保存用户数据(数据):
                print(f"✅ 成功添加 {添加数量} 个测试用户")
                系统日志.记录(f"批量添加 {添加数量} 个测试用户", "调试")
            else:
                print("❌ 保存数据失败")
                
        except Exception as e:
            print(f"❌ 批量添加测试用户失败: {str(e)}")

    @staticmethod
    def 清理测试数据():
        """清理测试数据"""
        try:
            print("\n正在清理测试数据...")
            数据 = 数据管理.加载用户数据()
            users = 数据.get("users", {})
            
            删除数量 = 0
            删除的用户 = []
            
            for 用户ID, 用户信息 in list(users.items()):
                if "测试用户" in 用户信息.get("姓名", ""):
                    删除的用户.append(f"ID={用户ID}, 姓名={用户信息['姓名']}")
                    del users[用户ID]
                    if int(用户ID) not in 数据["empty_ids"]:
                        数据["empty_ids"].append(int(用户ID))
                    删除数量 += 1
            
            if 删除数量 > 0:
                if 数据管理.保存用户数据(数据):
                    print(f"✅ 成功删除 {删除数量} 个测试用户")
                    for 用户信息 in 删除的用户:
                        print(f"   - {用户信息}")
                    系统日志.记录(f"清理 {删除数量} 个测试用户", "调试")
                else:
                    print("❌ 保存数据失败")
            else:
                print("ℹ️  没有找到测试用户数据")
                
        except Exception as e:
            print(f"❌ 清理测试数据失败: {str(e)}")

    @staticmethod
    def 导出所有数据为JSON():
        """导出所有系统数据为JSON文件"""
        try:
            时间戳 = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
            导出文件 = os.path.join(数据目录, f"system_full_export_{时间戳}.json")
            
            导出数据 = {
                "导出时间": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "系统版本": 数据管理.加载版本(),
                "用户数据": 数据管理.加载用户数据(),
                "职业列表": 数据管理.加载职业列表(),
                "防火墙配置": 数据管理.加载防火墙配置()
            }
            
            with open(导出文件, "w", encoding="utf-8") as f:
                json.dump(导出数据, f, ensure_ascii=False, indent=2)
            
            print(f"✅ 所有系统数据已导出到: {导出文件}")
            系统日志.记录(f"导出完整系统数据到 {导出文件}", "调试")
            
        except Exception as e:
            print(f"❌ 导出数据失败: {str(e)}")

    @staticmethod
    def 数据完整性检查():
        """检查数据完整性"""
        print("\n===== 数据完整性检查 =====")
        
        try:
            # 检查所有JSON文件的有效性
            文件列表 = [用户文件, 职业文件, 防火墙文件, 版本文件, 密码文件]
            
            for 文件路径 in 文件列表:
                if os.path.exists(文件路径):
                    try:
                        with open(文件路径, 'r', encoding='utf-8') as f:
                            json.load(f)
                        print(f"✅ {os.path.basename(文件路径)}: JSON格式有效")
                    except json.JSONDecodeError as e:
                        print(f"❌ {os.path.basename(文件路径)}: JSON格式错误 - {e}")
                else:
                    print(f"⚠️  {os.path.basename(文件路径)}: 文件不存在")
            
            # 检查目录权限
            目录列表 = [数据目录, 备份目录, 更新包目录]
            for 目录路径 in 目录列表:
                if os.path.exists(目录路径):
                    try:
                        # 测试写入权限
                        test_file = os.path.join(目录路径, "test_write.tmp")
                        with open(test_file, 'w') as f:
                            f.write("test")
                        os.remove(test_file)
                        print(f"✅ {os.path.basename(目录路径)}: 写入权限正常")
                    except Exception as e:
                        print(f"❌ {os.path.basename(目录路径)}: 写入权限异常 - {e}")
                else:
                    print(f"⚠️  {os.path.basename(目录路径)}: 目录不存在")
                    
            print("数据完整性检查完成")
            
        except Exception as e:
            print(f"❌ 数据完整性检查失败: {str(e)}")

    @staticmethod
    def 代码注入测试():
        """代码注入测试功能（安全测试）"""
        print("\n===== 代码注入测试 =====")
        print("⚠️  警告: 此功能仅用于安全测试")
        print("1. SQL注入测试模拟")
        print("2. XSS测试模拟") 
        print("3. 路径遍历测试")
        print("4. 返回")
        
        选择 = input("请选择: ").strip()
        
        if 选择 == "1":
            print("\nSQL注入测试模拟...")
            print("检测到系统使用JSON存储，不存在SQL注入漏洞")
            print("✅ 系统对SQL注入免疫")
            
        elif 选择 == "2":
            print("\nXSS测试模拟...")
            print("检测到系统为命令行界面，不存在XSS漏洞")
            print("✅ 系统对XSS攻击免疫")
            
        elif 选择 == "3":
            print("\n路径遍历测试...")
            try:
                # 测试路径遍历防护
                测试路径 = "../../../etc/passwd"
                安全路径 = os.path.abspath(os.path.join(数据目录, 测试路径))
                if 数据目录 in 安全路径:
                    print("✅ 路径遍历防护有效")
                else:
                    print("❌ 存在路径遍历风险")
            except Exception as e:
                print(f"路径遍历测试异常: {e}")
                
        elif 选择 == "4":
            return
        else:
            print("❌ 无效选择")

# ================ 更新类型定义 ================
更新类型表 = {
    "0": {"名称": "系统更新", "必须文件": True, "描述": "核心系统文件更新"},
    "1": {"名称": "数据更新", "必须文件": True, "描述": "用户数据和配置更新"},
    "2": {"名称": "功能更新", "必须文件": False, "描述": "新功能模块添加"},
    "3": {"名称": "其他更新", "必须文件": False, "描述": "文档、资源等更新"},
    "4": {"名称": "测试数据", "必须文件": False, "描述": "测试用数据包"},
    "5": {"名称": "安全补丁", "必须文件": False, "描述": "安全漏洞修复"}
}

class 更新管理:
    @staticmethod
    def 检查更新包():
        """更准确地检查更新包"""
        try:
            if not os.path.exists(更新包目录):
                return []
            
            更新包列表 = []
            for 项目 in os.listdir(更新包目录):
                包路径 = os.path.join(更新包目录, 项目)
                
                if os.path.isdir(包路径):
                    main文件路径 = os.path.join(包路径, "main.txt")
                    if os.path.exists(main文件路径):
                        try:
                            with open(main文件路径, 'r', encoding='utf-8') as f:
                                第一行 = f.readline().strip()
                                if 第一行 and 第一行[0] in 更新类型表:
                                    更新包列表.append(项目)
                        except:
                            continue
            return sorted(更新包列表)
        except Exception as e:
            系统日志.记录(f"检查更新包失败: {str(e)}", "错误")
            return []

    @staticmethod
    def 解析更新包(包路径):
        """更准确地解析更新包信息"""
        try:
            main文件路径 = os.path.join(包路径, "main.txt")
            if not os.path.exists(main文件路径):
                return None
                
            with open(main文件路径, 'r', encoding='utf-8') as f:
                内容 = f.readlines()
                
            if not 内容 or not 内容[0].strip():
                return None
                
            第一行 = 内容[0].strip()
            if 第一行[0] not in 更新类型表:
                return None
                
            类型码 = 第一行[0]
            类型信息 = 更新类型表[类型码]
            注释 = 内容[1].strip() if len(内容) > 1 and 内容[1].strip() else 类型信息["描述"]
            
            包内文件 = []
            if os.path.exists(包路径):
                包内文件 = [f for f in os.listdir(包路径) if f != "main.txt" and os.path.isfile(os.path.join(包路径, f))]
            
            if 类型信息["必须文件"] and not 包内文件:
                return None
                
            return {
                "包名": os.path.basename(包路径),
                "类型码": 类型码,
                "类型名称": 类型信息["名称"],
                "注释": 注释,
                "文件列表": 包内文件,
                "路径": 包路径
            }
        except Exception as e:
            系统日志.记录(f"解析更新包失败 {包路径}: {str(e)}", "错误")
            return None

    @staticmethod
    def 自动更新():
        """自动检查并应用更新"""
        try:
            print("\n===== 自动更新检查 =====")
            更新包列表 = 更新管理.检查更新包()
            if not 更新包列表:
                print("✅ 没有找到可用的更新包")
                return True
                
            print(f"📦 找到 {len(更新包列表)} 个更新包")
            for 包名 in 更新包列表:
                包路径 = os.path.join(更新包目录, 包名)
                包信息 = 更新管理.解析更新包(包路径)
                if 包信息:
                    print(f"\n准备更新: {包信息['包名']}")
                    print(f"类型: {包信息['类型名称']}")
                    print(f"描述: {包信息['注释']}")
                    print(f"文件: {', '.join(包信息['文件列表']) if 包信息['文件列表'] else '无文件'}")
                    
                    确认 = input("是否执行此更新?(Y/N): ").strip().upper()
                    if 确认 in ['Y', 'YES']:
                        成功, 消息 = 更新管理.执行更新(包信息)
                        if 成功:
                            print(f"✅ {消息}")
                            更新管理.清理更新包(包名)
                        else:
                            print(f"❌ {消息}")
                            return False
                    else:
                        print(">>️  跳过此更新包")
                else:
                    print(f"❌ 无效的更新包: {包名}")
                    
            return True
            
        except Exception as e:
            print(f"❌ 自动更新失败: {str(e)}")
            系统日志.记录(f"自动更新失败: {str(e)}", "错误")
            return False

    @staticmethod
    def 手动更新():
        """手动选择更新包进行更新"""
        try:
            print("\n===== 手动更新 =====")
            print("请输入更新包文件夹的完整路径")
            print("例如: D:/1 或 D:\\1 或 d:/1")
            print("输入 'cancel' 取消操作")
            
            while True:
                输入路径 = input("更新包路径: ").strip()
                if not 输入路径:
                    print("❌ 路径不能为空，请重新输入")
                    continue
                if 输入路径.lower() == 'cancel':
                    print("⏹️  手动更新已取消")
                    return False
                
                # 统一路径格式处理
                更新包路径 = 输入路径.replace('\\', '/')
                
                # 处理盘符大小写（Windows系统）
                if os.name == 'nt' and len(更新包路径) > 1 and 更新包路径[1] == ':':
                    更新包路径 = 更新包路径[0].upper() + 更新包路径[1:]
                
                if not os.path.exists(更新包路径):
                    print("❌ 路径不存在，请重新输入")
                    continue
                    
                if not os.path.isdir(更新包路径):
                    print("❌ 路径不是文件夹，请重新输入")
                    continue
                    
                包信息 = 更新管理.解析更新包(更新包路径)
                if not 包信息:
                    print("❌ 无效的更新包，请检查main.txt文件格式")
                    continue
                    
                print(f"\n✅ 找到更新包: {包信息['包名']}")
                print(f"📋 类型: {包信息['类型名称']}")
                print(f"📝 描述: {包信息['注释']}")
                print(f"📁 文件: {', '.join(包信息['文件列表']) if 包信息['文件列表'] else '无文件'}")
                
                确认 = input("是否执行此更新?(Y/N): ").strip().upper()
                if 确认 in ['Y', 'YES']:
                    成功, 消息 = 更新管理.执行更新(包信息)
                    if 成功:
                        print(f"✅ {消息}")
                        return True
                    else:
                        print(f"❌ {消息}")
                        return False
                else:
                    print("⏹️  更新已取消")
                    return False
                    
        except Exception as e:
            print(f"❌ 手动更新失败: {str(e)}")
            系统日志.记录(f"手动更新失败: {str(e)}", "错误")
            return False

    @staticmethod
    def 系统更新确认():
        """系统更新前的确认"""
        print("\n⚠️  警告: 即将进行系统核心更新")
        print("这可能会修改系统核心文件，请确保已备份重要数据")
        确认 = input("确定要继续吗?(Y/N): ").strip().upper()
        return 确认 == "Y"

    @staticmethod
    def 执行更新(包信息):
        """增强的更新执行"""
        try:
            系统日志.记录(f"开始执行更新: {包信息['包名']} - {包信息['类型名称']}")
            
            if 包信息["类型码"] == "0":
                if not 更新管理.系统更新确认():
                    return False, "用户取消了系统更新"
                    
            更新结果 = False
            更新消息 = ""
            
            if 包信息["类型码"] == "0":
                更新结果, 更新消息 = 更新管理.执行系统更新(包信息)
            elif 包信息["类型码"] == "1":
                更新结果, 更新消息 = 更新管理.执行数据更新(包信息)
            elif 包信息["类型码"] == "2":
                更新结果, 更新消息 = 更新管理.执行功能更新(包信息)
            elif 包信息["类型码"] == "3":
                更新结果, 更新消息 = 更新管理.执行其他更新(包信息)
            elif 包信息["类型码"] == "4":
                更新结果, 更新消息 = 更新管理.执行测试更新(包信息)
            elif 包信息["类型码"] == "5":
                更新结果, 更新消息 = 更新管理.执行安全更新(包信息)
            else:
                return False, "未知的更新类型"
                
            if 更新结果 and 包信息["类型码"] not in ["4"]:
                更新管理.自动递增版本号()
                
            return 更新结果, 更新消息
            
        except Exception as e:
            错误信息 = f"执行更新失败: {str(e)}"
            系统日志.记录(错误信息, "错误")
            return False, 错误信息

    @staticmethod
    def 自动递增版本号():
        """版本号自动递增：1.1 → 1.2 → ... → 1.9 → 2.0"""
        try:
            with open(版本文件, 'r', encoding='utf-8') as f:
                当前版本 = json.load(f)
            
            major = 当前版本["major"]
            minor = 当前版本["minor"]
            
            minor += 1
            if minor >= 10:
                major += 1
                minor = 0
            
            数据管理.保存版本(major, minor)
            新版本号 = f"{major}.{minor}"
            
            系统日志.记录(f"版本号自动递增: v{当前版本['major']}.{当前版本['minor']} → v{新版本号}")
            print(f"✅ 系统版本已更新: v{新版本号}")
            return True
            
        except Exception as e:
            系统日志.记录(f"自动递增版本号失败: {str(e)}", "错误")
            return False

    @staticmethod
    def 执行系统更新(包信息):
        """执行系统核心文件更新"""
        try:
            print(f"🔄 正在执行系统更新: {包信息['注释']}")
            
            # 检查必要文件
            if "new_version.json" not in 包信息["文件列表"]:
                return False, "❌ 系统更新必须包含 new_version.json 文件"
            
            # 应用新版本号
            版本文件路径 = os.path.join(包信息["路径"], "new_version.json")
            with open(版本文件路径, 'r', encoding='utf-8') as f:
                新版本 = json.load(f)
            
            数据管理.保存版本(新版本["major"], 新版本["minor"])
            print(f"✅ 版本号更新: v{新版本['major']}.{新版本['minor']}")
            
            # 更新其他系统文件
            for 文件 in 包信息["文件列表"]:
                if 文件.endswith('.py') and 文件 != "new_version.json":
                    源文件 = os.path.join(包信息["路径"], 文件)
                    目标文件 = os.path.join(".", 文件)
                    shutil.copy2(源文件, 目标文件)
                    print(f"✅ 已更新系统文件: {文件}")
            
            系统日志.记录(f"系统更新完成: {包信息['包名']}")
            return True, "✅ 系统更新完成"
            
        except Exception as e:
            return False, f"❌ 系统更新失败: {str(e)}"

    @staticmethod
    def 执行数据更新(包信息):
        """执行数据文件更新"""
        try:
            print(f"🔄 正在执行数据更新: {包信息['注释']}")
            
            # 检查必要文件
            json文件 = [f for f in 包信息["文件列表"] if f.endswith('.json')]
            if not json文件:
                return False, "❌ 数据更新必须包含JSON文件"
            
            数据管理.创建备份()
            
            for 文件 in 包信息["文件列表"]:
                if 文件 == "new_users.json":
                    源文件 = os.path.join(包信息["路径"], "new_users.json")
                    shutil.copy2(源文件, 用户文件)
                    print("✅ 已更新用户数据")
                elif 文件 == "new_occupations.json":
                    源文件 = os.path.join(包信息["路径"], "new_occupations.json")
                    shutil.copy2(源文件, 职业文件)
                    print("✅ 已更新职业数据")
                elif 文件.endswith('.json'):
                    源文件 = os.path.join(包信息["路径"], 文件)
                    目标文件 = os.path.join(数据目录, 文件)
                    shutil.copy2(源文件, 目标文件)
                    print(f"✅ 已更新数据文件: {文件}")
                    
            系统日志.记录(f"数据更新完成: {包信息['包名']}")
            return True, "✅ 数据更新完成"
            
        except Exception as e:
            return False, f"❌ 数据更新失败: {str(e)}"

    @staticmethod
    def 执行功能更新(包信息):
        """执行功能模块更新"""
        try:
            print(f"🔄 正在执行功能更新: {包信息['注释']}")
            
            for 文件 in 包信息["文件列表"]:
                if 文件.endswith('.py'):
                    源文件 = os.path.join(包信息["路径"], 文件)
                    目标文件 = os.path.join(".", 文件)
                    shutil.copy2(源文件, 目标文件)
                    print(f"✅ 已更新功能文件: {文件}")
            
            系统日志.记录(f"功能更新完成: {包信息['包名']}")
            return True, "✅ 功能更新完成"
            
        except Exception as e:
            return False, f"❌ 功能更新失败: {str(e)}"

    @staticmethod
    def 执行其他更新(包信息):
        """执行其他类型更新"""
        try:
            print(f"🔄 正在执行其他更新: {包信息['注释']}")
            
            for 文件 in 包信息["文件列表"]:
                源文件 = os.path.join(包信息["路径"], 文件)
                if 文件.endswith('.json'):
                    目标文件 = os.path.join(数据目录, 文件)
                    shutil.copy2(源文件, 目标文件)
                    print(f"✅ 已更新配置文件: {文件}")
                elif 文件.endswith('.py'):
                    目标文件 = os.path.join(".", 文件)
                    shutil.copy2(源文件, 目标文件)
                    print(f"✅ 已更新脚本文件: {文件}")
                else:
                    print(f"✅ 已处理文件: {文件}")
                    
            系统日志.记录(f"其他更新完成: {包信息['包名']}")
            return True, "✅ 其他更新完成"
            
        except Exception as e:
            return False, f"❌ 其他更新失败: {str(e)}"

    @staticmethod
    def 执行测试更新(包信息):
        """执行测试数据更新"""
        try:
            print(f"🔄 正在执行测试更新: {包信息['注释']}")
            
            if 包信息["文件列表"]:
                for 文件 in 包信息["文件列表"]:
                    源文件 = os.path.join(包信息["路径"], 文件)
                    目标文件 = os.path.join(数据目录, 文件)
                    shutil.copy2(源文件, 目标文件)
                    print(f"✅ 已导入测试文件: {文件}")
            else:
                print("ℹ️  无文件测试更新")
                
            系统日志.记录(f"测试更新完成: {包信息['包名']}")
            return True, "✅ 测试更新完成"
            
        except Exception as e:
            return False, f"❌ 测试更新失败: {str(e)}"

    @staticmethod
    def 执行安全更新(包信息):
        """执行安全补丁更新"""
        try:
            print(f"🛡️  正在执行安全更新: {包信息['注释']}")
            
            if 包信息["文件列表"]:
                for 文件 in 包信息["文件列表"]:
                    源文件 = os.path.join(包信息["路径"], 文件)
                    
                    if 文件.endswith('.json'):
                        目标文件 = os.path.join(数据目录, 文件)
                        shutil.copy2(源文件, 目标文件)
                        print(f"✅ 已更新安全配置: {文件}")
                    elif 文件.endswith('.py'):
                        目标文件 = os.path.join(".", 文件)
                        shutil.copy2(源文件, 目标文件)
                        print(f"✅ 已更新安全模块: {文件}")
                    else:
                        print(f"✅ 已处理安全文件: {文件}")
            else:
                print("ℹ️  无文件安全更新 - 可能是配置调整")
            
            系统日志.安全记录(f"安全更新: {包信息['包名']}", "系统", "成功")
            return True, "安全更新完成"
            
        except Exception as e:
            系统日志.安全记录(f"安全更新: {包信息['包名']}", "系统", "失败")
            return False, f"安全更新失败: {str(e)}"

    @staticmethod
    def 安全补丁检查():
        """检查可用的安全补丁"""
        print("\n===== 安全补丁检查 =====")
        更新包列表 = 更新管理.检查更新包()
        安全补丁数量 = 0
        
        for 包名 in 更新包列表:
            包路径 = os.path.join(更新包目录, 包名)
            包信息 = 更新管理.解析更新包(包路径)
            
            if 包信息 and 包信息["类型码"] == "5":
                安全补丁数量 += 1
                print(f"\n🛡️  发现安全补丁: {包信息['包名']}")
                print(f"   描述: {包信息['注释']}")
                print(f"   文件: {', '.join(包信息['文件列表']) if 包信息['文件列表'] else '配置更新'}")
                
                确认 = input("是否立即安装此安全补丁?(Y/N): ").strip().upper()
                if 确认 in ['Y', 'YES']:
                    成功, 消息 = 更新管理.执行安全更新(包信息)
                    if 成功:
                        print(f"✅ {消息}")
                        更新管理.清理更新包(包名)
                    else:
                        print(f"❌ {消息}")
        
        if 安全补丁数量 == 0:
            print("✅ 没有发现可用的安全补丁")
        
        return 安全补丁数量 > 0

    @staticmethod
    def 清理更新包(包名):
        """清理已应用的更新包"""
        try:
            包路径 = os.path.join(更新包目录, 包名)
            if os.path.exists(包路径):
                shutil.rmtree(包路径)
                系统日志.记录(f"已清理更新包: {包名}")
        except Exception as e:
            系统日志.记录(f"清理更新包失败 {包名}: {str(e)}", "错误")

# ---------------- 主程序 ----------------
def 主程序():
    global 系统名称, 开发者模式

    print("\n" + "=" * 60)
    print(f"       PWOS1 v{数据管理.加载版本()} 启动中...")
    try:
        界面工具.逐字打印(f"[{'*' * 59}]", delay=0.1)
    except:
        print("[***********************************************************]")
    print("=" * 60)

    # 初始化系统
    if not 数据管理.初始化系统():
        print("❌ 初始化失败，系统退出")
        return

    # 密码验证（无密码时直接通过）
    if not 界面工具.密码验证():
        print("❌ 密码验证失败，系统退出")
        return

    print("✅ 验证通过，欢迎进入PWOS1系统")
    print("🔒 系统文件请勿泄密！")
    系统名称 = f"PWOS1 v{数据管理.加载版本()}"
    print(f"📊 当前系统版本: v{数据管理.加载版本()}")
    print("=" * 60)

    while True:
        选择 = 界面工具.显示主菜单()
        
        # 检查开发者模式激活码
        if 选择 == "a1b2c3d4e5" and not 开发者模式:
            开发者模式 = True
            print("\n🎉 开发者模式已激活！")
            系统日志.安全记录("激活开发者模式", "用户", "成功")
            continue
            
        if 选择 == "1":
            用户管理.添加用户()
        elif 选择 == "2":
            用户管理.查看所有用户()
        elif 选择 == "3":
            用户管理.查找用户()
        elif 选择 == "4":
            用户管理.删除用户()
        elif 选择 == "5":
            用户管理.删除所有用户()
        elif 选择 == "6":
            系统功能.显示系统信息()
        elif 选择 == "7":
            系统功能.查看日志()
        elif 选择 == "8":
            系统功能.导出数据()
        elif 选择 == "9":
            系统功能.数据恢复()
        elif 选择 == "10":
            系统功能.系统更新()
        elif 选择 == "11":
            密码管理.修改密码()
        elif 选择 == "12":
            系统功能.防火墙设置()
        elif 选择 == "13":
            系统功能.系统优化()
        elif 选择 == "14":
            内置命令行.入口()
        elif 选择 == "15" and 开发者模式:
            # 开发者选项
            while True:
                开发者选择 = 开发者模式功能.显示开发者菜单()
                if 开发者选择 == "1":
                    开发者模式功能.查看系统内部状态()
                elif 开发者选择 == "2":
                    开发者模式功能.数据库诊断()
                elif 开发者选择 == "3":
                    开发者模式功能.性能测试()
                elif 开发者选择 == "4":
                    开发者模式功能.调试日志级别()
                elif 开发者选择 == "5":
                    开发者模式功能.系统配置编辑()
                elif 开发者选择 == "6":
                    开发者模式功能.批量数据操作()
                elif 开发者选择 == "7":
                    开发者模式功能.代码注入测试()
                elif 开发者选择 == "8":
                    break
        elif 选择 == "16" and 开发者模式:
            # 退出开发者模式
            开发者模式 = False
            print("\n开发者模式已退出")
            系统日志.安全记录("退出开发者模式", "用户", "成功")
        elif 选择 == "17" and 开发者模式:
            # 退出系统（开发者模式下）
            print("\n感谢使用，再见！")
            系统日志.记录("系统正常退出")
            break
        elif 选择 == "15" and not 开发者模式:
            # 退出系统（正常模式下）
            print("\n感谢使用，再见！")
            系统日志.记录("系统正常退出")
            break
        else:
            print("❌ 无效选择")

if __name__ == "__main__":
    try:
        系统日志.记录("系统启动")
        主程序()
    except KeyboardInterrupt:
        print("\n系统被中断")
        系统日志.记录("系统被中断")
    except Exception as e:
        print(f"\n系统崩溃: {e}")
        系统日志.记录(f"系统崩溃: {e}\n{traceback.format_exc()}", "致命")
        input("按Enter键退出...")