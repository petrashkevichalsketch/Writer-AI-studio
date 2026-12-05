"""Локализация интерфейса (UI): словарь EN с ключом по русскому тексту.

Русский — исходный язык приложения: translate() возвращает текст как
есть. Для EN выполняется lookup; строка, отсутствующая в словаре,
возвращается по-русски — пропуск перевода не ломает страницу, а только
оставляет её непереведённой до пополнения словаря.

Язык UI хранится в settings под ключом ui_language ('ru' по умолчанию)
и НЕ зависит от языка книги проекта (project.language).

Словарь составлен из секций: базовая _EN ниже + словари подсистем
(translations_help.py — подключается напрямую, translations_validator.py —
шаблоны сообщений валидатора, матчатся по позициям), которые
подхватываются автоматически, если файл существует.
"""

import db
import json
import re as _re

LANGS = ("ru", "en")

_EN: dict[str, str] = {
    # ── Шапка и навигация (base.html)
    "AI-Писатель": "AI Writer",
    "Старт": "Start",
    "Пайплайн": "Pipeline",
    "Мир": "World",
    "Персонажи": "Characters",
    "Структура": "Structure",
    "План": "Outline",
    "Книга": "Book",
    "Справка": "Help",
    "Настройки": "Settings",
    "Supervised по умолчанию": "Supervised by default",

    # ── Страница «Старт» (index.html)
    "Старт — AI-Писатель": "Start — AI Writer",
    "Создать проект": "Create a Project",
    "Стандартный (сборка мира)": "Standard (world building)",
    "Готовый план (Custom)": "Ready-made plan (Custom)",
    "Заполните пять полей. Всё остальное — мир, персонажи, сюжет — приложение построит само.":
        "Fill in five fields. Everything else — the world, characters, plot — the app will build itself.",
    "1. Тема": "1. Theme",
    "например: тайна старой усадьбы": "e.g.: the secret of an old manor",
    "2. Жанр / Категория": "2. Genre / Category",
    "2а. Формат": "2a. Format",
    "3. Место и эпоха": "3. Setting and era",
    "например: Царицын, 1890 год": "e.g.: Tsaritsyn, 1890",
    "4. Центральный конфликт": "4. Central conflict",
    "Одна фраза: кто с кем и из-за чего": "One sentence: who against whom, and over what",
    "5. Тональность (опционально)": "5. Tone (optional)",
    "мрачная, ироничная, медитативная": "dark, ironic, meditative",
    "6. Язык книги / Book Language": "6. Book Language",
    "Язык книги / Book Language": "Book Language",
    "Русский": "Russian",
    "7. Жанровый режим (модификатор)": "7. Genre mode (modifier)",
    "Каркас сюжета: 15 битов «Спаси кота» или 12 стадий «Путешествия героя». Выбор фиксируется при создании проекта. Подробно — в Справке.":
        "Plot framework: 15 Save the Cat beats or 12 Hero's Journey stages. The choice is fixed at project creation. Details — in Help.",
    "Каркас выбирается только при жанровом режиме «Обычный»: ЛитРПГ и Бояръ-анимэ приносят свой каркас.":
        "The framework is chosen only for the “Normal” genre mode: LitRPG and Boyar Anime bring their own.",
    "Спасти кота": "Save the Cat",
    "Путешествие героя": "Hero's Journey",
    "15 битов": "15 beats",
    "12 стадий": "12 stages",
    "Позиция 1 — текущее поведение и промпты. Позиции 2–3 (ЛитРПГ / РеалРПГ) заменяют промпты структуры, плана глав и сцен на жанровые: прокачка за счёт, лестница врагов, кривые силы и угрозы. Режим фиксируется при создании проекта.":
        "Position 1 — current behavior and prompts. Positions 2–3 (LitRPG / RealRPG) replace the structure, chapter outline and scene prompts with genre ones: paid progression, enemy ladder, power and threat curves. The mode is fixed at project creation.",
    # ── Старт: основная/начальная локация, историческая проза,
    #    база знаний мира (era_kb)
    "3. Место и эпоха (основная локация книги)":
        "3. Setting and era (the book's primary location)",
    "например: Лондон, 1888 год": "e.g.: London, 1888",
    "например: Москва, 1795 год": "e.g.: Moscow, 1795",
    "например: Москва, 2027 — для ЛитРПГ и попаданцев":
        "e.g.: Moscow, 2027 — for LitRPG and displaced heroes",
    "3б. Начальная локация (откуда герой — опционально)":
        "3b. Starting location (where the hero comes from — optional)",
    "например: Москва, 2024 — для ЛитРПГ и попаданцев":
        "e.g.: Moscow, 2024 — for LitRPG and displaced heroes",
    "8. Историческая проза (модификатор)":
        "8. Historical prose (modifier)",
    "9. База знаний мира/эпохи (справка — опционально)":
        "9. World/era knowledge base (reference — optional)",
    "Открыть справочник →": "Open the reference →",
    "База знаний мира/эпохи": "World/era knowledge base",
    "Знания о мире: хроника, институции, цены, названия, быт, техника. Не вставляйте сюжет и персонажей — их строит пайплайн. Факты справки будут приоритетнее догадок модели на всех мировых стадиях. Лимит: 60000 знаков.":
        "World knowledge: chronicle, institutions, prices, names, everyday life, technology. Do not paste plot or characters — the pipeline builds those. Reference facts take priority over the model's guesses on all world-building stages. Limit: 60000 characters.",
    "Для ЛитРПГ и попаданцев: откуда герой (город, время). Для обычных книг оставьте пустым. Подробнее — в Справке.":
        "For LitRPG and displaced heroes: where the hero comes from (city, time). Leave empty for ordinary books. Details in Help.",
    "ЛитРПГ / РеалРПГ — жанровые промпты всех стадий: мир из двух слоёв, «Жанр» — жанр игры. Бояръ-анимэ — путь воина в мире боярских родов: рост по ступеням дара и статуса, каждая ступень оплачивается. Подробнее — в Справке.":
        "LitRPG / RealRPG — genre prompts for every stage: a two-layer world, 'Genre' = the game world's genre. Boyar Anime — a warrior's path in a world of boyar clans: growth through the steps of the gift and of status, each step paid for. Details in Help.",
    "Мир эпохи — по реальной истории, не выдумывается; «Жанр» остаётся жанром книги. Подробнее — в Справке.":
        "The era world is built from real history, not invented; 'Genre' stays the book's genre. Details in Help.",
    "Справка о мире/эпохе — факты приоритетнее догадок модели. Не обязательно.":
        "A world/era reference — its facts take priority over the model's guesses. Optional.",
    "Факты справки приоритетнее догадок модели; сюжет и персонажей строит пайплайн. Лимит: 60000 знаков.":
        "Reference facts take priority over the model's guesses; the pipeline builds plot and characters. Limit: 60000 characters.",
    "Закрыть": "Close",
    "Очистить": "Clear",
    "знаков справки сохранено": "characters of the reference saved",
    "Справка слишком длинная: {n} знаков (максимум {m}).":
        "The reference is too long: {n} characters (max {m}).",
    "Построить мир →": "Build the world →",
    "Вставьте ваш готовый план. Приложение вызовет модель, которая извлечёт из текста персонажей, базовые правила мира и разобьёт ваши главы на сцены (beats).":
        "Paste your ready-made plan. The app will call the model to extract characters and basic world rules from the text and split your chapters into scenes (beats).",
    "⚠ Если проект уже существует — он будет заменён только после успешного разбора плана. Пока модель работает, старый проект в безопасности.":
        "⚠ If a project already exists, it will be replaced only after the plan is parsed successfully. While the model is working, the old project stays safe.",
    "Название проекта": "Project title",
    "Мой готовый роман": "My finished novel",
    "Текст плана": "Plan text",
    "Глава 1: Детектив приезжает в поместье и находит тело...&#10;Глава 2: Допрос дворецкого...":
        "Chapter 1: The detective arrives at the manor and finds a body...&#10;Chapter 2: Interrogating the butler...",
    "Импортировать и начать →": "Import and start →",
    "Текущий проект:": "Current project:",
    "создан": "created",
    "Удалить проект и весь прогресс? Действие необратимо.": "Delete the project and all progress? This action cannot be undone.",
    "Сбросить всё": "Reset everything",

    # ── Страница «Настройки» (settings.html)
    "например, qwen2.5-14b-instruct": "e.g., qwen2.5-14b-instruct",
    "Слов на главу (пусто = из формата книги)": "Words per chapter (empty = from the book format)",
    "напр. 3000; пусто — формат книги проекта": "e.g. 3000; empty — use the project's book format",
    "Max tokens генерации главы": "Max tokens for chapter generation",
    "Max tokens обычной модели — потолок вывода всех стадий (0 = без лимита)": "Max tokens of the main model — output ceiling for all stages (0 = no limit)",
    "Strong max tokens — потолок вывода сильной модели (0 = без лимита)": "Strong max tokens — output ceiling of the strong model (0 = no limit)",
    "Сохранить": "Save",
    "Сохранить все настройки": "Save all settings",
    "Редактировать персонажа": "Edit character",
    "Редактирование персонажа": "Editing a character",
    "Изменения сохраняются в базу и учитываются при генерации следующих глав. Связи (id, отношения, секреты) не затрагиваются.":
        "Changes are saved to the database and taken into account when generating the following chapters. References (id, relations, secrets) are not touched.",
    "Имя": "Name",
    "Роль в конфликте": "Role in the conflict",
    "Ставка": "Stake",
    "Противоречие": "Contradiction",
    "Цели (по одной в строке)": "Goals (one per line)",
    "Изъяны (по одной в строке)": "Flaws (one per line)",
    "Арка": "Arc",
    "Прошлая рана (backstory)": "Backstory wound",
    "Защитный механизм": "Defense mechanism",
    "Имя не может быть пустым": "The name cannot be empty",
    "Персонаж обновлён": "Character updated",
    "Имя персонажа не может быть пустым.": "The character's name cannot be empty.",
    "Персонаж {cid} не найден.": "Character {cid} not found.",
    "Бэкап проекта": "Project backup",
    "Сохранить копию": "Save a copy",
    "скачивает консистентный снапшот": "downloads a consistent snapshot of",
    "через": "via",
    "Работает на живом сервере, ничего не ломает. Складывайте копии в облако или на флешку.":
        "Works on a live server without breaking anything. Keep copies in the cloud or on a flash drive.",
    "Восстановить": "Restore",
    "принимает ранее сохранённый": "accepts a previously saved",
    "проверяет целостность, делает резервную копию текущей базы": "verifies its integrity, backs up the current database",
    "и подменяет файл.": "and swaps in the file.",
    "После восстановления нужно перезапустить uvicorn.": "After restoring, restart uvicorn.",
    "💾 Сохранить копию": "💾 Save a copy",
    "📥 Восстановить из файла": "📥 Restore from file",
    "Конвертер в fb2": "FB2 converter",
    "Верстка текста": "Text typesetting",
    "Конвертер собирает текст книги в FB2 — откроется в новой вкладке":
        "The converter assembles the book text into FB2 — opens in a new tab",
    "Книжная вёрстка для txt-текста — откроется в новой вкладке":
        "Book-quality typesetting for txt text — opens in a new tab",
    "Аннотация и обложка": "Annotation & cover",
    "Аннотация и промпт обложки из досье книги — откроется в новой вкладке":
        "Blurb and cover prompt from the book dossier — opens in a new tab",
    "Посетить сайт": "Visit website",
    "Официальный сайт проекта — откроется в новой вкладке":
        "The project's official website — opens in a new tab",
    "Восстановление базы": "Database restore",
    "Восстановить базу из файла «{name}»?\n\n• Текущая база будет сохранена как book_before_restore_*.db\n• После восстановления нужно ПЕРЕЗАПУСТИТЬ приложение":
        "Restore the database from file \"{name}\"?\n\n• The current database will be saved as book_before_restore_*.db\n• After restoring you must RESTART the application",
    "загрузка...": "loading...",
    "Резервная копия:": "Backup copy:",
    "ошибка:": "error:",

    # ── Страница «Пайплайн» (pipeline.html)
    "Компиляция мира и сюжета": "Compiling the world and the plot",
    "Запускайте стадии по порядку сверху вниз. Жёлтый индикатор — идёт генерация, зелёный — готово, красный — провал.":
        "Run the stages in order, top to bottom. Yellow — generating, green — done, red — failed.",
    "Кнопка": "The button",
    "внизу — проверка связи с локальной LLM.": "at the bottom tests the local LLM connection.",
    "Фаза 1 — Мир": "Phase 1 — World",
    "Фаза 2 — Персонажи и сюжет": "Phase 2 — Characters and plot",
    "Задать уточняющие вопросы": "Ask clarifying questions",
    "Запустить стадию": "Run the stage",
    "Промпт для внешней модели": "Prompt for an external model",
    "Вставить JSON": "Paste JSON",
    "Автосбор: мир + сюжет": "Auto-build: world + plot",
    "Автосбор с вопросами": "Auto-build with questions",
    "Проверить LLM (_ping)": "Test LLM (_ping)",
    "Очистить лог": "Clear log",
    "Автосбор": "Auto-build",
    "проходит все стадии Фазы 1 и Фазы 2 по порядку, пропускает уже готовые (✓), останавливается на первой ошибке.":
        "runs all Phase 1 and Phase 2 stages in order, skips completed ones (✓), and stops at the first error.",
    "— то же, но перед каждой стадией открывает wizard уточнений. Можно пропустить вопросы у стадии («Пропустить всё») или прервать весь автосбор (крестик).":
        "— the same, but opens a clarifying-questions wizard before each stage. You can skip a stage's questions (\"Skip all\") or abort the whole auto-build (the cross).",
    "Approve-кнопки и генерация глав — по-прежнему вручную.": "Approve buttons and chapter generation remain manual.",
    "Уточним стадию": "Clarify the stage",
    "Загрузка вопросов…": "Loading questions…",
    "← Назад": "← Back",
    "Пропустить": "Skip",
    "Пропустить всё": "Skip all",
    "Далее →": "Next →",

    # ── Страница «Мир» (world.html)
    "Все слои мира. Можно просмотреть, откатить любую стадию с каскадом или принять мир целиком.":
        "All world layers. You can view them, roll back any stage with a cascade, or approve the world as a whole.",
    "✓ Мир утверждён": "✓ World approved",
    "Отозвать approve": "Revoke approval",
    "Мир не утверждён": "World not approved",
    "✋ Approve #1 — принять мир": "✋ Approve #1 — accept the world",
    "Мир ещё не построен": "World not built yet",
    "Сгенерируйте все слои на": "Generate all the layers on",
    "Аудит": "Audit",
    "Сбросить стадию «{name}» и все зависимые?": "Reset stage \"{name}\" and everything downstream?",
    "Сбросить с каскадом": "Reset with cascade",
    "Слой ещё не сгенерирован.": "The layer has not been generated yet.",
    "Отчёт аудита целостности": "Consistency audit report",
    "Вердикт:": "Verdict:",
    "проблем:": "problems:",
    "слой:": "layer:",
    "🛠 Исправить": "🛠 Fix",
    "✏️ Ручная правка": "✏️ Manual edit",
    "Аудит ещё не запускался.": "The audit has not been run yet.",
    "Исправить проблему аудита": "Fix an audit problem",
    "Слой:": "Layer:",
    "Уровень:": "Severity:",
    "Проблема": "Problem",
    "Рекомендация": "Suggestion",
    "Внимание.": "Warning.",
    "После правки слоя": "After editing the layer",
    "все стадии ниже по каскаду будут": "all downstream stages will be",
    "сброшены": "reset",
    ", Approve #1 снят. Перед применением автоматически создаётся снапшот — его можно откатить.":
        "; Approve #1 is revoked. A snapshot is created automatically before applying — you can roll it back.",
    "🛠 Применить": "🛠 Apply",
    "↺ Откатить фикс": "↺ Roll back the fix",
    "↻ Обновить страницу": "↻ Reload the page",
    "Отмена": "Cancel",
    "Ручная правка слоя:": "Manual layer edit:",
    "Отредактируйте JSON ниже. Валидатор слоя проверит структуру перед записью. Ошибки будут показаны.":
        "Edit the JSON below. The layer validator will check the structure before saving. Errors will be shown.",
    "Проблема аудита": "Audit problem",
    "↻ Загрузить текущее": "↻ Load current",
    "JSON слоя…": "Layer JSON…",
    "Риск повреждения связей.": "Risk of breaking references.",
    "Правка сохраняется в": "The edit is saved to",
    "Слои ниже по каскаду останутся в": ". Downstream layers will stay at the",
    "старой": "old",
    "версии — возможен внутренний рассинхрон (например,": "version — an internal desync is possible (e.g.,",
    "изменён, а": "is changed while",
    "ссылается на старые события.": "still references the old events).",
    "Канон-таблицы (": "Canon tables (",
    "не обновляются": "are NOT updated",
    "этой правкой — они синхронизируются только при": "by this edit — they are synced only via",
    "из главы.": "from a chapter.",
    "↺ Сбросить все стадии ниже по каскаду (как при «🛠 Исправить»)": "↺ Reset all downstream stages (as with \"🛠 Fix\")",
    "💾 Записать": "💾 Save",

    # ── Страница «Глава» (chapter.html)
    "Глава {n}": "Chapter {n}",
    "Глава {n} —": "Chapter {n} —",
    "Оглавление": "Contents",
    "❓ Уточнить": "❓ Clarify",
    "📋 Промпт": "📋 Prompt",
    "📥 Вставить текст": "📥 Paste text",
    "Уточнить": "Clarify",
    "Промпт": "Prompt",
    "Вставить текст": "Paste text",
    "Скопировать всё": "Copy all",
    "Скачать .txt": "Download .txt",
    "Сохранить в главу": "Save into the chapter",
    "Генерация…": "Generating…",
    "Вернуться к тексту": "Back to the text",
    "[Промпт] → скопировать → вставить в чат с мощной моделью → её ответ вернуть через [Вставить текст] → [Analyze].":
        "[Prompt] → copy → paste into a chat with a powerful model → return its answer via [Paste text] → [Analyze].",
    "статус:": "status:",
    "слов:": "words:",
    "Редактирование:": "Editing:",
    "двойной клик по тексту — режим правки.": "double-click the text to edit it.",
    "Ctrl+V / Ctrl+C работают. Сохраняется кнопкой": "Ctrl+V / Ctrl+C work. Save with the button",
    "(клик вне текста — не сохраняет).": "(clicking outside the text does not save).",
    "Workflow с внешней моделью:": "Workflow with an external model:",
    "[📋 Промпт] → скопировать → вставить в чат с мощной моделью → её ответ вернуть через [📥 Вставить текст] → [🔎 Analyze].":
        "[📋 Prompt] → copy → paste into a chat with a powerful model → return its answer via [📥 Paste text] → [🔎 Analyze].",
    "Или нажмите": "Or press",
    "— модель задаст 3–5 вопросов о развитии главы перед генерацией.": "— the model will ask 3–5 questions about the chapter's development before generation.",
    "План главы": "Chapter plan",
    "Акт:": "Act:",
    "Цель:": "Purpose:",
    "Локация:": "Location:",
    "Сцены главы ({n})": "Chapter scenes ({n})",
    "Ключевые предметы": "Key objects",
    "Персонажи в сцене": "Characters in the scene",
    "Трогает секреты": "Touches secrets",
    "Патч канона": "Canon patch",
    "Промпт для главы {n}": "Prompt for chapter {n}",
    "Скопируйте целиком и вставьте в чат с мощной моделью (Claude, GPT, DeepSeek и т.п.). Первый блок — системная инструкция, второй — JSON с контекстом главы. Ответ модели — чистый текст главы.":
        "Copy it in full and paste it into a chat with a powerful model (Claude, GPT, DeepSeek, etc.). The first block is the system instruction, the second is the JSON with the chapter context. The model's answer is the plain text of the chapter.",
    "📋 Скопировать всё": "📋 Copy all",
    "⬇ Скачать .txt": "⬇ Download .txt",
    "Вставить текст главы {n}": "Paste text for chapter {n}",
    "Вставьте текст, полученный от внешней модели. Он заменит текущий текст главы и сохранится как черновик. Затем нажмите":
        "Paste the text received from the external model. It will replace the current chapter text and be saved as a draft. Then press",
    "для извлечения патча канона.": "to extract the canon patch.",
    "Markdown-обёртки": "Markdown wrappers",
    "вокруг всего текста снимаются автоматически.": "around the whole text are removed automatically.",

    # ── Авторский стиль (окно на странице главы) ──────────────────
    "Авторский стиль": "Author style",
    "Образец стилистики: отрывок задаёт манеру письма при генерации (обычный режим и по сценам). Сюжет из отрывка не берётся.":
        "Style benchmark: an excerpt sets the writing manner at generation (single-call and per-scene). No plot is taken from it.",
    "Отрывок чужого произведения — образец манеры письма: ритм, синтаксис, лексика, типография диалогов. При генерации (обычный режим и по сценам) он добавляется в системный промпт как эталон СТИЛЯ: имена, места, события и сюжет из него не берутся — только из данных проекта.":
        "An excerpt of someone else's prose is a model of the writing manner: rhythm, syntax, vocabulary, dialogue typography. At generation (single-call and per-scene) it is added to the system prompt as a STYLE benchmark: names, places, events and plot are not taken from it — only from the project's data.",
    "Рекомендуемый объём — 1500–3000 знаков.": "Recommended length — 1500–3000 characters.",
    "Вставьте отрывок произведения, чья стилистика близка желаемой манере…":
        "Paste an excerpt whose style is close to the manner you want…",
    "Применять при генерации": "Apply at generation",
    "Авторский стиль будет учтён при генерации": "Author style will be applied at generation",
    "Стиль сохранён (сейчас выключен)": "Style saved (currently off)",
    "Отрывок слишком длинный: {n} знаков (максимум {m}).":
        "The excerpt is too long: {n} characters (max {m}).",
    "Вставьте текст главы…": "Paste the chapter text…",
    "💾 Сохранить в главу": "💾 Save into the chapter",
    "Уточним главу": "Clarify the chapter",

    # ── Страница «Персонажи» (characters.html)
    "✓ Персонажи утверждены": "✓ Characters approved",
    "✋ Approve #2 — принять персонажей": "✋ Approve #2 — accept the characters",
    "Персонажи ещё не построены": "Characters not built yet",
    "Сначала сгенерируйте characters и relations на": "First generate characters and relations on",
    "Сбросить персонажей и ВСЮ последующую цепочку (relations, story_structure, chapter_outline)? Уже написанные главы и применённые патчи канона НЕ откатываются.":
        "Reset the characters and the ENTIRE downstream chain (relations, story_structure, chapter_outline)? Already written chapters and applied canon patches are NOT rolled back.",
    "↺ Сбросить персонажей + хвост": "↺ Reset characters + downstream",
    "Карточки": "Cards",
    "Ставка:": "Stake:",
    "Противоречие:": "Contradiction:",
    "Цели:": "Goals:",
    "Изъяны:": "Flaws:",
    "Арка:": "Arc:",
    "Сеть отношений": "Relationship network",

    # ── Страница «Структура» (structure.html)
    "Структура сюжета": "Plot structure",
    "Структура ещё не сгенерирована": "Structure not generated yet",
    "Запустите story_structure на": "Run story_structure on",
    "Глав:": "Chapters:",
    "Актов:": "Acts:",
    "Объём:": "Length:",
    "знаков": "chars",
    "Структура:": "Structure:",
    "Акты": "Acts",
    "Акт {n}": "Act {n}",
    "Главы:": "Chapters:",
    "POV-нити": "POV threads",
    "Кривая напряжения": "Tension curve",
    "Расписание раскрытий": "Reveal schedule",
    "— раскрытие в главе {n},": "— revealed in chapter {n},",
    "предвестники с главы {n}": "foreshadowed from chapter {n}",

    # ── Страница «План» (outline.html)
    "План глав": "Chapter outline",
    "✓ План утверждён": "✓ Outline approved",
    "Начать генерацию глав →": "Start generating chapters →",
    "✋ Approve #3 — принять план книги": "✋ Approve #3 — accept the book outline",
    "План ещё не сгенерирован": "Outline not generated yet",
    "Запустите chapter_outline на": "Run chapter_outline on",
    "Сбросить структуру сюжета и план глав? Уже написанные главы и применённые патчи канона НЕ откатываются.":
        "Reset the plot structure and the chapter outline? Already written chapters and applied canon patches are NOT rolled back.",
    "↺ Сбросить структуру + план": "↺ Reset structure + outline",
    "Название": "Title",
    "Акт": "Act",
    "Цель": "Purpose",
    "Локация": "Location",
    "Слов": "Words",

    # ── Страница «Книга» (book.html)
    "глав": "chapters",
    "слов": "words",
    "принято": "accepted",
    "черновиков": "drafts",
    "Пока ни одна глава не сгенерирована.": "No chapters have been generated yet.",
    "Глава {n}.": "Chapter {n}.",
    "(пусто)": "(empty)",
    "→ открыть в редакторе": "→ open in the editor",

    # ── Мост (модалки внешней модели, _bridge_modals.html)
    "Скопируйте целиком и вставьте в чат с мощной моделью (Sonnet, GPT, DeepSeek и т.п.). Ответ модели — JSON. Верните его через":
        "Copy it in full and paste it into a chat with a powerful model (Sonnet, GPT, DeepSeek, etc.). The model's answer is JSON. Return it via",
    "📥 Вставить JSON": "📥 Paste JSON",
    "Вставить JSON от внешней модели": "Paste JSON from the external model",
    "Вставьте JSON от внешней модели. Он пройдёт валидацию, и при успехе заменит текущую стадию в БД. Markdown-обёртки":
        "Paste the JSON from the external model. It will be validated and, on success, replace the current stage in the DB. Markdown wrappers",
    "вокруг": "around",
    "снимаются автоматически.": "are removed automatically.",
    "Вставьте JSON…": "Paste JSON…",
    "💾 Проверить и сохранить": "💾 Validate and save",

    # ── JavaScript (static/js/*.js, ключи те же — русская исходная строка)
    "ОК": "OK",
    "<b>{n}</b> слов": "<b>{n}</b> words",
    "цель {n}": "target {n}",
    "~{n} слов/мин": "~{n} wpm",
    "✓ готово": "✓ done",
    "✗ ошибка": "✗ error",
    "⛔ Ошибки ({n})": "⛔ Errors ({n})",
    "⚠ Предупреждения ({n})": "⚠ Warnings ({n})",
    "копировать": "copy",
    "Скопировано": "Copied",
    "Не удалось скопировать": "Could not copy",
    "Подтвердить": "Confirm",
    "▶ Запуск {name}": "▶ Running {name}",
    "  ! сеть: {msg}": "  ! network: {msg}",
    "  → старт": "  → start",
    "  попытка {a}/{m}": "  attempt {a}/{m}",
    "  ⚠ предупреждение: {w}": "  ⚠ warning: {w}",
    "  ⚠ {w}": "  ⚠ {w}",
    "  ✗ валидация: {e}": "  ✗ validation: {e}",
    "  ✓ готово. Превью: {p}": "  ✓ done. Preview: {p}",
    "  ✗ провал: {e}": "  ✗ failed: {e}",
    "— поток закрыт —": "— stream closed —",
    "Запустить автосбор?\n\n• Все стадии Фазы 1 и Фазы 2 по порядку\n• Уже готовые (done) будут пропущены\n• При первой ошибке автосбор останавливается\n\nЭто может занять 30–90 минут (зависит от модели).":
        "Start the auto-build?\n\n• All Phase 1 and Phase 2 stages in order\n• Completed (done) stages will be skipped\n• The auto-build stops at the first error\n\nThis can take 30–90 minutes (depends on the model).",
    "⏳ Автосбор идёт…": "⏳ Auto-build running…",
    "Автосбор идёт…": "Auto-build running…",
    "Автосбор с вопросами…": "Auto-build with questions…",
    "К свежим записям": "Jump to latest",
    "Сгенерировать с ответами": "Generate with answers",
    "═══ АВТОСБОР НАЧАТ ═══": "═══ AUTO-BUILD STARTED ═══",
    "Всего стадий: {n}": "Total stages: {n}",
    "⏭ {s} — уже готово, пропуск": "⏭ {s} — done, skipping",
    "⛔ Автосбор прерван на стадии «{s}»": "⛔ Auto-build aborted at stage \"{s}\"",
    "Проверьте ошибку выше, исправьте и запустите автосбор заново — готовые стадии будут пропущены.":
        "Review the error above, fix it, and start the auto-build again — completed stages will be skipped.",
    "═══ ✓ АВТОСБОР ЗАВЕРШЁН ═══": "═══ ✓ AUTO-BUILD FINISHED ═══",
    "Мир и сюжет готовы. Переходите на /world, /characters, /outline — проверяйте и жмите Approve.":
        "World and plot are ready. Go to /world, /characters, /outline — review and press Approve.",
    "Автосбор завершён — мир и сюжет готовы": "Auto-build finished — world and plot are ready",
    "Запустить автосбор с уточнениями?\n\n• Перед каждой стадией — wizard уточнений\n• «Пропустить всё» — идти без вопросов\n• Крестик — прервать весь автосбор\n• Уже готовые (done) — пропускаются\n\nПродолжить?":
        "Start the auto-build with clarifications?\n\n• A clarifications wizard opens before each stage\n• \"Skip all\" — go without questions\n• The cross — abort the whole auto-build\n• Completed (done) stages are skipped\n\nContinue?",
    "pipeline_wizard.js не загрузился.": "pipeline_wizard.js failed to load.",
    "⏳ Автосбор с вопросами…": "⏳ Auto-build with questions…",
    "═══ АВТОСБОР С ВОПРОСАМИ НАЧАТ ═══": "═══ AUTO-BUILD WITH QUESTIONS STARTED ═══",
    "  ❓ уточнения…": "  ❓ clarifications…",
    "⛔ Автосбор прерван пользователем": "⛔ Auto-build aborted by user",
    "  ⏭ вопросы пропущены": "  ⏭ questions skipped",
    "  ✓ получено ответов: {n}": "  ✓ answers received: {n}",
    "Автосбор прерван: {s}": "Auto-build aborted: {s}",
    "═══ ✓ АВТОСБОР С ВОПРОСАМИ ЗАВЕРШЁН ═══": "═══ ✓ AUTO-BUILD WITH QUESTIONS FINISHED ═══",
    "Мир и сюжет готовы. Переходите на /world, /characters, /outline.":
        "World and plot are ready. Go to /world, /characters, /outline.",
    "system: {a} симв. · user: {b} симв.": "system: {a} chars · user: {b} chars",
    "ошибка: {msg}": "error: {msg}",
    "Промпт скопирован": "Prompt copied",
    "Скопируйте вручную: Ctrl+C": "Copy manually: Ctrl+C",
    "Пусто.": "Empty.",
    "проверка…": "checking…",
    "✓ сохранено": "✓ saved",
    "Стадия обновлена": "Stage updated",
    "⏳ Генерация…": "⏳ Generating…",
    "Генерация главы": "Chapter generation",
    "Сгенерировать главу заново? Текущий текст будет перезаписан.":
        "Regenerate the chapter? The current text will be overwritten.",
    "Сгенерировать": "Generate",
    "соединение (с ответами на {n} вопросов)…": "connecting (with answers to {n} questions)…",
    "соединение с моделью…": "connecting to the model…",
    "Ошибка: {msg}": "Error: {msg}",
    "глава «{t}» · POV: {pov} · модель пишет…": "chapter \"{t}\" · POV: {pov} · the model is writing…",
    "Модель размышляет…": "Model is thinking…",
    "модель размышляет…": "the model is thinking…",
    "модель пишет…": "the model is writing…",
    "Размышления · {n} знаков": "Thinking · {n} chars",
    "глава короткая ({a}/{b} слов) — запрашиваю продолжение…":
        "the chapter is short ({a}/{b} words) — requesting a continuation…",
    "статус: draft · слов: <span id=\"wc\">{n}</span>": "status: draft · words: <span id=\"wc\">{n}</span>",
    "✓ готово · {w} слов · {c} знаков": "✓ done · {w} words · {c} chars",
    "Глава сгенерирована": "Chapter generated",

    # ── По-сценная генерация главы (кнопка «По сценам»)
    "По сценам": "Scene by scene",
    "По одному вызову модели на сцену плана. Уже написанные сцены продолжаются, а не переписываются.":
        "One model call per plan scene. Scenes already written are continued, not rewritten.",
    "Генерация по сценам": "Scene-by-scene generation",
    "Писать по сценам": "Write scene by scene",
    "В плане главы нет сцен — перестройте план (outline v2)":
        "The chapter plan has no scenes — rebuild the plan (outline v2)",
    "Написано {d} из {t} сцен. Продолжить со сцены {n} или написать главу заново?":
        "{d} of {t} scenes written. Continue from scene {n} or rewrite the chapter?",
    "Продолжить со сцены {n}": "Continue from scene {n}",
    "Написать заново": "Start over",
    "Все {t} сцен уже написаны. Перегенерировать главу по сценам заново? Текущий текст будет перезаписан.":
        "All {t} scenes are already written. Regenerate the chapter scene by scene? The current text will be overwritten.",
    "Написать главу по сценам ({t} сцен)? Текущий текст будет перезаписан.":
        "Write the chapter scene by scene ({t} scenes)? The current text will be overwritten.",
    "соединение с моделью (по-сценная генерация)…":
        "connecting to the model (scene-by-scene generation)…",
    "продолжение по сценам…": "continuing scene by scene…",
    "продолжение со сцены {a} из {b} · пишет {m}…":
        "continuing from scene {a} of {b} · {m} is writing…",
    "сцен: {b} · пишет {m}…": "{b} scenes · {m} is writing…",
    "сцена {a} из {b} · цель {c} слов":
        "scene {a} of {b} · target {c} words",
    "✓ сцена {a}/{b} · {c} слов": "✓ scene {a}/{b} · {c} words",
    "сцена короткая ({a}/{b} слов) — запрашиваю продолжение…":
        "the scene is short ({a}/{b} words) — requesting a continuation…",
    "✓ готово · {s} сцен · {w} слов": "✓ done · {s} scenes · {w} words",
    "Глава написана по сценам": "Chapter written scene by scene",
    "Для главы {n} уже выполняется генерация или редактура — дождитесь её завершения.":
        "Generation or editing is already running for chapter {n} — wait for it to finish.",
    "В плане главы нет сцен (beats) — по-сценный режим требует план outline v2.":
        "The chapter plan has no scenes (beats) — scene-by-scene mode requires an outline v2 plan.",
    "Все {n} сцен главы уже написаны — выберите «написать заново».":
        "All {n} scenes of the chapter are already written — choose \"Start over\".",
    "Ошибка генерации сцены {i}: {e}": "Scene {i} generation error: {e}",
    "Продолжение сцены не удалось: {e}": "Scene continuation failed: {e}",
    "Модель вернула пустой ответ для сцены {i}.":
        "The model returned an empty answer for scene {i}.",
    "Модель ответила комментарием вместо прозы — повторяю сцену {i}…":
        "The model replied with a comment instead of prose — retrying scene {i}…",
    "Модель дважды ответила комментарием вместо прозы сцены {i} — сцена не сохранена, написанные ранее сцены целы.":
        "The model twice replied with a comment instead of prose for scene {i} — the scene was not saved; the previously written scenes are intact.",
    "Продолжение сцены вернуло комментарий вместо прозы — продолжение отброшено.":
        "The scene continuation returned a comment instead of prose — the continuation was discarded.",
    "Сцена {i} повторяет уже написанную сцену {j} — повторяю с указанием бита…":
        "Scene {i} repeats the already-written scene {j} — retrying with the beat spelled out…",
    "Модель дважды прислала копию уже написанной сцены вместо сцены {i} — сцена не сохранена, написанные ранее сцены целы.":
        "The model twice returned a copy of an already-written scene instead of scene {i} — the scene was not saved; the previously written scenes are intact.",
    "Не удалось сохранить": "Could not save",
    "Сохранено": "Saved",
    "анализ…": "analyzing…",
    "✗ ошибки валидации — см. список ниже": "✗ validation errors — see the list below",
    "✓ анализ готов · {n} предупреждений": "✓ analysis ready · {n} warnings",
    "✓ анализ готов": "✓ analysis ready",
    "События ({n})": "Events ({n})",
    "Состояние персонажей": "Character states",
    "Отношения": "Relationships",
    "Знание": "Knowledge",
    "Секреты": "Secrets",
    "(частично)": "(partial)",
    "Новые локации": "New locations",
    "Новые институции": "New institutions",
    "Изменений нет": "No changes",
    "✗ нечего применять: сначала нажмите Analyze.": "✗ nothing to apply: press Analyze first.",
    "Применить патч": "Apply the patch",
    "Применить патч к канону? Будет создан снапшот для отката.":
        "Apply the patch to the canon? A snapshot for rollback will be created.",
    "Применить": "Apply",
    "применение…": "applying…",
    "✓ применено {t}": "✓ applied {t}",
    "Патч применён": "Patch applied",
    "патч применён, но текст главы менялся после него — запустите Analyze заново":
        "the patch is applied, but the chapter text changed after it — run Analyze again",
    "Откат канона": "Canon rollback",
    "Откатить канон к состоянию ДО главы {n}?": "Roll the canon back to the state BEFORE chapter {n}?",
    "Откатить": "Roll back",
    "Ошибка": "Error",
    "Ошибка отката": "Rollback error",
    "Откат выполнен": "Rollback complete",
    "✓ применён {t}": "✓ applied {t}",
    "анализ готов": "analysis ready",
    "Текст вставлен — нажмите Analyze": "Text pasted — press Analyze",

    # ── Корректор главы (chapter.html + chapter_editor.js) ──────
    "Редактор": "Editor",
    "Корректор — глава {n}": "Editor — chapter {n}",
    "Литературный редактор проверит главу по сценам (разделитель «***»): канцелярит, тавтологию, ритм, диалоги, грамматику — согласование, времена, деепричастные обороты. Каждая сцена видит уже отредактированные предыдущие. Сюжет и факты не трогаются. Галочка у замечания принимает правку: снимите её, чтобы оставить текст как был, или поправьте вариант прямо в таблице.":
        "A line editor will review the chapter scene by scene (the \"***\" separator): officialese, tautology, rhythm, dialogue, and grammar — agreement, verb tenses, dangling participial phrases. Each scene sees the previously edited ones. Plot and facts are left untouched. The checkbox by each note accepts the change: untick it to keep the text as it was, or edit the suggested wording right in the table.",
    "Проверить текст": "Check the text",
    "Проверка…": "Checking…",
    "Ручная правка": "Manual edit",
    "Сцена": "Scene",
    "✓": "✓",
    "Снимите галочку, чтобы оставить текст как был":
        "Untick to keep the text as it was",
    "Фрагмент не найден в тексте — правка не применена":
        "Fragment not found in the text — the change was not applied",
    "сцена {a} из {b}:": "scene {a} of {b}:",
    "{s} сцен": "{s} scenes",
    "✓ готово · {n} сцен · {s} c": "✓ done · {n} scenes · {s} s",
    "✓ сцена {a} из {b}": "✓ scene {a} of {b}",
    "Редактура этой главы уже выполняется — дождитесь её завершения.":
        "This chapter is already being edited — wait for it to finish.",
    "Запись станет доступна после проверки всех сцен":
        "Saving becomes available after all scenes are checked",
    "Редактуру сцены {i} не удалось распознать — в итоговый текст пойдёт исходная сцена.":
        "Could not parse the edited text for scene {i} — the original scene will be used in the result.",
    "Замечания": "Notes",
    "Отредактированный текст": "Edited text",
    "Ответ модели": "Model response",
    "Скопировать": "Copy",
    "Заменить текст главы": "Replace chapter text",
    "модель: {m} · в главе {n} слов": "model: {m} · {n} words in the chapter",
    "✓ готово · {s} c": "✓ done · {s} s",
    "Глава пуста — сначала сгенерируйте или вставьте текст.":
        "The chapter is empty — generate or paste text first.",
    "Замечаний нет — стилистических проблем не найдено.":
        "No notes — no stylistic problems found.",
    "Модель не вернула отредактированный вариант — смотрите вкладку «Ответ модели».":
        "The model did not return an edited version — see the \"Model response\" tab.",
    "Заменить": "Replace",
    "Редактура пуста — нечего записывать.": "The edited text is empty — nothing to save.",
    "Заменить текущий текст главы отредактированным вариантом? Текущий текст будет перезаписан.":
        "Replace the current chapter text with the edited version? The current text will be overwritten.",
    "Текст главы заменён отредактированным вариантом":
        "Chapter text replaced with the edited version",
    "Дождитесь окончания генерации главы.": "Wait for the chapter generation to finish.",
    "Ошибка корректора: {e}": "Editor error: {e}",
    "Модель вернула пустой ответ.": "The model returned an empty response.",

    "Модель формулирует вопросы…": "The model is composing questions…",
    "неизвестная": "unknown",
    "Ошибка сети: {msg}": "Network error: {msg}",
    "Вопрос {a} из {b}": "Question {a} of {b}",
    "Или свой вариант:": "Or your own variant:",
    "Свободный ответ…": "Free-form answer…",
    "▶ Сгенерировать с ответами": "▶ Generate with answers",
    "Прервать автосбор?": "Abort the auto-build?",
    "pipeline.js не загрузился — генерация недоступна.": "pipeline.js failed to load — generation is unavailable.",
    "(не указана)": "(not given)",
    "модель правит слой…": "the model is editing the layer…",
    "✓ применено": "✓ applied",
    "✓ Слой «{s}» обновлён.": "✓ Layer \"{s}\" updated.",
    "↺ Сброшено {n} стадий: {list}": "↺ Reset {n} stages: {list}",
    "Аудит: было {a} проблем ({v1}) → стало {b} ({v2}).": "Audit: was {a} problems ({v1}) → now {b} ({v2}).",
    "Откат фикса": "Roll back the fix",
    "Откатить фикс? Слой вернётся к состоянию до правки.": "Roll back the fix? The layer returns to its pre-edit state.",
    "откат…": "rolling back…",
    "✓ откат выполнен": "✓ rollback complete",
    "// ошибка: {msg}": "// error: {msg}",
    "загружено": "loaded",
    "✗ невалидный JSON: {msg}": "✗ invalid JSON: {msg}",
    "запись…": "saving…",
    "✗ HTTP {code}, ответ не-JSON: {body}": "✗ HTTP {code}, non-JSON response: {body}",
    "✓ записано": "✓ saved",
    "· предупреждений: {n}": "· warnings: {n}",
    "Нет данных о персонажах.": "No character data.",

    # ── Серверные сообщения (detail=, warnings, SSE) — trf() на бэкенде
    "Глава {num} не найдена в плане.": "Chapter {num} was not found in the outline.",
    "Глава не сгенерирована.": "The chapter has not been generated.",
    "Патч не найден.": "Patch not found.",
    "Сначала запустите Analyze.": "Run Analyze first.",
    "Патч этой главы уже применён. Для повторного применения откатите канон (Rollback) и запустите Analyze заново.":
        "The patch for this chapter has already been applied. To re-apply, roll the canon back (Rollback) and run Analyze again.",
    "Неизвестный формат: {fmt}": "Unknown format: {fmt}",
    "Пустой текст.": "Empty text.",
    "Не удалось создать снапшот: {e}": "Could not create a snapshot: {e}",
    "Ожидается файл .db": "A .db file is expected",
    "Файл слишком мал, чтобы быть базой.": "The file is too small to be a database.",
    "Файл не является SQLite-базой.": "The file is not an SQLite database.",
    "База повреждена: {res}": "The database is corrupt: {res}",
    "В файле нет таблицы pipeline_state — это не база AI-Романиста.":
        "The file has no pipeline_state table — it is not an AI Novelist database.",
    "Не удалось прочитать БД: {e}": "Could not read the database: {e}",
    "База восстановлена, но схему обновить не удалось: {e}. Перезапустите приложение вручную.":
        "The database was restored but the schema update failed: {e}. Restart the application manually.",
    "База восстановлена и схема обновлена.": "The database was restored and the schema updated.",
    "Слой '{stage}' пуст.": "The layer '{stage}' is empty.",
    "Слой '{layer}' пуст.": "The layer '{layer}' is empty.",
    "В аудите нет проблемы со слоем '{stage}'.": "The audit has no problem for the layer '{stage}'.",
    "Пустой JSON.": "Empty JSON.",
    "Невалидный JSON: {e}": "Invalid JSON: {e}",
    "base_url не настроен": "base_url is not configured",
    "LLM base_url не настроен (Settings).": "LLM base_url is not configured (Settings).",
    "LLM model_name не настроен (Settings).": "LLM model_name is not configured (Settings).",
    "Стадия '{name}' ещё не реализована.": "The stage '{name}' is not implemented yet.",
    "Стадия {stage} не поддерживается.": "The stage {stage} is not supported.",
    "Не удалось собрать промпт для {stage} — возможно, отсутствуют предыдущие стадии.":
        "Could not assemble the prompt for {stage} — previous stages may be missing.",
    "В тексте не найден JSON-объект.": "No JSON object found in the text.",
    "Ошибка парсинга JSON: {e}": "JSON parsing error: {e}",
    "Ошибка LLM: {e}": "LLM error: {e}",
    "Модель вернула не JSON-объект.": "The model returned something that is not a JSON object.",
    "Модель не смогла создать план глав.": "The model could not create the chapter outline.",
    "отброшено изменение состояния: {cid} не персонаж": "dropped a state change: {cid} is not a character",
    "отброшено отношение {a}↔{b}: отношения бывают только между персонажами":
        "dropped a relation {a}↔{b}: relations exist only between characters",
    "отброшено знание для {cid}: неизвестный персонаж": "dropped knowledge for {cid}: unknown character",
    "отброшено раскрытие секрета {sid}: неизвестный id": "dropped a secret reveal {sid}: unknown id",
    "отброшена локация {lid}: уже существует": "dropped location {lid}: already exists",
    "отброшена локация «{name}»: дубликат по имени": "dropped location \"{name}\": duplicate name",
    "отброшена институция {iid}: уже существует": "dropped institution {iid}: already exists",
    "отброшена институция «{name}»: дубликат по имени": "dropped institution \"{name}\": duplicate name",
    "отброшена способность для {cid}: неизвестный персонаж": "dropped an ability for {cid}: unknown character",
    "отброшена способность без имени": "dropped an ability without a name",
    "новая формулировка «{name}» — развитие существующей «{matched}»":
        "new wording \"{name}\" — a development of the existing \"{matched}\"",
    "«{name}» похожа на существующую «{matched}» у {cid} — переведена в abilities_upgraded (level {lv1} → {lv2})":
        "\"{name}\" resembles the existing \"{matched}\" of {cid} — moved to abilities_upgraded (level {lv1} → {lv2})",
    "отброшен апгрейд для {cid}: неизвестный персонаж": "dropped an upgrade for {cid}: unknown character",
    "отброшен апгрейд без имени": "dropped an upgrade without a name",
    "первое появление": "first appearance",
    "апгрейд «{name}» у {cid} с new_level={nl} — переведён в abilities_gained (level 1)":
        "upgrade \"{name}\" of {cid} with new_level={nl} — moved to abilities_gained (level 1)",
    "апгрейд «{name}» у {cid} урезан с {nl} до {target} (не более +1 за главу)":
        "upgrade \"{name}\" of {cid} capped from {nl} to {target} (at most +1 per chapter)",
    "Проблема с таким индексом не найдена.": "No problem with this index.",
    "Слой '{layer}' нельзя править через LLM.": "The layer '{layer}' cannot be edited via LLM.",
    "Для слоя '{layer}' нет валидатора.": "There is no validator for the layer '{layer}'.",
    "Слой '{layer}' пуст — нечего править.": "The layer '{layer}' is empty — nothing to fix.",
    "Модель не смогла исправить: {err}": "The model could not fix it: {err}",
    "Ошибка валидатора: {e}": "Validator error: {e}",
    "Перед фиксом {layer} (проблема #{idx})": "Before fixing {layer} (problem #{idx})",
    "Фикс применён, но ре-аудит упал: {e}": "The fix was applied but the re-audit failed: {e}",
    "Нет валидатора для слоя '{layer}'.": "No validator for the layer '{layer}'.",
    "Проблема не найдена.": "Problem not found.",
    "Модель не смогла: {err}": "The model could not: {err}",
    "Предложение модели не проходит валидацию:": "The model's suggestion fails validation:",
    "Слой '{layer}' нельзя править вручную.": "The layer '{layer}' cannot be edited manually.",
    "Ручная правка {layer} (downstream={mode})": "Manual edit of {layer} (downstream={mode})",
    "Проект не создан.": "No project has been created.",
    "Ошибка генерации: {e}": "Generation error: {e}",
    "Продолжение не удалось: {e}": "The continuation failed: {e}",
    "Соединение оборвалось — частичный текст ({n} слов) сохранён как черновик.":
        "The connection dropped — partial text ({n} words) saved as a draft.",
    "Ошибка запроса к модели: {e}": "Model request error: {e}",
    "Не удалось распарсить JSON: {e}": "Could not parse the JSON: {e}",
    "Ожидалось 3–5 вопросов, получено {n}.": "Expected 3–5 questions, got {n}.",

    # ── json_utils + questions (уточняющие вопросы)
    "JSON не найден: {text}": "JSON not found: {text}",
    "Не закрыта фигурная скобка.": "Unclosed curly brace.",
    "Не закрыта квадратная скобка.": "Unclosed square bracket.",
    "Пустой ответ модели.": "Empty model response.",
    "JSON не парсится: {err}. Начало: {chunk}": "JSON does not parse: {err}. Start: {chunk}",
    "Стадия {stage} не задаёт вопросов.": "The stage {stage} does not ask questions.",
    "Неизвестная стадия: {stage}.": "Unknown stage: {stage}.",
    "Модуль стадии {stage} не найден.": "The module for stage {stage} was not found.",
    "Сборка контекста: {e}": "Context assembly: {e}",
    "Стадия {stage} не использует LLM.": "The stage {stage} does not use the LLM.",
    "Элемент questions не объект.": "A questions item is not an object.",
    "У вопроса нет text.": "A question has no text.",
    "У вопроса {id} должно быть 2–4 варианта.": "Question {id} must have 2–4 options.",

    # ── Сильная модель (🤖) и варианты стадии (🗂)
    "Написать сильной моделью (профиль strong)":
        "Write with the strong model (strong profile)",
    "Варианты стадии: сравнить и применить":
        "Stage variants: compare and apply",
    "Сильная модель (облако) — для кнопки 🤖 в пайплайне":
        "Strong model (cloud) — for the 🤖 button in the pipeline",
    "Сильная модель (облако)": "Strong model (cloud)",
    "OpenAI-совместимый API внешней модели (Sonnet, GPT, DeepSeek и т.п.). Профиль для кнопки сильной модели в пайплайне. Если пусто — используется основной профиль.":
        "An OpenAI-compatible API of an external model (Sonnet, GPT, DeepSeek, etc.). The profile behind the strong-model button in the pipeline. If empty — the main profile is used.",
    "Сравнить": "Compare",
    "OpenAI-совместимый API внешней модели (Sonnet, GPT, DeepSeek и т.п.). Если пусто — кнопка 🤖 использует основной профиль.":
        "OpenAI-compatible API of an external model (Sonnet, GPT, DeepSeek, etc.). If empty, the 🤖 button falls back to the main profile.",
    "Strong API token": "Strong API token",
    "Strong model name": "Strong model name",
    "Strong max tokens (для больших JSON)": "Strong max tokens (for large JSON)",
    "Генерация плана глав": "Chapter outline generation",
    "Пакетная генерация (глав в пакете)": "Batched generation (chapters per batch)",
    "пусто — авто; 0 — одним вызовом; 3–10 — размер пакета":
        "empty — auto; 0 — single call; 3–10 — batch size",
    "Профиль сильной модели не настроен (Настройки → Сильная модель).":
        "The strong-model profile is not configured (Settings → Strong model).",
    "Профиль сильной модели не настроен.":
        "The strong-model profile is not configured.",
    "Не удалось восстановить payload промпта.":
        "Could not restore the prompt payload.",
    "JSON не распознан: {e}": "JSON not recognized: {e}",
    "🤖 Запрос к сильной модели: {name}":
        "🤖 Request to the strong model: {name}",
    "Сильная модель уже работает — дождитесь завершения":
        "The strong model is already running — wait for it to finish",
    "  → модель: {m}": "  → model: {m}",
    "  … получено {n} симв.": "  … {n} chars received",
    "  ✓ вариант «сильная модель» сохранён (id {id})":
        "  ✓ 'strong model' variant saved (id {id})",
    "попытка {a}/{m}": "attempt {a}/{m}",
    "Сильная модель закончила — вариант сохранён":
        "The strong model finished — variant saved",
    "Откройте 🗂 «Варианты стадии», чтобы сравнить и применить.":
        "Open 🗂 'Stage variants' to compare and apply.",
    "Варианты стадии": "Stage variants",
    "Варианты стадии: {stage}": "Stage variants: {stage}",
    "«Локальная модель» — результат кнопки ▶, «Сильная модель» — кнопки 🤖, «Вставка» — ручной вставки. Сравнение — с текущим активным слоем; применение заменяет его (после downstream-стадии может потребоваться пересбор).":
        "'Local model' — the result of the ▶ button, 'Strong model' — the 🤖 button, 'Manual paste' — pasted by hand. Comparison runs against the current active layer; applying replaces it (downstream stages may need rebuilding).",
    "«Локальная модель» — результат кнопки":
        "'Local model' — the result of the",
    ", «Сильная модель» — кнопки":
        ", 'Strong model' — the",
    ", «Вставка» — ручной вставки. Сравнение — с текущим активным слоем; применение заменяет его (после downstream-стадии может потребоваться пересбор).":
        ", 'Manual paste' — pasted by hand. Comparison runs against the current active layer; applying replaces it (downstream stages may need rebuilding).",
    "Проверить и сохранить": "Validate and save",
    "Запрос к сильной модели: {name}": "Request to the strong model: {name}",
    "Откройте «Варианты стадии», чтобы сравнить и применить.":
        "Open 'Stage variants' to compare and apply.",
    "Вариантов пока нет — запустите стадию {play}, нажмите {strong} или вставьте JSON через {paste}.":
        "No variants yet — run the stage {play}, press {strong}, or paste JSON via {paste}.",
    "Вариантов пока нет — запустите стадию ▶, нажмите 🤖 или вставьте JSON через 📥.":
        "No variants yet — run the stage ▶, press 🤖, or paste JSON via 📥.",
    "Локальная модель": "Local model",
    "Сильная модель": "Strong model",
    "Вставка вручную": "Manual paste",
    "активный": "active",
    "симв.": "chars",
    "⚖ Сравнить": "⚖ Compare",
    "✓ Применить": "✓ Apply",
    "сравнение…": "comparing…",
    "Текущий слой → выбранный вариант": "Current layer → selected variant",
    "Различий нет.": "No differences.",
    "⚠ Вариант не проходит валидацию против текущей библии ({n})":
        "⚠ The variant fails validation against the current bible ({n})",
    "Вариант валиден против текущей библии.":
        "The variant is valid against the current bible.",
    "Применить вариант": "Apply variant",
    "Вариант заменит текущий активный слой стадии «{stage}». Стадии, собранные после неё, могут стать неактуальными. Продолжить?":
        "The variant will replace the current active layer of the '{stage}' stage. Stages built after it may become outdated. Continue?",
    "Вариант применён": "Variant applied",
    "Вариант не найден.": "Variant not found.",
    "Глав (текущий → вариант)": "Chapters (current → variant)",
    "Глава {num}: {field}": "Chapter {num}: {field}",
    "Глава {num}: число сцен": "Chapter {num}: number of scenes",
    "Глава {num}: сумма word_target сцен":
        "Chapter {num}: sum of scene word_targets",
    "Глава {num}: events": "Chapter {num}: events",
    "Глава {num}: secrets_touched": "Chapter {num}: secrets_touched",
    "Глава {num}: без изменений": "Chapter {num}: unchanged",
    "{key}: элементов": "{key}: item count",
    "{key}: добавлены id": "{key}: ids added",
    "{key}: удалены id": "{key}: ids removed",
    "{key}: ключей": "{key}: key count",
    "Проверить сильную модель": "Test the strong model",
    "— стадию пишет сильная модель (профиль в Настройках),":
        "— the strong model writes the stage (profile in Settings),",
    "— варианты стадии: сравнить и применить.":
        "— stage variants: compare and apply.",

    # ── Проверка обновлений (Настройки)
    "Обновления": "Updates",
    "Проверить обновления": "Check for updates",
    "Проверка последнего релиза на GitHub. Результат сохраняется и показывается здесь при следующих запусках.":
        "Checks the latest release on GitHub. The result is saved and shown here on next launches.",
    "Последняя версия: v{v}": "Latest version: v{v}",
    "Доступно обновление": "Update available",

    # ── «Голографический экран» стадии
    "пакет {i}/{n} · главы {a}..{b}": "batch {i}/{n} · chapters {a}..{b}",
    "сборка и финальная проверка плана…":
        "assembling and final validation of the outline…",
    "одним вызовом": "single call",
    "<b>{n}</b> глав": "<b>{n}</b> chapters",
    "<b>{n}</b> знаков": "<b>{n}</b> chars",
    "сильная модель · {m}": "strong model · {m}",
    "валидация ответа…": "validating the response…",
    "✓ вариант сохранён": "✓ variant saved",

    # ── Переключатель модели генерации глав
    "Обычная модель": "Main model",
    "Основной профиль LLM — генерация глав и стадий пайплайна.":
        "The main LLM profile — chapter generation and pipeline stages.",
    "Профиль LLM для генерации глав (меняется в Настройках)":
        "LLM profile for chapter generation (change in Settings)",
    "не настроен — профиль в Настройках":
        "not configured — profile in Settings",
    "не настроен": "not configured",
    "Сильная модель не настроена (Настройки)":
        "The strong model is not configured (Settings)",
    "Главы пишет сильная модель": "The strong model writes the chapters",
    "Главы пишет обычная модель": "The main model writes the chapters",
    "Не удалось переключить: {msg}": "Could not switch: {msg}",
    "глава «{t}» · POV: {pov} · пишет {m}…":
        "chapter «{t}» · POV: {pov} · {m} is writing…",
    "Профиль должен быть main или strong.": "Profile must be main or strong.",

    # ── Параметры генерации моделей: thinking_level (Gemini 4) и
    #    effort (Opus 5.5) вместо температуры + промпт-кэш Anthropic
    #    (короткие подписи; подробные описания — в Справке, #h-genparams)
    "Thinking level (Gemini 4)": "Thinking level (Gemini 4)",
    "только Hydrogen/Neon": "Hydrogen/Neon only",
    "Уровень размышлений Gemini 4 вместо температуры (medium — не отправляется).":
        "Gemini 4 thinking depth instead of temperature (medium — not sent).",
    "Effort (Opus 5.5)": "Effort (Opus 5.5)",
    "Усилие Opus 5.5 вместо температуры (medium — не отправляется).":
        "Opus 5.5 effort instead of temperature (medium — not sent).",
    "Кэширование промптов (Anthropic)": "Prompt caching (Anthropic)",
    "Сцены главы читают лор и промпт из кэша Anthropic со скидкой (модели Claude).":
        "Chapter scenes read the lore and prompt from the Anthropic cache at a discount (Claude models).",

    # ── Выгрузка chapter_outline в файл (окно правки стадии)
    "Скачать .txt": "Download .txt",
    "Скачать JSON": "Download JSON",
    "ПЛАН ГЛАВ (chapter_outline) — выгрузка из базы, активный слой":
        "CHAPTER OUTLINE (chapter_outline) — database export, active layer",
    "Глав: {n}": "Chapters: {n}",
    "ГЛАВА {num}": "CHAPTER {num}",
    "СЦЕНА {n}": "SCENE {n}",
    " ({w} слов)": " ({w} words)",
    "Задача: {t}": "Task: {t}",
    "Цепочка событий:": "Action chain:",
    "Итог: {r}": "Result: {r}",

    # ── Селектор провайдеров и живой список моделей
    "Провайдер": "Provider",
    "— выбрать провайдера —": "— choose a provider —",
    "Модели провайдера": "Provider models",
    "загрузка моделей…": "loading models…",
    "✓ найдено {n} моделей — начните вводить имя или выберите из списка":
        "✓ {n} models found — start typing a name or pick one from the list",
    "Укажите base_url провайдера.": "Enter the provider base_url.",

    # ── ✏ Редактор результата стадии (/pipeline) ──────────────────
    "Редактировать результат стадии": "Edit stage result",
    "Редактирование стадии": "Edit stage",
    "Редактирование": "Editing",
    "Правка записывается в сырой слой world_bible и проходит полную валидацию стадии — при ошибках сохранение отклоняется.":
        "The edit is written to the raw world_bible layer and passes full stage validation — on errors the save is rejected.",
    "Редактировать можно только последнюю выполненную стадию: правка более ранней противоречила бы уже сгенерированному лору.":
        "Only the last completed stage can be edited: editing an earlier one would contradict the already generated lore.",
    "Стадия обновлена": "Stage updated",
    "Стадия больше не редактируема": "This stage is no longer editable",
    "У стадии нет результата в базе": "The stage has no result in the database",
    "Стадия {stage} не поддерживается.": "Stage {stage} is not supported.",
    "Стадия {stage} не является последней выполненной — редактирование заблокировано, чтобы не противоречить уже сгенерированному лору.":
        "Stage {stage} is not the last completed one — editing is blocked to avoid contradicting the already generated lore.",
    "Стадия {stage} больше не является последней выполненной — редактирование заблокировано, чтобы не противоречить сгенерированному лору.":
        "Stage {stage} is no longer the last completed one — editing is blocked to avoid contradicting the generated lore.",
    "У стадии {stage} нет результата в базе.": "Stage {stage} has no result in the database.",
    "Ожидался JSON-объект.": "A JSON object was expected.",
    "Акт": "Act",
    "Сцена": "Scene",

    # подписи полей редактора стадий
    "Ядро мира": "World core",
    "Правила мира": "World rules",
    "История": "History",
    "Институции": "Institutions",
    "География": "Geography",
    "Экономика": "Economy",
    "Конфликты": "Conflicts",
    "Структура истории": "Story structure",
    "Центральная концепция": "Central concept",
    "Название (2–4 слова)": "Name (2–4 words)",
    "Суть одним предложением": "The gist in one sentence",
    "Неизменяемые правила": "Immutable rules",
    "Правило": "Rule",
    "Может изменяться": "May change",
    "Центральный парадокс": "Central paradox",
    "Главный вопрос книги (ровно один «?)": "The book's core question (exactly one '?')",
    "Физика мира": "World physics",
    "Перемещение": "Travel",
    "Время": "Time",
    "Биология": "Biology",
    "Технологии": "Technology",
    "Энергия": "Energy",
    "Транспорт": "Transport",
    "Связь": "Communication",
    "Медицина": "Medicine",
    "Оружие": "Weapons",
    "Ограничения": "Constraints",
    "Ограничение": "Constraint",
    "Следствия": "Implications",
    "Запрещённые технологии": "Forbidden technologies",
    "Начальный год таймлайна": "Timeline start year",
    "События (10–20)": "Events (10–20)",
    "Год": "Year",
    "Тип": "Type",
    "Описание": "Description",
    "Причины (id событий)": "Causes (event ids)",
    "Следствия (id событий)": "Consequences (event ids)",
    "Неизменяемое": "Immutable",
    "Институции (5–6)": "Institutions (5–6)",
    "Название": "Name",
    "Публичная роль": "Public role",
    "Настоящая роль": "Real role",
    "Ресурсы": "Resources",
    "Слабости": "Weaknesses",
    "Цели": "Goals",
    "Методы": "Methods",
    "Локации (5–8)": "Locations (5–8)",
    "Черты": "Traits",
    "Контролируют (id институций)": "Controlled by (institution ids)",
    "Связи с локациями": "Connected to",
    "ID локации": "Location id",
    "Валюта": "Currency",
    "Основные ресурсы (≥3)": "Major resources (≥3)",
    "Дефицитные ресурсы (≥2)": "Scarce resources (≥2)",
    "Центры силы (id институций)": "Power centers (institution ids)",
    "Распределение богатства": "Wealth distribution",
    "Чёрные рынки": "Black markets",
    "Общество": "Society",
    "Классовая структура": "Class structure",
    "Формы семьи": "Family structure",
    "Образование": "Education",
    "Труд": "Work",
    "Преступность": "Crime",
    "Здравоохранение": "Healthcare",
    "Развлечения": "Entertainment",
    "Социальные нормы": "Social norms",
    "Табу": "Taboos",
    "Символы статуса": "Status symbols",
    "Общие страхи": "Common fears",
    "Общие желания": "Common desires",
    "Культура": "Culture",
    "Ценности": "Values",
    "Религии": "Religions",
    "Философии": "Philosophies",
    "Искусство": "Art",
    "Мода": "Fashion",
    "Изменения языка": "Language changes",
    "Обычаи": "Customs",
    "Праздники (макс 3)": "Holidays (max 3)",
    "Популярные мифы (≥3)": "Popular myths (≥3)",
    "Главный конфликт": "Primary conflict",
    "Фракции (ровно 2, id институций)": "Factions (exactly 2, institution ids)",
    "Из-за чего борьба": "What is fought over",
    "Что на карте": "What is at stake",
    "Почему неразрешим компромиссом": "Why no compromise is possible",
    "Вторичные конфликты (2–4)": "Secondary conflicts (2–4)",
    "Латентные конфликты (≥2)": "Latent conflicts (≥2)",
    "Видимость (hidden)": "Visibility (hidden)",
    "Условия активации": "Activation conditions",
    "Секреты (3–7)": "Secrets (3–7)",
    "Правда": "Truth",
    "Кто знает (id институций / public)": "Known by (institution ids / public)",
    "Правила раскрытия": "Reveal rules",
    "Раньше главы": "Earliest chapter",
    "Требуется форшадоуинг": "Foreshadowing required",
    "Частичное раскрытие": "Partial revelation",
    "Приоритет раскрытия (0..1)": "Reveal priority (0..1)",
    "Персонажи (3–7)": "Characters (3–7)",
    "Имя": "Name",
    "Возраст": "Age",
    "Роль в конфликте": "Role in the conflict",
    "Сторона (id институции или neutral)": "Side (institution id or neutral)",
    "Личная ставка": "Personal stake",
    "Противоречие": "Contradiction",
    "Знает секреты (id)": "Knows secrets (ids)",
    "Знание": "Knowledge",
    "Навыки": "Skills",
    "Изъяны": "Flaws",
    "Прошлая рана": "Backstory wound",
    "Защитный механизм": "Defense mechanism",
    "Потенциал арки": "Arc potential",
    "Стартовые способности (макс 3)": "Initial abilities (max 3)",
    "Уровень (1..3)": "Level (1..3)",
    "От (ID)": "From (id)",
    "К (ID)": "To (id)",
    "Предыстория отношений": "Relationship history",
    "Напряжение (0..100)": "Tension (0..100)",
    "Общий секрет (id)": "Shared secret (id)",
    "Всего глав": "Total chapters",
    "Биты (Save the Cat)": "Beats (Save the Cat)",
    "Ключ": "Key",
    "Глава": "Chapter",
    "Акты": "Acts",
    "№ акта": "Act no.",
    "Задача акта": "Act purpose",
    "Главы акта": "Act chapters",
    "POV-нити": "POV threads",
    "Персонаж (ID)": "Character (id)",
    "Голос нити": "Style anchor",
    "Арки персонажей": "Character arcs",
    "Исходная ложная вера": "Starting false belief",
    "Перелом": "Turning point",
    "Событие": "Event",
    "Финал арки": "Arc ending",
    "Новое состояние": "New state",
    "Расписание раскрытий": "Reveal schedule",
    "Секрет (ID)": "Secret (id)",
    "Раскрытие в главе": "Reveal at chapter",
    "Форшадоуинг с главы": "Foreshadow from chapter",
    "Кривая напряжения (0..1, по главе на значение)": "Tension curve (0..1, one value per chapter)",
    "Главы": "Chapters",
    "№ главы": "Chapter no.",
    "POV (ID персонажа)": "POV (character id)",
    "Драматургическая задача": "Dramatic purpose",
    "Локация (ID)": "Location (id)",
    "Целевой объём": "Word target",
    "Целевое напряжение (0..1)": "Tension target (0..1)",
    "Время суток": "Time of day",
    "Настроение": "Mood",
    "Ключевые предметы": "Key objects",
    "Персонажи в главе (ID)": "Characters present (ids)",
    "События (ID)": "Events (ids)",
    "Затронутые секреты (ID)": "Secrets touched (ids)",
    "Новых событий ожидается": "New events expected",
    "Сцены (ровно 5)": "Scenes (exactly 5)",
    "№ сцены": "Scene no.",
    "Объём сцены": "Scene word target",
    "Цепочка действий (микрособытия)": "Action chain (micro-events)",
    "Результат сцены": "Scene result",

    # ── Справка: быстрый переход по разделам ─────────────────────
    "Быстрый переход по разделам": "Quick navigation across sections",
    "Разделы": "Sections",
    "О программе": "About",
    "Настройка LLM": "LLM setup",
    "Создание проекта": "New project",
    "Сборка мира": "World building",
    "Утверждение": "Approvals",
    "Правка текста": "Text editing",
    "Корректор": "Corrector",
    "Внешняя модель": "External model",
    "Правка стадии": "Stage editing",
    "Экспорт": "Export",
    "Вопросы": "FAQ",

    # ── Справка: уточнения по стадиям и внешней модели ───────────
    "(уточняющие вопросы именно к стадии) есть у":
        "(clarifying questions for that specific stage) is available for",
    ", пока она не собрана; для остальных стадий вопросы доступны в режиме":
        " while it is unbuilt; for other stages, questions are available in",
    "«Автосбор с вопросами»": "“Auto-build with questions”",
    ". Ответы уходят в промпт генерации и приоритетнее догадок модели.":
        " Answers go into the generation prompt and take priority over the model's guesses.",
    ", а на Пайплайне — кнопку": ", or — on the Pipeline — the",
    "у последней выполненной стадии (см.":
        "button on the last completed stage (see",
    "«Правка результата стадии»": "“Stage result editing”",
    ").": ").",
    "те же кнопки есть у всех стадий Фазы 2 —":
        "the same buttons are available for all Phase 2 stages —",

    # ── Справка: раздел «Правка результата стадии» ───────────────
    "Правка результата стадии": "Stage result editing",
    "Пайплайне": "Pipeline",
    "у каждой LLM-стадии есть кнопка": "every LLM stage has a",
    "— структурная форма вместо JSON: текстовые поля, списки (по одному элементу в строке), перечисления, вложенные карточки — институции, локации, персонажи, главы со сценами. Поля id и ссылки между объектами (фракции, причины событий, «от→кому» в отношениях) — только для чтения, чтобы не сломать зависимости между стадиями.":
        "button — a structured form instead of JSON: text fields, lists (one item per line), enums, nested cards — institutions, locations, characters, chapters with scenes. Id fields and cross-object references (factions, event causes, from→to in relations) are read-only, so the dependencies between stages stay intact.",
    "Главное правило:": "The main rule:",
    "кнопка видна только у последней выполненной стадии и уходит на новую, как только следующая стадия сгенерирована.":
        "the button is visible only on the last completed stage and moves on to a new one as soon as the next stage is generated.",
    "Смысл: править можно только «хвост» сборки — тогда изменённые данные не противоречат уже сгенерированному лору, который на них опирается.":
        "The point: you can only edit the “tail” of the build — then the changed data cannot contradict the already generated lore that builds on it.",
    "Программные стадии (": "Programmatic stages (",
    ") не редактируются: если последняя выполненная — одна из них, кнопки нет нигде до перегенерации хвоста.":
        ") are not editable: if the last completed stage is one of them, the button is hidden everywhere until the tail is regenerated.",
    "Сохранение со строгой валидацией": "Saving with strict validation",
    "— правка проходит полный валидатор стадии: при ошибках ничего не записывается, список проблем показывается под формой.":
        "— the edit passes the stage's full validator: on errors nothing is written, the list of problems is shown under the form.",
    "Запись в сырой слой": "Write to the raw layer",
    "— правка попадает в": "— the edit goes into",
    "(источник истины для промптов) и в окно":
        "(the source of truth for prompts) and into the",
    "как вариант «Правка вручную» — его можно сравнить с остальными и откатить.":
        "as a “Manual edit” variant — it can be compared with the others and rolled back.",
    "Блокировка на сервере": "Server-side lock",
    "— даже если страница была открыта давно, сохранение стадии, за которой уже есть другие, вернёт ошибку: пользовательский интерфейс не сможет внести правку в обход правила.":
        "— even if the page has been open for a long time, saving a stage that already has others after it returns an error: the UI cannot work around the rule.",
    "Если нужно исправить стадию, после которой уже всё собрано — сбросьте хвост кнопкой «↺ Сбросить» на соответствующей странице и перегенерируйте.":
        "To fix a stage that already has everything built after it — reset the tail with the “↺ Reset” button on the corresponding page and regenerate.",
    "Нашёл опечатку/ошибку в собранной стадии. Как исправить?":
        "Found a typo/error in a completed stage. How do I fix it?",
    "Если это последняя выполненная стадия — кнопка":
        "If it is the last completed stage — the",
    "на Пайплайне (см.": "button on the Pipeline (see",
    "). Если после неё уже собраны другие — сбросьте хвост и перегенерируйте: правка «из середины» разошлась бы с зависимыми стадиями.":
        "). If other stages were already built after it — reset the tail and regenerate: an edit “from the middle” would diverge from the dependent stages.",
}

# ── Секции словаря подсистем. ВАЖНО: только СТАТИЧЕСКИЕ import —
# Nuitka не видит динамические __import__ и не включает такие модули
# в сборку (в установленной программе help/валидатор оставались
# русскими именно из-за этого). Отсутствие файла — норма (dev-режим).
try:
    import translations_help
    _EN.update(translations_help.STRINGS)
except ModuleNotFoundError:
    pass

# ── Шаблоны сообщений валидатора: validator.py возвращает ГОТОВЫЕ
# русские строки (значения уже подставлены), поэтому они переводятся
# сопоставлением с позиционными шаблонами ({0}, {1}, ...), а не lookup.
try:
    import translations_validator
    _VALIDATOR_TEMPLATES = dict(translations_validator.STRINGS)
except ModuleNotFoundError:
    _VALIDATOR_TEMPLATES = {}

_template_rx = None


def _match_template(text: str):
    """Сопоставить готовое сообщение с шаблоном валидатора.
    Возвращает EN-строку или None, если шаблон не найден."""
    en = _VALIDATOR_TEMPLATES.get(text)
    if en is not None:
        return en
    global _template_rx
    if _template_rx is None:
        _template_rx = []
        for ru, en in _VALIDATOR_TEMPLATES.items():
            parts = _re.split(r"\{\d+\}", ru)
            if len(parts) < 2:
                continue
            pat = _re.escape(parts[0])
            for i in range(1, len(parts)):
                pat += "(.*)" if i == len(parts) - 1 else "(.+?)"
                pat += _re.escape(parts[i])
            _template_rx.append(
                (_re.compile("^" + pat + "$", _re.S), en))
    for rx, en in _template_rx:
        m = rx.match(text)
        if m:
            try:
                return en.format(*m.groups())
            except Exception:
                return None
    return None


def current_lang() -> str:
    """Текущий язык интерфейса; 'ru', если настройка отсутствует или бита."""
    lang = db.get_setting("ui_language", "ru")
    return lang if lang in ("ru", "en") else "ru"


def translate(text: str) -> str:
    """Перевод строки UI на текущий язык (fallback — исходный русский)."""
    if current_lang() == "ru":
        return text
    en = _EN.get(text)
    if en is not None:
        return en
    # Готовые сообщения валидатора — сопоставлением с шаблоном.
    matched = _match_template(text)
    return matched if matched is not None else text


def trf(template: str, *args, **kw) -> str:
    """Перевод шаблона с подстановками: trf('глава {n}', n=1)."""
    s = translate(template)
    if args or kw:
        s = s.format(*args, **kw)
    return s


def stage_labels() -> dict:
    """Метки стадий пайплайна на языке UI."""
    import config
    return (config.STAGE_LABELS_EN if current_lang() == "en"
            else config.STAGE_LABELS)


def js_dict_json() -> str:
    """Весь EN-словарь как JSON для window.I18N (в RU-режиме — пустой)."""
    if current_lang() == "ru":
        return "{}"
    return json.dumps(_EN, ensure_ascii=False)
