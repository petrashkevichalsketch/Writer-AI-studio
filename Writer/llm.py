"""OpenAI-совместимый адаптер к локальной LLM (Unsloth и др.)."""

import json
import logging
import re
from typing import Iterator, Optional
from urllib.parse import urlparse

import httpx

import db
from translations import translate as _t

_log = logging.getLogger("llm")


class LLMError(RuntimeError):
    pass


# Инлайновые размышления: часть моделей (Qwen и др. без reasoning-parser)
# кладёт мысли прямо в content тегами <think>…</think>.
_THINK_OPEN = "<think>"
_THINK_CLOSE = "</think>"
_THINK_RE = re.compile(r"<think>.*?</think>", re.DOTALL)


def _strip_inline_think(text: str) -> str:
    """Вырезать парные <think>…</think> из полного ответа."""
    return _THINK_RE.sub("", text or "").strip()


def _partial_suffix_len(buf: str, tag: str) -> int:
    """Хвост buf, который может быть началом tag (тег порезан границей чанка)."""
    for n in range(min(len(buf), len(tag) - 1), 0, -1):
        if tag.startswith(buf[-n:]):
            return n
    return 0


class _ThinkSplitter:
    """Режет content-стрим на пары ('reasoning'|'content', text).

    Тег, разрезанный границей чанков, держится в буфере до уверенности.
    """

    def __init__(self) -> None:
        self.in_think = False
        self._buf = ""

    def feed(self, text: str) -> Iterator[tuple[str, str]]:
        self._buf += text
        while self._buf:
            tag = _THINK_CLOSE if self.in_think else _THINK_OPEN
            kind = "reasoning" if self.in_think else "content"
            idx = self._buf.find(tag)
            if idx < 0:
                keep = _partial_suffix_len(self._buf, tag)
                emit = len(self._buf) - keep
                if emit:
                    yield (kind, self._buf[:emit])
                    self._buf = self._buf[emit:]
                return
            if idx:
                yield (kind, self._buf[:idx])
            self._buf = self._buf[idx + len(tag):]
            self.in_think = not self.in_think

    def flush(self) -> Iterator[tuple[str, str]]:
        """Конец стрима: остаток буфера — текст текущего режима
        (незакрытый <think> значит, что модель оборвалась на мыслях)."""
        if self._buf:
            yield ("reasoning" if self.in_think else "content", self._buf)
            self._buf = ""


# chat_template_kwargs — расширение локальных серверов (vLLM, TabbyAPI).
# Облачные OpenAI-совместимые API отвечают 400 на неизвестный параметр,
# поэтому шлём его только на localhost.
_LOCAL_HOSTS = {"127.0.0.1", "localhost", "::1", "0.0.0.0"}


def _is_local(base_url: str) -> bool:
    try:
        host = urlparse(base_url).hostname or ""
    except ValueError:
        return False
    return host.lower() in _LOCAL_HOSTS


def _cfg(profile: str = "main") -> tuple[str, str, str, bool]:
    """(base_url, token, model, thinking) для профиля.

    Профиль 'strong' — облачная/сторонняя модель для стадий планирования.
    Если профиль не настроен (пустой base_url или model_name), падаем на
    основной профиль, чтобы кнопка 🤖 работала всегда."""
    s = db.get_settings()
    if profile == "strong":
        base = (s.get("strong_llm_base_url") or "").rstrip("/")
        model = s.get("strong_llm_model_name") or ""
        if base and model:
            return (
                base,
                s.get("strong_llm_api_token") or "",
                model,
                s.get("strong_enable_thinking", "false") == "true",
            )
    return (
        s.get("llm_base_url", "").rstrip("/"),
        s.get("llm_api_token", ""),
        s.get("llm_model_name", ""),
        s.get("enable_thinking", "false") == "true",
    )


def strong_configured() -> bool:
    """Настроен ли отдельный профиль сильной модели."""
    s = db.get_settings()
    return bool((s.get("strong_llm_base_url") or "").strip()
                and (s.get("strong_llm_model_name") or "").strip())


def strong_model_label() -> str:
    """Имя модели сильного профиля (для UI), или '' если не настроен."""
    s = db.get_settings()
    return s.get("strong_llm_model_name") or ""


def strong_max_tokens() -> int:
    v = _setting_tokens("strong_max_tokens")
    return v if v else DEFAULT_MAX_TOKENS


# Потолок вывода по умолчанию — из Настроек, а не по стадиям
DEFAULT_MAX_TOKENS = 128000
# Служебные запросы (пинг модели) — единственные, кто сохраняет свой
# маленький лимит
_SERVICE_MAX_TOKENS = 256


def _setting_tokens(key: str) -> Optional[int]:
    """Потолок вывода из Настроек. 0 или пусто — потолка нет:
    max_tokens не отправляется, сервер берёт свой максимум."""
    raw = (db.get_setting(key) or "").strip()
    if not raw:
        return None
    try:
        v = int(raw)
    except ValueError:
        return DEFAULT_MAX_TOKENS
    return v if v > 0 else None


def _output_ceiling(profile: str) -> Optional[int]:
    """Общий потолок вывода профиля: strong_max_tokens — для сильной
    модели, chapter_max_tokens — для обычной (всех её стадий)."""
    return _setting_tokens("strong_max_tokens" if profile == "strong"
                           else "chapter_max_tokens")


def _gen_param(profile: str, base_url: str, model: str) -> dict:
    """Доп. параметр генерации вместо температуры — по имени модели.

    Gemini 4: thinking_level (low/medium/high; xhigh — Hydrogen/Neon).
    Opus 5.5: output_config.effort (low/medium/high/xhigh/max).
    medium — дефолт провайдера, тогда параметр не отправляется:
    облачные OpenAI-совместимые API отвечают 400 на неизвестное поле
    (тот же принцип, что у chat_template_kwargs выше)."""
    if _is_local(base_url):
        return {}
    mdl = (model or "").lower()
    key = "strong_effort" if profile == "strong" else "thinking_level"
    level = (db.get_setting(key) or "medium").strip().lower()
    if not level or level == "medium":
        return {}
    if "opus" in mdl:
        return {"output_config": {"effort": level}}
    if "gemini-4" in mdl:
        return {"thinking_level": level}
    return {}


# Ретрай после обрыва генерации в размышлениях (лимит токенов мышления
# на стороне провайдера): следующий chat() принудительно занижает
# уровень размышлений, чтобы ответ влез в лимит. Ставится ретраером
# стадий (runner.py / pipeline_bridge.py) на одну попытку.
_thinking_retry = False


def set_thinking_retry(on: bool) -> None:
    global _thinking_retry
    _thinking_retry = bool(on)


def thinking_truncated(message: str) -> bool:
    """Похоже ли сообщение ошибки на обрыв генерации в размышлениях
    (JSON не влез в лимит вывода — parse_json и недописанный ответ)."""
    m = (message or "").lower()
    return "оборван" in m or "truncated" in m


def _retry_thinking_param(base_url: str, model: str) -> dict:
    if _thinking_retry and not _is_local(base_url):
        mdl = (model or "").lower()
        if "opus" in mdl:
            return {"output_config": {"effort": "low"}}
        if "gemini-4" in mdl:
            return {"thinking_level": "low"}
    return {}


def _log_cache_usage(usage) -> None:
    """В app.log: попадание промпта в кэш Anthropic (cache_control).

    Роутеры отдают нативные поля cache_creation_input_tokens /
    cache_read_input_tokens либо OpenAI-style prompt_tokens_details."""
    if not isinstance(usage, dict):
        return
    created = usage.get("cache_creation_input_tokens")
    read = usage.get("cache_read_input_tokens")
    if read is None:
        details = usage.get("prompt_tokens_details")
        if isinstance(details, dict):
            read = details.get("cached_tokens")
    if created or read:
        _log.info("prompt cache: created=%s read=%s", created, read)


def _headers(token: str) -> dict:
    h = {"Content-Type": "application/json"}
    if token:
        h["Authorization"] = f"Bearer {token}"
    return h


def list_models_at(base_url: str, token: str = "") -> tuple[list[str], str]:
    """Живой список моделей конкретного base_url (GET /models).
    Используется селектором провайдеров в настройках: адрес и токен
    берутся из ТЕКУЩИХ значений формы, а не из сохранённых настроек.
    Возвращает (models, error) — error пуст, если всё ок."""
    if not base_url:
        return [], _t("base_url не настроен")
    try:
        r = httpx.get(f"{base_url.rstrip('/')}/models",
                      headers=_headers(token), timeout=10)
        r.raise_for_status()
        models = [m["id"] for m in r.json().get("data", [])
                  if isinstance(m, dict) and m.get("id")]
        return sorted(models), ""
    except Exception as e:
        return [], f"{type(e).__name__}: {e}"


def list_models(profile: str = "main") -> tuple[list[str], str]:
    """Список моделей профиля из сохранённых настроек."""
    base, token, _, _ = _cfg(profile)
    return list_models_at(base, token)


def chat(messages: list[dict],
         model: Optional[str] = None,
         stream: bool = False,
         temperature: float = 0.8,
         max_tokens: Optional[int] = None,
         profile: str = "main",
         **extra) -> str | Iterator[tuple[str, str]]:
    base, token, default_model, thinking = _cfg(profile)
    if not base:
        raise LLMError(_t("LLM base_url не настроен (Settings)."))
    mdl = model or default_model
    if not mdl:
        raise LLMError(_t("LLM model_name не настроен (Settings)."))

    payload = {
        "model": mdl,
        "messages": messages,
        "temperature": temperature,
        "stream": stream,
    }
    # Лимиты по стадиям не действуют ни в одном режиме: попрошёлковые
    # числа (12000 на пакет плана, 5000 на сцену и т. п.) резали длинные
    # ответы. Потолок один — из Настроек по профилю; 0/пусто = без лимита.
    # Своё значение сохраняют только служебные запросы (пинг).
    if max_tokens is not None and max_tokens <= _SERVICE_MAX_TOKENS:
        payload["max_tokens"] = max_tokens
    else:
        ceiling = _output_ceiling(profile)
        if ceiling:
            payload["max_tokens"] = ceiling
    if not thinking and _is_local(base):
        payload["chat_template_kwargs"] = {"enable_thinking": False}
    payload.update(_gen_param(profile, base, mdl))
    payload.update(_retry_thinking_param(base, mdl))
    payload.update(extra)

    if not stream:
        r = httpx.post(f"{base}/chat/completions",
                       headers=_headers(token), json=payload, timeout=600)
        if r.status_code >= 400:
            raise LLMError(f"{r.status_code}: {r.text[:500]}")
        data = r.json()
        _log_cache_usage(data.get("usage"))
        msg = data["choices"][0]["message"]
        content = _strip_inline_think(msg.get("content") or "")
        if not content:
            content = (msg.get("reasoning_content")
                       or msg.get("reasoning")
                       or "").strip()
        return content

    def _gen() -> Iterator[tuple[str, str]]:
        """Пары (kind, text): 'reasoning' — размышления модели,
        'content' — текст ответа. Размышления берутся из поля
        reasoning_content/reasoning и из инлайновых <think>…</think>."""
        splitter = _ThinkSplitter()
        with httpx.stream("POST", f"{base}/chat/completions",
                          headers=_headers(token), json=payload, timeout=600) as r:
            if r.status_code >= 400:
                body = r.read().decode("utf-8", "ignore")
                raise LLMError(f"{r.status_code}: {body[:500]}")
            for line in r.iter_lines():
                if not line:
                    continue
                if line.startswith("data: "):
                    line = line[6:]
                if line == "[DONE]":
                    break
                try:
                    chunk = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if chunk.get("usage"):
                    _log_cache_usage(chunk["usage"])
                delta = chunk.get("choices", [{}])[0].get("delta", {})
                rd = delta.get("reasoning_content") or delta.get("reasoning")
                if rd:
                    yield ("reasoning", rd)
                if delta.get("content"):
                    yield from splitter.feed(delta["content"])
            yield from splitter.flush()

    return _gen()
