#!/usr/bin/env python3
"""Start the dashboard on a free local port and open the default browser."""

from __future__ import annotations

import threading
import webbrowser

from server import Handler, ThreadingHTTPServer


def create_server():
    for port in range(8000, 8011):
        try:
            return ThreadingHTTPServer(("127.0.0.1", port), Handler), port
        except OSError:
            continue
    raise SystemExit("端口 8000-8010 均被占用，请关闭其他服务后重试。")


if __name__ == "__main__":
    server, port = create_server()
    url = f"http://127.0.0.1:{port}"
    print("=" * 52)
    print("期货趋势看板已启动")
    print(url)
    print("关闭此窗口或按 Ctrl+C 即可停止服务。")
    print("=" * 52)
    threading.Timer(0.8, webbrowser.open, args=(url,)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n服务已停止。")
    finally:
        server.server_close()
