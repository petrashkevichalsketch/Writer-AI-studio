# -*- coding: utf-8 -*-
"""Каркас сюжета для обычного жанрового режима: «Спасти кота» (15 битов)
или «Путешествие героя» (12 стадий, К. Воглер).

В режиме «Путешествие героя» модель описывает сюжет стадиями
(`story_stages`), а технические биты Save the Cat (`story_beats`)
достраивает программа — вычисляемая правда вместо выдумки модели.
Остальной конвейер (валидатор, план глав, писатели, аннотации) работает
с `story_beats` как раньше и ничего о режиме не знает.
"""
from typing import Any

HERO_JOURNEY = "hero_journey"
STC = "stc"

# key, русское название, драматургическая функция
HERO_JOURNEY_STAGES: tuple[tuple[str, str], ...] = (
    ("ordinary_world",           "Обычный мир"),
    ("call_to_adventure",        "Зов к приключениям"),
    ("refusal_of_call",          "Отказ от зова"),
    ("mentor",                   "Наставник"),
    ("crossing_threshold",       "Преодоление порога"),
    ("tests_allies_enemies",     "Испытания, союзники, враги"),
    ("approach_to_inmost_cave",  "Приближение к сокровенной пещере"),
    ("ordeal",                   "Испытание"),
    ("reward",                   "Награда"),
    ("road_back",                "Дорога назад"),
    ("resurrection",             "Возрождение"),
    ("return_with_elixir",       "Возвращение с эликсиром"),
)

# Сокращённый каркас для рассказа и короткой повести (< 9 глав):
# полный в короткую книгу не помещается
HERO_JOURNEY_CORE = (
    "ordinary_world", "call_to_adventure", "ordeal", "road_back",
    "return_with_elixir",
)

HERO_JOURNEY_KEYS = tuple(k for k, _ in HERO_JOURNEY_STAGES)
HERO_JOURNEY_NAMES = dict(HERO_JOURNEY_STAGES)

# Бит Save the Cat → стадия «Путешествия героя» с той же драматургической
# функцией. Порядок — тот же, что в validator.ALLOWED_STORY_BEATS.
_HJ_TO_STC: tuple[tuple[str, str], ...] = (
    ("opening_image",       "ordinary_world"),
    ("theme_stated",        "ordinary_world"),
    ("setup",               "ordinary_world"),
    ("catalyst",            "call_to_adventure"),
    ("debate",              "refusal_of_call"),
    ("break_into_two",      "crossing_threshold"),
    ("b_story",             "tests_allies_enemies"),
    ("fun_and_games",       "tests_allies_enemies"),
    ("midpoint",            "ordeal"),
    ("bad_guys_close_in",   "reward"),
    ("all_is_lost",         "road_back"),
    ("dark_night",          "resurrection"),
    ("break_into_three",    "resurrection"),
    ("finale",              "return_with_elixir"),
    ("final_image",         "return_with_elixir"),
)


def is_hero_journey(project: dict | None) -> bool:
    """Каркас «Путешествие героя» действует только в обычном жанровом
    режиме: жанровые промпты (ЛитРПГ, Бояръ-анимэ) приносят свой каркас."""
    project = project or {}
    return ((project.get("rpg_mode") or "none") == "none"
            and project.get("plot_structure") == HERO_JOURNEY)


def required_stages(total_chapters: Any) -> list[str]:
    if isinstance(total_chapters, int) and total_chapters >= 9:
        return list(HERO_JOURNEY_KEYS)
    return list(HERO_JOURNEY_CORE)


def derive_story_beats(payload: Any) -> bool:
    """Достраивает story_beats из story_stages (мутит payload).

    Ничего не отбраковывает: если стадий нет или биты уже на месте —
    payload не тронут, дальше работает обычная проверка. Бит получает
    главу и описание своей стадии; в description перед текстом стоит
    имя стадии, чтобы бит не читали как «Save the Cat».
    """
    if not isinstance(payload, dict):
        return False
    stages = payload.get("story_stages")
    if not isinstance(stages, list) or payload.get("story_beats"):
        return False
    by_key: dict = {}
    for s in stages:
        if isinstance(s, dict) and s.get("key") in HERO_JOURNEY_NAMES:
            by_key[s["key"]] = s
    beats: list = []
    for stc_key, hj_key in _HJ_TO_STC:
        s = by_key.get(hj_key)
        if s is None:
            continue
        hj_name = s.get("name") or HERO_JOURNEY_NAMES[hj_key]
        desc = s.get("description") if isinstance(s.get("description"), str) else ""
        beats.append({
            "key":         stc_key,
            "name":        f"{hj_name} (Путешествие героя)",
            "chapter":     s.get("chapter"),
            "description": f"[{hj_name}] {desc}".strip(),
        })
    if not beats:
        return False
    payload["story_beats"] = beats
    return True


def story_stage_for_chapter(structure: dict | None, num: Any) -> dict | None:
    """Стадия, назначенная этой главе, — для контекста писателя."""
    for s in ((structure or {}).get("story_stages") or []):
        if isinstance(s, dict) and s.get("chapter") == num:
            return {
                "key":         s.get("key"),
                "name":        s.get("name"),
                "description": s.get("description"),
            }
    return None
