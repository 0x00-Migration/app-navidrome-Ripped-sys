# Navidrome for Dopame

**Star Hunter 2026 · Linux x86_64**

把音乐放进 `~/Music`，从 Dopame 启动器打开 Navidrome，就可以按歌手和专辑浏览本地收藏、播放歌曲、切换曲目并保存歌单。安装包包含音乐服务器和 FFmpeg，无需另行部署服务。

[下载比赛构建](https://github.com/0x00-Migration/app-navidrome-Ripped-sys/actions/runs/48052075912#artifacts) · [安装步骤](#快速安装) · [源码构建](#源码构建) · [验证范围](#验证范围)

## 快速安装

适用于 Linux x86_64 的 Dopame OS。以下步骤对应[CES 版本 7a0556d](https://github.com/0x00-Migration/app-navidrome-Ripped-sys/tree/7a0556d00fec8dd7f13b4e93b313978ba56e0890)。干净系统上的完整安装流程仍待实机验证。

1. 在 [GitHub Actions CES 构建 #6](https://github.com/0x00-Migration/app-navidrome-Ripped-sys/actions/runs/48052075912) 的 **Artifacts** 区下载 `package-7a0556d00fec8dd7f13b4e93b313978ba56e0890` 并解压。找到同时包含 `package.json`、`backend/` 和 `web/` 的目录。
2. 将该目录的**内容**放入当前用户的 `$XDG_DATA_HOME/acde/packages/navidrome/`。未设置 `XDG_DATA_HOME` 时使用 `~/.local/share/acde/packages/navidrome/`。完成后，`package.json` 应直接位于 `navidrome/` 下。
3. ZIP 解压后，从上述安装目录运行 `chmod u+x backend/runtime/navidrome backend/runtime/ffmpeg`，确保两个 Linux 程序具有执行权限。打开 Dopame 的应用启动器，选择 **Navidrome**。

**找不到下载文件？** 请先登录 GitHub。该工作流的构建产物保留 30 天。若已过期，请检出 CES 提交 `7a0556d00fec8dd7f13b4e93b313978ba56e0890`，使用下方所述 CES 工具链从源码构建。下方旧版复现命令仅用于历史版本。构建后，使用生成的 `.acde/` 目录完成安装。

## 首次使用与验收

将两首有歌手、专辑和曲名标签的授权测试 MP3 放入测试账号的 `~/Music/`，再打开应用。

1. 从首次启动页面创建管理员。扫描完成后，从歌手进入专辑，确认能看到两首曲目。
2. 点击播放，确认有声且进度增长。点击下一首，核对曲名、声音和播放进度。
3. 用 **Add to Playlist** 创建歌单并加入两首曲目。关闭所有 Navidrome 窗口，从启动器重新打开，核对歌单名称及曲序。

没有测试音乐时，可使用下方命令生成两首音高不同的样本。关闭窗口可以检查重新打开后的界面状态。后端重启后的数据持久化由冒烟测试单独验证。

## 移植工作

音乐库、播放器、账户和歌单由上游 Navidrome 提供。本项目负责将这些功能接入 Dopame 桌面。

| 文件 | 移植内容 |
| --- | --- |
| [acde.config.jsonc](acde.config.jsonc) | 注册桌面应用，指定窗口入口、后端和随包资源 |
| [server.ts](server.ts) | 启动 Navidrome 子进程，配置音乐目录、数据目录与 FFmpeg，转发停止信号 |
| [prepare-runtime.sh](scripts/prepare-runtime.sh) | 下载固定版本的 Linux 程序并校验 SHA-256 |
| [smoke.py](scripts/smoke.py) | 检查成品音频流、解码和重启后的歌单顺序 |

桌面窗口从 `/` 加载上游界面。设置 `ACDE_APP_SOCKETS` 时，Navidrome 监听该目录下的 `<PORT>.sock`，权限为 `0600`。独立运行时默认监听 `127.0.0.1:4533`。

## 当前 main 与比赛版本

当前 main 已合并 CES 适配，使用 acdev 与 SDK 1.2.3-ces.7，安装源为 https://dl.0x00.community/ces/acdev/ces-7/install.sh。下方固定提交的构建命令用于复现原比赛版本 24525e1，其工具链为 1.2.3。原比赛版本的测试记录不代表 CES 适配已经完成端到端验证。

## 源码构建

要复现比赛版本，先检出对应提交。

```bash
git clone https://github.com/0x00-Migration/app-navidrome-Ripped-sys.git
cd app-navidrome-Ripped-sys
git checkout --detach 24525e129b66308368ee837c3baee0f872081beb
```

使用 Linux x86_64、Bun 1.4.5、Bash、curl、tar、xz、sha256sum 和 Python 3。在仓库根目录执行。以下命令使用官方分发源安装比赛版本。[acdev 安装说明](https://docs.dopame.ai/zh/start/install/)

```bash
set -e
export ACDEV_DIST=https://pkgs.dopame.ai/acdev
installer=$(mktemp)
curl -fsSL "$ACDEV_DIST/install.sh" -o "$installer"
sh "$installer" --version 1.2.3 --no-modify-path
export PATH="$HOME/.acdev/bin:$PATH"
acdev --version
bun install --frozen-lockfile
./scripts/prepare-runtime.sh
acdev check --platform linux
acdev build
python3 scripts/smoke.py --packaged
```

准备脚本核验两个固定归档的 SHA-256，并把所需程序放入 `runtime/`。生成的包位于 `.acde/`，后端约 215 MB。冒烟测试在临时目录创建管理员、生成两首 MP3，通过包内后端的 Unix socket 请求曲流，核对原始字节并用包内 FFmpeg 解码，随后重启并核对歌单顺序。

### 生成测试音乐并启动调试窗口

在具有图形会话和音频输出的 Linux 测试账号中执行以下命令。该账号的音乐目录应专用于测试。命令生成两首可凭音高区分的 20 秒 MP3；`-n` 保护同名文件。

```bash
mkdir -p "$HOME/Music/StarHunter"
for n in 1 2; do
  runtime/ffmpeg -n -loglevel error -f lavfi -i "sine=frequency=$((220*n)):duration=20" \
    -metadata artist="Star Hunter" -metadata album="Desktop Test" -metadata track="$n" \
    -metadata title="Tone $n" "$HOME/Music/StarHunter/tone-$n.mp3" || exit 1
done
acdev doctor
acdev dev
```

在调试窗口按上方「首次使用与验收」复测。两首合成曲目的歌手是 **Star Hunter**，专辑是 **Desktop Test**。

## 验证范围

以下结果来自比赛版本的测试记录。

| 环境 | 检查内容 | 结果 |
| --- | --- | --- |
| [GitHub Actions #2](https://github.com/0x00-Migration/app-navidrome-Ripped-sys/actions/runs/47638012602) | Linux 检查、打包、Unix socket 成品冒烟测试 | 通过 |
| Chrome for Testing 158，同一源码文件树 | 创建管理员、浏览专辑、播放进度、切歌、创建歌单和重启后曲序 | 通过 |
| 干净的 Dopame OS | ZIP 安装、启动器打开、窗口播放、扬声器听音和重开歌单 | 待实机验证 |
| 服务端转码 | 请求转码并检查输出音频 | 待验证 |

已测试的是合成 MP3 原始曲流。浏览器播放事件可以确认进度变化，实际听音仍需在目标设备上检查。云端测试环境缺少可用的 Vulkan 驱动，开发会话也未能创建控制 socket。无 GPU 环境可参考[平台说明](https://docs.dopame.ai/zh/reference/platforms/)中的 Mesa lavapipe 方案，该组合尚未实测。

## 常见问题

- **音乐库为空**。确认运行应用的账号能读取 `~/Music`，等待扫描完成。若设置了 `ND_MUSICFOLDER`，请检查该目录。
- **解压后无法启动**。检查安装目录是否多套了一层文件夹，并按安装步骤恢复两个程序的执行权限。
- **账户和歌单保存在哪里？** 后端依次使用 `ND_DATAFOLDER`、`ACDE_APP_DATA`，均未设置时使用 `${XDG_DATA_HOME:-$HOME/.local/share}/navidrome`。迁移前请备份实际数据目录。

## 上游项目与许可

| 组件 | 版本与来源 | 在应用中的用途 |
| --- | --- | --- |
| Navidrome | [v0.65.0 Linux amd64](https://github.com/navidrome/navidrome/releases/tag/v0.65.0)，[GNU GPL v3 许可证文本](https://github.com/navidrome/navidrome/blob/v0.65.0/LICENSE) | 音乐扫描、元数据、Web 播放器、用户及歌单存储 |
| FFmpeg | [Linux x86_64 LGPL 构建 N-129547-gf9808ae2ce](https://github.com/FFmpeg-Builds/FFmpeg-Builds/releases/tag/autobuild-2026-12-05-12-43)，该二进制的 `ffmpeg -L` 声明 LGPL v3 或更新版 | 作为 Navidrome 的媒体处理程序，亦用于生成和解码测试音频 |
| Dopame 工具链 | acdev、SDK 与运行时 1.2.3；项目指定 Bun 1.4.5 | 检查、构建、启动应用后端 |

[Navidrome 对应源码](https://github.com/navidrome/navidrome/tree/v0.65.0) · [FFmpeg 源码提交](https://github.com/FFmpeg/FFmpeg/commit/f9808ae2ce) · [FFmpeg 构建项目](https://github.com/FFmpeg-Builds/FFmpeg-Builds)

## AI 工具使用说明

OpenAI Codex 协助编写了 Bun 启动入口、依赖准备和成品冒烟脚本，并使用 Playwright 驱动 Chrome 验证真实界面。浏览器测试使用临时管理员和合成音频。
