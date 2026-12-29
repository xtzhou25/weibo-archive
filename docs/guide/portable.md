# Windows x64 轻量便携版

无需安装 Python。完整解压后，双击 `start_windows.bat`。
配置网页由系统默认浏览器打开；扫码登录优先使用已安装的 Microsoft Edge，
无法启动时尝试 Google Chrome。便携包不包含浏览器，也不会下载浏览器。
只有 Firefox 或其他浏览器时，请先安装 Edge 或 Chrome；离线 HTML 可用常见浏览器阅读。

登录使用独立的临时浏览器会话，不读取个人浏览器配置、历史或已有 Cookie。
默认显示内嵌二维码；额外验证可点“打开官方窗口”。保存登录会话需主动勾选。
非标准安装位置可在启动前设置 `WEIBO_BROWSER_PATH` 为 Edge / Chrome 的完整 exe 路径。
浏览器被组织策略禁止自动化时，需要在允许使用这些功能的环境中运行。

1. 完整解压 ZIP 到可写目录，不要在压缩包内直接启动。
2. 双击 `start_windows.bat`，扫码确认后选择范围并开始备份。
3. 保持启动窗口打开；中断后可续传，已完成文件会复用。
4. `start_reader_v2.bat` 打开已有档案；`start_demo.bat` 打开虚构演示。

扫码和下载需联网，离线阅读无需联网。VPN/TUN 分流见[网络说明](network.md)。如果正在阅读包内的纯文本说明，相关文档位于 `docs/guide/`。

## 自定义档案位置

默认备份在程序目录的 `data/` 下。两种版本都可以在程序目录打开 PowerShell，指定数据目录和要阅读的账号。下例中的 `123456` 请替换为自己的数字账号目录名。

```powershell
.\start_windows.bat --data-dir "D:\MyWeiboArchive"
.\start_reader_v2.bat --account-dir "D:\MyWeiboArchive\accounts\123456"
```

## 从旧版升级与离线整理

1. 退出旧程序并保留原件。把新包解压到新目录，再将完整的旧 `data/` 复制到新程序旁边。如果使用自定义目录，先做副本。不要同时运行两个进程写入同一份档案。
2. 在新版里继续一次备份，或不登录，按下方命令整理副本。离线整理前请关闭备份程序。首次整理会在 SQLite 中增加变更表并建立媒体基线，无法回溯未记录的编辑。
3. 完成后打开账号目录的 `index.html`，检查评论分页、计数差异、媒体摘要与变更索引。确认新版本可用前保留旧版本和原始档案。

在新程序目录打开 PowerShell，按所用版本选择一条命令。将 `123456` 换成自己的账号目录名。

```powershell
# 便携版
.\refresh_local.bat --account-dir ".\data\accounts\123456" --full

# 已安装依赖的源码版
.\.venv\Scripts\python.exe refresh_local.py --account-dir ".\data\accounts\123456" --full
```

离线整理会更新数据库结构、清单、索引和两个阅读器。`--full` 会重新计算全部已完成媒体的摘要，耗时取决于档案大小。去掉它可复用大小与修改时间未变的文件摘要。遇到文件缺失、大小异常或摘要不符时会报错并保留原清单，请核对原文件与备份副本后再重试。

## 包里保留了什么

- Python 官方嵌入式运行时：隔离使用，不修改系统 Python。
- aiohttp、httpx 和必需的传递依赖：本地网页、下载、限流退避和网络通信。
- Playwright Python 控制库及其 Node 驱动：控制系统 Edge/Chrome 完成可靠的官方扫码登录。
  **Node 驱动不是浏览器**；它通过私有管道通信，不开放调试 TCP 端口。
- 应用代码、静态网页、虚构演示和第三方许可证。

已省去 Chromium、headless shell、FFmpeg、浏览器下载缓存、pip、setuptools、wheel，
项目开发测试文件及依赖中的测试、类型存根、头文件和 Python 字节码缓存。
锁定的运行依赖全部有实际用途，保留以确保扫码、备份和阅读功能完整。
`PORTABLE_BUILD.json` 记录版本和精简清单，`PORTABLE_MANIFEST.json` 记录文件 SHA-256。

应用采用 MIT 许可。Python 许可见 runtime/LICENSE.txt，依赖许可证保留在
runtime/Lib/site-packages 的对应 dist-info/licenses 或 LICENSE 文件中。
建议 Windows 11 x64；本机验证环境为 Windows 10 22H2 x64。
