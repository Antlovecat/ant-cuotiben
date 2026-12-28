"""操作撤销 / 重做栈：默认记忆最近 15 步操作（可配置 undo_depth）。

设计：每次改动前把“改动前的状态快照”压栈；撤销时弹出最近一份快照恢复，
并把当前状态压入重做栈。快照本身由界面层负责构造（图像用引用、题目框深拷贝）。
"""
from __future__ import annotations

from collections import deque


class HistoryStack:
    def __init__(self, limit: int = 15):
        self.limit = max(1, int(limit or 15))
        self._undo: deque = deque(maxlen=self.limit)
        self._redo: list[tuple[str, object]] = []

    # ---------- 查询 ----------
    def __len__(self) -> int:
        return len(self._undo)

    @property
    def can_undo(self) -> bool:
        return bool(self._undo)

    @property
    def can_redo(self) -> bool:
        return bool(self._redo)

    def undo_label(self) -> str:
        return self._undo[-1][0] if self._undo else ""

    def redo_label(self) -> str:
        return self._redo[-1][0] if self._redo else ""

    def labels(self) -> list[str]:
        """撤销栈里记录的操作名（从最早到最近）。"""
        return [lb for lb, _ in self._undo]

    def redo_labels(self) -> list[str]:
        """可重做的操作名（从最近可重做到最早，即重做时的先后顺序）。"""
        return [lb for lb, _ in reversed(self._redo)]

    # ---------- 变更 ----------
    def push(self, label: str, state) -> None:
        """在“操作发生前”调用：记录操作前的状态；新的操作会清空重做栈。"""
        self._undo.append((label, state))
        self._redo.clear()

    def undo(self, current):
        """返回 (label, 之前的状态)；没有可撤销时返回 None。"""
        if not self._undo:
            return None
        label, state = self._undo.pop()
        self._redo.append((label, current))
        return label, state

    def redo(self, current):
        """返回 (label, 撤销前的状态)；没有可重做时返回 None。"""
        if not self._redo:
            return None
        label, state = self._redo.pop()
        self._undo.append((label, current))
        return label, state

    def clear(self) -> None:
        self._undo.clear()
        self._redo.clear()
