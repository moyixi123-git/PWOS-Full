# -*- coding: utf-8 -*-
"""PWOS supplemental i18n overlay.

加载同目录的 i18n_extra.json，在非中文会话中接管 print/input 的提示文本。
由系统主程序在启动时调用 install(get_current_language)。
"""
import builtins
import json
import os
import re
import sys

_ORIG_PRINT = builtins.print
_ORIG_INPUT = builtins.input
_I18N = {}
_PATTERNS = []
_KEYS = []
_LANG_GETTER = None
_PH = re.compile(r"%(?!%)(?:\([^)]*\))?[-+ #0-9.*]*[sdifr]|\{[^{}]*\}")


def _cjk(text):
    for ch in text:
        if "\u4e00" <= ch <= "\u9fff":
            return True
    return False


def _auto_lang():
    base = os.path.dirname(os.path.abspath(__file__))
    try:
        with open(os.path.join(base, "i18n_config.json"), "r", encoding="utf-8") as fh:
            lang = str(json.load(fh).get("language", "auto"))
        if lang and lang != "auto":
            return lang
    except Exception:
        pass
    try:
        with open(os.path.join(base, "config.ini"), "r", encoding="utf-8", errors="ignore") as fh:
            text = fh.read()
        m = re.search(r"(?ms)^\[I18N\]\s*(.*?)(?=^\[|\Z)", text)
        if m:
            lm = re.search(r"(?m)^\s*language\s*=\s*(\S+)", m.group(1))
            if lm and lm.group(1) != "auto":
                return lm.group(1)
    except Exception:
        pass
    env = (os.environ.get("LC_ALL") or os.environ.get("LANG") or "").lower().replace("-", "")
    return "en-US" if env and "utf8" not in env else "zh-CN"


def _current_lang():
    lang = ""
    if _LANG_GETTER is not None:
        try:
            lang = str(_LANG_GETTER()).lower()
        except Exception:
            lang = ""
    auto = str(_auto_lang()).lower()
    if not lang or (lang.startswith("zh") and not auto.startswith("zh")):
        lang = auto
    return lang


def _apply(text):
    if not isinstance(text, str) or not text:
        return text
    try:
        lang = _current_lang()
    except Exception:
        return text
    # 英文覆盖表仅服务 en-*；其他语言交给主词库，避免英/中/目标语混排
    if not lang.startswith("en"):
        return text
    if not _cjk(text):
        return text
    value = _I18N.get(text)
    if value is not None:
        return value
    for rx, key in _PATTERNS:
        m = rx.fullmatch(text)
        if m:
            return _fill(_I18N[key], list(m.groups()))
    out = text
    for key in _KEYS:
        if key in out:
            out = out.replace(key, _I18N[key])
    return out


def _fill(tpl, groups):
    out = []
    last = 0
    gi = 0
    for m in _PH.finditer(tpl):
        out.append(tpl[last:m.start()].replace("%%", "%"))
        out.append(_apply(groups[gi]) if gi < len(groups) else "")
        gi += 1
        last = m.end()
    out.append(tpl[last:].replace("%%", "%"))
    return "".join(out)


def _print(*args, **kwargs):
    if args:
        args = tuple(_apply(a) if isinstance(a, str) else a for a in args)
    return _ORIG_PRINT(*args, **kwargs)


def _input(prompt=""):
    return _ORIG_INPUT(_apply(prompt))


class _I18nStream:
    _pwos_i18n_stream = True
    def __init__(self, inner):
        self._inner = inner
    def write(self, text):
        try:
            if isinstance(text, str):
                text = _apply(text)
        except Exception:
            pass
        return self._inner.write(text)
    def __getattr__(self, name):
        return getattr(self._inner, name)


def _wrap_streams():
    for name in ("stdout", "stderr"):
        stream = getattr(sys, name, None)
        if stream is not None and not getattr(stream, "_pwos_i18n_stream", False):
            setattr(sys, name, _I18nStream(stream))


def install(get_language=None):
    global _LANG_GETTER
    if get_language is not None:
        _LANG_GETTER = get_language
    if builtins.print is not _print:
        builtins.print = _print
    if builtins.input is not _input:
        builtins.input = _input
    _wrap_streams()


def _load():
    global _I18N, _PATTERNS, _KEYS
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "i18n_extra.json")
    try:
        with open(path, "r", encoding="utf-8") as fh:
            data = json.load(fh)
    except Exception:
        data = {}
    _I18N = data if isinstance(data, dict) else {}
    patterns = []
    keys = []
    for key in _I18N:
        if not any(_PH.findall(key)):
            keys.append(key)
            continue
        parts = []
        last = 0
        for m in _PH.finditer(key):
            parts.append(re.escape(key[last:m.start()].replace("%%", "%")))
            parts.append("(.*?)")
            last = m.end()
        parts.append(re.escape(key[last:].replace("%%", "%")))
        try:
            patterns.append((re.compile("".join(parts), re.S), key))
        except re.error:
            pass
    keys.sort(key=len, reverse=True)
    _PATTERNS = patterns
    _KEYS = keys


_load()
