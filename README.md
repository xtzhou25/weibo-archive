# 微博本地档案 · Weibo Archive

[![预发布版本](https://img.shields.io/badge/version-v0.1.0--beta.3-12645b)](https://github.com/xtzhou25/weibo-archive/releases/tag/v0.1.0-beta.3)
[![附件总下载量](https://img.shields.io/github/downloads/xtzhou25/weibo-archive/total)](https://github.com/xtzhou25/weibo-archive/releases)
[![Windows 测试](https://github.com/xtzhou25/weibo-archive/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/xtzhou25/weibo-archive/actions/workflows/tests.yml)
[![MIT 许可](https://img.shields.io/badge/license-MIT-blue)](LICENSE)

把自己发过的微博、照片、视频和评论存到电脑里。以后想找某张照片，或翻翻当时谁回了什么，打开本地网页就能看。

**[下载 Windows x64 免安装便携版（约 49.5 MiB）](https://github.com/xtzhou25/weibo-archive/releases/download/v0.1.0-beta.3/weibo-archive-v0.1.0-beta.3-windows-x64-portable.zip)** · [SHA-256 校验文件](https://github.com/xtzhou25/weibo-archive/releases/download/v0.1.0-beta.3/weibo-archive-v0.1.0-beta.3-windows-x64-portable.zip.sha256) · [源码版](https://github.com/xtzhou25/weibo-archive/releases/download/v0.1.0-beta.3/weibo-archive-v0.1.0-beta.3-windows.zip) · [更新记录](CHANGELOG.md)

便携版自带 Python。扫码登录需要电脑上装有 Edge 或 Chrome。想先看看效果，解压后双击 `start_demo.bat`，无需登录。

![beta.3 虚构数据演示。点击评论核查表里的日期，直接查看这条微博的九张照片和评论。](docs/images/weibo-archive-v0.1.0-beta.3-feature-overview.jpg)

## 第一次备份

1. 把便携包完整解压到可写的文件夹，双击 **`start_windows.bat`**。备份期间保持启动窗口打开。
2. 在弹出的网页点“获取登录二维码”，用微博 App 扫码确认。选好日期和媒体类型，点“开始 / 继续备份”。日期按北京时间计算，留空会备份能访问的全部历史。
3. 备份结束后，打开 **`data/accounts/<UID>/index.html`**。`<UID>` 是你的数字账号目录。以后断网也能从这里进入阅读器。

**从旧版升级**时，先退出程序，把新版解压到新目录，复制完整的旧 `data/` 到新目录。保留原件，确认新版可用后再处理。已有档案可以[离线整理](docs/guide/portable.md)，无需重新扫码或下载。

## 备份后能做什么

- **按时间翻微博**。搜关键词，按年、月或日期筛选，点开九宫格看原图、视频和楼中楼回复。转发原文和配图也会保留。
- **接着上次备份**。中断后按原选项继续，已完成的文件会复用。也可单独补评论、更新可见范围，或仅重试失败的图片和视频。
- **核对评论**。档案首页分别列出分页未完成、回复对象待确认和条数有差异的微博。点日期就能展开原帖评论。平台计数会变，差几条不一定是漏抓。
- **查找变动**。记录本机见过的微博和评论旧版本，用 SHA-256 核对媒体文件。同帖重复图片合并展示，磁盘上的原件保留。

## 数据和隐私

请只备份自己有权保存的内容。服务只监听 `127.0.0.1`。登录使用独立的临时浏览器会话，只有主动勾选保存后才会写入 `data/private/session.json`。

**不要公开上传 `data/` 或阅读器 HTML。** 网页内嵌正文和评论，数据库还可能包含编辑前的内容。迁移时请连同媒体和数据库一起复制。

## 有哪些限制

只能保存微博向当前账号返回的内容。已删除、屏蔽或折叠的记录可能无法取得。增量备份不会逐条重查所有旧帖，源端删除也不会抹去本地副本。转发原文的评论区不单独抓取。

单个视频默认上限为 500 MB，设为 0 可取消限制。动态照片的视频部分、直播、HLS 和 DRM 内容尚未完整支持。

## 更多说明

[安装与升级](docs/guide/portable.md) · [离线阅读与文件说明](docs/guide/reader.md) · [网络设置](docs/guide/network.md) · [常见问题与失败重试](docs/guide/troubleshooting.md)

源码版需要 Python 3.12+（推荐 3.13）和 `py` 启动器。双击 `start_windows.bat` 会创建虚拟环境并联网安装依赖。GitHub 的 **Code → Download ZIP** 下载的也是源码。

[开发与打包](CONTRIBUTING.md) · [验证记录](docs/verification/overview.md) · [来源与许可](NOTICE.md)
