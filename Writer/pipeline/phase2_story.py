"""Стадии Фазы 2: characters, relations, story_structure, chapter_outline."""

import json
import logging
import threading
from typing import Any

import db
import llm
import prompt_loader
import plot_structure
import validator

from config import ERA_KB_MAX_CHARS, era_kb_kind
from . import progress as prog
from .json_utils import parse_json
from .registry import StageSpec, register

_log = logging.getLogger(__name__)

# Бюджет вывода пакета плана глав: не меньше 12000 токенов и по столько
# на каждую главу пакета
OUTLINE_TOKENS_PER_CHAPTER = 4400

# Какая стадия сейчас вызывает _call в этом потоке: включает стрим
# с отчётом в progress-store (для «голографического экрана» в UI).
# Нити — потому что стадии исполняются в executor-потоке.
_STAGE_LOCAL = threading.local()


def _system_prompt(name: str) -> str:
    return prompt_loader.get_prompt(name)


# Правила справочника для ПОСЕВНЫХ стадий (characters,
# story_structure): справка — не только факты мира, но и материал
# книги. Набор зависит от режима проекта (config.era_kb_kind):
# «hist» — реальные лица входят в персонажи, реальные события —
# вехами каркаса; «rpg» — лор игры/Системы; «boyar» — мир боярских
# родов; «world» — канон вымышленного сеттинга. Передача справки от
# режима не зависит.
_ERA_KB_PLOT_RULES = {
    "hist": {"ru": (
        "\n\n━━━ СПРАВОЧНИК ЭПОХИ (era_kb) — посевной материал ━━━\n"
        "Во входных данных есть input.era_kb — справка пользователя о "
        "реальной эпохе/мире из источников.\n"
        "- Реальные исторические лица из справки (князья, воеводы, "
        "купцы, чиновники) можно и нужно делать персонажами книги: "
        "включай их в общий массив со своими id наравне с "
        "вымышленными; их возраст, должности и известные деяния "
        "согласуй со справкой. Если справка прямо называет главное "
        "лицо книги из реальных лиц — используй его.\n"
        "- Реальные события из справки и хроники (походы, битвы, "
        "стройки, реформы) — канон мира: вехи каркаса (catalyst, "
        "midpoint, all_is_lost и другие) могут опираться на них, а "
        "герой может быть их участником или свидетелем.\n"
        "- НЕ приписывай реальным лицам вымышленных ключевых "
        "поступков сверх источника и не сдвигай их реальные деяния во "
        "времени. Герой-попаданец (если задан) остаётся вымышленным.\n"
        "- Построенная библия — канон сюжета; справка не заменяет "
        "стадии, а засевает их."
    ), "en": (
        "\n\n━━━ ERA REFERENCE (era_kb) — story seed material ━━━\n"
        "The input contains input.era_kb — a user-supplied reference "
        "about the real era/world, compiled from sources.\n"
        "- Real historical figures from the reference (princes, "
        "voivodes, merchants, officials) can and should become book "
        "characters: include them in the same array with their own "
        "ids alongside fictional ones; align their age, offices and "
        "known deeds with the reference. If the reference explicitly "
        "names a real person as the book's protagonist — use them.\n"
        "- Real events from the reference and the chronicle (campaigns, "
        "battles, construction, reforms) are world canon: framework "
        "beats (catalyst, midpoint, all_is_lost, etc.) may rest on "
        "them, and the hero may take part in them or witness them.\n"
        "- Do NOT attribute invented key actions to real figures "
        "beyond the source, and do not shift their real deeds in "
        "time. A displaced hero (if set) remains fictional.\n"
        "- The resulting bible is the plot canon; the reference seeds "
        "the stages, it does not replace them."
    )},
    # Обычный режим: персонажи и события канона сеттинга — материал книги.
    "world": {"ru": (
        "\n\n━━━ СПРАВОЧНИК МИРА (era_kb) — посевной материал ━━━\n"
        "Во входных данных есть input.era_kb — справка пользователя о "
        "мире книги (канон сеттинга).\n"
        "- Персонажи, народы, организации и события, названные в "
        "справке, — часть канона мира, их можно и нужно использовать в "
        "книге. Персонажей из справки включай в общий массив со своими "
        "id наравне с новыми вымышленными; имена, статус, способности "
        "и отношения согласуй со справкой.\n"
        "- События и хронология из справки — канон мира: вехи каркаса "
        "(catalyst, midpoint, all_is_lost и другие) могут опираться на "
        "них, а герой может быть их участником или свидетелем.\n"
        "- Не приписывай персонажам из справки поступков, которых "
        "справка не допускает, и не сдвигай названные в ней события во "
        "времени. Главный герой, если справка его не задаёт, — новый "
        "вымышленный персонаж.\n"
        "- Построенная библия — канон сюжета; справка не заменяет "
        "стадии, а засевает их."
    ), "en": (
        "\n\n━━━ WORLD REFERENCE (era_kb) — story seed material ━━━\n"
        "The input contains input.era_kb — the user's reference for the "
        "book's world (the setting's canon).\n"
        "- Characters, peoples, organizations, and events named in the "
        "reference are part of the world's canon; use them in the book. "
        "Include characters from the reference in the same array with "
        "their own ids alongside new fictional ones; align their names, "
        "status, abilities, and relationships with the reference.\n"
        "- Events and chronology from the reference are world canon: "
        "framework beats (catalyst, midpoint, all_is_lost, etc.) may "
        "rest on them, and the hero may take part in them or witness "
        "them.\n"
        "- Do not attribute actions the reference does not allow to "
        "characters from it, and do not shift the events it names in "
        "time. The protagonist, unless the reference sets them, is a new "
        "fictional character.\n"
        "- The resulting bible is the plot canon; the reference seeds "
        "the stages, it does not replace them."
    )},
    # ЛитРПГ / РеалРПГ: лор игры/Системы — канон для персонажей,
    # гроссбуха прокачки, правил системы и лестницы врагов.
    "rpg": {"ru": (
        "\n\n━━━ СПРАВОЧНИК МИРА (era_kb) — посевной материал ━━━\n"
        "Во входных данных есть input.era_kb — справка пользователя о "
        "мире игры/Системы и реальности героя.\n"
        "- Персонажи, гильдии, фракции, классы и события, названные в "
        "справке, — канон мира, их можно и нужно использовать в книге. "
        "Персонажей из справки включай в общий массив со своими id "
        "наравне с новыми; имена, ранги, способности и отношения "
        "согласуй со справкой.\n"
        "- Законы Системы и прокачки из справки — канон: гроссбух "
        "прокачки, правила системы и лестницу врагов строй в согласии с "
        "ними, не отменяя названных в справке цен и пределов.\n"
        "- События и хронология из справки — канон: вехи каркаса "
        "(catalyst, midpoint, all_is_lost и другие) могут опираться на "
        "них, а герой может быть их участником или свидетелем.\n"
        "- Не приписывай персонажам из справки поступков, которых "
        "справка не допускает, и не сдвигай названные в ней события во "
        "времени. Главный герой, если справка его не задаёт, — новый "
        "вымышленный персонаж (для litrpg — игрок, для realrpg — "
        "человек в мире с Системой).\n"
        "- Построенная библия — канон сюжета; справка не заменяет "
        "стадии, а засевает их."
    ), "en": (
        "\n\n━━━ WORLD REFERENCE (era_kb) — story seed material ━━━\n"
        "The input contains input.era_kb — the user's reference for the "
        "game world / System and the hero's reality.\n"
        "- Characters, guilds, factions, classes, and events named in "
        "the reference are world canon; use them in the book. Include "
        "characters from the reference in the same array with their own "
        "ids alongside new ones; align their names, ranks, abilities, "
        "and relationships with the reference.\n"
        "- The System's and progression's laws from the reference are "
        "canon: build the progression ledger, the system rules, and the "
        "enemy ladder in agreement with them, without cancelling the "
        "prices and limits the reference names.\n"
        "- Events and chronology from the reference are canon: framework "
        "beats (catalyst, midpoint, all_is_lost, etc.) may rest on them, "
        "and the hero may take part in them or witness them.\n"
        "- Do not attribute actions the reference does not allow to "
        "characters from it, and do not shift the events it names in "
        "time. The protagonist, unless the reference sets them, is a new "
        "fictional character (for litrpg — a player, for realrpg — a "
        "person in a world with the System).\n"
        "- The resulting bible is the plot canon; the reference seeds "
        "the stages, it does not replace them."
    )},
    # Бояръ-анимэ: мир боярских родов — канон для персонажей, ступеней
    # дара, лестницы эскалации и узлов давления.
    "boyar": {"ru": (
        "\n\n━━━ СПРАВОЧНИК МИРА (era_kb) — посевной материал ━━━\n"
        "Во входных данных есть input.era_kb — справка пользователя о "
        "мире бояръ-анимэ (рода и дома, дар и его ступени, закон рода, "
        "разломы).\n"
        "- Персонажи, рода, школы, фракции и события, названные в "
        "справке, — канон мира, их можно и нужно использовать в книге. "
        "Персонажей из справки включай в общий массив со своими id "
        "наравне с новыми; имена, ступени, способности и отношения "
        "согласуй со справкой.\n"
        "- Закон рода, ступени дара и устройство разломов из справки — "
        "канон: лестницу эскалации и узлы давления строй в согласии с "
        "ними, не отменяя названных в справке цен и запретов.\n"
        "- События и хронология из справки — канон: вехи каркаса "
        "(catalyst, midpoint, all_is_lost и другие) могут опираться на "
        "них, а герой может быть их участником или свидетелем.\n"
        "- Не приписывай персонажам из справки поступков, которых "
        "справка не допускает, и не сдвигай названные в ней события во "
        "времени. Главный герой, если справка его не задаёт, — новый "
        "вымышленный персонаж на пути воина.\n"
        "- Построенная библия — канон сюжета; справка не заменяет "
        "стадии, а засевает их."
    ), "en": (
        "\n\n━━━ WORLD REFERENCE (era_kb) — story seed material ━━━\n"
        "The input contains input.era_kb — the user's reference for the "
        "boyar-anime world (clans and houses, the gift and its steps, "
        "clan law, rifts).\n"
        "- Characters, clans, schools, factions, and events named in the "
        "reference are world canon; use them in the book. Include "
        "characters from the reference in the same array with their own "
        "ids alongside new ones; align their names, steps, abilities, "
        "and relationships with the reference.\n"
        "- Clan law, the steps of the gift, and the rifts from the "
        "reference are canon: build the escalation ladder and the "
        "pressure nodes in agreement with them, without cancelling the "
        "prices and prohibitions the reference names.\n"
        "- Events and chronology from the reference are canon: framework "
        "beats (catalyst, midpoint, all_is_lost, etc.) may rest on them, "
        "and the hero may take part in them or witness them.\n"
        "- Do not attribute actions the reference does not allow to "
        "characters from it, and do not shift the events it names in "
        "time. The protagonist, unless the reference sets them, is a new "
        "fictional character on the warrior's path.\n"
        "- The resulting bible is the plot canon; the reference seeds "
        "the stages, it does not replace them."
    )},
}


def _era_kb_rule() -> str:
    """Блок правил справочника для системного промпта, если справка
    заполнена; иначе — пустая строка."""
    kb = (db.get_era_kb() or "")[:ERA_KB_MAX_CHARS]
    if not kb:
        return ""
    lang = prompt_loader.current_language()
    rules = _ERA_KB_PLOT_RULES[era_kb_kind(db.get_project())]
    return rules.get(lang, rules["ru"])


# Правило слоёв локаций для попаданца: активируется для ЛЮБОГО режима,
# когда заполнен start_setting И в географии реально есть локации
# layer «start» (иначе старые планы не получат противоречивых
# инструкций). В hist-географии слои «era»|«start», в базовой —
# «main»|«start».
_OUTLINE_START_RULES = {
    "ru": (
        "\n\n━━━ ПОПАДАНЕЦ: СЛОИ ЛОКАЦИЙ ━━━\n"
        "У героя есть начальный мир (input.project.start_setting). "
        "В географии локации помечены layer: «start» (мир, откуда "
        "герой перенёсся) и layer основного мира («era» в "
        "историческом режиме, «main» — в остальных).\n"
        "- Главы-пролог, где герой ещё живёт в начальном мире и до "
        "переноса, ставь в локации layer «start».\n"
        "- Главы после переноса героя в основной мир (обычно с "
        "catalyst) — в локации основного мира.\n"
        "- Глава, в которой происходит сам перенос, может начинаться "
        "в «start» и заканчиваться в основном мире: ставь локацию "
        "того слоя, где разворачивается основное действие главы.\n"
        "- Никогда не ставь главе пролога локацию основного мира и "
        "наоборот."
    ),
    "en": (
        "\n\n━━━ DISPLACED HERO: LOCATION LAYERS ━━━\n"
        "The hero has a starting world (input.project.start_setting). "
        "Geography locations are tagged layer: 'start' (the world the "
        "hero came from) and the primary world's layer ('era' in "
        "historical mode, 'main' otherwise).\n"
        "- Prologue chapters, where the hero still lives in the "
        "starting world before the transfer, use layer 'start' "
        "locations.\n"
        "- Chapters after the transfer into the primary world "
        "(usually from the catalyst) use primary-world locations.\n"
        "- The chapter where the transfer itself happens may begin "
        "in 'start' and end in the primary world: use the location of "
        "the layer where most of the chapter's action takes place.\n"
        "- Never give a prologue chapter a primary-world location, or "
        "vice versa."
    ),
}


def _outline_start_rule(bible: dict) -> str:
    project = db.get_project() or {}
    if not (project.get("start_setting") or "").strip():
        return ""
    locs = (bible.get("geography") or {}).get("locations") or []
    if not any(isinstance(l, dict) and l.get("layer") == "start"
               for l in locs):
        return ""
    lang = prompt_loader.current_language()
    return _OUTLINE_START_RULES.get(lang, _OUTLINE_START_RULES["ru"])


def _inject_prev_errors(user_payload: dict,
                        prev_errors: list[str] | None) -> dict:
    if not prev_errors:
        return user_payload
    user_payload = dict(user_payload)
    user_payload["previous_attempt_errors"] = prev_errors
    user_payload["instruction"] = (
        "The previous attempt failed validation. Fix exactly these "
        "problems without changing anything else."
        if prompt_loader.current_language() == "en" else
        "Предыдущая попытка не прошла валидацию. Исправь именно эти проблемы, "
        "не меняя остальное."
    )
    return user_payload


def _call(system: str, user_payload: dict, max_tokens: int,
          prev_errors: list[str] | None = None) -> dict:
    user_payload = _inject_prev_errors(user_payload, prev_errors)
    messages = [
        {"role": "system", "content": system},
        {"role": "user",
         "content": json.dumps(user_payload, ensure_ascii=False, indent=2)},
    ]

    stage = getattr(_STAGE_LOCAL, "stage", None)
    if stage:
        # Стрим с отчётом в progress-store: runner раз в ~0.5 с отдаёт
        # символы и хвост размышлений в UI («голографический экран»).
        parts: list[str] = []
        chars = 0
        stream = llm.chat(messages, stream=True,
                          temperature=0.7, max_tokens=max_tokens)
        for kind, text in stream:
            if kind == "reasoning":
                prog.update(stage, thinking_delta=len(text),
                            tail_delta=text)
                continue
            parts.append(text)
            chars += len(text)
            prog.update(stage, chars=chars)
        return parse_json("".join(parts))

    text = llm.chat(messages, stream=False,
                    temperature=0.7, max_tokens=max_tokens)
    return parse_json(text)


def _project_block(project: dict) -> dict:
    return {
        "theme":         project["theme"],
        "genre":         project["genre"],
        "setting":       project["setting"],
        "start_setting": project.get("start_setting") or "",
        "conflict":      project["conflict"],
        "tone":          project.get("tone") or "",
        "language":      project.get("language") or "ru",
        "rpg_mode":      project.get("rpg_mode") or "none",
        "plot_structure": ("hero_journey"
                           if plot_structure.is_hero_journey(project) else "stc"),
    }


# ────────────────────────────────────────────────────────────────
# CHARACTERS
# ────────────────────────────────────────────────────────────────

def characters_fn(ctx: dict) -> dict:
    b = ctx["bible"]
    rule = _era_kb_rule()
    payload = {
        "task": "characters",
        "input": {
            "project":      _project_block(ctx["project"]),
            "era_kb":       (db.get_era_kb() or "")[:ERA_KB_MAX_CHARS],
            "world_core":   b.get("world_core") or {},
            "world_rules":  b.get("world_rules") or {},
            "institutions": b.get("institutions") or {},
            "society":      b.get("society") or {},
            "conflicts":    b.get("conflicts") or {},
            "secrets":      b.get("secrets") or {},
        },
    }
    system = _system_prompt("characters") + rule
    return _call(system, payload,
                 max_tokens=8000, prev_errors=ctx.get("prev_errors"))


def characters_validator(ctx: dict, payload: dict) -> list[str]:
    return validator.validate_characters(payload, ctx["bible"])


register(StageSpec(
    name="characters",
    fn=characters_fn,
    validator=characters_validator,
    max_calls=3, retry=3,
    requires=["conflicts", "secrets"],
))


# ────────────────────────────────────────────────────────────────
# RELATIONS
# ────────────────────────────────────────────────────────────────

def relations_fn(ctx: dict) -> dict:
    b = ctx["bible"]
    payload = {
        "task": "relations",
        "input": {
            "characters": b.get("characters") or {},
            "conflicts":  b.get("conflicts") or {},
            "secrets":    b.get("secrets") or {},
        },
    }
    return _call(_system_prompt("relations"), payload,
                 max_tokens=6000, prev_errors=ctx.get("prev_errors"))


def relations_validator(ctx: dict, payload: dict) -> list[str]:
    return validator.validate_relations(payload, ctx["bible"])


register(StageSpec(
    name="relations",
    fn=relations_fn,
    validator=relations_validator,
    max_calls=3, retry=3,
    requires=["characters"],
))


# ────────────────────────────────────────────────────────────────
# STORY_STRUCTURE
# ────────────────────────────────────────────────────────────────

def story_structure_fn(ctx: dict) -> dict:
    import config
    b = ctx["bible"]
    project = ctx["project"] or {}
    fmt_key = project.get("book_format") or config.DEFAULT_BOOK_FORMAT
    fmt = config.BOOK_FORMATS.get(fmt_key, config.BOOK_FORMATS[config.DEFAULT_BOOK_FORMAT])
    rule = _era_kb_rule()
    hj = plot_structure.is_hero_journey(project)
    book_spec = {
        "format":               fmt_key,
        "format_label":         fmt["label"],
        "total_length_estimate": fmt["chars_default"],
        "chars_min":            fmt["chars_min"],
        "chars_max":            fmt["chars_max"],
        "chapters_min":         fmt["chapters_min"],
        "chapters_max":         fmt["chapters_max"],
        "chapters_default":     fmt["chapters_default"],
        "chapter_word_target":  fmt["words_per_chapter"],
        "rpg_mode":             project.get("rpg_mode") or "none",
    }
    # «Путешествие героя»: вместо битов Save the Cat — обязательные стадии
    if hj:
        book_spec["required_story_stages"] = list(plot_structure.HERO_JOURNEY_KEYS)
    else:
        book_spec["required_story_beats"] = [
            "opening_image", "theme_stated", "setup", "catalyst",
            "debate", "break_into_two", "b_story", "fun_and_games",
            "midpoint", "bad_guys_close_in", "all_is_lost",
            "dark_night", "break_into_three", "finale", "final_image",
        ]

    payload = {
        "task": "story_structure",
        "input": {
            "project":     _project_block(project),
            "era_kb":      (db.get_era_kb() or "")[:ERA_KB_MAX_CHARS],
            "world_core":  b.get("world_core") or {},
            "characters":  b.get("characters") or {},
            "relations":   b.get("relations") or {},
            "conflicts":   b.get("conflicts") or {},
            "secrets":     b.get("secrets") or {},
            "book_spec":   book_spec,
        },
    }
    return _call(_system_prompt("story_structure") + rule, payload,
                 max_tokens=10000, prev_errors=ctx.get("prev_errors"))


def story_structure_validator(ctx: dict, payload: dict) -> list[str]:
    validator.sanitize_story_structure(payload)
    return validator.validate_story_structure(payload, ctx["bible"])


register(StageSpec(
    name="story_structure",
    fn=story_structure_fn,
    validator=story_structure_validator,
    max_calls=3, retry=3,
    requires=["characters", "relations"],
))


# ────────────────────────────────────────────────────────────────
# CHAPTER_OUTLINE
# ────────────────────────────────────────────────────────────────

def chapter_outline_fn(ctx: dict, allow_chunking: bool = True) -> dict:
    import config
    b = ctx["bible"]
    project = ctx["project"] or {}
    stage = ctx.get("stage") or "chapter_outline"
    prog.start(stage)
    _STAGE_LOCAL.stage = stage
    try:
        return _chapter_outline_body(ctx, allow_chunking, stage)
    finally:
        _STAGE_LOCAL.stage = None
        prog.finish(stage)


def _chapter_outline_body(ctx: dict, allow_chunking: bool,
                          stage: str) -> dict:
    import config
    b = ctx["bible"]
    project = ctx["project"] or {}
    fmt_key = project.get("book_format") or config.DEFAULT_BOOK_FORMAT
    fmt = config.BOOK_FORMATS.get(fmt_key, config.BOOK_FORMATS[config.DEFAULT_BOOK_FORMAT])

    # Явные списки доступных id — чтобы модель не выдумывала CH6
    chars = (b.get("characters") or {}).get("characters") or []
    char_ids = [c.get("id") for c in chars if isinstance(c, dict) and c.get("id")]
    loc_ids = [
        l.get("id") for l in (b.get("geography") or {}).get("locations", [])
        if isinstance(l, dict) and l.get("id")
    ]
    secret_ids = [
        s.get("id") for s in (b.get("secrets") or {}).get("secrets", [])
        if isinstance(s, dict) and s.get("id")
    ]

    # Также передаём компактную карту "pov_thread_id → character_id",
    # чтобы модель не путала POV1 с CH1.
    pov_map = {}
    for th in (b.get("story_structure") or {}).get("pov_threads", []) or []:
        if isinstance(th, dict):
            pov_map[th.get("id")] = th.get("character")

    payload = {
        "task": "chapter_outline",
        "input": {
            "story_structure": b.get("story_structure") or {},
            "characters":      b.get("characters") or {},
            "geography":       b.get("geography") or {},
            "history":         b.get("history") or {},
            "secrets":         b.get("secrets") or {},
            "allowed_ids": {
                "characters": char_ids,
                "locations":  loc_ids,
                "secrets":    secret_ids,
                "pov_map":    pov_map,
                "rule": "Поле pov принимает ТОЛЬКО значения из allowed_ids.characters. "
                        "POV1, POV2 — это НЕ персонажи, это идентификаторы нитей. "
                        "В allowed_ids.pov_map указано, какая нить какому персонажу "
                        "соответствует.",
            },
            "book_spec": {
                "format":              fmt_key,
                "format_label":        fmt["label"],
                "chapters_min":        fmt["chapters_min"],
                "chapters_max":        fmt["chapters_max"],
                "chapter_word_target": fmt["words_per_chapter"],
                "total_length_estimate": fmt["chars_default"],
            },
        },
    }
    system = _system_prompt("chapter_outline") + _outline_start_rule(b)
    # ── Пакетная генерация: роман (≥10 глав) локальная модель
    #    одним вызовом не вытягивает (обрыв по max_tokens и арифметика
    #    word_target). Делим на пакеты по несколько глав.
    total_n = (b.get("story_structure") or {}).get("total_chapters")
    batch = _outline_batch_size(fmt) if allow_chunking else 0
    if batch >= 2 and isinstance(total_n, int) and total_n > batch:
        return _chapter_outline_chunked(
            system, payload, ctx,
            total_n, batch, stage)

    prog.update(stage, phase_key="single",
                total_chapters=total_n if isinstance(total_n, int) else 0)
    data = _call(system, payload,
                 max_tokens=13000, prev_errors=ctx.get("prev_errors"))
    validator.sanitize_chapter_outline(data, ctx["bible"])
    return data


def _outline_batch_size(fmt: dict) -> int:
    """0 — одним вызовом; N≥2 — пакетами по N глав.
    Настройка outline_batch_size: пусто — авто, 0 — одним вызовом,
    3..10 — фиксированный размер пакета. Авто: романам (≥10 глав
    по умолчанию) — пакетами по 5, малым форматам — одним вызовом."""
    import db
    raw = (db.get_setting("outline_batch_size") or "").strip()
    if raw:
        try:
            v = int(raw)
        except ValueError:
            return 0
        return v if v >= 2 else 0
    return 5 if fmt["chapters_default"] >= 10 else 0


def _compact_chapter(c: dict) -> dict:
    """Компактная сводка уже сгенерированной главы — для преемственности."""
    return {
        "num":            c.get("num"),
        "title":          c.get("title"),
        "pov":            c.get("pov"),
        "act":            c.get("act"),
        "purpose":        c.get("purpose"),
        "location":       c.get("location"),
        "tension_target": c.get("tension_target"),
    }


def _build_batch_payload(payload: dict, done: list[dict],
                         start: int, end: int, total_n: int) -> dict:
    """Payload пакета: тот же input + инструкция диапазона и сводка
    уже сгенерированных глав для преемственности."""
    import copy
    p = copy.deepcopy(payload)
    last = done[-1] if done else None
    p["input"]["batch"] = {
        "total_chapters": total_n,
        "generate_nums":  list(range(start, end + 1)),
        "already_generated_compact": [_compact_chapter(c) for c in done],
        "previous_chapter_beats": (last or {}).get("beats"),
        "instruction": (
            f"Сгенерируй ТОЛЬКО главы {start}..{end} из {total_n}. "
            "Ответ — JSON вида {\"chapters\":[...]}, содержащий только эти "
            "главы; поля глав и сцен — по схеме и правилам системного "
            "промпта. Соблюдай преемственность с уже сгенерированными "
            "главами (already_generated_compact, previous_chapter_beats) "
            "и не повторяй их события."
            if prompt_loader.current_language() == "ru" else
            f"Generate ONLY chapters {start}..{end} of {total_n}. "
            "Answer with JSON of the form {\"chapters\":[...]} containing "
            "only these chapters; chapter and scene fields follow the "
            "schema and rules of the system prompt. Keep continuity with "
            "the already generated chapters (already_generated_compact, "
            "previous_chapter_beats) and do not repeat their events."
        ),
    }
    return p


def _validate_batch(data: Any, start: int, end: int) -> list[str]:
    """Лёгкая структурная проверка пакета глав (без библии — id-проверки
    делает финальная валидация merged-плана)."""
    e: list[str] = []
    if not isinstance(data, dict) or not isinstance(data.get("chapters"), list):
        return ["пакет: ожидался JSON-объект с массивом chapters."]
    chs = data["chapters"]
    nums = [c.get("num") for c in chs if isinstance(c, dict)]
    if nums != list(range(start, end + 1)):
        e.append(f"пакет: ожидались главы {start}..{end}, получены {nums}.")
    for c in chs:
        if not isinstance(c, dict):
            continue
        cid = c.get("num", "?")
        beats = c.get("beats")
        if not isinstance(beats, list) or len(beats) != 5:
            e.append(f"ch.{cid}: beats — ровно 5 сцен, получено "
                     f"{len(beats) if isinstance(beats, list) else '?'}.")
            continue
        scene_nums: list = []
        sum_wt = 0
        for i, b in enumerate(beats):
            if not isinstance(b, dict):
                e.append(f"ch.{cid}.beats[{i}]: должен быть объектом.")
                continue
            scene_nums.append(b.get("scene"))
            wt = b.get("word_target")
            if isinstance(wt, int) and wt > 0:
                sum_wt += wt
            ac = b.get("action_chain")
            if not isinstance(ac, list) or not (4 <= len(ac) <= 6):
                e.append(f"ch.{cid}.beats[{i}].action_chain: "
                         f"4–6 микрособытий.")
            res = b.get("result")
            if not isinstance(res, str) or not res.strip():
                e.append(f"ch.{cid}.beats[{i}].result: пусто.")
        if scene_nums != [1, 2, 3, 4, 5]:
            e.append(f"ch.{cid}: сцены должны идти 1..5 по порядку.")
        ch_wt = c.get("word_target")
        if (isinstance(ch_wt, int) and sum_wt > 0
                and abs(sum_wt - ch_wt) / ch_wt > 0.12):
            e.append(f"ch.{cid}: сумма word_target сцен ({sum_wt}) "
                     f"отклоняется от word_target главы ({ch_wt}) "
                     f"более чем на 12%.")
    return e


def _chapter_outline_chunked(system: str, payload: dict, ctx: dict,
                             total_n: int, batch: int, stage: str) -> dict:
    """План глав пакетами: батч → лёгкая проверка → ретрай пакета с
    ошибками → следующий батч → финальная полная валидация merged.
    Каждый батч стримится с отчётом в progress-store (фаза пакета,
    символы, хвост размышлений) — «голографический экран» в UI."""
    ranges = [(s, min(s + batch - 1, total_n))
              for s in range(1, total_n + 1, batch)]
    chapters: list[dict] = []
    est_per_chapter = 2800  # начальная оценка; уточняется по факту пакетов
    for i, (start, end) in enumerate(ranges, 1):
        n_ch = end - start + 1
        prog.update(stage, phase_key="batch",
                    phase_params={"i": i, "n": len(ranges),
                                  "a": start, "b": end},
                    batch_chapters=n_ch,
                    est_batch_chars=est_per_chapter * n_ch,
                    done_chapters=len(chapters),
                    total_chapters=total_n)
        batch_payload = _build_batch_payload(payload, chapters,
                                             start, end, total_n)
        # prev_errors стадии (ретрай раннера) уходят в первый пакет.
        stage_errors = ctx.get("prev_errors") if start == 1 else []
        data = None
        batch_errors: list[str] = []
        for attempt in (1, 2):
            try:
                # Бюджет вывода — на главу, а не на пакет: жанровой план
                # (Бояръ-анимэ: каркас, ставки, стороны узла) выходит ~5 тыс.
                # знаков на главу, и пять глав не влезали в прежние 12000 —
                # JSON обрывался, попытка уходила впустую без объяснения
                data = _call(system, batch_payload,
                             max_tokens=max(12000, OUTLINE_TOKENS_PER_CHAPTER * n_ch),
                             prev_errors=stage_errors or batch_errors)
            except Exception as ex:
                _log.warning("chapter_outline (пакет %d..%d), попытка %d: %s: %s",
                             start, end, attempt, type(ex).__name__, str(ex)[:300])
                if attempt == 2:
                    raise
                continue
            # до проверки пакета: сумма word_target сцен чинится зажимом,
            # чтобы не тратить ретрай на арифметический промах модели
            validator.sanitize_chapter_outline(data, ctx["bible"])
            batch_errors = _validate_batch(data, start, end)
            if batch_errors:
                _log.warning("chapter_outline (пакет %d..%d), попытка %d не принята: %s",
                             start, end, attempt, "; ".join(batch_errors)[:400])
            else:
                break
        if data is None or batch_errors:
            raise RuntimeError(
                f"chapter_outline (пакет {start}..{end}): "
                + "; ".join(batch_errors or ["модель не вернула JSON"]))
        got = data.get("chapters") or []
        chapters.extend(got)
        # Уточняем оценку объёма по фактическому размеру пакета.
        snap = prog.snapshot(stage)
        if snap and n_ch and snap.get("chars"):
            est_per_chapter = max(1200, int(snap["chars"] / n_ch))
        prog.update(stage, done_chapters=len(chapters))

    prog.update(stage, phase_key="merging", phase_params={})
    merged = {"total_chapters": total_n, "chapters": chapters}
    validator.sanitize_chapter_outline(merged, ctx["bible"])
    errs = validator.validate_chapter_outline(merged, ctx["bible"])
    if errs:
        raise RuntimeError("chapter_outline (merge): " + "; ".join(errs[:6]))
    return merged


def chapter_outline_validator(ctx: dict, payload: dict) -> list[str]:
    return validator.validate_chapter_outline(payload, ctx["bible"])


register(StageSpec(
    name="chapter_outline",
    fn=chapter_outline_fn,
    validator=chapter_outline_validator,
    max_calls=3, retry=3,
    requires=["story_structure"],
))
