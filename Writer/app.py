"""FastAPI-каркас. Этап 1-2: index, создание проекта, пайплайн + SSE."""

import asyncio
import hashlib
import json
import logging
import os
import re
import shutil
import tempfile
from contextlib import asynccontextmanager
from datetime import datetime
from pathlib import Path
from typing import Optional
from urllib.parse import urlparse

from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import (
    FileResponse,
    HTMLResponse,
    JSONResponse,
    PlainTextResponse,
    RedirectResponse,
    Response,
    StreamingResponse,
)
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from starlette.background import BackgroundTask

import httpx

import analyzer
import annotation
import chapter_engine
import config
import db
import exporter
import llm
import pipeline_bridge
import stage_edit
import state_manager
import translations
import validator
from translations import trf as _t, translate as _tr
from pipeline import run_stage

BASE = Path(__file__).parent
templates = Jinja2Templates(directory=str(BASE / "templates"))
# '_' доступен во всех шаблонах без ctx(): {{ _('Старт') }};
# i18n_json — весь EN-словарь как JSON для window.I18N в JS;
# sv — версия статики для cache-busting (?v=...).
templates.env.globals["_"] = translations.translate
templates.env.globals["i18n_json"] = translations.js_dict_json
templates.env.globals["sv"] = config.STATIC_VERSION
templates.env.globals["app_version"] = config.APP_VERSION


# ── Идентификатор сборки кода: хэшmtime ключевых файлов локализации.
# Виден в футере и в /api/debug/build — мгновенно видно, каким кодом
# работает запущенный процесс (старый процесс = другой build).
_BUILD_FILES = [
    "translations.py", "translations_help.py", "translations_validator.py",
    "pipeline/json_utils.py", "pipeline/questions.py",
    "chapter_engine.py", "audit_fix.py",
    "static/js/ui.js", "static/js/pipeline.js", "static/js/pipeline_wizard.js",
    "templates/base.html",
]


def _build_id() -> str:
    h = hashlib.md5()
    latest = 0.0
    for rel in _BUILD_FILES:
        try:
            mt = (BASE / rel).stat().st_mtime
            latest = max(latest, mt)
            h.update(f"{rel}:{mt:.0f}".encode())
        except OSError:
            h.update(f"{rel}:missing".encode())
    stamp = datetime.fromtimestamp(latest).strftime("%d.%m %H:%M")
    return f"{h.hexdigest()[:8]}·{stamp}"


BUILD_ID = _build_id()
templates.env.globals["build_id"] = BUILD_ID


@asynccontextmanager
async def lifespan(_app: FastAPI):
    db.init()
    # Названия глав, застрявшие на дефолте «Глава N» (главы вставлены
    # до появления плана), выравниваются по текущему плану — иначе
    # экспорт печатал дубль «Глава 5. Глава 5».
    fixed = db.backfill_chapter_titles()
    if fixed:
        logging.getLogger("uvicorn").info(
            "chapter titles backfilled from outline: %d", fixed)
    yield


app = FastAPI(title="Autonomous AI Novelist", lifespan=lifespan)
app.mount("/static", StaticFiles(directory=str(BASE / "static")), name="static")


@app.middleware("http")
async def _block_foreign_origins(request: Request, call_next):
    """Локальное приложение: мутирующий запрос с чужим Origin — это CSRF
    со стороны какой-либо страницы, открытой в браузере пользователя."""
    origin = request.headers.get("origin", "")
    if request.method in ("POST", "PUT", "DELETE") and origin:
        host = (urlparse(origin).hostname or "").lower()
        if host not in ("127.0.0.1", "localhost", "::1"):
            return JSONResponse(status_code=403,
                                content={"detail": "Forbidden origin"})
    response = await call_next(request)
    # HTML не кэшируем: после обновления страницы обязаны прийти свежие
    # (иначе браузер показывает смесь старого и нового перевода).
    ctype = response.headers.get("content-type", "")
    if ctype.startswith("text/html"):
        response.headers["Cache-Control"] = "no-cache"
    return response


def ctx(**kw) -> dict:
    ui_lang = translations.current_lang()
    genre_labels = (config.GENRE_LABELS_EN if ui_lang == "en"
                    else config.GENRE_LABELS)
    rpg_mode_labels = (config.RPG_MODE_LABELS_EN if ui_lang == "en"
                       else config.RPG_MODE_LABELS)
    hist_mode_labels = (config.HIST_MODE_LABELS_EN if ui_lang == "en"
                        else config.HIST_MODE_LABELS)
    book_formats = config.BOOK_FORMATS
    if ui_lang == "en":
        book_formats = {
            k: {**fmt, **config.BOOK_FORMATS_LABELS_EN.get(k, {})}
            for k, fmt in config.BOOK_FORMATS.items()
        }
    base = {
        "project":         db.get_project(),
        "settings":        db.get_settings(),
        "genres":          config.GENRES,
        "genre_labels":    genre_labels,
        "rpg_modes":       config.RPG_MODES,
        "rpg_mode_labels": rpg_mode_labels,
        "hist_modes":       config.HIST_MODES,
        "hist_mode_labels": hist_mode_labels,
        "autonomy_levels": config.AUTONOMY_LEVELS,
        "book_formats":    book_formats,
        "default_format":  config.DEFAULT_BOOK_FORMAT,
        "ui_lang":         ui_lang,
    }
    base.update(kw)
    return base


# ────────────────────────────────────────────────────────────────
# Index / создание проекта
# ────────────────────────────────────────────────────────────────

@app.get("/", response_class=HTMLResponse)
def index(request: Request):
    return templates.TemplateResponse(request, "index.html", ctx())


@app.post("/api/project")
def api_create_project(
    theme: str = Form(...),
    genre: str = Form(...),
    setting: str = Form(...),
    start_setting: str = Form(""),
    conflict: str = Form(...),
    tone: str = Form(""),
    book_format: str = Form("novel"),
    language: str = Form("ru"),
    rpg_mode: str = Form("none"),
    hist_mode: str = Form("none"),
    plot_structure: str = Form("stc"),
):
    if book_format not in config.BOOK_FORMATS:
        book_format = config.DEFAULT_BOOK_FORMAT
    if language not in ("ru", "en"):
        language = "ru"
    if rpg_mode not in config.RPG_MODES:
        rpg_mode = "none"
    if hist_mode not in config.HIST_MODES:
        hist_mode = "none"
    if plot_structure not in config.PLOT_STRUCTURES:
        plot_structure = "stc"

    # Защита от смешивания книг: если старый проект есть, стираем его
    # вместе с флагами утверждения. Иначе старые галочки останутся.
    if db.get_project() is not None:
        db.wipe()

    db.create_project(
        theme=theme.strip(),
        genre=genre.strip(),
        setting=setting.strip(),
        start_setting=start_setting.strip(),
        conflict=conflict.strip(),
        tone=tone.strip(),
        autonomy=db.get_setting("autonomy_level", "supervised"),
        book_format=book_format,
        language=language,
        rpg_mode=rpg_mode,
        hist_mode=hist_mode,
        plot_structure=plot_structure,
    )
    return RedirectResponse(url="/pipeline", status_code=303)


@app.post("/api/project/reset")
def api_reset_project():
    db.wipe()
    return RedirectResponse(url="/", status_code=303)


@app.get("/api/debug/build")
def api_debug_build():
    """Диагностика: каким кодом работает запущенный процесс."""
    def _read(rel: str) -> str:
        try:
            return (BASE / rel).read_text(encoding="utf-8")
        except OSError:
            return ""
    return {
        "build": BUILD_ID,
        "static_version": config.STATIC_VERSION,
        "ui_lang": translations.current_lang(),
        "dict_entries": len(translations._EN),
        "validator_templates": len(translations._VALIDATOR_TEMPLATES),
        "checks": {
            "i18n_script_in_base": "i18n_json() | safe" in _read("templates/base.html"),
            "tr_in_ui_js": "window.tr = tr" in _read("static/js/ui.js"),
            "help_dict_loaded": any("Полное руководство" in k for k in translations._EN),
            "json_utils_wrapped": "trf as _t" in _read("pipeline/json_utils.py"),
            "questions_5000_tokens": "max_tokens=5000" in _read("pipeline/questions.py"),
            "validator_boundary_tr": "translate(x)" in _read("pipeline/runner.py"),
        },
    }


@app.get("/api/ui/language")
def api_get_ui_language():
    """Текущий язык интерфейса — для автономных инструментов (/static/*.html)."""
    return {"lang": translations.current_lang()}


@app.post("/api/ui/language")
def api_set_ui_language(lang: str = Form("ru"), next: Optional[str] = Form(None)):
    """Переключение языка интерфейса (глобально, не зависит от книги).

    Без поля next (вызов из инструментов через fetch) — JSON-ответ вместо
    редиректа."""
    if lang not in ("ru", "en"):
        lang = "ru"
    db.save_settings({"ui_language": lang})
    if next is None:
        return {"ok": True, "lang": lang}
    # Принимаем только внутренние пути — защита от open redirect.
    if not next.startswith("/") or next.startswith("//"):
        next = "/"
    return RedirectResponse(url=next, status_code=303)


@app.post("/api/project/import_plan")
async def api_import_custom_plan(
    request: Request,
    theme: str = Form(...),
    plan_text: str = Form(...),
    language: str = Form("ru"),
):
    import plan_parser

    if language not in ("ru", "en"):
        language = "ru"

    # 1. Сначала — долгий LLM-разбор плана (в executor, чтобы не
    #    блокировать event loop). Старый проект остаётся нетронутым:
    #    если модель не справилась, ничего не теряем.
    loop = asyncio.get_running_loop()
    result = await loop.run_in_executor(
        None, lambda: plan_parser.parse_custom_plan(plan_text)
    )
    if not result.get("ok"):
        raise HTTPException(status_code=400, detail=result.get("error"))
    data = result["data"]

    # 2. Разбор прошёл — только теперь заменяем проект.
    if db.get_project():
        db.wipe()

    db.create_project(
        theme=theme.strip(), genre="custom", setting="custom",
        conflict="custom", tone="custom",
        book_format="novel", language=language
    )
    plan_parser.apply_custom_plan(data)

    # Снимаем approve-флаги, чтобы можно было сразу генерить
    db.set_setting("world_approved", "1")
    db.set_setting("characters_approved", "1")
    db.set_setting("outline_approved", "1")

    return RedirectResponse(url="/chapter/1", status_code=303)


# ────────────────────────────────────────────────────────────────
# Экраны (заглушки, наполняются по мере этапов)
# ────────────────────────────────────────────────────────────────

@app.get("/pipeline", response_class=HTMLResponse)
def pipeline(request: Request):
    return templates.TemplateResponse(
        request,
        "pipeline.html",
        ctx(
            stages=config.STAGES_PHASE1,
            stages_phase2=config.STAGES_PHASE2,
            pipeline=db.get_pipeline(),
            # ✏ правка результата: только на последней выполненной стадии
            editable_stage=stage_edit.editable_stage(),
            editable_stages=sorted(stage_edit.EDITABLE_STAGES),
        ),
    )


@app.get("/world", response_class=HTMLResponse)
def world(request: Request):
    bible = db.get_full_bible()
    audit = bible.get("consistency_audit")
    approved = db.get_setting("world_approved", "0") == "1"

    pipeline_map = {r["stage_name"]: r["status"] for r in db.get_pipeline()}

    stages_data = []
    for s in config.STAGES_PHASE1:
        content = bible.get(s)
        stages_data.append({
            "key":         s,
            "label":       translations.stage_labels().get(s, s),
            "status":      pipeline_map.get(s, "pending"),
            "has_content": bool(content),
            "content":     json.dumps(content, ensure_ascii=False, indent=2)
                           if content is not None else "",
        })

    all_done = all(
        pipeline_map.get(s) == "done"
        for s in config.STAGES_PHASE1
    )

    return templates.TemplateResponse(
        request,
        "world.html",
        ctx(stages=stages_data, audit=audit, approved=approved, all_done=all_done),
    )


@app.post("/api/world/approve")
def api_world_approve():
    db.set_setting("world_approved", "1")
    db.set_setting("world_approved_at", db.now())
    return RedirectResponse(url="/world", status_code=303)


@app.post("/api/world/unapprove")
def api_world_unapprove():
    db.set_setting("world_approved", "0")
    return RedirectResponse(url="/world", status_code=303)


@app.post("/api/world/reset/{stage}")
def api_world_reset(stage: str):
    if stage not in config.STAGES_PHASE1:
        raise HTTPException(status_code=404, detail=f"Unknown stage {stage}")
    idx = config.ALL_STAGES.index(stage)
    to_reset = config.ALL_STAGES[idx:]
    db.reset_stages(to_reset)
    db.set_setting("world_approved", "0")
    return RedirectResponse(url="/world", status_code=303)

@app.post("/api/phase2/reset/{stage}")
def api_phase2_reset(stage: str):
    if stage not in config.STAGES_PHASE2:
        raise HTTPException(status_code=404, detail=f"Unknown phase2 stage {stage}")
    idx = config.STAGES_PHASE2.index(stage)
    to_reset = config.STAGES_PHASE2[idx:]
    db.reset_stages(to_reset)

    # Снять approve-флаги, если они касаются сбрасываемого хвоста
    if "characters" in to_reset:
        db.set_setting("characters_approved", "0")
    if "chapter_outline" in to_reset:
        db.set_setting("outline_approved", "0")

    # Куда вернуть пользователя
    if stage in ("characters", "relations"):
        return RedirectResponse(url="/characters", status_code=303)
    return RedirectResponse(url="/outline", status_code=303)


@app.get("/characters", response_class=HTMLResponse)
def characters(request: Request):
    bible = db.get_full_bible()
    chars = (bible.get("characters") or {}).get("characters") or []
    rels = (bible.get("relations") or {}).get("relations") or []
    approved = db.get_setting("characters_approved", "0") == "1"
    all_done = bool(chars) and bool(rels)
    return templates.TemplateResponse(
        request, "characters.html",
        ctx(characters=chars, relations=rels,
            approved=approved, all_done=all_done),
    )


@app.post("/api/characters/approve")
def api_characters_approve():
    db.set_setting("characters_approved", "1")
    db.set_setting("characters_approved_at", db.now())
    return RedirectResponse(url="/characters", status_code=303)


@app.post("/api/characters/unapprove")
def api_characters_unapprove():
    db.set_setting("characters_approved", "0")
    return RedirectResponse(url="/characters", status_code=303)


@app.post("/api/characters/{cid}/edit")
async def api_character_edit(cid: str, request: Request):
    """Ручная правка карточки персонажа: сырой слой + таблица — атомарно,
    id и связи (relations/pov/secrets/состояние) не затрагиваются."""
    try:
        fields = await request.json()
    except Exception:
        fields = None
    if not isinstance(fields, dict):
        raise HTTPException(status_code=400,
                            detail=_t("Ожидался JSON-объект."))
    if not (fields.get("name") or "").strip():
        raise HTTPException(status_code=400,
                            detail=_t("Имя персонажа не может быть пустым."))
    if not db.update_character(cid, fields):
        raise HTTPException(status_code=404,
                            detail=_t("Персонаж {cid} не найден.", cid=cid))
    return {"ok": True}


@app.get("/structure", response_class=HTMLResponse)
def structure(request: Request):
    bible = db.get_full_bible()
    ss = bible.get("story_structure") or {}
    return templates.TemplateResponse(
        request, "structure.html", ctx(structure=ss),
    )


@app.get("/outline", response_class=HTMLResponse)
def outline(request: Request):
    bible = db.get_full_bible()
    chapters = (bible.get("chapter_outline") or {}).get("chapters") or []
    approved = db.get_setting("outline_approved", "0") == "1"
    all_done = bool(chapters)
    return templates.TemplateResponse(
        request, "outline.html",
        ctx(chapters=chapters, approved=approved, all_done=all_done),
    )


@app.post("/api/outline/approve")
def api_outline_approve():
    db.set_setting("outline_approved", "1")
    db.set_setting("outline_approved_at", db.now())
    return RedirectResponse(url="/outline", status_code=303)


@app.post("/api/outline/unapprove")
def api_outline_unapprove():
    db.set_setting("outline_approved", "0")
    return RedirectResponse(url="/outline", status_code=303)


@app.get("/chapter/{num}", response_class=HTMLResponse)
def chapter(request: Request, num: int):
    bible = db.get_full_bible()
    outline = (bible.get("chapter_outline") or {}).get("chapters") or []
    plan = next((c for c in outline if c.get("num") == num), None)
    if plan is None:
        raise HTTPException(status_code=404, detail=_t("Глава {num} не найдена в плане.", num=num))

    # карта персонажей и локаций для правой панели
    chars_map = {
        c.get("id"): c.get("name")
        for c in (bible.get("characters") or {}).get("characters", [])
    }
    locs_map = {
        l.get("id"): l.get("name")
        for l in (bible.get("geography") or {}).get("locations", [])
    }
    secrets_map = {
        s.get("id"): (s.get("truth") or "")[:160]
        for s in (bible.get("secrets") or {}).get("secrets", [])
    }

    ch = db.get_chapter(num) or {}

    patch_row = db.get_patch(num) or {}
    applied_at = patch_row.get("applied_at") if patch_row.get("accepted") else None

    # прогресс по-сценной генерации: всего битов в плане / готово сцен в черновике
    scenes_total = len(plan.get("beats") or [])
    ch_text = (ch.get("text") or "").strip()
    scenes_done = 0
    if scenes_total and ch_text:
        scenes_done = min(len(chapter_engine.split_scenes(ch_text)), scenes_total)

    return templates.TemplateResponse(
        request, "chapter.html",
        ctx(
            num=num,
            plan=plan,
            chapters=outline,
            text=ch.get("text") or "",
            status=ch.get("status") or "pending",
            word_count=ch.get("word_count") or 0,
            applied_at=applied_at,
            chars_map=chars_map,
            locs_map=locs_map,
            secrets_map=secrets_map,
            scenes_total=scenes_total,
            scenes_done=scenes_done,
        ),
    )


@app.post("/api/chapter/{num}/generate")
async def api_chapter_generate(num: int, request: Request):
    qa_answers = None
    ct = request.headers.get("content-type", "")
    if "multipart/form-data" in ct or "x-www-form-urlencoded" in ct:
        try:
            form = await request.form()
            qa_raw = form.get("qa_json")
            if qa_raw:
                qa_answers = json.loads(qa_raw)
        except Exception:
            qa_answers = None

    async def _gen():
        async for ev in chapter_engine.generate_chapter(num,
                                                       qa_answers=qa_answers):
            yield f"data: {json.dumps(ev, ensure_ascii=False)}\n\n"
        yield 'data: {"type":"end"}\n\n'

    return StreamingResponse(
        _gen(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@app.post("/api/chapter/{num}/generate_scenes")
async def api_chapter_generate_scenes(num: int, request: Request):
    """По-сценная генерация главы (SSE): бит плана — один вызов LLM.

    mode=continue — дописать недостающие сцены (прогресс по числу сцен
    в черновике), mode=restart — переписать главу с первой сцены."""
    qa_answers = None
    mode = "continue"
    ct = request.headers.get("content-type", "")
    if "multipart/form-data" in ct or "x-www-form-urlencoded" in ct:
        try:
            form = await request.form()
            qa_raw = form.get("qa_json")
            if qa_raw:
                qa_answers = json.loads(qa_raw)
            mode = (form.get("mode") or "continue").strip()
        except Exception:
            qa_answers = None
    if mode not in ("continue", "restart"):
        mode = "continue"

    async def _gen():
        async for ev in chapter_engine.generate_chapter_scenes(
                num, qa_answers=qa_answers, mode=mode):
            # См. api_chapter_editor: без проверки обрыва клиента
            # генерация гоняла бы модель призраком после ухода со страницы.
            if await request.is_disconnected():
                return
            yield f"data: {json.dumps(ev, ensure_ascii=False)}\n\n"
        yield 'data: {"type":"end"}\n\n'

    return StreamingResponse(
        _gen(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )

@app.post("/api/chapter/{num}/questions")
async def api_chapter_questions(num: int):
    result = await chapter_engine.ask_questions(num)
    if not result.get("ok"):
        raise HTTPException(status_code=400,
                            detail=result.get("error", _t("Ошибка")))
    return result


@app.post("/api/chapter/{num}/editor")
async def api_chapter_editor(num: int, request: Request):
    """Корректор: стилистическая вычитка текущего текста главы (SSE)."""
    async def _gen():
        async for ev in chapter_engine.editor_review(num):
            # StreamingResponse сам не замечает обрыв клиента: без этой
            # проверки перезагрузка страницы оставляла редактуру гонять
            # модель призраком — вплоть до переполнения видеопамяти,
            # когда пользователь запускает проверку заново.
            if await request.is_disconnected():
                return
            yield f"data: {json.dumps(ev, ensure_ascii=False)}\n\n"
        yield 'data: {"type":"end"}\n\n'

    return StreamingResponse(
        _gen(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )

@app.post("/api/chapter/{num}/save")
async def api_chapter_save(num: int, request: Request):
    form = await request.form()
    text = form.get("text") or ""
    wc = chapter_engine.save_manual_text(num, text)
    return {"ok": True, "word_count": wc}


# ────────────────────────────────────────────────────────────────
# Авторский стиль: отрывок-образец стилистики для генерации глав.
# Хранится в settings (один на проект), в system-промпт генерации
# добавляется движком (chapter_engine._author_style_block) — в
# user-JSON с данными сюжета не попадает.
# ────────────────────────────────────────────────────────────────

# Лимит textarea в UI тот же; по-сценный режим близок к потолку n_ctx,
# поэтому больше отрывка и не нужно.
STYLE_MAX_CHARS = 6000


@app.get("/api/author-style")
def api_author_style_get():
    return {
        "text": db.get_setting("author_style_text") or "",
        "enabled": (db.get_setting("author_style_enabled") or "") == "true",
    }


@app.post("/api/author-style")
async def api_author_style_post(request: Request):
    data = await request.json()
    text = (data.get("text") or "").strip()
    if len(text) > STYLE_MAX_CHARS:
        raise HTTPException(
            400,
            _t("Отрывок слишком длинный: {n} знаков (максимум {m}).",
               n=len(text), m=STYLE_MAX_CHARS),
        )
    db.set_setting("author_style_text", text)
    db.set_setting("author_style_enabled",
                   "true" if data.get("enabled") else "false")
    return {"ok": True, "chars": len(text),
            "enabled": bool(data.get("enabled"))}


# ────────────────────────────────────────────────────────────────
# База знаний мира/эпохи (era_kb): справка пользователя о реальном
# периоде/месте/вселенной. Инъектируется в мировые стадии Фазы 1;
# сюжет и персонажей из неё брать нельзя (правило в системных
# промптах). Хранится в book_meta — чистится wipe() с проектом.
# ────────────────────────────────────────────────────────────────

@app.get("/api/era-kb")
def api_era_kb_get():
    return {"text": db.get_era_kb(),
            "max_chars": config.ERA_KB_MAX_CHARS}


@app.post("/api/era-kb")
async def api_era_kb_post(request: Request):
    data = await request.json()
    text = (data.get("text") or "").strip()
    if len(text) > config.ERA_KB_MAX_CHARS:
        raise HTTPException(
            400,
            _t("Справка слишком длинная: {n} знаков (максимум {m}).",
               n=len(text), m=config.ERA_KB_MAX_CHARS),
        )
    db.save_era_kb(text)
    return {"ok": True, "chars": len(text)}


# ────────────────────────────────────────────────────────────────
# Settings
# ────────────────────────────────────────────────────────────────

@app.get("/settings", response_class=HTMLResponse)
def settings_page(request: Request):
    return templates.TemplateResponse(
        request, "settings.html",
        ctx(providers=config.LLM_PROVIDERS,
            provider_urls=[p[2] for p in config.LLM_PROVIDERS]))


@app.get("/help", response_class=HTMLResponse)
def help_page(request: Request):
    return templates.TemplateResponse(request, "help.html", ctx())


@app.post("/api/settings")
async def api_save_settings(request: Request):
    form = await request.form()
    allowed = set(config.DEFAULTS.keys())
    payload = {k: v for k, v in form.items() if k in allowed}
    db.save_settings(payload)
    return RedirectResponse(url="/settings", status_code=303)


GITHUB_LATEST_URL = (
    "https://api.github.com/repos/petrashkevichalsketch/"
    "Writer-AI-studio/releases/latest"
)
RELEASES_PAGE_URL = (
    "https://github.com/petrashkevichalsketch/Writer-AI-studio/releases"
)


def _version_key(v: str) -> Optional[tuple]:
    """'v0.5.9.1' -> (0, 5, 9, 1); None, если в строке нет цифр."""
    nums = re.findall(r"\d+", v or "")
    return tuple(int(n) for n in nums) or None


def _is_newer(candidate: str, current: str) -> bool:
    """Числовое сравнение версий по сегментам: 0.3.1 < 0.5.9.1."""
    a, b = _version_key(candidate), _version_key(current)
    if not a or not b:
        return False
    pad = max(len(a), len(b))
    a += (0,) * (pad - len(a))
    b += (0,) * (pad - len(b))
    return a > b


@app.post("/api/update/check")
def api_update_check():
    """Проверка обновлений: последний релиз на GitHub -> settings.

    Синхронный def (threadpool): 10-секундный сетевой вызов не должен
    блокировать event loop при локальной LLM-генерации.
    """
    try:
        r = httpx.get(
            GITHUB_LATEST_URL,
            headers={
                "Accept": "application/vnd.github+json",
                "User-Agent": "WriterAIStudio",
            },
            timeout=10,
        )
        r.raise_for_status()
        data = r.json()
    except (httpx.HTTPError, ValueError) as e:
        raise HTTPException(status_code=502, detail=f"GitHub недоступен: {e}")

    tag = (data.get("tag_name") or "").strip()
    latest = tag.lstrip("vV") or tag
    db.save_settings({"latest_release_version": latest})
    return {
        "ok": True,
        "latest": latest,
        "current": config.APP_VERSION,
        "update_available": _is_newer(latest, config.APP_VERSION),
        "html_url": data.get("html_url") or RELEASES_PAGE_URL,
    }


# ────────────────────────────────────────────────────────────────
# Pipeline: запуск и SSE
# ────────────────────────────────────────────────────────────────

@app.post("/api/pipeline/run/{stage}")
async def api_run_stage(stage: str, request: Request):
    qa_answers = None
    ct = request.headers.get("content-type", "")
    if "multipart/form-data" in ct or "x-www-form-urlencoded" in ct:
        try:
            form = await request.form()
            qa_raw = form.get("qa_json")
            if qa_raw:
                qa_answers = json.loads(qa_raw)
        except Exception:
            qa_answers = None

    async def _gen():
        async for ev in run_stage(stage, qa_answers=qa_answers):
            yield f"data: {json.dumps(ev, ensure_ascii=False)}\n\n"
        yield 'data: {"type":"end"}\n\n'

    return StreamingResponse(
        _gen(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@app.get("/api/pipeline/state")
def api_pipeline_state():
    return {"pipeline": db.get_pipeline()}

# ────────────────────────────────────────────────────────────────
# Chapter: analyze / patch / apply / rollback
# ────────────────────────────────────────────────────────────────

@app.post("/api/chapter/{num}/analyze")
def api_chapter_analyze(num: int):
    ch = db.get_chapter(num)
    if not ch or not ch.get("text"):
        raise HTTPException(status_code=400, detail=_t("Глава не сгенерирована."))

    bible = db.get_full_bible()
    plan = json.loads(ch.get("plan_json") or "{}")

    # 1. Вызов анализатора
    try:
        patch = analyzer.analyze(num, ch["text"], plan, bible)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Analyzer error: {e}")

    # 2. Sanitize — отбрасываем несовместимые записи
    patch, warnings = analyzer.sanitize_patch(patch, bible)

    # 3. Валидатор — сообщения на языке UI (WARN: сохраняется)
    raw = validator.validate_state_patch(patch, bible, num)
    raw = [_tr(x) if isinstance(x, str) else x for x in raw]
    errors = [x for x in raw if not x.startswith("WARN:")]
    warn2 = [x[len("WARN:"):].strip() for x in raw if x.startswith("WARN:")]
    all_warnings = (warnings or []) + warn2

    # 4. Сохраняем патч в БД В ЛЮБОМ СЛУЧАЕ — пусть пользователь решает
    db.save_patch(num, patch, applied=False)
    db.set_chapter_status(num, "analyzed")

    return {
        "ok":       len(errors) == 0,
        "patch":    patch,
        "errors":   errors,
        "warnings": all_warnings,
    }


@app.get("/api/chapter/{num}/patch")
def api_chapter_get_patch(num: int):
    p = db.get_patch(num)
    if not p:
        raise HTTPException(status_code=404, detail=_t("Патч не найден."))
    ch = db.get_chapter(num) or {}
    return {
        "chapter_num": num,
        "patch":       p["patch"],
        "accepted":    bool(p["accepted"]),
        "applied_at":  p["applied_at"],
        # статус главы: патч может быть применён к канону, но текст
        # главы позже пересохранён (перегенерация/ручная правка) и
        # глава вернулась в draft — UI обязан это показывать
        "chapter_status": ch.get("status"),
    }


@app.get("/api/chapter/{num}/text")
def api_chapter_text(num: int):
    """Текст главы как он сохранён в БД (для UI после по-сценной генерации)."""
    ch = db.get_chapter(num) or {}
    return {"ok": True, "text": ch.get("text") or "",
            "word_count": ch.get("word_count") or 0}


@app.post("/api/chapter/{num}/apply")
def api_chapter_apply(num: int):
    p = db.get_patch(num)
    if not p:
        raise HTTPException(status_code=400, detail=_t("Сначала запустите Analyze."))
    if p.get("accepted"):
        raise HTTPException(
            status_code=400,
            detail=_t("Патч этой главы уже применён. Для повторного применения "
                      "откатите канон (Rollback) и запустите Analyze заново."),
        )

    bible = db.get_full_bible()

    # Инициализация канона из bible — при первом apply
    latest_n, _ = db.get_latest_canon_snapshot()
    if latest_n is None:
        state_manager.init_canon_from_bible(bible)

    stats = state_manager.apply_patch(num, p["patch"])
    db.save_patch(num, p["patch"], applied=True)
    return {"ok": True, "stats": stats}


@app.post("/api/chapter/{num}/rollback")
def api_chapter_rollback(num: int):
    try:
        state_manager.rollback_to(num)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return {"ok": True}

# ────────────────────────────────────────────────────────────────
# Book: просмотр и экспорт
# ────────────────────────────────────────────────────────────────

@app.get("/book", response_class=HTMLResponse)
def book(request: Request):
    chapters = exporter._chapters()
    stats = exporter._stats(chapters)
    meta = exporter._meta()
    return templates.TemplateResponse(
        request, "book.html",
        ctx(chapters=chapters, stats=stats, meta=meta),
    )


@app.get("/api/book/export/{fmt}")
def api_book_export(fmt: str):
    if fmt == "md":
        text = exporter.to_markdown()
        path = exporter.EXPORT_DIR / (exporter._safe_name(exporter._meta()["title"]) + ".md")
        path.write_text(text, encoding="utf-8")
        return FileResponse(path, media_type="text/markdown",
                            filename=path.name)
    if fmt == "txt":
        text = exporter.to_txt()
        path = exporter.EXPORT_DIR / (exporter._safe_name(exporter._meta()["title"]) + ".txt")
        path.write_text(text, encoding="utf-8")
        return FileResponse(path, media_type="text/plain",
                            filename=path.name)
    if fmt == "docx":
        data = exporter.to_docx_bytes()
        path = exporter.EXPORT_DIR / (exporter._safe_name(exporter._meta()["title"]) + ".docx")
        path.write_bytes(data)
        return FileResponse(
            path,
            media_type=("application/vnd.openxmlformats-officedocument"
                        ".wordprocessingml.document"),
            filename=path.name,
        )
    raise HTTPException(status_code=400, detail=_t("Неизвестный формат: {fmt}", fmt=fmt))

# ────────────────────────────────────────────────────────────────
# Chapter: prompt для внешней модели + вставка текста
# ────────────────────────────────────────────────────────────────

@app.get("/api/chapter/{num}/prompt")
def api_chapter_prompt(num: int):
    try:
        return chapter_engine.build_prompt_text(num)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.get("/api/chapter/{num}/prompt.txt")
def api_chapter_prompt_txt(num: int):
    try:
        data = chapter_engine.build_prompt_text(num)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return Response(
        content=data["combined"],
        media_type="text/plain; charset=utf-8",
        headers={
            "Content-Disposition":
                f'attachment; filename="chapter_{num}_prompt.txt"',
        },
    )


@app.post("/api/chapter/{num}/paste")
async def api_chapter_paste(num: int, request: Request):
    form = await request.form()
    text = (form.get("text") or "").strip()
    if not text:
        raise HTTPException(status_code=400, detail=_t("Пустой текст."))
    wc = chapter_engine.paste_external_text(num, text)
    return {"ok": True, "word_count": wc}


@app.post("/api/chapter/profile")
async def api_chapter_profile(request: Request):
    """Переключение профиля LLM для генерации глав: 'main' | 'strong'."""
    try:
        data = await request.json()
    except Exception:
        data = {}
    profile = (data or {}).get("profile")
    if profile not in ("main", "strong"):
        raise HTTPException(status_code=400,
                            detail=_t("Профиль должен быть main или strong."))
    if profile == "strong" and not llm.strong_configured():
        raise HTTPException(status_code=400,
                            detail=_t("Профиль сильной модели не настроен."))
    db.set_setting("chapter_profile", profile)
    return {"ok": True, "profile": profile}

# ────────────────────────────────────────────────────────────────
# Backup: скачать / загрузить book.db
# ────────────────────────────────────────────────────────────────

@app.get("/api/backup/download")
def api_backup_download():
    # VACUUM INTO требует, чтобы файл-назначение не существовал.
    fd, tmp_path = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    os.unlink(tmp_path)

    try:
        with db.conn() as c:
            # Атомарный консистентный снапшот даже при активной работе.
            # Путь — параметром: имена пользователей бывают с пробелами.
            c.execute("VACUUM INTO ?", (str(tmp_path),))
    except Exception as e:
        if os.path.exists(tmp_path):
            os.unlink(tmp_path)
        raise HTTPException(status_code=500,
                            detail=_t("Не удалось создать снапшот: {e}", e=e))

    fname = f"book_{datetime.now().strftime('%Y-%m-%d_%H%M%S')}.db"
    return FileResponse(
        tmp_path,
        media_type="application/octet-stream",
        filename=fname,
        background=BackgroundTask(lambda: os.unlink(tmp_path)),
    )


@app.post("/api/backup/upload")
async def api_backup_upload(file: UploadFile = File(...)):
    if not file.filename.lower().endswith(".db"):
        raise HTTPException(status_code=400, detail=_t("Ожидается файл .db"))

    data = await file.read()
    if len(data) < 1024:
        raise HTTPException(status_code=400,
                            detail=_t("Файл слишком мал, чтобы быть базой."))
    if not data.startswith(b"SQLite format 3\x00"):
        raise HTTPException(status_code=400,
                            detail=_t("Файл не является SQLite-базой."))

    # Проверяем целостность и схему через временный файл
    fd, tmp_path = tempfile.mkstemp(suffix=".db")
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data)

        import sqlite3
        try:
            c = sqlite3.connect(tmp_path)
            res = c.execute("PRAGMA integrity_check").fetchone()
            if not res or res[0] != "ok":
                raise HTTPException(
                    status_code=400,
                    detail=_t("База повреждена: {res}",
                              res=res[0] if res else 'unknown')
                )
            # Минимальная проверка схемы
            try:
                c.execute("SELECT COUNT(*) FROM pipeline_state").fetchone()
            except sqlite3.OperationalError:
                raise HTTPException(
                    status_code=400,
                    detail=_t("В файле нет таблицы pipeline_state — "
                              "это не база AI-Романиста.")
                )
            c.close()
        except sqlite3.DatabaseError as e:
            raise HTTPException(status_code=400,
                                detail=_t("Не удалось прочитать БД: {e}", e=e))

        # Резервная копия текущей БД
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_path = db.DB_PATH.parent / f"book_before_restore_{ts}.db"
        if db.DB_PATH.exists():
            shutil.copy2(db.DB_PATH, backup_path)

        # Подменяем
        shutil.copy2(tmp_path, db.DB_PATH)

        # Накатываем актуальную схему на восстановленную БД —
        # старые сейвы могут быть без новых таблиц (например, world_snapshots).
        try:
            db.init()
        except Exception as e:
            return {
                "ok": True,
                "backup_path": str(backup_path),
                "message": _t("База восстановлена, но схему обновить не удалось: {e}. "
                              "Перезапустите приложение вручную.", e=e),
            }

        return {
            "ok": True,
            "backup_path": str(backup_path),
            "message": _t("База восстановлена и схема обновлена."),
        }
    finally:
        if os.path.exists(tmp_path):
            os.unlink(tmp_path)

# ────────────────────────────────────────────────────────────────
# Pipeline bridge: промпт для внешней LLM и импорт JSON
# ────────────────────────────────────────────────────────────────

@app.get("/api/pipeline/{stage}/prompt")
def api_pipeline_prompt(stage: str):
    try:
        return pipeline_bridge.build_prompt(stage)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.get("/api/pipeline/{stage}/prompt.txt")
def api_pipeline_prompt_txt(stage: str):
    try:
        data = pipeline_bridge.build_prompt(stage)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return PlainTextResponse(
        content=data["combined"],
        headers={
            "Content-Disposition":
                f'attachment; filename="{stage}_prompt.txt"',
        },
    )


@app.post("/api/pipeline/{stage}/paste")
async def api_pipeline_paste(stage: str, request: Request):
    form = await request.form()
    text = (form.get("text") or "").strip()
    if not text:
        raise HTTPException(status_code=400, detail=_t("Пустой текст."))
    result = pipeline_bridge.import_payload(stage, text)
    if not result.get("ok"):
        result["errors"] = [_tr(x) if isinstance(x, str) else x
                            for x in result.get("errors") or []]
    return result


# ── 🤖 Сильная модель: стрим, варианты, сравнение ──────────────

@app.post("/api/pipeline/{stage}/strong")
async def api_pipeline_strong(stage: str):
    async def _gen():
        async for ev in pipeline_bridge.run_strong_stage(stage):
            yield f"data: {json.dumps(ev, ensure_ascii=False)}\n\n"
        yield 'data: {"type":"end"}\n\n'

    return StreamingResponse(
        _gen(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@app.get("/api/pipeline/{stage}/variants")
def api_pipeline_variants(stage: str):
    vs = db.get_stage_variants(stage)
    return {"stage": stage,
            "variants": [{k: v for k, v in x.items() if k != "content"}
                         for x in vs]}


@app.get("/api/pipeline/{stage}/variants/{variant_id}/compare")
def api_pipeline_variant_compare(stage: str, variant_id: int):
    result = pipeline_bridge.compare_variant(stage, variant_id)
    if not result.get("ok"):
        result["errors"] = [_tr(x) if isinstance(x, str) else x
                            for x in result.get("errors") or []]
    return result


@app.post("/api/pipeline/{stage}/variants/{variant_id}/activate")
def api_pipeline_variant_activate(stage: str, variant_id: int):
    result = pipeline_bridge.activate_variant(stage, variant_id)
    if not result.get("ok"):
        result["errors"] = [_tr(x) if isinstance(x, str) else x
                            for x in result.get("errors") or []]
    return result


# ── ✏ Ручная правка результата стадии (только последняя выполненная) ──

@app.get("/api/pipeline/{stage}/edit")
def api_stage_edit_get(stage: str):
    if stage not in stage_edit.EDITABLE_STAGES:
        raise HTTPException(status_code=404,
                            detail=_t("Стадия {stage} не поддерживается.",
                                      stage=stage))
    if stage_edit.editable_stage() != stage:
        raise HTTPException(
            status_code=409,
            detail=_t("Стадия {stage} не является последней выполненной — "
                      "редактирование заблокировано, чтобы не противоречить "
                      "уже сгенерированному лору.", stage=stage))
    content = stage_edit.get_stage_content(stage)
    if content is None:
        raise HTTPException(
            status_code=404,
            detail=_t("У стадии {stage} нет результата в базе.", stage=stage))
    return {"stage": stage, "content": content}


@app.post("/api/pipeline/{stage}/edit")
async def api_stage_edit_post(stage: str, request: Request):
    try:
        data = await request.json()
    except Exception:
        data = None
    result = stage_edit.save_stage_edit(stage, data)
    if not result.get("ok"):
        # 409 — нарушено правило «последняя выполненная»; 422 — валидация.
        code = 409 if result.get("code") == "locked" else 422
        raise HTTPException(status_code=code, detail=result["errors"])
    return {"ok": True}


# ── ⬇ Выгрузка готового chapter_outline в файл (анализ внешней
#    моделью). Файл пишется в exports/ и отдаётся как attachment —
#    на Android перехватывается DownloadListener'ом в «Загрузки»,
#    как экспорт книги и бэкап. ────────────────────────────────────

@app.get("/api/pipeline/chapter_outline/export.txt")
def api_outline_export_txt():
    data = stage_edit.get_outline_for_export()
    if data is None:
        raise HTTPException(
            status_code=400,
            detail=_t("У стадии {stage} нет результата в базе.",
                      stage="chapter_outline"))
    path = exporter.EXPORT_DIR / "chapter_outline.txt"
    path.write_text(stage_edit.build_outline_txt(data), encoding="utf-8")
    return FileResponse(path, media_type="text/plain; charset=utf-8",
                        filename="chapter_outline.txt")


@app.get("/api/pipeline/chapter_outline/export.json")
def api_outline_export_json():
    data = stage_edit.get_outline_for_export()
    if data is None:
        raise HTTPException(
            status_code=400,
            detail=_t("У стадии {stage} нет результата в базе.",
                      stage="chapter_outline"))
    path = exporter.EXPORT_DIR / "chapter_outline.json"
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2),
                    encoding="utf-8")
    return FileResponse(path, media_type="application/json; charset=utf-8",
                        filename="chapter_outline.json")


@app.post("/api/llm/ping/strong")
def api_llm_ping_strong():
    """Проверка связи с профилем сильной модели из настроек."""
    if not llm.strong_configured():
        raise HTTPException(status_code=400,
                            detail=_t("Профиль сильной модели не настроен."))
    try:
        text = llm.chat(
            [
                {"role": "system",
                 "content": "You are a test assistant. Answer with strict "
                            "JSON, no markdown."},
                {"role": "user",
                 "content": 'Return JSON {"ok": true, "message": "<one word>"}'},
            ],
            stream=False, temperature=0.2, max_tokens=64,
            profile="strong",
        )
    except Exception as e:
        raise HTTPException(status_code=502, detail=str(e))
    return {"ok": bool(text and text.strip()), "raw": (text or "")[:200]}


@app.post("/api/llm/models")
async def api_llm_models(request: Request):
    """Живой список моделей провайдера (GET {base_url}/models).
    Принимает ТЕКУЩИЕ значения формы настроек (ещё не сохранённые):
    {"profile": "main"|"strong", "base_url": "...", "token": "..."}."""
    try:
        data = await request.json()
    except Exception:
        data = {}
    base = ((data or {}).get("base_url") or "").strip()
    token = (data or {}).get("token") or ""
    if not base:
        raise HTTPException(status_code=400,
                            detail=_t("Укажите base_url провайдера."))
    models, error = llm.list_models_at(base, token)
    if error:
        raise HTTPException(status_code=502, detail=error)
    return {"ok": True, "models": models, "count": len(models)}


@app.post("/api/pipeline/{stage}/questions")
async def api_pipeline_questions(stage: str):
    from pipeline import questions as pq
    result = await pq.ask_questions(stage)
    if not result.get("ok"):
        raise HTTPException(status_code=400,
                            detail=result.get("error", _t("Ошибка")))
    return result

# ────────────────────────────────────────────────────────────────
# Audit fix
# ────────────────────────────────────────────────────────────────

@app.post("/api/audit/fix/{index}")
def api_audit_fix(index: int):
    import audit_fix
    try:
        result = audit_fix.fix_problem(index)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    if not result.get("ok"):
        raise HTTPException(status_code=400,
                            detail="; ".join(result.get("errors") or [_t("Ошибка")]))
    return result


@app.get("/api/audit/snapshots")
def api_audit_snapshots():
    return {"snapshots": db.list_world_snapshots(limit=10)}


@app.post("/api/audit/rollback/{snapshot_id}")
def api_audit_rollback(snapshot_id: int):
    try:
        db.restore_world_snapshot(snapshot_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    db.set_setting("world_approved", "0")
    return {"ok": True}


@app.get("/api/bible/{stage}")
def api_get_bible_stage(stage: str):
    content = db.get_bible_stage(stage)
    if content is None:
        raise HTTPException(status_code=404,
                            detail=_t("Слой '{stage}' пуст.", stage=stage))
    return {"stage": stage, "content": content}


@app.post("/api/audit/suggest/{stage}")
def api_audit_suggest(stage: str):
    """Возвращает предложение модели для слоя БЕЗ записи в БД.
    Использует рекомендацию первой проблемы с этим слоем."""
    import audit_fix
    bible = db.get_full_bible()
    audit = bible.get("consistency_audit") or {}
    problems = audit.get("problems") or []

    # Ищем первую проблему с указанным слоем
    match = next(
        (i for i, p in enumerate(problems) if p.get("layer") == stage),
        None,
    )
    if match is None:
        raise HTTPException(
            status_code=404,
            detail=_t("В аудите нет проблемы со слоем '{stage}'.", stage=stage),
        )

    result = audit_fix.suggest_fix(match)
    if not result.get("ok"):
        raise HTTPException(status_code=400,
                            detail="; ".join(result.get("errors") or [_t("Ошибка")]))
    return {"stage": stage, "content": result["content"]}


@app.post("/api/audit/manual_edit/{stage}")
async def api_audit_manual_edit(stage: str, request: Request):
    """Сохраняет отредактированный слой. По умолчанию — без сброса downstream."""
    import audit_fix
    import traceback as _tb

    form = await request.form()
    raw = (form.get("content_json") or "").strip()
    reset_flag = form.get("reset_downstream") == "1"

    if not raw:
        raise HTTPException(status_code=400, detail=_t("Пустой JSON."))

    try:
        content = json.loads(raw)
    except json.JSONDecodeError as e:
        raise HTTPException(status_code=400, detail=_t("Невалидный JSON: {e}", e=e))

    try:
        result = audit_fix.save_manual_edit(stage, content,
                                            reset_downstream=reset_flag)
    except Exception as e:
        # Возвращаем трейсбек как JSON, а не как plain "Internal Server Error"
        raise HTTPException(
            status_code=500,
            detail=f"{type(e).__name__}: {e}\n\n{_tb.format_exc()}",
        )

    if not result.get("ok"):
        raise HTTPException(status_code=400,
                            detail="; ".join(result.get("errors") or [_t("Ошибка")]))
    return result

# ────────────────────────────────────────────────────────────────
# LLM info
# ────────────────────────────────────────────────────────────────
@app.get("/api/llm_models")
def api_llm_models():
    models, error = llm.list_models()
    return {"models": models, "error": error}


# ────────────────────────────────────────────────────────────────
# Аннотация: досье, генерация (SSE), сохранение в book_meta
# ────────────────────────────────────────────────────────────────

@app.get("/api/annotation/context")
def api_annotation_context():
    """Досье книги для инструмента «Аннотация» (БЕЗ текстов глав)."""
    if not db.get_project():
        raise HTTPException(status_code=400,
                            detail=_t("Проект не создан."))
    ctx = annotation.build_context()
    ctx["profiles"] = {
        "main_model": db.get_setting("llm_model_name") or "",
        "strong_configured": llm.strong_configured(),
        "strong_model": llm.strong_model_label(),
    }
    return ctx


@app.post("/api/annotation/generate")
async def api_annotation_generate(request: Request):
    """SSE-генерация аннотаций / промптов обложки / правки.

    body: {"kind": "annotation"|"cover"|"refine",
           "profile": "main"|"strong",
           "target": "annotation"|"cover"   (для refine),
           "instruction": str               (для refine),
           "history": [{role, content}, …]  (для refine)}"""
    try:
        data = await request.json()
    except Exception:
        data = {}
    data = data if isinstance(data, dict) else {}

    async def _gen():
        async for ev in annotation.generate(
                kind=(data.get("kind") or "annotation"),
                profile=(data.get("profile") or "main"),
                target=(data.get("target") or "annotation"),
                instruction=data.get("instruction"),
                history=data.get("history")):
            yield f"data: {json.dumps(ev, ensure_ascii=False)}\n\n"
        yield 'data: {"type":"end"}\n\n'

    return StreamingResponse(
        _gen(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@app.get("/api/annotation/saved")
def api_annotation_saved():
    return annotation.load_saved()


@app.post("/api/annotation/save")
async def api_annotation_save(request: Request):
    try:
        data = await request.json()
    except Exception:
        data = {}
    data = data if isinstance(data, dict) else {}
    result = annotation.save_result(
        annotation=data.get("annotation"),
        cover_prompt=data.get("cover_prompt"),
        profile=(data.get("profile") or "main"),
    )
    if not result.get("ok"):
        raise HTTPException(status_code=400, detail=result.get("error"))
    return result