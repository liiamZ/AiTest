"""
启动脚本：在导入 uvicorn 之前应用 _overlapped 补丁，
解决 Windows 沙箱环境中 IOCP 不可用的问题。
"""
import sys
import types


def _patch_overlapped() -> None:
    if "_overlapped" in sys.modules:
        return

    _stub = types.ModuleType("_overlapped")
    _stub.CreateEvent = lambda *args, **kwargs: None
    _stub.CreateIoCompletionPort = lambda *args, **kwargs: None
    _stub.Overlapped = lambda *args, **kwargs: None
    _stub.RegisterWaitWithQueue = lambda *args, **kwargs: None
    _stub.GetQueuedCompletionStatus = lambda *args, **kwargs: ()
    _stub.UnregisterWait = lambda *args, **kwargs: None
    _stub.UnregisterWaitEx = lambda *args, **kwargs: None
    _stub.ConnectPipe = lambda *args, **kwargs: None
    _stub.WSAConnect = lambda *args, **kwargs: None
    _stub.BindLocal = lambda *args, **kwargs: None
    _stub.PostQueuedCompletionStatus = lambda *args, **kwargs: None
    _stub.ERROR_IO_PENDING = 997
    _stub.ERROR_NETNAME_DELETED = 64
    _stub.ERROR_OPERATION_ABORTED = 995
    _stub.ERROR_PIPE_BUSY = 231
    _stub.INVALID_HANDLE_VALUE = -1
    _stub.SO_UPDATE_ACCEPT_CONTEXT = 0x700B
    _stub.SO_UPDATE_CONNECT_CONTEXT = 0x7010
    _stub.NULL = 0
    sys.modules["_overlapped"] = _stub


_patch_overlapped()

import asyncio

asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

import uvicorn

if __name__ == "__main__":
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
    )