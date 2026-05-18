"""
模块名：patch_asyncio.py
功能：在当前 Windows 沙箱环境中，_overlapped.pyd（IOCP C 扩展）无法加载，
     导致 asyncio 导入失败。本模块通过注入 stub 替代 _overlapped，
     并强制使用 SelectorEventLoop 来绕过此限制。
注意：此补丁仅在 Windows 沙箱环境需要，正常 Windows 环境不受影响。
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


def apply_patch() -> None:
    _patch_overlapped()

    import asyncio

    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())