# Arch dotfiles

Arch Linux + KDE Plasma 6 的桌面环境配置整理。提供便携配置、软件包清单及带备份的恢复入口。

## 当前结构

| 路径 | 内容 |
| --- | --- |
| `portable/` | 可迁移的 KDE、KWin、快捷键、电源、通知、Dolphin、Kate、Fcitx5 配置与桌面工具 |
| `packages/pacman-explicit.txt` | 当前官方仓库显式安装包（99 个） |
| `packages/foreign-explicit.txt` | 当前非官方显式安装包（14 个），可能来自 AUR 或本地构建 |
| `packages/desktop.txt` | 33 个桌面和壁纸依赖 |
| `packages/apps.txt` / `packages/aur-apps.txt` | 附加的官方和 AUR 应用 |
| `examples/bashrc` | 可选 Shell 基础设置 |
| `home/` | 本机当前快照，保留在本地并由 Git 排除 |
| `snapshot-packages/` | 整理前的包清单，保留在本地 |

## 新系统快速恢复

在 Arch Linux 基础系统上完成网络配置与系统升级，启用 multilib 软件仓库。使用普通用户从 TTY 执行。

```sh
sudo pacman -Syu
sudo pacman -S --needed git python
git clone https://github.com/3265204/arch-dotfiles.git
cd arch-dotfiles
```

完整桌面恢复入口为 `--full`，包含 33 个桌面依赖、便携设置、[KDE Wallpaper](https://github.com/3265204/kde-wallpaper)、官方 Wallpaper Engine 插件、登录管理器和首次登录自动启用壁纸服务。加上 `--apps` 将安装另外 56 个官方应用及 7 个 AUR 应用，必要时构建 yay，保留包管理器的交互和审阅流程。

```sh
python bootstrap.py --full --apps                # 查看计划
python bootstrap.py --apply --full --apps        # 执行
```

如有个人恢复包，加入 `--personal` 即可一并恢复原始桌面、主题、播放列表和输入法数据。也可将本仓库的 `restore-kit.sh` 复制到恢复套件并重命名为 restore.sh，随后直接运行 `bash /path/to/kit/restore.sh --apply`。它会校验备份、更新系统、克隆仓库并执行完整恢复。

```sh
python bootstrap.py --apply --full --apps --personal ~/desktop-recovery.tar.gz
```

`--full` 会通过 [CaptSilver 官方发布](https://github.com/CaptSilver/wallpaper-engine-kde-plugin/releases/tag/v1.5) 安装已核验的 1.5-1 Arch 插件包。恢复包旁的 `packages/` 如果包含同名包，会自动使用本地副本并校验 SHA-256。已存在的插件保持原状，登录后由 doctor 校验接口。

安装后可重启，首次进入 Plasma 时，`arch-dotfiles-first-login.service` 自动等待插件就绪、启用四项壁纸联动服务并在成功后取消自身启用状态。若 Steam 或插件尚未准备好，下次登录会重试，也可手动运行 `systemctl --user start arch-dotfiles-first-login.service`。

基础配置采用系统拼音和默认 Fcitx5 主题。如果有个人包且 Fcitx5/Qt/架构兼容，会恢复本地 VType 输入法运行文件与私有词库。VType 登录身份不进入恢复包，需要重新关联；不兼容时自动回退系统拼音，已有词库保留，按 [vtype-linux 分支](https://github.com/3265204/vtype-linux/tree/feat/auto-spacing) 的说明重新安装。

如果没有个人播放列表，需先在 Wallpaper Engine 插件中创建列表，再通过 `~/.local/bin/wallpaper-workshop-sync --list-playlists` 和 `--set-playlist ID` 选择同步目标。

## 恢复个人桌面

公开仓库包含便携设置。完整配置和个人数据通过私有恢复包保存。不要将恢复包上传到公开仓库。

在旧系统创建恢复包并保存到独立磁盘。

```sh
python personal.py backup ~/desktop-recovery.tar.gz
```

恢复包包含原始 KDE 面板与活动布局、WhiteSur/Monet 主题和图标、字体、静态壁纸、个人播放列表、配色设置，以及已有的 VType 运行文件、主题与本地词库。个人日历组件仅在 Plasma/Qt 和架构版本完全一致时恢复，否则将原面板的日历换成 Plasma 内置时钟。Steam Workshop 内容由 Steam 自行下载。

恢复过程会将原有配置保存至目标目录的 `~/.local/state/arch-dotfiles/backups/` 和 `personal-backups/`。可通过 `--home /path/to/staging-home --wallpaper --first-login --personal /path/to/archive` 在独立目录验证，或使用 `--wallpaper-source /path/to/kde-wallpaper` 本地安装。

完整重装中仍需人工确认的环节见 [恢复检查清单](docs/RESTORE-CHECKLIST.md)。

## 保存及更新

```sh
python export_portable.py
```

只导出明确列入 allowlist 的配置，过滤绝对用户路径、机器 UUID、已知敏感字段以及部分运行状态。当前便携配置使用系统 BreezeDark 和 Breeze 图标，原本的 WhiteSur/Monet 主题、动态壁纸与个人素材仍从本机快照参考。公开便携配置使用系统拼音，个人恢复包可迁移兼容的 VType 运行文件。Wallpaper Engine 轮播和 Material You 功能由独立的 `kde-wallpaper` 项目提供。

## 当前阶段

- 已整理基础便携配置、Fcitx5 设置、两份准确的包清单和恢复脚本。
- 本机快照已补齐最新变更（旧版本保存在本地 snapshot-history/），并保留完整面板布局、主题、壁纸素材和自定义日历 plasmoid。面板含显示器/机器状态，自定义日历含未找到对应源码的编译插件，暂未纳入便携恢复入口。
- 已通过隔离目录的便携配置与壁纸联合恢复，并使用本机实际个人恢复包恢复面板布局、WhiteSur 图标、日历二进制和播放列表。验证了备份、文件权限及重复执行，并提供日历 ABI 兼容检查。实际换系统后的 Plasma 首次登录和硬件相关配置需在真实环境确认。

## 自检

```sh
python -m unittest discover -s tests -v
```
