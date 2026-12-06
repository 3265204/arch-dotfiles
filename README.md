# Arch dotfiles

Arch Linux + KDE Plasma 6 的桌面环境配置整理。提供便携配置、软件包清单及带备份的恢复入口。

## 当前结构

| 路径 | 内容 |
| --- | --- |
| `portable/` | 可迁移的 KDE、KWin、快捷键、电源、通知、Dolphin、Kate、Fcitx5 配置与桌面工具 |
| `packages/pacman-explicit.txt` | 当前官方仓库显式安装包（99 个） |
| `packages/foreign-explicit.txt` | 当前非官方显式安装包（14 个），可能来自 AUR 或本地构建 |
| `examples/bashrc` | 可选 Shell 基础设置 |
| `home/` | 本机当前快照，保留在本地并由 Git 排除 |
| `snapshot-packages/` | 整理前的包清单，保留在本地 |

## 在新环境恢复

包清单来自本机 Arch Linux。先根据新设备硬件和需要检查清单，尤其是显卡驱动、内核及外部构建包。官方软件包可在审阅后安装。

```sh
sudo pacman -S --needed - < packages/pacman-explicit.txt
```

外部包清单用于逐项查找适配的 AUR/上游构建版本。安装所需桌面程序之后，在未启用或已退出 Plasma 会话的用户环境执行。

```sh
python restore.py             # 预览将写入的文件
python restore.py --apply     # 写入并备份原配置
```

恢复程序默认操作当前用户目录，也可以通过 `--home /path/to/staging-home` 检验一份独立目录。已有文件先保存在目标目录的 `~/.local/state/arch-dotfiles/backups/` 下。

Shell 片段可按需引入原有 bashrc。Git 身份、代理、账号凭据和自定义词库需要在新计算机单独配置。

## 保存及更新

```sh
python export_portable.py
```

只导出明确列入 allowlist 的配置，过滤绝对用户路径、机器 UUID、已知敏感字段以及部分运行状态。当前便携配置使用系统 BreezeDark 和 Breeze 图标，原本的 WhiteSur/Monet 主题、动态壁纸与个人素材仍从本机快照参考。若 Fcitx5 配置引用 wetype，需要另行安装 vtype-linux。Wallpaper Engine 轮播和 Material You 功能由独立的 `kde-wallpaper` 项目提供。

## 当前阶段

- 已整理基础便携配置、Fcitx5 设置、两份准确的包清单和恢复脚本。
- 本机快照已补齐最新变更（旧版本保存在本地 snapshot-history/），并保留完整面板布局、主题、壁纸素材和自定义日历 plasmoid。面板含显示器/机器状态，自定义日历含未找到对应源码的编译插件，暂未纳入便携恢复入口。
- 已验证 19 个便携文件的隔离目录写入、备份、文件权限和重复执行。完整新机 Plasma 登录后的面板、主题与日历插件复现仍需验证。
