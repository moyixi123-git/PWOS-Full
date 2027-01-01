<div align="center">

# PWOS 全家桶 · 系统下载仓库
### PWOS Full Collection · System Download Repository

&nbsp;

🇨🇳 [中文](#chinese) 　 | 　 🇺🇸 [English](#english)

&nbsp;

> 本仓库收录 PWOS 项目 **全部 11 个系统** 的完整源码、教程与原始安装包。
> This repository contains the **complete source code, tutorials and original installers** of **all 11 systems** in the PWOS project.

</div>

---

<a id="chinese"></a>

## 🇨🇳 中文版

> PWOS 是一套用 Python 编写的「模拟操作系统」教学/爱好者项目，并非真正的操作系统，而是模拟命令行操作的程序集合——用户管理、文件系统、防火墙、脚本引擎、AI 助手、七层加密等。

> 📢 **账号名已更新**：本仓库所属账号已由 `moyixi123-git` 更名为 **`pwos-io`**。旧链接会自动跳转到新地址，访问时请留意新名称。
> Account renamed: `moyixi123-git` → **`pwos-io`**. Old links redirect automatically.
> 🆕 **2027 新年版（2027-01-01）**：`PWOSA` 新增三档加密等级（主菜单输入 `enc`：A 级零恢复 / 标准级可恢复 / 无加密保护需大写 `YES`），并修复版本号字典序误判、`OSError` 漏网、多语言混排与菜单冗余标注。[补丁说明](docs/patches/PWOSA-2027-NewYear-补丁说明.md) · [完整 DIFF](docs/patches/PWOSA-2027-NewYear-补丁.diff)

> 🌐 **项目展示页 / Showcase**：https://pwos-io.github.io/PWOS-Full/ （含两年完整编年史）

### 30 秒跑起来

```bash
git clone https://github.com/pwos-io/PWOS-Full.git && cd PWOS-Full
python3 systems/PWOSA/PWOSA.py
```

手机 Termux：`pkg install python -y && termux-setup-storage`，再执行上面第二行即可。Python 3.8+，起步零第三方依赖，不用联网。

### 它不是纸面项目

- **一部能跑的 Python 演进史**：从 1 代 2,700 行的 12 个类骨架，一路长到 A 系统 81,000 行、114 个类、七层加密 + 内存保护 + AI 底座，想学哪一段就打开哪一代。
- **真的接过硬件**：树莓派 5 + Pico + GPS 做过小车定位；6i + 30 个 GPS 节点画过 300㎡ 全屋坐标热力图。
- **手机、局域网都能玩**：A 系统带 21 项扩展菜单、`.pwos` 脚本引擎、主控/被控互传文件、AI 助手与多语言包。
- **永久免费开源**，附一键安装器、MD5/SHA256 校验值和中英双语教程。

> 第一次上手建议直接从 **PWOSA（A 系统）** 进，其余 11 个系统按代际排好，一视同仁。

---

### 一、系统一览表

| 系统 | 定位 | 加密体系 | 源码规模 | 特点 |
|---|---|---|---|---|
| **PWOS1** | 教学级起点 | 无（明文密码） | 2,743 行 | 12 个中文类骨架，一切的起点 |
| **PWOS2** | 架构定型 | PBKDF2 哈希 | 16,844 行 | 46 个英文类，AI 助手、智能更新 |
| **PWOS3** | 加密奠基 | 四层加密（首次） | 18,622 行 | 脚本引擎诞生，STD 标准库 |
| **PWOS4** | 国际化 | 四层加密 | 40,724 行 | 中英双语翻译、暗号恢复机制 |
| **PWOS5** | 安全加固 | 四层 + 原生后端 | 49,386 行 | 沙箱、安全启动、GPU/图像 |
| **PWOS5i** | AI 强化 | 四层加密 | 49,376 行 | AI 代码 ×8.5，i 版 |
| **PWOS6** | 主线集大成 | 四层加密 | 74,000 行 | 功能最全的主线版 |
| **PWOS6i** | 主线顶点 | **七层 + 内存保护** | 80,000 行 | 扩展中心、Agent、硬件自适应 |
| **PWOSE** | 嵌入式演示 | — | 1,777 行 | WiFi/传感器/远程控制 |
| **PWOSF** | 嵌入式正式版 | — | 3,323 行 | 存储管理、完整性检查、备份恢复 |
| **PWOST** | 工具与协作 | 四层加密 | 53,396 行 | 内网通讯、通话、性能监控 |
| **PWOSA** ✅ | 新架构·全平台 | 七层（四层为其兼容子类） | 81,511 行 | 6i+T 融合、AI 驱动、114 个类（正式版） |

> ✅ **PWOSA（A 系统）已通过完整测试，正式发布**。全套配套文件（使用教程、STD 标准库、多语言包）已补齐，与其他系统一视同仁。

---

### 二、演进路线

```
1代  明文密码 · 12类骨架 · 教学级
 ↓
2代  架构定型 · PBKDF2哈希 · 23类扩充
 ↓
3代  四层加密诞生 ★ · 脚本引擎 · STD库
 ↓
4代  在线翻译 · 暗号恢复 · T系统的改造底版
 ↓
5代  原生加密后端 · 沙箱 · 安全启动
 ↓
5i   AI能力强化包
 ↓
6代 → 6i  七层加密+内存保护 ★ · 扩展中心
 ↓
A 系统  新架构 · 全平台 · 6i+T 融合 · AI 驱动 ★★（正式发布）
```

三条平行血脉：

- **数字主线**：1 → 2 → 3 → 4 → 5 → 5i → 6 → 6i（用户管理 → 安全 → AI 的纵向深度）
- **字母分支**：E / F（嵌入式方向）、T（工具协作方向，基于第 4 代改造）
- **新纪元**：A 系统（6i 与 T 的融合，全新架构，全平台）

---

### 三、目录结构

```
PWOS-Full/
├── README.md                    # 本文件：总览、表格、注意事项（中英双语）
├── installer/                   # 原始交付文件
│   ├── PWOS_系统自动安装器.py    # 跨平台安装器（内嵌全部11个系统）
│   ├── PWOS_系统自动安装器.msi   # Windows 安装包
│   ├── PWOS_系统自动安装器_使用说明.txt
│   ├── PWOS_系统自动安装器_校验.txt   # MD5 / SHA256 校验值
│   └── PWOS_系统自动安装器_双层压缩版.7z  # 15MB 双层7z整合包（含 exe/msi/py）
└── systems/                     # 各系统源码（每个系统独立文件夹）
    ├── PWOS1/  { PWOS1.py, 使用教程.txt }
    ├── PWOS2/  { PWOS2.py, 使用教程.txt }
    ├── PWOS3/  { PWOS3.py, std_lib.py, 使用教程.txt }
    ├── PWOS4/  { PWOS4.py, std_lib.py, i18n_extra.*, 使用教程.txt }
    ├── PWOS5/  { ... }
    ├── PWOS5i/ { ... }
    ├── PWOS6/  { ... }
    ├── PWOS6i/ { ... }
    ├── PWOSE/  { PWOSE.py, 使用教程.txt }
    ├── PWOSF/  { PWOSF.py, 使用教程.txt }
    ├── PWOST/  { PWOST.py, i18n_extra.*, 使用教程.txt }
    └── PWOSA/  { PWOSA.py, std_lib.py, i18n_extra.*, 使用教程.txt }  ✅ 正式版
```

每个系统文件夹内：

- `<系统名>.py` —— 主程序
- `使用教程.txt` —— 该系统的详细说明
- `std_lib.py` —— 可选标准库（部分系统）
- `i18n_extra.py / .json` —— 多语言资源（部分系统）

---

### 四、各系统单独介绍

进入对应文件夹查看 `使用教程.txt`，以下为简述：

#### PWOS1
一切的起点。最基础的用户管理系统：添加/查找/删除用户、查看日志、导出恢复。密码是明文存储在 `valid_passwords.json`，无加密。定义了整个家族的 12 个类的雏形。

#### PWOS2
架构定型的一代。12 个中文类全部推倒重写为 46 个英文类（`CommandLine`、`DataManagement` 等）。密码改为 PBKDF2 加盐哈希。引入 AI 助手和智能更新系统。

#### PWOS3
加密奠基的一代。**四层加密（`QuadLayerEncryption`）首次出现**，Fernet 加密落盘，脚本引擎诞生，STD 标准库（`std_lib.py`）可选安装。四层加密从这里一直沿用到第 6 代和 T 系统。

#### PWOS4
国际化的一代。新增 4 个翻译类（`EnhancedTranslator`、`OnlineTranslator`、`TranslationCache`、`LanguageSwitcher`），中英双语一键切换、离线缓存。**暗号恢复机制也首次在这一代出现**。T 系统就是以这一代为骨架改造的。

#### PWOS5
安全加固的一代。新增 `NativeCrypto`、`SmartCrypto`（原生加密后端）、`SafeBootManager`（安全启动）、`SandboxEnvironment`（沙箱）、`BuiltinScriptManager`、`ConfigManager`。还引入图像/GPU 处理。

#### PWOS5i
5 代的 AI 强化版。类数量与 5 代完全相同，但 AI 相关代码从 552 处暴增到 4,752 处——i 即 intelligent。为 6i 的 AI 大爆发埋下伏笔。

#### PWOS6
主线的集大成版。用户管理、备份中心、防火墙、AI 助手、更新系统、多语言全部拉满。但加密仍是四层，并多了一个"机器绑定开关"。

#### PWOS6i
主线顶点。七层加密（熵源/口令/设备/混合/包裹/数据完整性/内存）+ `MemoryGuard` 内存保护（禁 core dump、mlock 锁页、反调试告警）。扩展中心（输入 `ext`）：驾驶舱、Agent 四阶段、轻量在线模型、天气、定位、局域网主控/被控、文件共享、硬件自适应。暗号恢复槽独立于口令、跨机器、带审计日志。

#### PWOSE
嵌入式/边缘系统演示版。模拟一块嵌入式板卡：用户管理、WiFi 扫描/连接、温湿度/气压/光照传感器日志、远程控制、脚本引擎。默认英文可切中文。在普通电脑上 WiFi/传感器显示 `unknown` 或 `0` 属正常。

#### PWOSF
嵌入式 v1.0 正式版。E 的重写版——类全部 `PWOSF` 前缀。在 E 基础上加了存储管理（文件列表、备份、恢复、完整性检查、结构升级）和脚本超时保护。能上生产的版本。

#### PWOST
工具与协作专业版。基于第 4 代改造——第 4 代的 31 个核心类 100% 继承，另加 105 个独有类。核心特色：内网通讯（局域网广播发现、最多 5 台设备聊天/通话）、性能监控（CPU/内存/进程）、专业脚本引擎、自建工具库（BloomFilter、AsyncExecutor、EventBus、GPIO 等）。网络安全提醒：内网通讯会广播发现同网段设备，切勿在公司/公共网络随意开启。

#### PWOSA（A 系统）✅ 正式版
全新架构的新纪元作品，6i 与 T 的融合。主程序 8 万行、114 个类，AI 相关命中 6,700 余处——AI 不再是某个功能，而是整个系统的底座。加密上把 `QuadLayerEncryption`（四层）做成 `SevenLayerEncryption`（七层）的子类，一套代码两种强度、向下兼容。全平台设计（Windows/Linux + 云 + 跨平台），标准库 `std_lib.py` 独立模块化。**已通过完整测试，正式发布**，配套文件与其他系统一视同仁：使用教程、STD 标准库、多语言包（简中/繁中/英/日/韩）齐全。详见本目录的《使用教程.txt》。

---

### 五、注意事项

**运行方式**
```bash
python3 systems/PWOS6i/PWOS6i.py
```
`std_lib.py`、`i18n_extra.*` 需与主程序放在同一目录。需要 Python 3.8+。

**安全提醒**
1. **校验值**：`installer/PWOS_系统自动安装器_校验.txt` 提供 MD5/SHA256。注意——校验值只能证明文件与打包时一致，**不能证明来源可信**。
2. **MSI 未签名**：Windows SmartScreen/杀软可能报警，属正常现象。
3. **首次启动可空密码进入**：6i 教程写明连续两次回车可空密码进入（会记日志）。建议设置密码。
4. **敏感权限功能**：6i 的"主控/被控""定位""麦克风""摄像头"、T 的"内网通讯"，建议在虚拟机或隔离环境试用，不要在主力机授权。
5. **1 代密码是明文**：仅作教学演示，不要存放真实数据。

**加密体系差异**
- 1 代：无加密，明文密码
- 2 代：PBKDF2 哈希
- 3~6 代 / T：四层加密
- 6i：七层加密 + 内存保护

---

### 六、免责声明

本项目为个人学习/教学性质的模拟系统，非真实操作系统。涉及网络、加密、权限等功能仅供学习研究，请在隔离/可信环境中使用。


<a id="sponsor"></a>

### 七、支持项目

如果 PWOS 全家桶对你的学习或研究有帮助，欢迎通过**支付宝**打赏支持开发。你的每一份支持，都是我持续维护与改进的动力。

<div align="center">

| 支付宝收款码 |
|:---:|
| <img src="assets/alipay-qrcode.png" alt="支付宝收款码" width="220"> |

</div>

> 打赏完全自愿，与任何软件功能无关。PWOS 全家桶、融合安装器及全部源码**永久免费开源**。

---

---
---

<a id="english"></a>

## 🇺🇸 English Version

> PWOS is an "operating system simulator" educational/hobby project written in Python. It is **not a real operating system**, but a collection of programs that simulate command-line operations — user management, file systems, firewall, script engine, AI assistant, seven-layer encryption, and more.

> 🆕 **2027 New Year Edition (2027-01-01)**: `PWOSA` adds three encryption levels (main menu `enc`: A = zero-recovery, STANDARD = recoverable, NONE = type uppercase `YES`), plus fixes for version string comparison, `OSError` handling, mixed-language UI and menu tags. [Patch notes](docs/patches/PWOSA-2027-NewYear-%E8%A1%A5%E4%B8%81%E8%AF%B4%E6%98%8E.md)

### Try it in 30 seconds

```bash
git clone https://github.com/pwos-io/PWOS-Full.git && cd PWOS-Full
python3 systems/PWOSA/PWOSA.py
```

On Android/Termux: `pkg install python -y && termux-setup-storage`, then run the second line above. Python 3.8+, no third-party dependencies to get started, works offline.

### More than a paper project

- **A runnable history of Python engineering**: from Gen 1 (2,700 lines, 12 class skeletons) to A System (81,000 lines, 114 classes, seven-layer encryption, memory guard, AI-driven core). Open any generation you want to study.
- **Real hardware, real data**: a Raspberry Pi 5 + Pico + GPS rover, and a 300 m² indoor coordinate heatmap built with 6i + 30 GPS nodes.
- **Phone & LAN ready**: A System ships 21 extension menus, a `.pwos` script engine, master/controlled file transfer, AI assistant and multi-language packs.
- **Free and open source forever**, with a one-click installer, MD5/SHA256 checksums and bilingual guides.

> New here? Start with **PWOSA (A System)**. The other 11 systems are organized by generation and treated equally.

---

### 1. System Overview

| System | Role | Encryption | Lines of Code | Highlights |
|---|---|---|---|---|
| **PWOS1** | Teaching starter | None (plaintext password) | 2,743 | 12 Chinese class skeletons, the origin of it all |
| **PWOS2** | Architecture defined | PBKDF2 hashing | 16,844 | 46 English classes, AI assistant, smart update |
| **PWOS3** | Encryption foundation | Four-layer (first ever) | 18,622 | Script engine born, STD standard library |
| **PWOS4** | Internationalization | Four-layer | 40,724 | Chinese/English switching, secret-phrase recovery |
| **PWOS5** | Security hardening | Four-layer + native backend | 49,386 | Sandbox, secure boot, GPU/image processing |
| **PWOS5i** | AI enhanced | Four-layer | 49,376 | AI code ×8.5, the "i" edition |
| **PWOS6** | Mainline culmination | Four-layer | 74,000 | Most feature-complete mainline build |
| **PWOS6i** | Mainline peak | **Seven layers + memory protection** | 80,000 | Extension center, Agent, hardware adaptation |
| **PWOSE** | Embedded demo | — | 1,777 | WiFi / sensors / remote control |
| **PWOSF** | Embedded production | — | 3,323 | Storage management, integrity check, backup & restore |
| **PWOST** | Tools & collaboration | Four-layer | 53,396 | LAN messaging, calls, performance monitoring |
| **PWOSA** ✅ | New architecture · All-platform | Seven-layer (four-layer as subclass) | 81,511 | 6i+T fusion, AI-driven, 114 classes (official release) |

> ✅ **PWOSA (A System) has passed full testing and is now officially released.** Its complete companion files (user guide, STD library, multi-language pack) are included — treated equally with every other system.

---

### 2. Evolution Roadmap

```
Gen 1   Plaintext password · 12 class skeletons · teaching level
  ↓
Gen 2   Architecture defined · PBKDF2 hashing · expanded classes
  ↓
Gen 3   Four-layer encryption born ★ · script engine · STD library
  ↓
Gen 4   Online translation · secret recovery · blueprint for T
  ↓
Gen 5   Native crypto backend · sandbox · secure boot
  ↓
5i      AI capability boost pack
  ↓
Gen 6 → 6i   Seven-layer encryption + memory protection ★ · extension center
  ↓
A System     New architecture · All-platform · 6i+T fusion · AI-driven ★★ (officially released)
```

Three parallel bloodlines:

- **Numeric mainline**: 1 → 2 → 3 → 4 → 5 → 5i → 6 → 6i (depth in user management → security → AI)
- **Letter branches**: E / F (embedded direction), T (tools & collaboration, rebuilt from Gen 4)
- **New era**: A System (fusion of 6i and T, brand-new architecture, all-platform)

---

### 3. Directory Structure

```
PWOS-Full/
├── README.md                    # This file: overview, tables, notes (bilingual)
├── installer/                   # Original delivery files
│   ├── PWOS_系统自动安装器.py    # Cross-platform installer (embeds all 11 systems)
│   ├── PWOS_系统自动安装器.msi   # Windows installer package
│   ├── PWOS_系统自动安装器_使用说明.txt
│   ├── PWOS_系统自动安装器_校验.txt   # MD5 / SHA256 checksums
│   └── PWOS_系统自动安装器_双层压缩版.7z  # 15MB dual-layer 7z pack (exe/msi/py)
└── systems/                     # Source of each system (one folder per system)
    ├── PWOS1/  { PWOS1.py, 使用教程.txt }
    ├── PWOS2/  { PWOS2.py, 使用教程.txt }
    ├── PWOS3/  { PWOS3.py, std_lib.py, 使用教程.txt }
    ├── PWOS4/  { PWOS4.py, std_lib.py, i18n_extra.*, 使用教程.txt }
    ├── PWOS5/  { ... }
    ├── PWOS5i/ { ... }
    ├── PWOS6/  { ... }
    ├── PWOS6i/ { ... }
    ├── PWOSE/  { PWOSE.py, 使用教程.txt }
    ├── PWOSF/  { PWOSF.py, 使用教程.txt }
    ├── PWOST/  { PWOST.py, i18n_extra.*, 使用教程.txt }
    └── PWOSA/  { PWOSA.py, std_lib.py, i18n_extra.*, 使用教程.txt }  ✅ official
```

Inside each system folder:

- `<SystemName>.py` — main program
- `使用教程.txt` — detailed tutorial for that system (in Chinese)
- `std_lib.py` — optional standard library (some systems)
- `i18n_extra.py / .json` — multilingual resources (some systems)

---

### 4. Individual System Introductions

Open the corresponding folder and read `使用教程.txt`. Short summaries below:

#### PWOS1
The origin. The most basic user management system: add / find / delete users, view logs, export & restore. Passwords are stored in plaintext in `valid_passwords.json`, no encryption. Defines the prototype of the 12 classes for the whole family.

#### PWOS2
The generation that defined the architecture. All 12 Chinese classes were rewritten into 46 English classes (`CommandLine`, `DataManagement`, etc.). Passwords switched to PBKDF2 salted hashing. Introduced the AI assistant and smart update system.

#### PWOS3
The foundation of encryption. **Four-layer encryption (`QuadLayerEncryption`) appeared for the first time**, Fernet encryption at rest, script engine born, STD standard library (`std_lib.py`) optionally installable. Four-layer encryption carried from here through Gen 6 and the T system.

#### PWOS4
The internationalized generation. Added 4 translation classes (`EnhancedTranslator`, `OnlineTranslator`, `TranslationCache`, `LanguageSwitcher`), one-click Chinese/English switching with offline cache. **The secret-phrase recovery mechanism also debuted in this generation.** The T system was rebuilt on this generation as its blueprint.

#### PWOS5
The security-hardened generation. Added `NativeCrypto`, `SmartCrypto` (native crypto backend), `SafeBootManager` (secure boot), `SandboxEnvironment` (sandbox), `BuiltinScriptManager`, `ConfigManager`. Also introduced image / GPU processing.

#### PWOS5i
The AI-enhanced edition of Gen 5. Same number of classes as Gen 5, but AI-related code exploded from 552 to 4,752 occurrences — "i" stands for intelligent. Paved the way for the AI explosion in 6i.

#### PWOS6
The culmination of the mainline. User management, backup center, firewall, AI assistant, update system and multilingual support all maxed out. Encryption is still four-layer, with an extra "machine binding switch".

#### PWOS6i
The peak of the mainline. Seven-layer encryption (entropy source / password / device / hybrid / wrapping / data integrity / memory) + `MemoryGuard` memory protection (disable core dumps, mlock page locking, anti-debugging alerts). Extension center (type `ext`): cockpit, Agent four stages, lightweight online models, weather, location, LAN master/controlled, file sharing, hardware adaptation. Secret-phrase recovery slot independent of the password, cross-machine, with an audit log.

#### PWOSE
Embedded / edge system demo. Simulates an embedded board: user management, WiFi scan / connect, temperature / humidity / pressure / light sensor logs, remote control, script engine. Defaults to English, switchable to Chinese. On a regular PC, WiFi / sensors showing `unknown` or `0` is normal.

#### PWOSF
Embedded v1.0 production release. A rewrite of E — all classes prefixed with `PWOSF`. Adds storage management (file list, backup, restore, integrity check, structure upgrade) and script timeout protection on top of E. A production-ready build.

#### PWOST
Tools & collaboration professional edition. Rebuilt from Gen 4 — 100% of Gen 4's 31 core classes inherited, plus 105 unique classes. Core features: LAN messaging (broadcast discovery, chat / calls with up to 5 devices), performance monitoring (CPU / memory / processes), professional script engine, self-built tool library (BloomFilter, AsyncExecutor, EventBus, GPIO, etc.). Security note: LAN messaging broadcasts to discover devices on the same subnet — do not enable it casually on corporate or public networks.

#### PWOSA (A System) ✅ Official release
A new-era work with a brand-new architecture — the fusion of 6i and T. Main program of 80,000 lines and 114 classes, with over 6,700 AI-related hits — AI is no longer a single feature but the very foundation of the system. On encryption, `QuadLayerEncryption` (four-layer) is made a subclass of `SevenLayerEncryption` (seven-layer): one codebase, two strengths, fully backward-compatible. All-platform design (Windows / Linux + cloud + cross-platform), with the standard library `std_lib.py` split out into a modular component. **Fully tested and officially released**, with companion files treated equally with every other system: user guide, STD library, and multi-language pack (Simplified Chinese / Traditional Chinese / English / Japanese / Korean). See 《使用教程.txt》 in this directory for details.

---

### 5. Notes & Cautions

**How to run**
```bash
python3 systems/PWOS6i/PWOS6i.py
```
`std_lib.py` and `i18n_extra.*` must be placed in the same directory as the main program. Requires Python 3.8+. For the latest A System: `python3 systems/PWOSA/PWOSA.py`.

**Security notes**
1. **Checksums**: `installer/PWOS_系统自动安装器_校验.txt` provides MD5 / SHA256. Note — checksums only prove the files match what was packaged, **not that the source is trustworthy**.
2. **Unsigned MSI**: Windows SmartScreen / antivirus may raise alerts; this is normal.
3. **Empty password on first launch**: the 6i tutorial states that pressing Enter twice allows empty-password entry (logged). Setting a password is recommended.
4. **Sensitive-permission features**: 6i's "master / controlled", "location", "microphone", "camera" and T's "LAN messaging" should be tried in a virtual machine or isolated environment — do not grant permission on your main machine.
5. **Gen 1 passwords are plaintext**: for teaching demonstration only — do not store real data.

**Encryption differences**
- Gen 1: no encryption, plaintext password
- Gen 2: PBKDF2 hashing
- Gen 3~6 / T: four-layer encryption
- 6i: seven-layer encryption + memory protection

---

### 6. Disclaimer

This project is a personal learning / teaching simulator, not a real operating system. Features involving networking, encryption and permissions are for study and research only — please use them in an isolated / trusted environment.

<a id="sponsor-en"></a>

### 7. Support this Project

If the PWOS full collection has helped your learning or research, feel free to support development via **Alipay**. Every bit of support keeps me maintaining and improving the project.

<div align="center">

| Alipay QR Code |
|:---:|
| <img src="assets/alipay-qrcode.png" alt="Alipay QR code" width="220"> |

</div>

> Donation is entirely voluntary and unrelated to any software feature. The whole PWOS collection, the hybrid installer and all source code are **free and open source forever**.

