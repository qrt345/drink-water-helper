"""单实例保证：同一时间只允许一个喝水小助手在跑。

机制：用具名 QLocalServer。首个实例建服务并监听；后续启动尝试连上该服务，
连得上说明已有实例 → 发一条 show 让老实例把挂件唤到前面，自己随即退出。
"""

from PySide6.QtCore import QObject, Signal
from PySide6.QtNetwork import QLocalServer, QLocalSocket

KEY = "huishui_xiaozhushou_single_instance_v1"


class SingleInstance(QObject):
    activated = Signal()   # 又有人想启动，老实例据此把自己显示到前台

    def __init__(self):
        super().__init__()
        self._server = None

    def is_running(self) -> bool:
        """已有实例返回 True（并已请求其显示）；否则占住服务返回 False。"""
        sock = QLocalSocket()
        sock.connectToServer(KEY)
        if sock.waitForConnected(200):
            sock.write(b"show")
            sock.flush()
            sock.waitForBytesWritten(200)
            sock.disconnectFromServer()
            return True
        # 没人监听 → 我是首个实例。清掉可能残留的服务名再监听
        QLocalServer.removeServer(KEY)
        self._server = QLocalServer()
        if not self._server.listen(KEY):
            # 监听失败也按单实例继续，至少不阻塞启动
            self._server = None
            return False
        self._server.newConnection.connect(self._on_new_connection)
        return False

    def _on_new_connection(self):
        conn = self._server.nextPendingConnection()
        if conn is not None:
            conn.readyRead.connect(conn.readAll)  # 读掉数据，内容不关心
        self.activated.emit()
