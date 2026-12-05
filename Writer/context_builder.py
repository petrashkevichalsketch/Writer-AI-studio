"""Сборка контекста для генерации одной главы. Программно, без LLM."""

import json
from typing import Any

from plot_structure import story_stage_for_chapter


def _project_block(project: dict) -> dict:
    return {
        "theme":         project["theme"],
        "genre":         project["genre"],
        "setting":       project["setting"],
        "start_setting": project.get("start_setting") or "",
        "conflict":      project["conflict"],
        "tone":          project.get("tone") or "",
        "language":      project.get("language") or "ru",
    }


def _rpg_writer_context(bible: dict, outline: dict, num: int) -> dict:
    """Жанровые подмножества для писателя сцен в RPG-режиме.

    Собирается из story_structure (progression_ledger, enemy_ladder,
    system_rules, build_arc) и жанровых полей плана этой главы.
    Писатель видит пределы навыков (limit/cost), активные тиры и
    затронутые правила — без них жанровые правила промпта работают
    вслепую.
    """
    ss = bible.get("story_structure") or {}

    rules = ss.get("system_rules") or []
    touched = set(outline.get("rules_touched") or [])
    # затронутые правилами главы + все, установленные системой к этой главе
    active_rules = [
        r for r in rules
        if isinstance(r, dict)
        and (r.get("id") in touched
             or (isinstance(r.get("established_at"), int)
                 and r["established_at"] <= num))
    ]

    progression = [
        g for g in (ss.get("progression_ledger") or [])
        if isinstance(g, dict)
        and isinstance(g.get("chapter"), int) and g["chapter"] <= num
    ]

    enemies = [
        e for e in (ss.get("enemy_ladder") or [])
        if isinstance(e, dict) and num in (e.get("chapters") or [])
    ]

    rpg_ctx = {
        "system_rules": active_rules,
        "progression": progression,
        "enemies": enemies,
    }
    if ss.get("build_arc"):
        rpg_ctx["build_arc"] = ss["build_arc"]
    return rpg_ctx


def _get_outline(bible: dict, num: int) -> dict | None:
    chapters = (bible.get("chapter_outline") or {}).get("chapters") or []
    for c in chapters:
        if isinstance(c, dict) and c.get("num") == num:
            return c
    return None


def _get_story_beat(bible: dict, num: int) -> dict | None:
    """Возвращает Save the Cat бит, назначенный этой главе.

    В «Путешествии героя» бит — техническое зеркало стадии; писателю
    отдаём саму стадию (без имени бита Save the Cat)."""
    ss = bible.get("story_structure") or {}
    stage = story_stage_for_chapter(ss, num)
    if stage is not None:
        return stage
    for b in ss.get("story_beats") or []:
        if isinstance(b, dict) and b.get("chapter") == num:
            return {
                "key":         b.get("key"),
                "name":        b.get("name"),
                "description": b.get("description"),
            }
    return None


def _get_pov_style_anchor(bible: dict, num: int) -> str | None:
    """Стилевой якорь POV-нити этой главы (голос: лексика, ритм, оптика)."""
    ss = bible.get("story_structure") or {}
    for th in ss.get("pov_threads") or []:
        if isinstance(th, dict) and num in (th.get("chapters") or []):
            return th.get("style_anchor")
    return None


def _characters_by_ids(bible: dict, ids: list[str]) -> list[dict]:
    all_chars = (bible.get("characters") or {}).get("characters") or []
    wanted = set(ids or [])
    return [c for c in all_chars if c.get("id") in wanted]


def _relations_for(bible: dict, ids: list[str]) -> list[dict]:
    rels = (bible.get("relations") or {}).get("relations") or []
    wanted = set(ids or [])
    # Эволюция отношений из БД: анализатор патчит оси (trust += delta и
    # т.д.), а сырая библия знает только стартовые значения — и часто
    # вообще одну ось tension. Читаем текущие значения поверх библии,
    # как _abilities_for читает способности.
    import db
    db_map: dict[tuple[str, str], dict] = {}
    try:
        with db.conn() as c:
            rows = c.execute(
                "SELECT from_char, to_char, trust, sympathy, "
                "resentment, attraction, tension FROM relations").fetchall()
        for r in rows:
            db_map[(r["from_char"], r["to_char"])] = dict(r)
    except Exception:
        pass
    out = []
    for r in rels:
        if r.get("from") in wanted and r.get("to") in wanted:
            r2 = dict(r)
            pair = db_map.get((r.get("from"), r.get("to")))
            if pair:
                for axis in ("trust", "sympathy", "resentment",
                             "attraction", "tension"):
                    v = pair.get(axis)
                    if isinstance(v, (int, float)) and v:
                        r2[axis] = int(v)
            # амбивалентность считаем по слитым значениям, не по t₀
            r2["ambivalence"] = _ambivalence_notes(r2)
            out.append(r2)
    return out


def _ambivalence_notes(rel: dict) -> list[str]:
    """Программно вычислить противоречия в чувствах.
    Модель тратит меньше внимания на анализ чисел."""
    trust = rel.get("trust") or 0
    symp  = rel.get("sympathy") or 0
    res   = rel.get("resentment") or 0
    attr  = rel.get("attraction") or 0

    notes = []
    if symp >= 50 and trust < 30:
        notes.append("симпатия высокая, доверие низкое — "
                     "тёплые жесты, холодные решения")
    if attr >= 50 and res >= 50:
        notes.append("притяжение и обида одновременно — "
                     "любовь-ненависть")
    if trust >= 50 and symp < 30:
        notes.append("доверяет, но не симпатизирует — "
                     "деловой тон без тепла")
    if trust < 30 and res >= 50:
        notes.append("не доверяет и обижен — "
                     "закрытость, короткие ответы")
    if attr >= 50 and trust < 30:
        notes.append("влечение без доверия — "
                     "сближение через конфликт")
    return notes

def _abilities_for(chars: list[dict], limit: int = 10) -> dict:
    """Способности персонажей сцены — читаем из БД (таблица characters,
    поле current_state_json), а не из bible."""
    import db
    if not chars:
        return {}

    ids = [c.get("id") for c in chars if c.get("id")]
    if not ids:
        return {}

    placeholders = ",".join("?" * len(ids))
    with db.conn() as conn:
        rows = conn.execute(
            f"SELECT id, current_state_json FROM characters "
            f"WHERE id IN ({placeholders})",
            ids,
        ).fetchall()

    state_by_id = {r["id"]: r["current_state_json"] for r in rows}

    out = {}
    for cid in ids:
        raw = state_by_id.get(cid)
        if not raw:
            continue
        try:
            state = json.loads(raw)
        except Exception:
            continue

        abilities = state.get("abilities") or {}
        items = []
        for name, data in abilities.items():
            if not isinstance(data, dict):
                continue
            items.append({
                "name":        name,
                "level":       data.get("level", 1),
                "description": data.get("description", ""),
                "since":       data.get("since"),
            })

        items.sort(key=lambda a: (a["since"] or 0, a["level"]), reverse=True)
        if items:
            out[cid] = items[:limit]

    return out


def _find_location(bible: dict, loc_id: str) -> dict | None:
    for l in (bible.get("geography") or {}).get("locations") or []:
        if l.get("id") == loc_id:
            return l
    return None


def _knowledge_for(chars: list[dict]) -> dict:
    """Факты, узнанные персонажами в написанных главах (knowledge_gained
    патчей). Библия хранит только стартовое знание карточки; наработанное
    живёт в БД и без этого блока писателю не видно — он будет играть
    персонажей, не знающими того, что они уже узнали."""
    import db
    if not chars:
        return {}
    ids = [c.get("id") for c in chars if c.get("id")]
    if not ids:
        return {}
    placeholders = ",".join("?" * len(ids))
    try:
        with db.conn() as c:
            rows = c.execute(
                f"SELECT id, knowledge_json FROM characters "
                f"WHERE id IN ({placeholders})", ids).fetchall()
    except Exception:
        return {}
    out = {}
    for r in rows:
        try:
            facts = json.loads(r["knowledge_json"] or "[]")
        except Exception:
            continue
        facts = [f.strip() for f in facts
                 if isinstance(f, str) and f.strip()]
        if facts:
            out[r["id"]] = facts
    return out


def _recent_events(num: int, limit: int = 10) -> list[dict]:
    """События ПРЕДЫДУЩИХ ГЛАВ. История мира сюда не подмешивается:
    события многолетней давности под ярлыком «предыдущих глав» модель
    читает как недавний канон — они уходят в background_events."""
    import db

    chapter_events = db.get_recent_chapter_events(num, limit=limit)
    out = []
    for ev in chapter_events:
        try:
            parts = json.loads(ev.get("participants_json") or "[]")
        except Exception:
            parts = []
        out.append({
            "id":           ev.get("id"),
            "chapter":      ev.get("chapter_num"),
            "type":         ev.get("type"),
            "description":  ev.get("description"),
            "participants": parts,
        })
    return out


def _world_history_events(bible: dict, limit: int = 5) -> list[dict]:
    """События истории мира (до начала романа) — отдельный фоновый блок
    с ясной семантикой, чтобы модель не путала их с главами."""
    events = (bible.get("history") or {}).get("events") or []
    events = sorted(
        [e for e in events
         if isinstance(e, dict) and isinstance(e.get("year"), int)],
        key=lambda e: e["year"],
    )
    return [
        {"id": e.get("id"), "year": e["year"],
         "description": e.get("description")}
        for e in events[-limit:]
    ]


def _relevant_lore(bible: dict, threshold: float = 0.5) -> dict:
    rel = (bible.get("relevance_map") or {}).get("relevance") or {}
    institutions = (bible.get("institutions") or {}).get("institutions") or []
    locations = (bible.get("geography") or {}).get("locations") or []

    keep_inst = [
        i for i in institutions
        if rel.get(i.get("id"), 0) >= threshold
    ]
    keep_loc = [
        l for l in locations
        if rel.get(l.get("id"), 0) >= threshold
    ]
    return {
        "institutions": keep_inst,
        "locations": keep_loc,
    }


def _secrets_view(bible: dict, num: int) -> tuple[list, list]:
    """(активные, досрочно раскрытые).

    Активные — плановое окно foreshadow_from ≤ num ≤ reveal_at_chapter.
    Секрет с revealed_at_chapter в БД уже частично или полностью раскрыт
    в предыдущих главах: требовать от писателя «не раскрывай» об уже
    раскрытом — противоречие с каноном, поэтому он уходит в отдельный
    блок already_revealed."""
    import db
    ss = bible.get("story_structure") or {}
    schedule = {x.get("secret_id"): x for x in (ss.get("reveal_schedule") or [])}
    secrets = (bible.get("secrets") or {}).get("secrets") or []

    revealed: dict = {}
    try:
        with db.conn() as c:
            rows = c.execute(
                "SELECT id, revealed_at_chapter FROM secrets "
                "WHERE revealed_at_chapter IS NOT NULL").fetchall()
        revealed = {r["id"]: r["revealed_at_chapter"] for r in rows}
    except Exception:
        pass

    active, already = [], []
    for s in secrets:
        sid = s.get("id")
        sch = schedule.get(sid)
        if not sch:
            continue
        if sid in revealed:
            already.append({
                "id": sid,
                "truth": s.get("truth"),
                "revealed_at_chapter": revealed[sid],
            })
            continue
        ff = sch.get("foreshadow_from", 1)
        rc = sch.get("reveal_at_chapter", 999)
        if ff <= num <= rc:
            active.append({
                "id": sid,
                "truth": s.get("truth"),
                "reveal_at_chapter": rc,
                "foreshadow_from": ff,
                "reveal_priority": s.get("reveal_priority"),
            })
    return active, already


def _prev_chapter_tail(bible: dict, num: int, max_chars: int = 2000) -> str:
    """Последние ~2000 знаков предыдущей главы, если она уже написана."""
    if num <= 1:
        return ""
    prev = _get_outline(bible, num - 1)
    if not prev:
        return ""
    import db
    with db.conn() as c:
        row = c.execute(
            "SELECT text FROM chapters WHERE num = ?", (num - 1,)
        ).fetchone()
    if not row or not row["text"]:
        return ""
    text = row["text"]
    return text[-max_chars:]


def _story_so_far(num: int) -> list[dict]:
    """Пересказы всех предыдущих глав — сжатая история того,
    что уже произошло. Каждый — 3–5 предложений."""
    import db
    return db.get_story_so_far(num)


def build_context(project: dict, bible: dict, num: int,
                  word_target: int = 3000,
                  qa_answers: list[dict] | None = None) -> dict:
    """Полный контекст для вызова LLM при генерации главы."""
    outline = _get_outline(bible, num)
    if outline is None:
        raise ValueError(f"Глава {num} не найдена в chapter_outline.")

    present_ids = outline.get("characters_present") or []
    present_chars = _characters_by_ids(bible, present_ids)
    rels = _relations_for(bible, present_ids)
    loc = _find_location(bible, outline.get("location"))

    abilities_map = _abilities_for(present_chars)
    pov_id = outline.get("pov")

    chapter_block = {
        "num": num,
        "title": outline.get("title"),
        "pov": pov_id,
        "act": outline.get("act"),
        "purpose": outline.get("purpose"),
        "beats": outline.get("beats") or [],
        "key_objects": outline.get("key_objects") or [],
        "time_of_day": outline.get("time_of_day"),
        "mood": outline.get("mood"),
        "location": loc,
        "tension": outline.get("tension_target"),
        "word_target": word_target,
        "story_beat": _get_story_beat(bible, num),
        "pov_style_anchor": _get_pov_style_anchor(bible, num),
        "secrets_touched": outline.get("secrets_touched") or [],
    }

    # Жанровые поля плана (RPG — цели кривых и жанровые ссылки;
    # «Бояръ-анимэ» — каркас главы, ставка, цена успеха и внешнее
    # давление): прокидываются в блок chapter, чтобы писатель их видел;
    # у обычных проектов этих полей в плане нет — контекст остаётся
    # прежним.
    ss = bible.get("story_structure") or {}
    if ss.get("rpg_mode"):
        chapter_block["rpg_mode"] = ss["rpg_mode"]
    for _k in ("power_target", "threat_target", "progression_refs",
               "enemy_refs", "rules_touched", "cost_paid",
               "frame", "stakes", "cost_of_success", "external_pressure"):
        if _k in outline:
            chapter_block[_k] = outline[_k]
    if qa_answers:
        chapter_block["user_answers"] = qa_answers

    active_secrets, already_revealed = _secrets_view(bible, num)
    ctx = {
        "project":           _project_block(project),
        "chapter":           chapter_block,
        "world_core":        bible.get("world_core") or {},
        "world_rules":       bible.get("world_rules") or {},
        "characters":        present_chars,
        "relations":         rels,
        "knowledge_later":   _knowledge_for(present_chars),
        "abilities":         abilities_map,
        "pov_abilities":     abilities_map.get(pov_id, []),
        "recent_events":     _recent_events(num, limit=10),
        "background_events": _world_history_events(bible),
        "story_so_far":      _story_so_far(num),
        "relevant_lore":     _relevant_lore(bible, threshold=0.5),
        "active_secrets":    active_secrets,
        "already_revealed":  already_revealed,
        "prev_chapter_tail": _prev_chapter_tail(bible, num, max_chars=2000),
    }
    if ss.get("rpg_mode"):
        ctx.update(_rpg_writer_context(bible, outline, num))
    return ctx