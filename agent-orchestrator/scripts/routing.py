from collections.abc import Iterable
from typing import Any

KINDS = frozenset({
    "implement", "research", "explore", "review",
    "process", "test", "decision", "mechanical", "brain",
})
STRATEGIES = frozenset({"balanced", "save", "quality"})
SIZES = frozenset({"small", "medium", "large"})
RISKS = frozenset({"normal", "high"})
NEON_HIGH = "gemini-4-neon-high"
NEON_XHIGH = "gemini-4-neon-xhigh"
HELIUM_XHIGH = "gemini-helium-xhigh"


def _res(engine: str, model: str | None, mode: str, review: bool, reason: str) -> dict[str, Any]:
    return {"engine": engine, "model": model, "mode": mode, "review": review, "reason": reason}


def route(
    kind: str, strategy: str = "balanced", size: str = "medium",
    coupled: bool = False, risk: str = "normal", available: Iterable[str] | None = None,
) -> dict[str, Any]:
    for name, val, valid in (
        ("kind", kind, KINDS), ("strategy", strategy, STRATEGIES),
        ("size", size, SIZES), ("risk", risk, RISKS),
    ):
        if not isinstance(val, str) or val not in valid:
            raise ValueError(f"未知 {name}: {val!r}")
    if type(coupled) is not bool:
        raise ValueError(f"coupled 必须为 bool: {coupled!r}")

    avail: set[str] | None = None
    if available is not None:
        if isinstance(available, (str, bytes)) or not isinstance(available, Iterable):
            raise ValueError(f"无效 available: {available!r}")
        items = list(available)
        if not all(isinstance(m, str) for m in items):
            raise ValueError("available 元素必须为字符串")
        avail = set(items)

    if kind == "mechanical":
        return _res("local", None, "direct", False, "机械任务本地直接执行")
    if kind == "decision" or coupled:
        reason = "决策任务由 astra 直接处理" if kind == "decision" else "高耦合任务由 astra 直接处理"
        return _res("astra", None, "direct", False, reason)
    if kind == "brain":
        model, mode, reason = NEON_XHIGH, "brain", "brain 任务使用 neon-xhigh 深度思考"
    elif size == "small" and strategy != "save":
        return _res("astra", None, "direct", False, "非省额模式下小任务由 astra 直接处理")
    elif kind in ("process", "test"):
        model, mode, reason = HELIUM_XHIGH, "lead", f"{kind} 任务交由 helium-xhigh 执行"
    elif strategy == "quality" and size == "large":
        model, mode, reason = NEON_XHIGH, "lead", "高质量大任务升级 neon-xhigh 执行"
    else:
        model, mode, reason = NEON_HIGH, "lead", f"{kind} 任务交由 neon-high 执行"

    if avail is not None and model not in avail:
        return _res("astra", None, "direct", False, f"目标模型 {model} 不可用，回退 astra")
    return _res("agy", model, mode, size == "large" or risk == "high", reason)
