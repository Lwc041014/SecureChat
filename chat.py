import sys, select
import argparse
import asyncio
import getpass
import ssl
import threading
from identity import ROOT, initialize, context
from history import History


def keyboard(loop, queue):
    while True:
        try:
            if sys.platform != "win32" and not select.select([sys.stdin], [], [], 0.2)[0]:
                continue
            line = input()
        except EOFError:
            line = '/quit'
        loop.call_soon_threadsafe(queue.put_nowait, line)
        if line == '/quit':
            return


async def session(reader, writer, log):
    tls = writer.get_extra_info('ssl_object')
    print('双向认证成功', tls.version(), tls.cipher()[0], tls.getpeercert()['subject'])
    print('直接输入消息，按回车发送。输入 /quit 退出。')
    queue = asyncio.Queue()
    threading.Thread(target=keyboard, args=(asyncio.get_running_loop(), queue), daemon=True).start()

    async def send():
        while True:
            line = await queue.get()
            if line == '/quit':
                return
            if not line.strip():
                continue
            if len(line.encode()) > 4096:
                print('消息超过 4096 字节')
                continue
            writer.write(line.encode() + b'\n')
            await writer.drain()
            log.add('我', line)

    async def receive():
        while data := await reader.readline():
            if not data.endswith(b'\n') or len(data) > 4097:
                raise ValueError('消息格式异常')
            message = ''.join(c for c in data[:-1].decode() if c.isprintable())
            log.add('对方', message)
            print('对方>', message, flush=True)

    tasks = [asyncio.create_task(f()) for f in (send, receive)]
    done, pending = await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
    for task in pending:
        task.cancel()
    await asyncio.gather(*pending, return_exceptions=True)
    for task in done:
        task.result()


async def run(args, log):
    ctx = context(args.role)
    options = dict(ssl=ctx, ssl_handshake_timeout=10, limit=4097)
    if args.role == 'server':
        accepted = asyncio.get_running_loop().create_future()

        def accept(reader, writer):
            if accepted.done():
                writer.close()
                return
            accepted.set_result((reader, writer))

        async with await asyncio.start_server(accept, args.host, args.port, **options):
            print('等待连接', args.host, args.port, flush=True)
            reader, writer = await accepted
            writer.write(b'OK\n')
            await writer.drain()
            await session(reader, writer, log)
            writer.close()
            await writer.wait_closed()
    else:
        reader, writer = await asyncio.open_connection(
            args.host, args.port, server_hostname='server.chat.test', **options)
        if await asyncio.wait_for(reader.readline(), 10) != b'OK\n':
            raise ValueError('服务端未确认认证或已有会话')
        await session(reader, writer, log)
        writer.close()
        await writer.wait_closed()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('role', choices=['init', 'server', 'client', 'view'])
    parser.add_argument('owner', nargs='?', choices=['server', 'client'])
    parser.add_argument('--host', default='127.0.0.1')
    parser.add_argument('--port', type=int, default=8443)
    args = parser.parse_args()
    print(ssl.OPENSSL_VERSION)
    if args.role == 'init':
        initialize()
        print('证书已生成')
        return
    viewing = args.role == 'view'
    if viewing != bool(args.owner):
        parser.error('仅 view 需要指定 server 或 client')
    role = args.owner or args.role
    path = ROOT / (role + '.enc')
    if viewing and not path.exists():
        raise ValueError('暂无记录')
    password = getpass.getpass('本地记录口令：')
    if not path.exists():
        if len(password) < 8 or password != getpass.getpass('再次输入：'):
            raise ValueError('口令至少 8 位且两次输入须一致')
    log = History(path, password, role, create=not viewing)
    if viewing:
        for row in log.rows:
            print(*row)
    else:
        asyncio.run(run(args, log))


if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        pass
    except (OSError, ValueError, TimeoutError) as error:
        raise SystemExit(f'操作失败：{error}') from None
