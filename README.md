# SecureChat · 基于 OpenSSL 的点对点安全聊天

用两个 VS Code 终端就能完成一次安全通信实验。服务端和客户端通过 TLS 1.3 互相验证证书，直接收发中文消息。双方各自用口令加密本地聊天记录，离线时也能查看。

[Windows 首次运行](#windows) · [双层目录](#nested) · [开始聊天](#chat) · [验证记录](#history) · [常见问题](#faq) · [实验报告](./实验报告.md)

> 已看到「双向认证成功」？直接输入一行消息，按回车发送。切换到另一个终端回复。输入 `/quit` 结束聊天，然后[验证加密记录](#history)。此时无需再次启动服务端。

<a id="windows"></a>
## 1. Windows 首次运行

推荐使用 VS Code 的 PowerShell 终端和 Python 3.12 或 3.13。聊天程序通过 Python 的 `ssl` 模块调用 OpenSSL，无需单独安装 OpenSSL 命令行工具。

### 确认打开了正确的目录

下载 ZIP 并解压，或使用 Git 克隆仓库。在 VS Code 中选择「文件 → 打开文件夹」，打开**直接包含 `chat.py` 和 `requirements.txt` 的目录**。新建终端，执行以下命令。

```powershell
Get-ChildItem -Name
py --list
```

第一条命令应列出这两个文件。第二条列出 Python 启动器能找到的版本。如果外层有 `.venv`、内层才有代码，请跳到[双层目录](#nested)。

### 创建虚拟环境并安装依赖

逐行执行，遇到错误先查看[常见问题](#faq)。以下命令直接调用虚拟环境中的解释器，无需运行激活脚本。

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r .\requirements.txt
.\.venv\Scripts\python.exe -c "import ssl, cryptography; print(ssl.OPENSSL_VERSION, cryptography.__version__)"
```

最后一行能输出 OpenSSL 和 cryptography 的版本，就可以生成证书了。

### 生成证书（仅首次）

```powershell
.\.venv\Scripts\python.exe .\chat.py init
```

看到「证书已生成」后，直接进入[开始聊天](#chat)。已有完整的 `certs` 目录时跳过这一步。程序会拒绝覆盖已有目录。

<a id="nested"></a>
## 2. ZIP 解压后有两层 SecureChat-main 怎么办？

仅当目录如下所示时使用本节。可以保留现有虚拟环境，也无需移动文件。

```text
SecureChat-main/                ← 两个 PowerShell 终端都从这里运行
├── .venv/
└── SecureChat-main/
    ├── .vscode/
    ├── chat.py
    ├── identity.py
    ├── history.py
    └── requirements.txt
```

如果已安装依赖、生成证书，跳过下面两条命令。

```powershell
.\.venv\Scripts\python.exe -m pip install -r .\SecureChat-main\requirements.txt
.\.venv\Scripts\python.exe .\SecureChat-main\chat.py init
```

**终端 A** 启动服务端，输入口令后等到显示「等待连接」。

```powershell
.\.venv\Scripts\python.exe .\SecureChat-main\chat.py server --port 9443
```

**终端 B** 启动客户端。

```powershell
.\.venv\Scripts\python.exe .\SecureChat-main\chat.py client --port 9443
```

连接后按[收发消息](#send)操作。退出后在外层目录运行以下命令查看记录。

```powershell
Format-Hex .\SecureChat-main\client.enc
.\.venv\Scripts\python.exe .\SecureChat-main\chat.py view client
.\.venv\Scripts\python.exe .\SecureChat-main\chat.py view server
```

<a id="chat"></a>
## 3. 开始聊天

以下命令适用于 `.venv` 和 `chat.py` 在同一层的目录。程序默认监听 `127.0.0.1:8443`。为避开常见的端口冲突，本教程统一指定 **9443**。两端必须使用同一端口。

**终端 A · 服务端**

```powershell
.\.venv\Scripts\python.exe .\chat.py server --port 9443
```

首次为该角色设置至少 8 个字符的本地记录口令，建议使用长随机口令。输入时屏幕不会显示字符，输完按回车，再输入一次确认。看到以下提示后保留该终端。

```text
等待连接 127.0.0.1 9443
```

**终端 B · 客户端**

点击 VS Code 终端右上角的 `+` 新建终端，确认当前目录与终端 A 一致，再运行以下命令。

```powershell
.\.venv\Scripts\python.exe .\chat.py client --port 9443
```

客户端单独设置口令，两端口令可以不同。口令只用于本地记录，网络身份由证书验证。即使上一次端口绑定失败，程序也可能已创建记录文件，此时应输入上次设置的口令。

<a id="send"></a>
### 收发消息

客户端成功连接时会出现类似输出，具体密码套件可能不同。

```text
双向认证成功 TLSv1.3 TLS_AES_256_GCM_SHA384 ((('commonName', 'server'),),)
直接输入消息，按回车发送。输入 /quit 退出。
```

1. 在客户端输入「你好，我是客户端」，按回车。
2. 服务端应显示「对方> 你好，我是客户端」。在服务端输入「已收到」，按回车。
3. 客户端应显示「对方> 已收到」。截取双方认证和对话画面。
4. 任一端输入 `/quit` 并回车。等终端回到 PowerShell 提示符后再输入命令。

每条消息最多 4096 个 UTF-8 字节。下次聊天只需先启动服务端，再启动客户端，沿用各自的口令。

<a id="history"></a>
## 4. 验证聊天记录

退出聊天后，在 `chat.py` 所在目录能找到 `client.enc` 和 `server.enc`。查看记录无需连接对端。

| 实验步骤 | 预期结果 |
| --- | --- |
| 用 `Format-Hex` 查看客户端文件 | 看到二进制数据，可用于展示存储形式 |
| 运行 `view client`，故意输错口令 | 提示「口令错误或记录已损坏」，不显示正文 |
| 再次运行 `view client`，输入正确口令 | 显示时间、我或对方、消息内容 |
| 运行 `view server`，输入服务端口令 | 同一段对话中的收发角色相反 |

```powershell
Format-Hex .\client.enc
.\.venv\Scripts\python.exe .\chat.py view client
.\.venv\Scripts\python.exe .\chat.py view server
```

**实验截图建议**：双向认证与聊天、密文十六进制、错误口令被拒绝、正确口令解密。使用测试消息，避免展示私钥、口令或私人对话。

<a id="faq"></a>
## 5. 常见问题

| 现象 | 处理方法 |
| --- | --- |
| `No suitable Python runtime found` | 用 `py --list` 查看版本。只有 3.13 时可用 `py -3.13 -m venv .venv`。没有合适版本时从 [Python 官网](https://www.python.org/downloads/windows/) 安装后重启 VS Code。 |
| 找不到 `.venv\Scripts\python.exe` | 执行 `Test-Path .\.venv\Scripts\python.exe`。若为 False，检查目录以及创建虚拟环境的命令是否成功。 |
| 找不到 `requirements.txt` 或 `chat.py` | 执行 `Get-ChildItem -Name`。若只看到子目录和虚拟环境，使用[双层目录命令](#nested)。 |
| `WinError 10048` | 端口已被占用。检查之前是否已启动服务端。用 `Get-NetTCPConnection -LocalPort 8443 -State Listen` 查看监听进程。若 9443 也被占用，两端一起改用其他空闲端口。 |
| `WinError 10061` | 确认服务端已输入口令并显示「等待连接」，检查两端地址和端口。 |
| 证书验证失败 | 检查系统时间、证书有效期及两端 CA 是否一致。不要关闭证书验证。 |
| 口令错误或记录已损坏 | 检查角色、输入法和大小写。保留原文件，遗忘口令无法恢复原记录。 |

### pip 报 SSL 或 UNEXPECTED_EOF_WHILE_READING

如果已经出现 `Successfully installed`，后续报错的地址又以 `/simple/pip/` 结尾，可能只是 pip 自身的更新检查失败。先运行第 1 节的版本检查。若能正常导入两个模块，继续操作即可。

若依赖下载失败，检查网络、代理与系统时间，也可通过清华大学 PyPI 镜像重试。按目录结构**任选一条**，保留 HTTPS 证书验证。

```powershell
# 同层目录
.\.venv\Scripts\python.exe -m pip install -r .\requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple
# 双层目录
.\.venv\Scripts\python.exe -m pip install -r .\SecureChat-main\requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple
```

## 6. 其他运行方式

### VS Code 调试配置

打开包含 `.vscode` 的目录，安装微软 Python 和 Python Debugger 扩展。通过 `Ctrl+Shift+P` → `Python: Select Interpreter` 选择已安装依赖的虚拟环境。在「运行和调试」中选择角色。仓库自带的启动配置默认使用 **8443**。如需使用 9443，使用上面的终端命令，或在服务端和客户端配置的 `args` 中都追加 `"--port", "9443"`。

### Linux

在项目根目录执行。首次安装需要 Python 3、venv 和支持 TLS 1.3 的 OpenSSL。

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python chat.py init
.venv/bin/python chat.py server --port 9443
# 在第二个终端中运行
.venv/bin/python chat.py client --port 9443
# 退出后查看
.venv/bin/python chat.py view client
```

### 局域网两台电脑

在可信电脑上只初始化一次，通过安全渠道部署代码及各自需要的证书文件。两台电脑分别安装依赖。

| 电脑 | 放入各自 certs 目录的文件 |
| --- | --- |
| 服务端 | `ca.pem`、`server.pem`、`server.key` |
| 客户端 | `ca.pem`、`client.pem`、`client.key` |

在两端启动命令末尾都追加 `--host 192.168.1.10`，将示例地址替换为服务端实际局域网 IP。仅允许对端访问服务端 TCP 9443。客户端按证书中的 `server.chat.test` 验证服务端身份，无需配置 DNS。

### 可选实验：验证无证书客户端被拒绝

安装了 OpenSSL 命令行工具时，在服务端等待连接期间，从包含 `certs` 的目录执行以下命令。此命令只提供 CA，不提供客户端证书。

```powershell
openssl s_client -connect 127.0.0.1:9443 -servername server.chat.test -CAfile certs/ca.pem -tls1_3
```

可能先看到服务端证书，随后出现需要证书的警报或连接断开。未收到应用层的 `OK`，无法聊天。再启动正常客户端验证连接。

## 7. 实现与安全边界

- [chat.py](./chat.py) 使用 asyncio 管理一对一直连和双向消息。终端滚动缓冲区可能留有明文。
- [identity.py](./identity.py) 生成实验 CA 和两端证书，证书有效期 365 天。CA 私钥仅在初始化期间存在。端点私钥没有口令保护，应限制文件读取权限，切勿上传或分享整个 `certs` 目录。
- [history.py](./history.py) 用 PBKDF2-HMAC-SHA256、随机盐和 600000 次迭代派生密钥，通过 AES-256-GCM 加密并验证记录。每次保存重写整份文件，适合短会话。每个目录的同一角色只运行一个实例。认证标签能检测内容篡改，不能阻止整个文件被删除或回滚。
