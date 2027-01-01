# PWOSA 2027 新年版补丁说明

## 一、来源与版本核对

- **官网源**：`https://raw.githubusercontent.com/pwos-io/PWOS-Full/main/`
- **在线清单**：`manifest.json`（生成于 `2026-12-16T08:54:05Z`，共 45 个文件）
- **重新下载**：`systems/PWOSA/` 下 5 个文件全部重下并做 **SHA-256 逐项校验，5/5 通过**

| 文件 | 大小 | 校验 |
|---|---|---|
| `PWOSA.py` | 3,840,744 B（原版） | ✅ |
| `std_lib.py` | 150,715 B | ✅ |
| `i18n_extra.py` | 4,801 B（原版） | ✅ |
| `i18n_extra.json` | 267,845 B | ✅ |
| `使用教程.txt` | 12,353 B | ✅ |

**与本地文件的差异**：官网版 `PWOSA.py` 与 `/workspace/PWOS-repo/systems/PWOSA/PWOSA.py` 完全一致；`/workspace/A系统_修复版/PWOSA.py` 比官网版少 1,620 字节，是较早的 12 月快照。官网最新版**已包含**此前修好的 `LibraryManager.check_all_libraries()` 双 `except (ImportError, OSError)`。

> 源码结构说明：`PWOSA.py` 内含一份大体积「源码自备份字符串」，因此以下所有修改均**同步作用于可执行代码与自备份字符串两处**，避免镜像自检出现版本漂移。

---

## 二、本次修复的逻辑问题

### 1. 版本号用字符串字典序比较 → 新版本被误判为"版本过低"

- **位置**：`SmartLibraryManagement.check_version()`、`LibraryManager._wheel_version_ok()`
- **根因**：原代码 `return version >= min_version` 直接比字符串。`"10.0.0" >= "4.0.0"` 为 `False`（因为 `'1' < '4'`），`"0.10.0" >= "0.4.0"` 同样为 `False`。结果：装了较新版本反被标 `[WARN] 版本可能过低` 并塞进缺失列表。
- **连带问题**：`_wheel_version_ok()` 用 `str.isdigit()` 拼接所有数字，`1.2.3rc1` 被解析成 `[1, 2, 31]`，误判高于 `1.2.3`。
- **修复**：新增 `_version_tuple()` / `_version_ge()`，按数值段比较并处理 `dev/a/b/rc`（低于正式版）、`post`（高于正式版）；`check_version()` 与 `_wheel_version_ok()` 统一复用，同时把裸 `except:` 收窄为 `except Exception:`。

### 2. 底层系统库缺失时抛 `OSError` 逃逸 → 功能被安全引导误禁用

- **位置**：`SmartLibraryManagement.check_library_safe()`、`check_library_normal()`、`check_and_import()`、`AIAssistant._require_lib()`（共 6 处可执行代码 + 6 处自备份）
- **根因**：12 月已修 `check_all_libraries()`，但同源的库检测入口仍只捕 `ImportError`。在安卓 Termux 上 `sounddevice` 已安装而 PortAudio 系统库缺失时，`__import__` 抛的是 `OSError`，异常逃到 `SafeBootManager.safe_call()`，被判为"功能崩溃"直接禁用整项功能——这就是"放行后又被再次禁用"的漏网路径。
- **修复**：6 处统一改为 `except (ImportError, OSError)`，并在提示里显示底层原因（如 `PortAudio library not found`），不再让异常逃逸。

### 3. 库管理交互遇到 EOF / Ctrl+C 异常逃逸

- **位置**：`LibraryManager.check_all_libraries()` 与 `offline_install_wheel()` 的 `input()`
- **修复**：包裹 `try / except (EOFError, KeyboardInterrupt)`，打印 `[取消]` 后正常返回。

### 4. 语言切换时中 / 英 / 目标语三语混排

- **位置**：`i18n_extra.py` 的 `_apply()`、`PWOSA.py` 的 `_ext_tr()` 与 `_a_t()`
- **根因**：主词库 `_BASE_TRANSLATIONS` 五语各 1423 条、其实齐全，但三个「英文覆盖层」的生效条件写的是**「非简体中文就套英文」**（`if lang.startswith("zh"): return text` / `return zh if ... else en`）。于是切到 `zh-TW` / `ja-JP` / `ko-KR` 时，`i18n_extra.json`（3677 条英文）、`_EXT_EN`、`_a_t` 会强行把大量中文替换成英文，再叠上主词库的目标语言译文与未覆盖中文 → 屏幕上中英日/韩混成一锅。
- **修复**：三处条件统一收紧为**仅 `en-*` 启用英文覆盖层**，其余语言直接交回主词库翻译，不再被英文层污染。
- **如实说明**：`ja-JP` 核心词库中有 **1287 / 1423 条本身仍是中文原文**（历史词库内容缺口，不是逻辑 bug）；本次修掉的是"英文乱入"这一逻辑漏洞，日语词条翻译完整度需后续补词库或开启在线翻译解决。

### 5. EXT / A 联合中心菜单项后面的冗余标注

- **位置**：`PWOSAExtensions.main_menu()`（可执行 + 自备份各一份）
- **清理项**：`1. 统一驾驶舱（A + 6i + T）`、`2. 内网通讯（T 能力）`、`3. 性能监控（T 能力）`、`4. 一键健康体检（新）`、`5. 数据快照与校验（新）`、`6. 翻译审计（新）`、`7. 发布清单/哈希助手（新）` 及对应英文 `(A + 6i + T)` / `(T feature)` / `(new)`，共 7 条 × 中英 × 两处镜像。
- **效果**：只保留编号与功能名，例如 `4. 一键健康体检` / `4. One-click health check`。

---

## 三、新增功能：三档加密等级切换

新增 `EncryptionLevelManager`，复用现有七层加密的 v2 密钥文件「槽位制」（`password` / `machine` / `recovery`），**只重建槽位策略、不触碰已加密的用户数据、不另造加密原语**。

| 等级 | 槽位策略 | 语义 |
|---|---|---|
| **A 级（最高）** | 仅 `password` + 用户自设 `recovery` 暗号槽，**移除 `machine` 槽** | 密码或暗号可解；两者俱忘 = 永久不可解，官方/设备级也无后门 |
| **标准级（默认）** | `password` / `recovery` + `machine` 设备级槽 | 当前行为，支持暗号与设备级/官方恢复 |
| **无加密保护** | 仅 `machine` 槽，清空口令与暗号 | 本机直接进，官方手段可恢复；**需手打大写 `YES` 确认** |

**入口**：主菜单新增 `enc / 加密等级切换`（F8 菜单自定义自动兼容），密码管理页也加了入口提示。

**安全护栏**：
- 切换必须处于**已解锁会话**，锁定状态直接拒绝；
- A 级要求至少已设密码或暗号，否则拒绝（防止把自己锁死）；切 A 需 `Y` 确认并醒目警告"密码与暗号俱忘则官方也无法恢复"；
- 从 A 级降档必须过一次 `UITools.password_verification(context='reauth')`；
- 无加密档严格区分大小写校验 `YES`；
- 状态落盘 `user_system_data/encryption_level.json`，最近 30 条切换记录可在菜单 4 查看，每次切换写 `SystemLog.security_log` 审计。

---

## 四、核查过但**没有动**的部分（原本就是对的）

- `SevenLayerEncryption` 七层加密、`_sle_on_password_set` / `_sle_on_password_cancelled` 的 fail-closed 回滚逻辑均完整。
- 取消密码时 `DataManagement.save_secret_question(None)` **已联动调用** `SevenLayerEncryption.clear_recovery()`，暗号恢复槽不会残留——不需要额外补丁。
- 中文文件名 URL 编码、`needs_rewrap` 自愈、机器绑定切换重包裹均已就位。

---

## 五、验证结果

运行 `python3 补丁自检.py`，**78 项断言全部通过**，覆盖：

- 旧版两个字典序 bug 与 `OSError` 逃逸复现，新版全部修复；
- 可执行代码 + 源码自备份字符串镜像一致性；
- 7 组旧菜单标注清零、新菜单项到位；
- 五种语言的覆盖层分派（`en-US` 正常翻译，`zh-TW` / `ja-JP` / `ko-KR` 不再串入英文），韩语/繁体核心界面命中目标语言；
- **三档加密实测**（独立临时目录）：A 级移除 `machine` 槽后设备级解锁失败、正确口令仍可解且 HMAC 通过、错误口令被拒；标准级恢复设备级解锁；无加密档仅留 `machine` 槽并清空凭据；无密码/暗号拒绝切 A 且不改动密钥文件；菜单拒绝小写 `yes`、接受大写 `YES`；切换记录留痕。

补丁规模：**+561 / -67 行**，unified diff 见 `2027新年版补丁.diff`。

---

## 六、使用方式与边界

1. 直接把本目录的 5 个文件覆盖到 `PWOSA.py` 所在目录（建议先备份原目录）；
2. 或只拿 `2027新年版补丁.diff` 合并进自己的 GitHub 仓库；
3. 启动 `python PWOSA.py` 后：菜单 17「库依赖管理」验证库检查、语言切换菜单验证非英语界面、主菜单输入 `enc` 验证三档加密、输入 `ext` 与 `a` 验证菜单标注已清理。
