# 安装

## 环境要求

| 项目 | 要求 |
| --- | --- |
| 操作系统 | **macOS 或 Linux**。Windows 用户请在 WSL 中安装和运行；首版不支持原生 Windows。 |
| Python | **3.10 或更高**。运行时只依赖 Python 标准库。 |
| Node.js | 仅在使用 npm 安装时需要，**18 或更高**。 |

::: warning npm 不会替你安装 Python
npm 包只是一个启动器：它在本机查找 Python 3.10+（依次尝试 `python3`、`python`），然后运行包内自带的 Python 核心。没有 postinstall 脚本，也不会下载 Python 或其它 npm 依赖。若 Python 不在默认路径，可设置环境变量 `MDDB_PYTHON` 指向解释器。
:::

## 方式一：npm（推荐）

```sh
npm install -g @peiiii/mddb
mddb --version
```

正式版发布在 npm 默认的 `latest` 通道，因此上面的命令会安装当前稳定版 0.1.0。包名是带作用域的 **`@peiiii/mddb`**；npm 上另有一个无关的、无作用域的 `mddb` 包，请不要混淆。

升级与卸载：

```sh
npm install -g @peiiii/mddb@latest
npm uninstall -g @peiiii/mddb
```

## 方式二：Python 独立应用（pipx）

Python 分发名为 `mddb-agent`，从 GitHub 上的版本标签安装：

```sh
pipx install 'git+https://github.com/Peiiii/mddb.git#v0.1.0'
mddb --version
```

卸载：`pipx uninstall mddb-agent`。

::: info 关于 PyPI
MDDB **尚未发布到 PyPI**。请不要使用 `pip install mddb` 或 `pip install mddb-agent` 从 PyPI 安装——那里不是本项目的发布渠道。Python wheel 附在 [GitHub Releases](https://github.com/Peiiii/mddb/releases) 中，也可以下载后用 `pipx install <wheel 文件>` 安装。
:::

## 其它方式

- **GitHub Releases**：每个版本附带 wheel 和 npm 压缩包，见 [Releases 页面](https://github.com/Peiiii/mddb/releases)。
- **从源码安装 npm 启动器**：`npm install -g git+https://github.com/Peiiii/mddb.git#v0.1.0`。
- **开发者**：克隆仓库后可以直接运行 `bin/mddb`，或在仓库根目录执行 `python3 -m mddb`。

## 验证安装

```sh
mddb --version   # 输出 0.1.0
mddb --help      # 列出所有子命令
```

如果看到 `MDDB supports macOS and Linux. Windows users can use WSL.`，说明当前运行在原生 Windows 上；请改用 WSL。如果看到 `Python 3.10+ is required`，请安装 Python 3.10+ 或设置 `MDDB_PYTHON`。

## 安装之后

- [快速开始](/guide/quickstart)：初始化、查询、预览、保存、回查。
- [安装 Agent Skill](/guide/agent#安装-skill)：让 Agent 学会正确使用 MDDB。
- [启动本机工作空间](/guide/workspace)。
