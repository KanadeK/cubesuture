# CubeSuture

[English](README.md)

从六张顺序或旋转不可信的面图中，恢复一个有证据、可复验的立方体贴图。

CubeSuture 是离线命令行工具。它会全局搜索六个面位和面内旋转，测量立方体全部 12 条缝，
比较最优解与次优解，并可在不修改原图的前提下导出规范命名的 PNG 副本。它面向游戏、
图形、全景、Blender、Unity、Unreal 与 AI 图像资产流程。

> 像素连续性只能恢复自洽的相对布局。若没有由用户提供的锚点，它不能推断真实世界的绝对方向。

## 真实功能

- 搜索六个面位与四种旋转；只有显式传入 `--allow-mirror` 才搜索水平镜像。
- 输出最优/次优分数、置信差，以及 12 条带方向的逐缝分数。
- 将“通过”和“输入有效但歧义/断缝”明确分开。
- 生成确定性的 JSON 和完全离线、无脚本的 HTML 检查页。
- 可导出 `front/right/back/left/up/down` 六张修复副本。
- 不联网、不改原图、拒绝覆盖已有输出路径。

CubeSuture 不做全景投影转换、缝隙涂抹、mipmap 或 HDR，也不假装知道引擎的绝对朝向。
完整边界见[规格](docs/spec.md)。

## 快速开始

需要 Python 3.11+。在源码仓库中安装 [uv](https://docs.astral.sh/uv/) 后执行：

```powershell
uv sync --dev
uv run cubesuture validate examples/scrambled/manifest.json
uv run cubesuture solve examples/scrambled/manifest.json --output build/example-report --emit-faces --max-seam-score 0.001 --min-confidence-gap 0.001
```

最后一条命令应输出：

```text
pass: wrote report to build/example-report
```

查看 `build/example-report/report.html` 可人工检查面位和逐缝证据；自动化流程读取
`report.json`；带 `--emit-faces` 时，规范面图位于 `faces/`。输出目录必须预先不存在。

若从 GitHub Release 下载 wheel：

```powershell
python -m pip install .\cubesuture-0.1.0-py3-none-any.whl
cubesuture --version
```

## 输入清单

```json
{
  "schema_version": 1,
  "mode": "infer",
  "faces": [
    {"id": "north-window", "file": "a.png"},
    {"id": "east-stripe", "file": "b.png"},
    {"id": "rear-grid", "file": "c.png"},
    {"id": "west-mark", "file": "d.png"},
    {"id": "zenith", "file": "e.png"},
    {"id": "nadir", "file": "f.png"}
  ],
  "anchor": {"face_id": "north-window", "slot": "front"}
}
```

图片路径相对清单解析。必须恰好六张不同文件，且都是同尺寸正方形 PNG、JPEG 或 WebP。
锚点可省略，但这时报告只承诺相对布局，并明确标记绝对朝向任意。若要审计已有布局，
使用 `mode: "locked"`，为六张图分别声明 `slot`、`rotation` 与可选 `mirror`。

## 退出码与处理

| 退出码 | 含义 | 下一步 |
| --- | --- | --- |
| `0` | 校验通过，或唯一解满足两项阈值 | 查看或消费报告 |
| `1` | 输入有效，但结果歧义或至少一条缝超阈值 | 查看 `findings` 与最高逐缝分数 |
| `2` | 命令、清单、图片或输出边界无效 | 修复终端错误；此时不声称得到解 |

退出 `1` 仍会写证据报告。输入校验失败导致的退出 `2` 不创建报告。
[故障修复指南](docs/troubleshooting.md)给出了可直接执行的重试流程。

## 完整验收

```powershell
uv run python scripts/check.py
```

这一条命令统一执行 Ruff、严格 mypy、分支覆盖率、依赖审计、源码包/wheel 构建、隔离安装，
以及通过安装后 CLI 跑真实样例。Linux 和 Windows CI 使用同一门禁；可观察成功标准见
[验收说明](docs/acceptance.md)。

## 为什么不是又一个转换器

成熟项目已经很好地解决了投影转换、滤波、mipmap、预览和缝隙混合。CubeSuture 只补一个
更窄的前置缺口：六张未知面图进入这些工具之前，自动恢复布局并留下可审计证据。带日期、
来源和结论限制的竞品比较见[调研记录](docs/research.md)。这是一项差异化判断，不是对高 Star
或 GitHub 上绝对唯一的保证。

## 文档

- [架构](docs/architecture.md)
- [完整规格](docs/spec.md)
- [验收命令](docs/acceptance.md)
- [失败修复](docs/troubleshooting.md)
- [贡献指南](CONTRIBUTING.md)与[安全策略](SECURITY.md)

## 许可证

[MITNC-1.0](LICENSE) © 2026 KanadeK。
