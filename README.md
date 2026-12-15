# 基于 OpenSSL 的点到点安全聊天系统

## Windows + VS Code 上机步骤

安装 Python 3.12、VS Code 和微软 Python、Python Debugger 扩展。解压后用 VS Code 打开含 chat.py 的 SecureChat 文件夹。在集成终端 PowerShell 执行以下命令，无需激活虚拟环境。

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe chat.py init
.\.venv\Scripts\python.exe chat.py server
```

首次设置至少 8 位的本地口令，建议使用长随机口令。输入时不回显。看到“等待连接”后保留该终端，点击终端右上角加号，新开第二个终端。

```powershell
.\.venv\Scripts\python.exe chat.py client
```

客户端独立设置口令。双方显示“双向认证成功”后，分别输入中文消息并回车。任一端输入 /quit 即可结束。再次聊天需要重新启动双方，沿用原口令。init 只执行一次，已有 certs 时会拒绝覆盖。

```powershell
.\.venv\Scripts\python.exe chat.py view server
.\.venv\Scripts\python.exe chat.py view client
```

也可通过 Ctrl+Shift+P 运行 Python: Select Interpreter 选择 .venv，然后在“运行和调试”中选择对应配置。请使用集成终端输入口令。

## Linux

使用 Python 3.12 和支持 TLS 1.3 的 OpenSSL。在两个终端中分别运行相应命令。

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python chat.py init
.venv/bin/python chat.py server
# 第二个终端
.venv/bin/python chat.py client
# 退出后
.venv/bin/python chat.py view client
```

## 两台电脑

在可信电脑上初始化一次。通过安全渠道分别部署代码和 certs 子目录。双方都需要同一份 ca.pem，服务端另需 server.pem、server.key，客户端另需 client.pem、client.key。不要把整个含私钥的目录发给对方。限制私钥仅本人可读。服务端命令末尾加 --host 192.168.1.10，客户端也加相同参数，示例地址替换为服务端的局域网地址。仅允许对端访问 TCP 8443。端口占用时双方加 --port 9443。证书验证名称固定为 server.chat.test，连接地址由 --host 指定，无需配置 DNS。

## 演示与排错

1. 截取两端协商出的 TLS 版本、密码套件、对端身份和收发消息。
2. 在服务端等待连接时，可用安装了 OpenSSL 命令行的终端执行下列命令，验证没有客户端证书时无法聊天。TLS 1.3 可能先显示服务端证书，随后报告证书必需或断开。服务端继续等待正常客户端。

   `openssl s_client -connect 127.0.0.1:8443 -servername server.chat.test -CAfile certs/ca.pem -tls1_3`

3. 退出后用 view 先输错口令，再用正确口令查看记录，截图对比。不要在截图中展示口令、私钥。
4. 连接被拒绝时检查服务端是否已输入口令并开始监听。认证失败时检查时间、证书有效期和两端 CA 是否一致。记录解密失败时保留原文件，核对角色和口令。遗忘口令无法恢复历史。
