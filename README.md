# hackneyed cursor

[Hackneyed 0.9.3](https://gitlab.com/Enthymeme/hackneyed-x11-cursors/-/releases/0.9.3) 的 Windows 与 Linux 光标合集。原主题由 Richard Ferreira 设计。本仓库保留官方发布的 18 个压缩包，并提供 Windows 一键安装与卸载脚本。

## Windows HD Default

[安装说明](Windows-HD-Default/使用说明.txt) · [一键安装](Windows-HD-Default/一键安装.cmd)

Windows 高清版只保留 HD Default。第 1 档的箭头主体为 12×19 像素（32×32 画布，不计淡阴影）。浅色和深色均有左右手方案，静态图标 21 档，动画 5 档。安装后在「鼠标属性 → 指针」中选择带有 HD Default 的方案。

普通箭头、帮助和后台运行光标优先复用原版 Linux Xcursor 帧及点击位置。32 和 48 像素画布分别采用 24 和 36 像素原帧，其他缺失尺寸按同一比例从 SVG 渲染。升级后切换到其他方案并应用，再切回 HD Default 可刷新指针。

## Linux HD

[浅色](Linux-HD/Light) · [深色](Linux-HD/Dark) · [安装说明](Linux-HD/使用说明.txt)

保留原 SVG 和 7 档 Xcursor 位图，为每种光标新增 30 档位图。每套有 61 种光标，静态与动画均覆盖 16 至 256 像素。直接使用 SVG 的应用可能看不出差异。四套可独立安装。

## 从原包构建

使用 Python 3.10 及以上版本，依赖 Pillow 13.0.0 和 resvg-py 0.5.0。运行 `python tools/build_hd.py` 重建 Windows HD Default，运行 `python tools/build_linux_hd.py` 重建 Linux HD。高清版均为本仓库的非官方扩展。

## Windows 原版

双击 [Windows/一键安装.cmd](Windows/一键安装.cmd)，在「鼠标属性 → 指针」里选中方案并应用。安装只影响当前用户。请保留同目录下的 Original 文件夹，脚本会从中读取两个官方 ZIP。

| 浅色 Light | 深色 Dark |
| --- | --- |
| ![浅色主题预览](Windows/Light.png) | ![深色主题预览](Windows/Dark.png) |

两种配色均提供标准、加大、左手和右手组合，共 8 套方案。卸载前先切换至其他方案并应用，再双击 [Windows/卸载.cmd](Windows/卸载.cmd)。详见 [Windows 使用说明](Windows/使用说明.txt)。

## Linux 原版

在 [Light](Linux/Light) 或 [Dark](Linux/Dark) 下选择 Scalable、24px、36px 或 48px，再按左右手选取压缩包。可缩放版包含 Xcursor 和 KDE SVG 光标。详见 [Linux 使用说明](Linux/使用说明.txt)。

## 来源与许可

- [原作者说明](README-upstream.md) · [下载来源](来源.txt) · [原主题许可证](Windows/LICENSE.txt)
- [SHA-256 校验清单](SHA256SUMS.txt) 覆盖原版及高清版发行文件。
