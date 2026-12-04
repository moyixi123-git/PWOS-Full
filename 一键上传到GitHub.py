# -*- coding: utf-8 -*-
"""
PWOS 全家桶 —— 一键上传到 GitHub（无需 git，走 API）
=====================================================

使用方法（按顺序）：
  1. 在 GitHub 申请一个 fine-grained token：
     - 只授权这一个仓库（PWOS-Download）
     - 权限只勾选：Contents  ->  Read and Write
     - 有效期设最短
  2. 把 token 存到环境变量 GITHUB_TOKEN（不要写进脚本、不要贴聊天里）：
     - Windows CMD:        set GITHUB_TOKEN=你的token
     - Windows PowerShell: $env:GITHUB_TOKEN="你的token"
     - macOS / Linux:      export GITHUB_TOKEN="你的token"
  3. 把整个 PWOS-repo 文件夹放到任意目录，在本脚本所在文件夹打开命令行：
        python 一键上传到GitHub.py
  4. 脚本会先打印"即将创建仓库 PWOS-Download（公开）"并等你确认，
     确认后才开始上传。

只依赖 Python 标准库，无需 pip install 任何东西。
"""

import os
import sys
import json
import time
import base64
import urllib.request
import urllib.error

# ============ 配置（一般不用改）============
REPO_NAME = "PWOS-Download"      # 仓库英文名
REPO_DESC = "PWOS 全家桶：11 个系统的完整源码、教程与安装包"
PRIVATE = False                  # False = 公开仓库；想私有改成 True
API = "https://api.github.com"
BRANCH = "main"
SKIP_FILES = {"一键上传到GitHub.py", ".git", "__pycache__", ".DS_Store", "Thumbs.db"}
SKIP_DIRS = {".git", "__pycache__"}
RETRY = 3

# 每个系统的单独介绍（脚本会写入各系统文件夹的 README.md）
SYSTEM_INTRO = {
    "PWOS1": "# PWOS1 —— 教学级起点\n\n一切的起点。最基础的用户管理系统：添加/查找/删除用户、查看日志、导出恢复。\n密码明文存储在 `valid_passwords.json`，**无加密**。这里定义了整个家族 12 个类的雏形。\n\n- 主程序：`PWOS1.py`（2,743 行）\n- 运行：`python PWOS1.py`\n- 详细见 `使用教程.txt`\n",
    "PWOS2": "# PWOS2 —— 架构定型\n\n12 个中文类推倒重写为 46 个英文类。密码改为 PBKDF2 加盐哈希。引入 AI 助手与智能更新系统。\n\n- 主程序：`PWOS2.py`（16,844 行）\n- 运行：`python PWOS2.py`\n- 详细见 `使用教程.txt`\n",
    "PWOS3": "# PWOS3 —— 加密奠基\n\n**四层加密（QuadLayerEncryption）首次出现**，Fernet 加密落盘。脚本引擎诞生，STD 标准库（`std_lib.py`）可选安装。四层加密从这里一直沿用到第 6 代和 T 系统。\n\n- 主程序：`PWOS3.py`（18,622 行）\n- 依赖：`std_lib.py` 需与主程序同目录\n- 运行：`python PWOS3.py`\n- 详细见 `使用教程.txt`\n",
    "PWOS4": "# PWOS4 —— 国际化\n\n新增 4 个翻译类，中英双语一键切换、离线缓存。**暗号恢复机制首次出现**。T 系统就是以这一代为骨架改造的。\n\n- 主程序：`PWOS4.py`（40,724 行）\n- 运行：`python PWOS4.py`\n- 详细见 `使用教程.txt`\n",
    "PWOS5": "# PWOS5 —— 安全加固\n\n新增原生加密后端（NativeCrypto/SmartCrypto）、安全启动（SafeBootManager）、沙箱（SandboxEnvironment）等。还引入图像/GPU 处理。\n\n- 主程序：`PWOS5.py`（49,386 行）\n- 运行：`python PWOS5.py`\n- 详细见 `使用教程.txt`\n",
    "PWOS5i": "# PWOS5i —— AI 强化版\n\n5 代的 AI 强化版。类数量与 5 代完全相同，但 AI 相关代码从 552 处暴增到 4,752 处——i 即 intelligent。\n\n- 主程序：`PWOS5i.py`（49,376 行）\n- 运行：`python PWOS5i.py`\n- 详细见 `使用教程.txt`\n",
    "PWOS6": "# PWOS6 —— 主线集大成\n\n用户管理、备份中心、防火墙、AI 助手、更新系统、多语言全部拉满。加密仍为四层，多了一个机器绑定开关。\n\n- 主程序：`PWOS6.py`（74,000 行）\n- 运行：`python PWOS6.py`\n- 详细见 `使用教程.txt`\n",
    "PWOS6i": "# PWOS6i —— 主线顶点\n\n**七层加密 + MemoryGuard 内存保护**（禁 core dump、mlock 锁页、反调试告警）。扩展中心（输入 `ext`）：驾驶舱、Agent 四阶段、在线模型、天气、定位、局域网主控/被控、文件共享、硬件自适应。暗号恢复槽独立于口令、跨机器、带审计日志。\n\n- 主程序：`PWOS6i.py`（80,000 行）\n- 依赖：`std_lib.py`、`i18n_extra.*` 需与主程序同目录\n- 运行：`python PWOS6i.py`\n- 详细见 `使用教程.txt`\n",
    "PWOSE": "# PWOSE —— 嵌入式演示版\n\n模拟一块嵌入式板卡：用户管理、WiFi 扫描/连接、温湿度/气压/光照传感器日志、远程控制、脚本引擎。默认英文可切中文。在普通电脑上 WiFi/传感器显示 `unknown` 或 `0` 属正常。\n\n- 主程序：`PWOSE.py`（1,777 行）\n- 运行：`python PWOSE.py`\n- 详细见 `使用教程.txt`\n",
    "PWOSF": "# PWOSF —— 嵌入式正式版\n\nE 的重写版，类全部 `PWOSF` 前缀。增加存储管理（文件列表、备份、恢复、完整性检查、结构升级）和脚本超时保护。能上生产的版本。\n\n- 主程序：`PWOSF.py`（3,323 行）\n- 运行：`python PWOSF.py`\n- 详细见 `使用教程.txt`\n",
    "PWOST": "# PWOST —— 工具与协作专业版\n\n基于第 4 代改造——第 4 代 31 个核心类 100% 继承，另加 105 个独有类。核心特色：内网通讯（局域网广播发现、最多 5 台设备聊天/通话）、性能监控、专业脚本引擎、自建工具库（BloomFilter、AsyncExecutor、GPIO 等）。\n\n> ⚠️ 内网通讯会广播发现同网段设备，切勿在公司/公共网络随意开启。\n\n- 主程序：`PWOST.py`（53,396 行）\n- 运行：`python PWOST.py`\n- 详细见 `使用教程.txt`\n",
}


def api(method, path, data=None, raw=False):
    """调用 GitHub API，返回解析后的 JSON。"""
    url = API + path
    headers = {
        "Accept": "application/vnd.github+json",
        "Authorization": "Bearer " + TOKEN,
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "PWOS-Uploader",
    }
    body = None
    if data is not None:
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=body, headers=headers, method=method)
    last_err = None
    for attempt in range(RETRY):
        try:
            with urllib.request.urlopen(req, timeout=120) as resp:
                text = resp.read().decode("utf-8", "replace")
                return json.loads(text) if text else {}
        except urllib.error.HTTPError as e:
            detail = e.read().decode("utf-8", "replace")[:300]
            last_err = "HTTP %d: %s" % (e.code, detail)
            if e.code in (401, 403):
                raise RuntimeError("认证失败或权限不足（%s）。请检查 token 是否有效、是否勾选 Contents 读写权限。" % last_err)
            if e.code == 422 and "already exists" in detail:
                return {"__already_exists__": True}
        except Exception as e:
            last_err = str(e)
        time.sleep(2 * (attempt + 1))
    raise RuntimeError("请求失败（已重试 %d 次）：%s" % (RETRY, last_err))


def get_login():
    me = api("GET", "/user")
    login = me.get("login")
    if not login:
        raise RuntimeError("无法获取账号信息，token 可能无效。返回：%s" % me)
    return login


def create_repo(owner):
    print("\n[1/4] 创建仓库 %s ..." % REPO_NAME)
    res = api("POST", "/user/repos", {
        "name": REPO_NAME,
        "description": REPO_DESC,
        "private": PRIVATE,
        "auto_init": False,
    })
    if res.get("__already_exists__"):
        print("      仓库已存在，将直接向其中上传文件。")
    else:
        print("      仓库创建成功：%s" % res.get("html_url", ""))
    return "%s/%s" % (owner, REPO_NAME)


def upload_file(full_repo, path, content_bytes, message):
    """通过 Contents API 上传单个文件；path 为仓库内相对路径。"""
    encoded = base64.b64encode(content_bytes).decode("ascii")
    import urllib.parse
    url_path = "/repos/%s/contents/%s" % (full_repo, urllib.parse.quote(path, safe="/"))
    data = {"message": message, "content": encoded, "branch": BRANCH}
    api("PUT", url_path, data)


def collect_files(root):
    """收集需要上传的文件，返回 [(相对路径, 绝对路径), ...]"""
    result = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for fn in filenames:
            if fn in SKIP_FILES:
                continue
            ap = os.path.join(dirpath, fn)
            rel = os.path.relpath(ap, root).replace(os.sep, "/")
            result.append((rel, ap))
    return result


def main():
    global TOKEN
    TOKEN = os.environ.get("GITHUB_TOKEN", "").strip()
    if not TOKEN:
        print("错误：未找到环境变量 GITHUB_TOKEN。")
        print("请先申请 fine-grained token 并设置环境变量（见脚本顶部说明）。")
        sys.exit(1)

    print("=" * 56)
    print(" PWOS 全家桶 一键上传到 GitHub")
    print("=" * 56)
    print("Token 已读取（长度 %d，不会显示内容）" % len(TOKEN))

    try:
        owner = get_login()
    except Exception as e:
        print("获取账号失败：", e)
        sys.exit(1)
    print("已确认账号：%s" % owner)

    print("\n即将创建仓库：%s（%s）" % (REPO_NAME, "私有" if PRIVATE else "公开"))
    confirm = input("确认继续？输入 yes 回车：").strip().lower()
    if confirm != "yes":
        print("已取消，未做任何改动。")
        sys.exit(0)

    full_repo = create_repo(owner)

    # 收集文件
    root = os.path.dirname(os.path.abspath(__file__))
    files = collect_files(root)

    # 注入每个系统的单独介绍 README
    injected = []
    for sysname, intro in SYSTEM_INTRO.items():
        d = os.path.join(root, "systems", sysname)
        if os.path.isdir(d):
            rp = os.path.join(d, "README.md")
            with open(rp, "w", encoding="utf-8") as f:
                f.write(intro)
            injected.append("systems/%s/README.md" % sysname)

    # 上传顺序：README 优先（建立 main 分支），然后其余
    ordered = sorted(files, key=lambda x: (x[0] != "README.md", x[0]))
    total = len(ordered)
    print("\n[2/4] 开始上传，共 %d 个文件 ..." % total)

    done = 0
    for rel, ap in ordered:
        try:
            with open(ap, "rb") as f:
                data = f.read()
            upload_file(full_repo, rel, data, "Upload %s" % rel)
            done += 1
            print("  [%d/%d] OK  %s" % (done, total, rel))
        except Exception as e:
            print("  [%d/%d] 失败 %s -> %s" % (done + 1, total, rel, e))
            retry = input("  重试该文件？(y/N): ").strip().lower()
            if retry == "y":
                try:
                    with open(ap, "rb") as f:
                        data = f.read()
                    upload_file(full_repo, rel, data, "Upload %s" % rel)
                    done += 1
                    print("  [%d/%d] OK(重试) %s" % (done, total, rel))
                except Exception as e2:
                    print("  仍失败，跳过：", e2)
            else:
                print("  已跳过")

    print("\n[3/4] 上传完成：%d/%d 个文件" % (done, total))
    print("[4/4] 全部完成！")
    print("\n仓库地址：https://github.com/%s" % full_repo)
    print("（刚创建的仓库可能需要几秒才能在页面显示）")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n已中断。")
