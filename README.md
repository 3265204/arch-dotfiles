# Arch dotfiles

Arch Linux + KDE Plasma 6 的桌面环境配置整理。提供便携配置、软件包清单及带备份的恢复入口。

## 当前结构

| 路径 | 内容 |
| --- | --- |
| `portable/` | 可迁移的 KDE、KWin、快捷键、电源、通知、Dolphin、Kate、Fcitx5 配置与桌面工具 |
| `packages/pacman-explicit.txt` | 当前官方仓库显式安装包（99 个） |
| `packages/foreign-explicit.txt` | 当前非官方显式安装包（14 个），可能来自 AUR 或本地构建 |
| `packages/desktop.txt` | 快速恢复桌面和壁纸依赖的官方包 |
| `examples/bashrc` | 可选 Shell 基础设置 |
| `home/` | 本机当前快照，保留在本地并由 Git 排除 |
| `snapshot-packages/` | 整理前的包清单，保留在本地 |

## 新系统快速恢复

在 Arch Linux 基础系统上完成网络配置与系统升级。启用 multilib 软件仓库后安装 Git 和 Python，然后克隆本仓库。

```sh
sudo pacman -Syu
sudo pacman -S --needed git python
git clone https://github.com/3265204/arch-dotfiles.git
cd arch-dotfiles
```

在 Plasma 首次启动前或退出会话后，安装 23 个基础桌面包、便携配置，并从 GitHub 安装 [KDE Wallpaper](https://github.com/3265204/kde-wallpaper) 的脚本和单元。

```sh
python bootstrap.py --packages --wallpaper
python bootstrap.py --apply --packages --wallpaper
```

第一条只预览，第二条实际安装。基础桌面包清单为 `packages/desktop.txt`，包含 Plasma、Fcitx5、Steam、Matugen 和配色工具。完整的本机包清单单独保留，按硬件和需要选择内核、驱动、开发工具和外部构建包。

Wallpaper Engine 插件按照 [上游安装说明](https://github.com/CaptSilver/wallpaper-engine-kde-plugin) 安装，启用其 Plasma 壁纸。自定义微信输入法参考 [vtype-linux 分支](https://github.com/3265204/vtype-linux/tree/feat/auto-spacing)。

完成桌面登录及 Steam/Wallpaper Engine 配置后，启用壁纸服务。

```sh
cd ~/.local/share/arch-dotfiles/kde-wallpaper
python doctor.py --session
python install.py --apply --enable
```

如果没有个人恢复包，先在 Wallpaper Engine 中创建播放列表，使用 `~/.local/bin/wallpaper-workshop-sync --list-playlists` 查询 ID，再用 `--set-playlist ID` 配置同步目标。

## 恢复个人桌面

公开仓库包含便携设置。完整个人配置和主题资源通过本地恢复包保存，避免将个人路径、播放列表、原始主题资产和自定义日历二进制公开到 GitHub。

在旧系统创建恢复包，复制到可保留的磁盘。

```sh
python personal.py backup ~/desktop-recovery.tar.gz
```

在新系统退出 Plasma 会话，从 TTY 执行（将路径换成实际备份位置）。

```sh
python bootstrap.py --apply --packages --wallpaper --personal ~/desktop-recovery.tar.gz
```

恢复包包含原始 KDE 面板与活动布局、WhiteSur/Monet 主题和图标、自有字体、静态壁纸、个人播放列表及配色设置。同步播放列表 ID 会从现有有效配置迁移。日历二进制仅在 Plasma/Qt 和架构版本完全一致时恢复，否则将原面板中的日历换成 Plasma 内置时钟。换硬件时建议先用便携配置。Steam Workshop 图片和账号数据由 Steam 自行恢复。

恢复过程会将原有配置保存至目标目录的 `~/.local/state/arch-dotfiles/backups/` 和 `personal-backups/`。可以使用 `--home /path/to/staging-home` 在独立目录验证，且可配合 `--wallpaper-source /path/to/kde-wallpaper` 本地安装。

## 保存及更新

```sh
python export_portable.py
```

只导出明确列入 allowlist 的配置，过滤绝对用户路径、机器 UUID、已知敏感字段以及部分运行状态。当前便携配置使用系统 BreezeDark 和 Breeze 图标，原本的 WhiteSur/Monet 主题、动态壁纸与个人素材仍从本机快照参考。若 Fcitx5 配置引用 wetype，需要另行安装 vtype-linux。Wallpaper Engine 轮播和 Material You 功能由独立的 `kde-wallpaper` 项目提供。

## 当前阶段

- 已整理基础便携配置、Fcitx5 设置、两份准确的包清单和恢复脚本。
- 本机快照已补齐最新变更（旧版本保存在本地 snapshot-history/），并保留完整面板布局、主题、壁纸素材和自定义日历 plasmoid。面板含显示器/机器状态，自定义日历含未找到对应源码的编译插件，暂未纳入便携恢复入口。
- 已通过隔离目录的便携配置与壁纸联合恢复，并使用本机实际个人恢复包恢复面板布局、WhiteSur 图标、日历二进制和播放列表。验证了备份、文件权限及重复执行，并提供日历 ABI 兼容检查。实际换系统后的 Plasma 首次登录和硬件相关配置需在真实环境确认。

## 自检

```sh
python -m unittest discover -s tests -v
```
