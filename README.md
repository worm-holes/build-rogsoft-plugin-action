# build-rogsoft-plugin-action

将 rogsoft（KoolCenter 软件中心）插件源码仓库构建为 `.tar.gz` 插件包，读取插件版本号，并判断本次构建是否需要进行后续发布。

该 action 为 composite action，可作为调用方 workflow 中的一个 step 使用，其两个输出（`version`、`release_needed`）可作为后续 step（如发布到 GitHub Release / SourceForge）的输入与条件依赖。

## 用法

```yaml
on:
  push:
    branches: [main]
  schedule:
    - cron: "0 7 * * *"
  workflow_dispatch:

permissions:
  contents: read

jobs:
  release:
    runs-on: ubuntu-latest
    steps:
      - name: Checkout repository
        uses: actions/checkout@v5

      - name: Build plugin and check release
        id: build
        uses: worm-holes/build-rogsoft-plugin-action@main
        with:
          plugin_name: cloudreve
          gh_token: ${{ github.token }}

      - name: Publish to GitHub Release
        if: steps.build.outputs.release_needed == 'true'
        run: |
          echo "Publishing version ${{ steps.build.outputs.version }} ..."
          # 上传 cloudreve.tar.gz 并创建 release
```

## 输入

| 输入          | 必填 | 默认值                | 说明                                                                                                                                                            |
| ------------- | ---- | --------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `plugin_name` | 是   | -                     | 插件包名。插件源码位于 `./<plugin_name>` 目录，构建脚本需生成 `<plugin_name>/version`（版本号）与 `<plugin_name>.tar.gz`（插件包）。                            |
| `gh_token`    | 否   | `${{ github.token }}` | 用于查询 releases API 的 GitHub token。以 `GH_TOKEN` 环境变量提供，并经 `run_build.py` 注入为 build.py 的 `--gh-token` 参数（token 不出现在进程参数与日志中）。 |

## 输出

| 输出             | 说明                                                                                                                                                                                      |
| ---------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `version`        | 插件版本号，读取自 `./<plugin_name>/version`。                                                                                                                                            |
| `release_needed` | 布尔值（`'true'` / `'false'`）。当该版本尚无 Release，或本次构建的包 MD5 与同版本已有 Release body 中记录的 MD5 不一致时为 `'true'`，应触发发布；MD5 一致时为 `'false'`，可跳过重复发布。 |

## 工作原理

1. 通过 `run_build.py` 执行插件源码仓库自带的构建脚本 `build.py`：token 从 `GH_TOKEN` 环境变量读取后，在 Python 层注入为 build.py 的 `--gh-token` 参数（不经过 OS 命令行，进程参数与日志中均不会出现 token），`build.py` 的原有接口保持不变。构建脚本产出 `<plugin_name>.tar.gz`，并在 `<plugin_name>/version` 中写入版本号（如 [rogsoft_cloudreve](https://github.com/Genius-Society/rogsoft_cloudreve) 的 `build.py`）。
2. 读取 `<plugin_name>/version`，作为 `version` 输出。
3. 计算 `<plugin_name>.tar.gz` 的 MD5，通过 GitHub API 查询同版本号的 Release（`Authorization` 头从临时文件中读取，token 不进入进程参数）：
   - 不存在（HTTP 404）→ `release_needed=true`；
   - 存在且 body 中记录的 MD5 相同 → `release_needed=false`；
   - 存在但 MD5 不同 → `release_needed=true`。

> 兼容性说明：`build.py` 的 `--gh-token` 入参契约保持不变，调用方仓库无需任何改动。旧版以 `--gh-token <token>` 直接出现在 shell 命令中的做法会使 token 暴露在进程参数列表，现已由 `run_build.py` 从环境变量注入，规避该风险。

## 前提条件

- 调用方 job 需先 checkout 插件源码仓库（构建脚本位于仓库根目录）。
- 调用方 workflow 需具备 `contents: read` 权限以查询 releases。
- 运行环境为 `ubuntu-latest`（依赖 `python`、`curl`、`jq`、`md5sum`）。
