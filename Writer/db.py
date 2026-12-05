"""SQLite — source of truth. Все таблицы и минимальный CRUD."""

import json
import shutil
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator, Optional

from config import BASE_DIR, DB_PATH, DEFAULTS


# ────────────────────────────────────────────────────────────────
# Подключение
# ────────────────────────────────────────────────────────────────

@contextmanager
def conn() -> Iterator[sqlite3.Connection]:
    """Контекст-менеджер: открывает соединение и ГАРАНТИРОВАННО
    закрывает его. Без этого на Windows файл БД остаётся залоченным."""
    c = sqlite3.connect(DB_PATH)
    c.row_factory = sqlite3.Row
    c.execute("PRAGMA foreign_keys = ON")
    c.execute("PRAGMA busy_timeout = 5000")
    try:
        yield c
        c.commit()
    except Exception:
        c.rollback()
        raise
    finally:
        c.close()


def now() -> str:
    return (datetime.now(timezone.utc).replace(tzinfo=None)
            .isoformat(timespec="seconds"))


# ────────────────────────────────────────────────────────────────
# Схема
# ────────────────────────────────────────────────────────────────

SCHEMA = """
CREATE TABLE IF NOT EXISTS project (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    theme          TEXT NOT NULL,
    genre          TEXT NOT NULL,
    setting        TEXT NOT NULL,
    conflict       TEXT NOT NULL,
    tone           TEXT,
    created_at     TEXT NOT NULL,
    autonomy_level TEXT NOT NULL DEFAULT 'supervised',
    book_format    TEXT NOT NULL DEFAULT 'novel',
    language       TEXT NOT NULL DEFAULT 'ru'
);

CREATE TABLE IF NOT EXISTS world_bible (
    stage_name   TEXT PRIMARY KEY,
    content_json TEXT,
    validated    INTEGER NOT NULL DEFAULT 0,
    created_at   TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS characters (
    id                  TEXT PRIMARY KEY,
    name                TEXT NOT NULL,
    role_in_conflict    TEXT,
    side                TEXT,
    personal_stake      TEXT,
    contradiction       TEXT,
    goals_json          TEXT,
    secrets_json        TEXT,
    knowledge_json      TEXT,
    current_state_json  TEXT,
    created_at          TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS relations (
    from_char   TEXT NOT NULL,
    to_char     TEXT NOT NULL,
    type        TEXT,
    history     TEXT,
    tension     INTEGER DEFAULT 0,
    sympathy    INTEGER DEFAULT 0,
    trust       INTEGER DEFAULT 0,
    resentment  INTEGER DEFAULT 0,
    attraction  INTEGER DEFAULT 0,
    updated_at  TEXT,
    PRIMARY KEY (from_char, to_char)
);

CREATE TABLE IF NOT EXISTS locations (
    id                 TEXT PRIMARY KEY,
    name               TEXT,
    type               TEXT,
    population         TEXT,
    traits_json        TEXT,
    controlled_by_json TEXT,
    connected_to_json  TEXT
);

CREATE TABLE IF NOT EXISTS institutions (
    id              TEXT PRIMARY KEY,
    name            TEXT,
    type            TEXT,
    public_role     TEXT,
    real_role       TEXT,
    resources_json  TEXT,
    weaknesses_json TEXT,
    goals_json      TEXT
);

CREATE TABLE IF NOT EXISTS events (
    id                  TEXT PRIMARY KEY,
    chapter_num         INTEGER,
    type                TEXT,
    description         TEXT,
    participants_json   TEXT,
    causes_json         TEXT,
    consequences_json   TEXT,
    created_at          TEXT
);

CREATE TABLE IF NOT EXISTS secrets (
    id                    TEXT PRIMARY KEY,
    truth                 TEXT,
    known_by_json         TEXT,
    reveal_rules_json     TEXT,
    revealed_at_chapter   INTEGER
);

CREATE TABLE IF NOT EXISTS chapters (
    num         INTEGER PRIMARY KEY,
    title       TEXT,
    pov_char    TEXT,
    plan_json   TEXT,
    text        TEXT,
    status      TEXT DEFAULT 'draft',
    word_count  INTEGER DEFAULT 0,
    created_at  TEXT,
    updated_at  TEXT
);

CREATE TABLE IF NOT EXISTS patches (
    chapter_num INTEGER PRIMARY KEY,
    patch_json  TEXT,
    applied_at  TEXT,
    accepted    INTEGER DEFAULT 0
);

CREATE TABLE IF NOT EXISTS canon_versions (
    chapter_num INTEGER PRIMARY KEY,
    canon_json  TEXT,
    created_at  TEXT
);

CREATE TABLE IF NOT EXISTS story_structure (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    structure_json TEXT,
    created_at     TEXT
);

CREATE TABLE IF NOT EXISTS pipeline_state (
    stage_name  TEXT PRIMARY KEY,
    status      TEXT NOT NULL DEFAULT 'pending',
    started_at  TEXT,
    finished_at TEXT,
    error       TEXT
);

CREATE TABLE IF NOT EXISTS settings (
    key   TEXT PRIMARY KEY,
    value TEXT
);

CREATE TABLE IF NOT EXISTS world_snapshots (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    reason      TEXT,
    bible_json  TEXT NOT NULL,
    created_at  TEXT NOT NULL
);

-- Варианты стадии от разных источников: 'local' (локальная модель),
-- 'strong' (сильная модель по API), 'manual' (вставка через 📥).
-- Активный вариант продублирован в world_bible — читается как раньше.
CREATE TABLE IF NOT EXISTS stage_variants (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    stage_name    TEXT NOT NULL,
    variant       TEXT NOT NULL,
    content_json  TEXT NOT NULL,
    errors_json   TEXT,
    created_at    TEXT NOT NULL,
    is_active     INTEGER NOT NULL DEFAULT 0
);

-- Метаданные готовой книги: аннотация, промпт обложки (инструмент
-- «Аннотация»). Ключи: 'annotation', 'cover_prompt'; value — JSON.
CREATE TABLE IF NOT EXISTS book_meta (
    key        TEXT PRIMARY KEY,
    value_json TEXT,
    updated_at TEXT NOT NULL
);
"""


ALL_TABLES = (
    "project", "world_bible", "characters", "relations",
    "locations", "institutions", "events", "secrets",
    "chapters", "patches", "canon_versions",
    "story_structure", "pipeline_state", "settings",
    "world_snapshots", "stage_variants", "book_meta",
)


def _migrate_legacy_db() -> None:
    """Одноразовый перенос book.db из папки программы в DATA_DIR."""
    if DB_PATH.exists():
        return
    legacy = BASE_DIR / "book.db"
    if legacy.exists():
        try:
            shutil.copy2(legacy, DB_PATH)
        except OSError:
            pass  # читаемая старая база, но не пишемая — стартуем с новой


def init() -> None:
    """Создать схему + дефолтные настройки + записи pipeline_state.
    Также накатывает миграции на существующие базы."""
    _migrate_legacy_db()
    with conn() as c:
        # WAL: параллельные читатели не блокируются писателем,
        # меньше шансов поймать 'database is locked'.
        c.execute("PRAGMA journal_mode = WAL")
        c.executescript(SCHEMA)

        # ── Миграция: добавить book_format в project, если ещё нет
        cols = {r["name"] for r in c.execute("PRAGMA table_info(project)").fetchall()}
        if "book_format" not in cols:
            c.execute(
                "ALTER TABLE project ADD COLUMN book_format "
                "TEXT NOT NULL DEFAULT 'novel'"
            )

        # ── Миграция: добавить language в project, если ещё нет
        cols = {r["name"] for r in c.execute("PRAGMA table_info(project)").fetchall()}
        if "language" not in cols:
            c.execute(
                "ALTER TABLE project ADD COLUMN language "
                "TEXT NOT NULL DEFAULT 'ru'"
            )

        # ── Миграция: режим RPG (none / litrpg / realrpg), фиксируется
        # при создании проекта; 'none' — обычные промпты
        cols = {r["name"] for r in c.execute("PRAGMA table_info(project)").fetchall()}
        if "rpg_mode" not in cols:
            c.execute(
                "ALTER TABLE project ADD COLUMN rpg_mode "
                "TEXT NOT NULL DEFAULT 'none'"
            )

        # ── Миграция: режим исторической прозы (none / historical);
        # 'historical' — мир эпохи строится по знанию модели, не выдумка
        cols = {r["name"] for r in c.execute("PRAGMA table_info(project)").fetchall()}
        if "hist_mode" not in cols:
            c.execute(
                "ALTER TABLE project ADD COLUMN hist_mode "
                "TEXT NOT NULL DEFAULT 'none'"
            )

        # ── Миграция: начальная локация (откуда герой) — для ЛитРПГ
        # (реальный мир героя) и попаданцев (откуда перенёсся); пусто —
        # не используется
        cols = {r["name"] for r in c.execute("PRAGMA table_info(project)").fetchall()}
        if "start_setting" not in cols:
            c.execute(
                "ALTER TABLE project ADD COLUMN start_setting "
                "TEXT NOT NULL DEFAULT ''"
            )

        # ── Миграция: каркас сюжета (stc / hero_journey), фиксируется
        # при создании проекта; 'stc' — биты Save the Cat
        cols = {r["name"] for r in c.execute("PRAGMA table_info(project)").fetchall()}
        if "plot_structure" not in cols:
            c.execute(
                "ALTER TABLE project ADD COLUMN plot_structure "
                "TEXT NOT NULL DEFAULT 'stc'"
            )

        # ── Миграция: добавить qa_json в chapters, если ещё нет
        cols_ch = {r["name"] for r in c.execute("PRAGMA table_info(chapters)").fetchall()}
        if "qa_json" not in cols_ch:
            c.execute("ALTER TABLE chapters ADD COLUMN qa_json TEXT")

        # ── Миграция: добавить summary в chapters, если ещё нет
        cols_ch = {r["name"] for r in c.execute("PRAGMA table_info(chapters)").fetchall()}
        if "summary" not in cols_ch:
            c.execute("ALTER TABLE chapters ADD COLUMN summary TEXT")

        from config import ALL_STAGES

        # Миграция: chapter_words раньше был жёстким значением (3000),
        # теперь это опциональный override (пусто = из формата книги).
        # Старый дефолт убираем, пользовательские значения не трогаем.
        row_cw = c.execute(
            "SELECT value FROM settings WHERE key = 'chapter_words'"
        ).fetchone()
        if row_cw and row_cw["value"] == str(3000):
            c.execute("DELETE FROM settings WHERE key = 'chapter_words'")

        for k, v in DEFAULTS.items():
            c.execute(
                "INSERT OR IGNORE INTO settings(key, value) VALUES (?, ?)",
                (k, v),
            )
        for st in ALL_STAGES:
            c.execute(
                "INSERT OR IGNORE INTO pipeline_state(stage_name) VALUES (?)",
                (st,),
            )


# ────────────────────────────────────────────────────────────────
# Settings
# ────────────────────────────────────────────────────────────────

def get_settings() -> dict:
    with conn() as c:
        rows = c.execute("SELECT key, value FROM settings").fetchall()
    return {r["key"]: r["value"] for r in rows}


def save_settings(data: dict) -> None:
    with conn() as c:
        for k, v in data.items():
            c.execute(
                "INSERT INTO settings(key, value) VALUES (?, ?) "
                "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
                (k, str(v)),
            )


def get_setting(key: str, default: Optional[str] = None) -> Optional[str]:
    with conn() as c:
        row = c.execute("SELECT value FROM settings WHERE key = ?", (key,)).fetchone()
    return row["value"] if row else default


# ────────────────────────────────────────────────────────────────
# Project
# ────────────────────────────────────────────────────────────────

def create_project(theme: str, genre: str, setting: str,
                   conflict: str, tone: str,
                   autonomy: str = "supervised",
                   book_format: str = "novel",
                   language: str = "ru",
                   rpg_mode: str = "none",
                   hist_mode: str = "none",
                   start_setting: str = "",
                   plot_structure: str = "stc") -> int:
    with conn() as c:
        cur = c.execute(
            """INSERT INTO project(theme, genre, setting, start_setting,
                                   conflict, tone, created_at,
                                   autonomy_level, book_format,
                                   language, rpg_mode, hist_mode,
                                   plot_structure)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (theme, genre, setting, start_setting, conflict, tone, now(),
             autonomy, book_format, language, rpg_mode, hist_mode,
             plot_structure),
        )
        return cur.lastrowid


def get_project() -> Optional[dict]:
    with conn() as c:
        row = c.execute("SELECT * FROM project ORDER BY id DESC LIMIT 1").fetchone()
    return dict(row) if row else None


# ────────────────────────────────────────────────────────────────
# Pipeline state
# ────────────────────────────────────────────────────────────────

def set_stage(stage: str, status: str, error: Optional[str] = None) -> None:
    with conn() as c:
        c.execute(
            """UPDATE pipeline_state
                  SET status = ?,
                      error = ?,
                      started_at  = CASE WHEN ? = 'running' THEN ? ELSE started_at END,
                      finished_at = CASE WHEN ? IN ('done','failed','waiting_approval')
                                         THEN ? ELSE finished_at END
                WHERE stage_name = ?""",
            (status, error, status, now(), status, now(), stage),
        )


def get_pipeline() -> list[dict]:
    with conn() as c:
        rows = c.execute("SELECT * FROM pipeline_state").fetchall()
    return [dict(r) for r in rows]


# ────────────────────────────────────────────────────────────────
# world_bible
# ────────────────────────────────────────────────────────────────

def save_bible_stage(stage: str, content: Any, validated: bool = False) -> None:
    payload = json.dumps(content, ensure_ascii=False, indent=2)
    with conn() as c:
        c.execute(
            """INSERT INTO world_bible(stage_name, content_json, validated, created_at)
               VALUES (?, ?, ?, ?)
               ON CONFLICT(stage_name) DO UPDATE SET
                   content_json = excluded.content_json,
                   validated    = excluded.validated,
                   created_at   = excluded.created_at""",
            (stage, payload, int(validated), now()),
        )


def get_bible_stage(stage: str) -> Optional[Any]:
    with conn() as c:
        row = c.execute(
            "SELECT content_json FROM world_bible WHERE stage_name = ?", (stage,)
        ).fetchone()
    return json.loads(row["content_json"]) if row and row["content_json"] else None


def get_outline_title(num: int) -> Optional[str]:
    """Название главы из плана (chapter_outline); None — если его нет."""
    content = get_bible_stage("chapter_outline") or {}
    for ch in (content.get("chapters") or []):
        if isinstance(ch, dict) and ch.get("num") == num:
            t = (ch.get("title") or "").strip()
            return t or None
    return None


def backfill_chapter_titles() -> int:
    """Проставить главам названия из плана там, где title отсутствует или
    равен дефолту «Глава N». Реальные названия не трогаются.
    Идемпотентно; возвращает число исправленных строк.

    Названия в chapters фиксируются в момент генерации: если план потом
    заменили (без названий → с названиями), экспорт печатал дубль
    «Глава 5. Глава 5»."""
    content = get_bible_stage("chapter_outline") or {}
    titles = {c.get("num"): (c.get("title") or "").strip()
              for c in (content.get("chapters") or [])
              if isinstance(c, dict) and c.get("num")}
    if not titles:
        return 0
    fixed = 0
    with conn() as c:
        rows = c.execute("SELECT num, title FROM chapters").fetchall()
        for r in rows:
            new = titles.get(r["num"]) or ""
            old = (r["title"] or "").strip()
            if not new or old == new:
                continue
            if old and old not in (f"Глава {r['num']}",
                                   f"Chapter {r['num']}"):
                continue  # реальное название не трогаем
            c.execute("UPDATE chapters SET title = ? WHERE num = ?",
                      (new, r["num"]))
            fixed += 1
    return fixed


def update_character(cid: str, fields: dict) -> bool:
    """Точечная правка персонажа из карточки на /characters.

    Меняет ровно два места и делает это атомарно (одно соединение):
      1) сырой слой world_bible['characters'] — источник истины для
         страницы, промптов стадий, variants и chars_map;
      2) распакованную таблицу characters — копию для быстрого доступа.
    НЕ затрагивает: id персонажа (на нём держатся relations, pov_threads,
    chars_map и патчи), secrets (таблица secrets), knowledge_json и
    current_state_json (живое состояние из патчей канона).
    Возвращает True, если персонаж найден и обновлён."""
    text_fields = ("name", "role_in_conflict", "personal_stake",
                   "contradiction", "arc_potential",
                   "backstory_wound", "defense_mechanism")
    list_fields = ("goals", "flaws")

    with conn() as c:
        row = c.execute(
            "SELECT content_json FROM world_bible WHERE stage_name = 'characters'"
        ).fetchone()
        if not row or not row["content_json"]:
            return False
        try:
            data = json.loads(row["content_json"])
        except (ValueError, TypeError):
            return False
        entry = next((ch for ch in (data.get("characters") or [])
                      if isinstance(ch, dict) and ch.get("id") == cid), None)
        if entry is None:
            return False

        for k in text_fields:
            if k in fields:
                entry[k] = (fields.get(k) or "").strip()
        for k in list_fields:
            if k in fields:
                entry[k] = [s.strip() for s in (fields.get(k) or [])
                            if isinstance(s, str) and s.strip()]

        c.execute(
            """UPDATE world_bible SET content_json = ?, validated = 1
               WHERE stage_name = 'characters'""",
            (json.dumps(data, ensure_ascii=False, indent=2),),
        )
        c.execute(
            """UPDATE characters SET name = ?, role_in_conflict = ?,
                   side = ?, personal_stake = ?, contradiction = ?,
                   goals_json = ?, secrets_json = ?
               WHERE id = ?""",
            (entry.get("name"), entry.get("role_in_conflict"),
             entry.get("side"), entry.get("personal_stake"),
             entry.get("contradiction"),
             json.dumps(entry.get("goals") or [], ensure_ascii=False),
             json.dumps(entry.get("secrets") or [], ensure_ascii=False),
             cid),
        )
    return True


def get_full_bible() -> dict:
    with conn() as c:
        rows = c.execute("SELECT stage_name, content_json FROM world_bible").fetchall()
    return {
        r["stage_name"]: (json.loads(r["content_json"]) if r["content_json"] else None)
        for r in rows
    }


# ────────────────────────────────────────────────────────────────
# Варианты стадии (локальная / сильная модель / вставка)
# ────────────────────────────────────────────────────────────────

def save_stage_variant(stage: str, variant: str, content: Any,
                       errors: Optional[list[str]] = None,
                       is_active: bool = False) -> int:
    """Сохранить вариант результата стадии. На каждый (stage, variant)
    — одна строка: повторный запуск того же источника перезаписывает её.
    Возвращает id строки."""
    payload = json.dumps(content, ensure_ascii=False)
    errors_json = (json.dumps(errors or [], ensure_ascii=False)
                   if errors is not None else None)
    with conn() as c:
        c.execute(
            """DELETE FROM stage_variants
                WHERE stage_name = ? AND variant = ?""",
            (stage, variant),
        )
        if is_active:
            c.execute(
                "UPDATE stage_variants SET is_active = 0 WHERE stage_name = ?",
                (stage,),
            )
        cur = c.execute(
            """INSERT INTO stage_variants
                   (stage_name, variant, content_json, errors_json,
                    created_at, is_active)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (stage, variant, payload, errors_json, now(),
             int(is_active)),
        )
        return cur.lastrowid


def get_stage_variants(stage: str) -> list[dict]:
    """Все варианты стадии, свежие сверху."""
    with conn() as c:
        rows = c.execute(
            """SELECT id, stage_name, variant, content_json, errors_json,
                      created_at, is_active
                 FROM stage_variants WHERE stage_name = ?
                ORDER BY is_active DESC, created_at DESC, id DESC""",
            (stage,),
        ).fetchall()
    out = []
    for r in rows:
        try:
            content = json.loads(r["content_json"]) if r["content_json"] else None
        except json.JSONDecodeError:
            content = None
        try:
            errors = json.loads(r["errors_json"]) if r["errors_json"] else []
        except json.JSONDecodeError:
            errors = []
        out.append({
            "id":         r["id"],
            "stage":      r["stage_name"],
            "variant":    r["variant"],
            "content":    content,
            "errors":     errors,
            "created_at": r["created_at"],
            "is_active":  bool(r["is_active"]),
            "chars":      len(r["content_json"] or ""),
        })
    return out


def get_stage_variant(variant_id: int) -> Optional[dict]:
    """Один вариант по id (без раскрытия content — только метаданные)."""
    with conn() as c:
        r = c.execute(
            """SELECT id, stage_name, variant, errors_json, created_at,
                      is_active
                 FROM stage_variants WHERE id = ?""",
            (variant_id,),
        ).fetchone()
    if not r:
        return None
    return {
        "id": r["id"], "stage": r["stage_name"], "variant": r["variant"],
        "created_at": r["created_at"], "is_active": bool(r["is_active"]),
    }


def get_stage_variant_content(variant_id: int) -> Optional[Any]:
    with conn() as c:
        r = c.execute(
            "SELECT content_json FROM stage_variants WHERE id = ?",
            (variant_id,),
        ).fetchone()
    return json.loads(r["content_json"]) if r and r["content_json"] else None


def mark_variant_active(stage: str, variant_id: int) -> None:
    """Пометить вариант активным (остальные — неактивными)."""
    with conn() as c:
        c.execute(
            "UPDATE stage_variants SET is_active = 0 WHERE stage_name = ?",
            (stage,),
        )
        c.execute(
            "UPDATE stage_variants SET is_active = 1 WHERE id = ?",
            (variant_id,),
        )


# ────────────────────────────────────────────────────────────────
# Reset
# ────────────────────────────────────────────────────────────────

# Таблицы, которые wipe НЕ трогает — пользовательские настройки.
PRESERVE_TABLES = ("settings",)


def wipe() -> None:
    """Полный сброс проекта: чистим всё, кроме settings.
    Файл book.db не удаляем — на Windows его может держать
    другая сессия SQLite.
    Исключение — справка мира (era_kb): она переживает пересоздание
    проекта, набирать её на эпоху заново каждый раз мучительно.
    Специальная очистка — кнопка «Очистить» в окне справочника."""
    era_kb = get_era_kb()
    tables = [t for t in ALL_TABLES if t not in PRESERVE_TABLES]
    with conn() as c:
        c.execute("PRAGMA foreign_keys = OFF")
        for t in tables:
            c.execute(f"DELETE FROM {t}")

        # Сбрасываем флаги утверждения, иначе они остаются от старой книги
        c.execute(
            "DELETE FROM settings WHERE key IN "
            "('world_approved', 'characters_approved', 'outline_approved', "
            "'world_approved_at', 'characters_approved_at', 'outline_approved_at')"
        )

        c.execute("DELETE FROM sqlite_sequence WHERE name='project'")
        c.execute("PRAGMA foreign_keys = ON")
    init()
    if era_kb:
        save_era_kb(era_kb)

# ────────────────────────────────────────────────────────────────
# Одиночный set_setting
# ────────────────────────────────────────────────────────────────

def set_setting(key: str, value: str) -> None:
    save_settings({key: value})


# ────────────────────────────────────────────────────────────────
# Reset отдельных стадий (каскад)
# ────────────────────────────────────────────────────────────────

def reset_stages(stages: list[str]) -> None:
    """Помечает список стадий как pending и удаляет их из world_bible."""
    with conn() as c:
        for s in stages:
            c.execute(
                "UPDATE pipeline_state "
                "SET status='pending', started_at=NULL, finished_at=NULL, error=NULL "
                "WHERE stage_name=?",
                (s,),
            )
            c.execute("DELETE FROM world_bible WHERE stage_name=?", (s,))

# ────────────────────────────────────────────────────────────────
# Chapters
# ────────────────────────────────────────────────────────────────

def get_chapter(num: int) -> Optional[dict]:
    with conn() as c:
        row = c.execute("SELECT * FROM chapters WHERE num = ?", (num,)).fetchone()
    return dict(row) if row else None


def list_chapters() -> list[dict]:
    with conn() as c:
        rows = c.execute(
            "SELECT num, title, status, word_count, updated_at "
            "FROM chapters ORDER BY num"
        ).fetchall()
    return [dict(r) for r in rows]

# ────────────────────────────────────────────────────────────────
# Patches
# ────────────────────────────────────────────────────────────────

def save_patch(chapter_num: int, patch: dict, applied: bool = False) -> None:
    with conn() as c:
        c.execute(
            """INSERT INTO patches(chapter_num, patch_json, applied_at, accepted)
               VALUES (?, ?, ?, ?)
               ON CONFLICT(chapter_num) DO UPDATE SET
                   patch_json = excluded.patch_json,
                   applied_at = excluded.applied_at,
                   accepted   = excluded.accepted""",
            (chapter_num, json.dumps(patch, ensure_ascii=False),
             now() if applied else None, 1 if applied else 0),
        )


def get_patch(chapter_num: int) -> Optional[dict]:
    with conn() as c:
        row = c.execute(
            "SELECT * FROM patches WHERE chapter_num = ?", (chapter_num,)
        ).fetchone()
    if not row:
        return None
    out = dict(row)
    out["patch"] = json.loads(out["patch_json"]) if out["patch_json"] else {}
    return out


# ────────────────────────────────────────────────────────────────
# Canon versions (снапшоты)
# ────────────────────────────────────────────────────────────────

def save_canon_snapshot(chapter_num: int, canon: dict) -> None:
    with conn() as c:
        c.execute(
            """INSERT INTO canon_versions(chapter_num, canon_json, created_at)
               VALUES (?, ?, ?)
               ON CONFLICT(chapter_num) DO UPDATE SET
                   canon_json = excluded.canon_json,
                   created_at = excluded.created_at""",
            (chapter_num, json.dumps(canon, ensure_ascii=False), now()),
        )


def get_canon_snapshot(chapter_num: int) -> Optional[dict]:
    with conn() as c:
        row = c.execute(
            "SELECT canon_json FROM canon_versions WHERE chapter_num = ?",
            (chapter_num,),
        ).fetchone()
    return json.loads(row["canon_json"]) if row and row["canon_json"] else None


def get_latest_canon_snapshot() -> tuple[Optional[int], Optional[dict]]:
    with conn() as c:
        row = c.execute(
            "SELECT chapter_num, canon_json FROM canon_versions "
            "ORDER BY chapter_num DESC LIMIT 1"
        ).fetchone()
    if not row:
        return None, None
    return row["chapter_num"], json.loads(row["canon_json"])


def get_latest_canon_snapshot_before(num: int) -> tuple[Optional[int], Optional[dict]]:
    """Ближайший снапшот с номером < num — канон на момент до главы num.
    Главы могли пропускаться, поэтому точного num-1 может не быть."""
    with conn() as c:
        row = c.execute(
            "SELECT chapter_num, canon_json FROM canon_versions "
            "WHERE chapter_num < ? ORDER BY chapter_num DESC LIMIT 1",
            (num,),
        ).fetchone()
    if not row:
        return None, None
    return row["chapter_num"], json.loads(row["canon_json"])


def clear_patches_from(num: int) -> None:
    """Удаляет патчи глав num и старше — после отката канона
    они ссылаются на уже несуществующее состояние."""
    with conn() as c:
        c.execute("DELETE FROM patches WHERE chapter_num >= ?", (num,))


def set_chapter_status(num: int, status: str) -> None:
    with conn() as c:
        c.execute(
            "UPDATE chapters SET status = ?, updated_at = ? WHERE num = ?",
            (status, now(), num),
        )

# ────────────────────────────────────────────────────────────────
# Пересказы глав
# ────────────────────────────────────────────────────────────────

def set_chapter_summary(num: int, summary: str) -> None:
    """Сохраняет краткий сюжетный пересказ главы."""
    with conn() as c:
        c.execute(
            "UPDATE chapters SET summary = ?, updated_at = ? WHERE num = ?",
            (summary, now(), num),
        )


def get_story_so_far(num: int) -> list[dict]:
    """Возвращает пересказы всех предыдущих глав (num < текущей),
    у которых есть summary. Отсортированы по номеру главы."""
    with conn() as c:
        rows = c.execute(
            """SELECT num, title, summary
                 FROM chapters
                WHERE num < ? AND summary IS NOT NULL AND summary != ''
                ORDER BY num""",
            (num,),
        ).fetchall()
    return [dict(r) for r in rows]


def get_chapter_events(num: int) -> list[dict]:
    """События, порождённые конкретной главой."""
    with conn() as c:
        rows = c.execute(
            """SELECT id, type, description, participants_json,
                      causes_json, consequences_json
                 FROM events
                WHERE chapter_num = ?
                ORDER BY id""",
            (num,),
        ).fetchall()
    return [dict(r) for r in rows]


def get_recent_chapter_events(before_num: int, limit: int = 10) -> list[dict]:
    """Последние N событий из глав, написанных ДО указанной.
    Не включает события из истории мира (chapter_num IS NULL)."""
    with conn() as c:
        rows = c.execute(
            """SELECT id, chapter_num, type, description, participants_json
                 FROM events
                WHERE chapter_num IS NOT NULL AND chapter_num < ?
                ORDER BY chapter_num DESC, id DESC
                LIMIT ?""",
            (before_num, limit),
        ).fetchall()
    return [dict(r) for r in rows]

# ────────────────────────────────────────────────────────────────
# World snapshots (для отката правок аудита)
# ────────────────────────────────────────────────────────────────

def save_world_snapshot(reason: str) -> int:
    """Сохраняет полный снимок world_bible. Возвращает id снапшота."""
    bible = get_full_bible()
    with conn() as c:
        cur = c.execute(
            """INSERT INTO world_snapshots(reason, bible_json, created_at)
               VALUES (?, ?, ?)""",
            (reason, json.dumps(bible, ensure_ascii=False), now()),
        )
        return cur.lastrowid


def get_world_snapshot(snapshot_id: int) -> Optional[dict]:
    with conn() as c:
        row = c.execute(
            "SELECT * FROM world_snapshots WHERE id = ?", (snapshot_id,)
        ).fetchone()
    if not row:
        return None
    out = dict(row)
    out["bible"] = json.loads(out["bible_json"])
    return out


def list_world_snapshots(limit: int = 10) -> list[dict]:
    with conn() as c:
        rows = c.execute(
            "SELECT id, reason, created_at FROM world_snapshots "
            "ORDER BY id DESC LIMIT ?",
            (limit,),
        ).fetchall()
    return [dict(r) for r in rows]


def restore_world_snapshot(snapshot_id: int) -> None:
    """Восстанавливает world_bible из снапшота.
    pipeline_state не трогает — пользователь сам решает, что перегенерировать."""
    snap = get_world_snapshot(snapshot_id)
    if not snap:
        raise ValueError(f"Снапшот {snapshot_id} не найден.")
    bible = snap["bible"]
    with conn() as c:
        c.execute("DELETE FROM world_bible")
        for stage_name, content in bible.items():
            if content is None:
                continue
            c.execute(
                """INSERT INTO world_bible(stage_name, content_json,
                                           validated, created_at)
                   VALUES (?, ?, 1, ?)""",
                (stage_name, json.dumps(content, ensure_ascii=False), now()),
            )


# ────────────────────────────────────────────────────────────────
# Book meta: аннотация, промпт обложки (инструмент «Аннотация»)
# ────────────────────────────────────────────────────────────────

def save_book_meta(key: str, value: Any) -> None:
    with conn() as c:
        c.execute(
            """INSERT INTO book_meta(key, value_json, updated_at)
               VALUES (?, ?, ?)
               ON CONFLICT(key) DO UPDATE SET
                   value_json = excluded.value_json,
                   updated_at = excluded.updated_at""",
            (key, json.dumps(value, ensure_ascii=False), now()),
        )


def get_book_meta(key: str) -> Optional[dict]:
    with conn() as c:
        row = c.execute(
            "SELECT value_json, updated_at FROM book_meta WHERE key = ?",
            (key,),
        ).fetchone()
    if not row or not row["value_json"]:
        return None
    try:
        value = json.loads(row["value_json"])
    except json.JSONDecodeError:
        return None
    if isinstance(value, dict):
        value["updated_at"] = row["updated_at"]
    return value


# ────────────────────────────────────────────────────────────────
# База знаний мира/эпохи (era_kb): справка пользователя о реальном
# периоде/месте/вселенной. Инъектируется в мировые стадии Фазы 1.
# Хранится в book_meta, но переживает wipe() — создаётся проект заново,
# справка эпохи сохраняется (снимается только кнопкой «Очистить»).
# ────────────────────────────────────────────────────────────────

def save_era_kb(text: str) -> None:
    save_book_meta("era_kb", {"text": text})


def get_era_kb() -> str:
    meta = get_book_meta("era_kb") or {}
    return meta.get("text") or ""