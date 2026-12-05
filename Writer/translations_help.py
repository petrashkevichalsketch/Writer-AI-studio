"""EN-словарь страницы «Справка» (help.html).

Ключ — точный русский текст из шаблона (в т.ч. обрывки предложений
вокруг инлайн-тегов <b>/<code>/<a>), значение — английский фрагмент.
Подхватывается translations.py автоматически.
"""

STRINGS = {
    "Полное руководство от установки до готовой книги.":
        "The complete guide, from setup to a finished book.",

    # ── Что это такое
    "Что это такое": "What it is",
    "AI Novelist — локальный инструмент, который пишет литературное произведение целиком. Достаточно задать пять полей — приложение построит мир, персонажей, сюжет и сгенерирует главы одну за другой. Весь прогресс хранится локально в файле":
        "AI Novelist is a local tool that writes a literary work in full. You fill in five fields, and the app builds the world, the characters, the plot, and generates the chapters one by one. All progress is stored locally in",
    "Работает с любой OpenAI-совместимой моделью: локальной (Unsloth, vLLM, Ollama) или облачной (OpenAI, DeepSeek, OpenRouter, Groq и др.).":
        "Works with any OpenAI-compatible model: local (Unsloth, vLLM, Ollama) or cloud (OpenAI, DeepSeek, OpenRouter, Groq, etc.).",

    # ── Шаг 1
    "Шаг 1. Настройка LLM": "Step 1. Setting up the LLM",
    "Откройте": "Open",
    "Три поля, которые необходимо заполнить:": "Three fields to fill in:",
    "— адрес OpenAI-совместимого сервера. По умолчанию":
        "— the address of an OpenAI-compatible server. Default:",
    "Для облачных провайдеров:": "For cloud providers:",
    "Для локальных:": "For local servers:",
    "— ключ доступа. Для облачных провайдеров (OpenAI, DeepSeek, OpenRouter) обязателен. Для локальных серверов часто можно оставить пустым (Ollama, LM Studio). Однако если ваш локальный сервер (например, Unsloth Studio или vLLM с флагом":
        "— the access key. Required for cloud providers (OpenAI, DeepSeek, OpenRouter). For local servers it can often be left empty (Ollama, LM Studio). However, if your local server (e.g., Unsloth Studio or vLLM started with the",
    ") требует токен, укажите его здесь. Приложение будет передавать его в заголовке":
        ") flag requires a token, enter it here. The app will send it in the",
    "— точное имя модели, как его знает сервер. Для локальных:":
        "— the exact model name as the server knows it. For local servers:",
    "и т.п. Для облачных — то, что указано в документации провайдера.":
        "etc. For cloud providers — whatever their documentation specifies.",
    "Слов на главу": "Words per chapter",
    "и": "and",
    "— оставьте по умолчанию, если сомневаетесь.":
        "— leave at the defaults if unsure.",
    "После заполнения нажмите": "After filling in, press",
    ". Проверить связь с моделью можно кнопкой":
        ". To test the model connection, use the button",
    "на странице": "on the",
    "— она отправит тестовый запрос и покажет ответ в логе.":
        "— it sends a test request and shows the answer in the log.",

    # ── Шаг 2
    "Шаг 2. Создание проекта": "Step 2. Creating a project",
    "На": "On the",
    "главной": "home page",
    "заполните пять полей и выберите формат:": "fill in the five fields and choose a format:",
    "Тема": "Theme",
    "— о чём книга («цена бессмертия»).": "— what the book is about (\"the price of immortality\").",
    "Жанр": "Genre",
    "— тип фантастики.": "— the type of fiction.",
    "Формат": "Format",
    "— рассказ (1–3 главы), повесть (4–8), роман (15–20).":
        "— short story (1–3 chapters), novella (4–8), novel (15–20).",
    "Место и эпоха": "Setting and era",
    "— например, «Земля, 2187 год».": "— e.g., \"Earth, year 2187\".",
    "Центральный конфликт": "Central conflict",
    "— одна фраза, кто с кем и из-за чего.": "— one sentence: who against whom, and over what.",
    "Тональность": "Tone",
    "— необязательно («мрачная», «ироничная»).": "— optional (\"dark\", \"ironic\").",
    "Нажмите": "Press",
    "Построить мир": "Build the world",
    "Откроется пайплайн.": "The pipeline will open.",

    # ── Шаг 3
    "Шаг 3. Сборка мира и сюжета": "Step 3. Building the world and the plot",
    "На странице": "On the",
    "две кнопки автосбора:": "page there are two auto-build buttons:",
    "— проходит все 17 стадий Фазы 1 и Фазы 2 последовательно, без остановок на уточнения. Это быстрее, но результат — на усмотрение модели.":
        "— runs all 17 stages of Phase 1 and Phase 2 sequentially, without stopping for clarifications. Faster, but the result is up to the model.",
    "— то же самое, но": "— the same, but",
    "перед каждой стадией": "before each stage",
    "открывается wizard уточнений. Модель задаёт 3–5 вопросов о том, как развить эту стадию. Ответы уходят в промпт генерации и приоритетнее догадок модели.":
        "a clarifications wizard opens. The model asks 3–5 questions about how to develop that stage. The answers go into the generation prompt and take priority over the model's guesses.",
    "Полный автосбор занимает 30–90 минут — в зависимости от модели и от того, используются ли уточнения.":
        "A full auto-build takes 30–90 minutes — depending on the model and on whether clarifications are used.",
    "Если стадия завершится ошибкой — автосбор остановится. Исправьте ошибку и запустите автосбор заново — уже готовые стадии будут пропущены.":
        "If a stage fails, the auto-build stops. Fix the error and start the auto-build again. Completed stages will be skipped.",
    "Можно запускать стадии вручную — по одной кнопкой ▶ напротив каждой.":
        "You can also run stages manually — one at a time with the ▶ button next to each.",
    "Или нажать": "Or press",
    "у стадии, чтобы получить вопросы именно к ней, а потом запустить генерацию с ответами.":
        "on a stage to get questions for that specific stage, and then run the generation with the answers.",

    # ── Шаг 4
    "Шаг 4. Проверка и утверждение": "Step 4. Review and approval",
    "После автосбора откройте": "After the auto-build, open the",
    ". Там все слои в виде JSON и отчёт аудита целостности. Если всё устраивает — нажмите":
        ". It shows all layers as JSON and the consistency audit report. If you like what you see, press",
    "Затем": "Then",
    "— карточки и сеть отношений. Если нравится —":
        "— the cards and the relationship network. If you like them, press",
    ". Проверьте список глав и утвердите —": ". Review the chapter list and approve —",
    "Сбросить любой слой — на соответствующей странице. Кнопка":
        "Reset any layer on its own page. The button",
    "обнулит слой и все зависящие.": "clears the layer and everything downstream.",
    "↺ Сбросить с каскадом": "↺ Reset with cascade",
    "▶▶ Автосбор: мир + сюжет": "▶▶ Auto-build: world + plot",
    "❓▶▶ Автосбор с вопросами": "❓▶▶ Auto-build with questions",
    "ссылается на старые события).": "still references the old events).",

    # ── Аудит
    "Работа с аудитом целостности": "Working with the consistency audit",
    "странице Мира": "World page",
    "есть вкладка": "has a",
    "«Аудит»": "\"Audit\"",
    ". Модель-судья проверяет мир на противоречия между слоями, битые ссылки и логические дыры. Вердикт —":
        " tab. The judge model checks the world for contradictions between layers, broken references, and logical holes. The verdict is",
    "(0–2 проблемы),": "(0–2 problems),",
    "Каждую проблему можно": "Each problem can be",
    "исправить одним из двух способов": "fixed in one of two ways",
    "— модель получает одну проблему и один слой, возвращает новую версию слоя. После применения все стадии ниже по каскаду":
        "— the model receives one problem and one layer, and returns a new version of that layer. After applying, all downstream stages",
    "сбрасываются": "are reset",
    "— их придётся перегенерировать. Перед применением автоматически делается снапшот — можно откатить.":
        "— you will have to regenerate them. A snapshot is made automatically before applying — you can roll back.",
    "— открывается редактор JSON текущего слоя. Внесите правки вручную и сохраните. Downstream":
        "— opens a JSON editor for the current layer. Edit it manually and save. Downstream",
    "не сбрасывается": "is NOT reset",
    "— но это и риск: возможен рассинхрон (например,":
        "— but that is also the risk: a desync is possible (e.g.,",
    ") обновятся только при следующем": ") are updated only at the next",
    "главы.": "of a chapter.",
    "Важно:": "Important:",
    "избегайте": "avoid",
    "на слоях верхнего каскада (": "on top-cascade layers (",
    "), если мир уже развит. Сброс 16 стадий — большая потеря. Для точечных правок лучше использовать":
        ") if the world is already developed. Resetting 16 stages is a big loss. For targeted edits, prefer",
    "✏️ Ручную правку": "✏️ Manual edit",
    "Некоторые «проблемы» — намеренные (например, «запрет на код, но кто-то его обходит» — это и есть сюжет). Аудит — советник, не судья.":
        "Some \"problems\" are intentional (e.g., \"code is banned, but someone circumvents it\" — that IS the plot). The audit is an advisor, not a judge.",

    # ── Шаг 5
    "Шаг 5. Генерация глав": "Step 5. Generating chapters",
    "Главу 1": "Chapter 1",
    "и нажмите": "and press",
    ". Текст будет стримиться в центр экрана. Когда генерация завершится — нажмите":
        ". The text will stream into the center of the screen. When it finishes, press",
    "Analyze — это второй вызов модели: она читает текст и извлекает":
        "Analyze is a second model call: it reads the text and extracts the",
    "патч канона": "canon patch",
    "— что изменилось в мире после этой главы (события, состояния персонажей, раскрытые секреты).":
        "— what changed in the world after this chapter (events, character states, revealed secrets).",
    "Проверьте diff и нажмите": "Review the diff and press",
    "— патч применится, снапшот канона сохранится. Если что-то не так —":
        "— the patch is applied and a canon snapshot is saved. If something is wrong,",
    "откатит.": "rolls it back.",
    "Перед генерацией можно нажать": "Before generating you can press",
    "— модель задаст 3–5 вопросов о развитии главы. Ответы уйдут в промпт генерации. Это тот же механизм, что и у стадий пайплайна.":
        "— the model will ask 3–5 questions about the chapter's development. The answers go into the generation prompt. This is the same mechanism the pipeline stages use.",

    # ── Редактирование
    "Редактирование текста главы": "Editing the chapter text",
    "Готовый текст можно править прямо в браузере — например, поправить диалог или убрать лишний абзац.":
        "You can edit the finished text right in the browser — for example, fix a line of dialogue or remove an extra paragraph.",
    "Двойной клик": "Double-click",
    "по тексту — он станет редактируемым (появится синяя рамка вокруг).":
        "the text — it becomes editable (a blue frame appears around it).",
    "Правьте как в обычном текстовом редакторе: клавиатура, мышь,":
        "Edit as in a regular text editor: keyboard, mouse,",
    ". Правой кнопкой мыши вызывается системное контекстное меню браузера — Вставить, Копировать, Вырезать.":
        ". Right-click opens the browser's system context menu — Paste, Copy, Cut.",
    "Когда закончите — нажмите": "When done, press",
    ". Счётчик слов обновится, текст сохранится в базу.":
        ". The word counter updates and the text is saved to the database.",
    "Клик вне текста тоже выключает режим редактирования, но":
        "Clicking outside the text also exits edit mode, but",
    "не сохраняет": "does NOT save",
    ". Для сохранения используйте кнопку.": ". Save with the button.",
    "После ручной правки нажмите": "After manual edits, press",
    ", чтобы канон учёл изменения. Иначе патч будет построен по старой версии текста.":
        " so the canon accounts for the changes. Otherwise the patch will be built from the old version of the text.",

    # ── Корректор (кнопка «Редактор»)
    "Корректор — кнопка": "The line editor — the",
    "на странице главы запускает литературного редактора: модель читает текущий текст главы (написанный или вставленный) и проверяет его по чек-листу.":
        "button on the chapter page launches a line editor: the model reads the current chapter text (generated or pasted) and checks it against a checklist.",
    "Стилистика:": "Style:",
    "канцелярит и плеоназмы, тавтология, ритм предложений, естественность диалогов, «показывай, а не рассказывай».":
        "officialese and pleonasm, tautology, sentence rhythm, natural dialogue, \"show, don't tell\".",
    "Грамматика:": "Grammar:",
    "согласование в роде, числе и падеже, связь подлежащего и сказуемого в длинных фразах, необоснованная смена времён глаголов, ошибки в деепричастных оборотах.":
        "agreement in gender, number, and case, the subject–predicate connection in long sentences, unmotivated verb-tense shifts, dangling participial phrases.",
    "Результат открывается в окне с тремя вкладками:": "The result opens in a window with three tabs:",
    "— таблица «фрагмент → проблема → вариант правки»;":
        "— a table of \"fragment → problem → suggested fix\";",
    "— глава с внесёнными правками;": "— the chapter with the edits applied;",
    "— сырой ответ целиком.": "— the raw response in full.",
    "делает редактуру редактируемой — поправьте вариант прямо в окне перед записью.":
        "makes the edited text editable — tweak the version right in the window before saving it.",
    "— записать редактуру (с вашими правками) в главу как черновик;":
        "— save the edited text (with your manual edits) to the chapter as a draft;",
    "— копирует содержимое активной вкладки.": "— copies the contents of the active tab.",
    "Корректор не меняет сюжет, факты и характеры и сам текст главы не перезаписывает: замена — только по кнопке. После замены нажмите":
        "The editor never changes the plot, facts, or characters and does not overwrite the chapter text by itself: replacement happens only via the button. After replacing, press",
    ", чтобы канон учёл новый текст.": " so the canon takes the new text into account.",
    "Проверка использует ту же модель, что выбрана переключателем «Обычная/Сильная модель» на странице главы.":
        "The check uses the same model as selected by the \"Main model / Strong model\" switch on the chapter page.",

    # ── Внешняя модель
    "Альтернатива: внешняя модель": "Alternative: an external model",
    "Если локальной модели не хватает качества для прозы, но есть доступ к сильной (например, веб-версия Claude или GPT), используйте кнопки":
        "If your local model is too weak for prose but you have access to a strong one (e.g., the web version of Claude or GPT), use the",
    "— откроется готовый промпт с контекстом главы.":
        "— a ready-made prompt with the chapter context opens.",
    "Скопируйте и вставьте в чат с мощной моделью.": "Copy it and paste it into a chat with a powerful model.",
    "Получите текст главы — верните его через": "Get the chapter text — return it via",
    "— дальше как обычно.": "— then as usual.",
    "те же кнопки есть у стадий": "the same buttons exist for the stages",
    "— их можно сгенерировать во внешней модели и вернуть через":
        "— they can be generated with an external model and returned via",

    # ── Экспорт и бэкап
    "Экспорт книги": "Exporting the book",
    "Когда главы готовы, откройте": "When the chapters are ready, open the",
    "Книгу": "Book",
    "— увидите весь текст и статистику. Экспорт в":
        " page — you will see the full text and statistics. Export to",
    "— одной кнопкой.": "— one button each.",
    "Бэкап": "Backup",
    "есть кнопки": "page there are the buttons",
    "Настройках": "Settings",
    ". Первая — скачивает снапшот": ". The first one downloads a snapshot of",
    ", вторая — загружает ранее сохранённый. Перед восстановлением текущая база копируется в":
        ", the second one uploads a previously saved copy. Before restoring, the current database is copied to",
    "не копируйте": "do not copy",
    "через проводник при работающем сервере — файл окажется повреждён. Для резервных копий используйте кнопку. После восстановления нужно перезапустить uvicorn.":
        " with File Explorer while the server is running — you will get a corrupt file. Use the button for backups. After restoring, restart uvicorn.",

    # ── FAQ
    "Частые вопросы": "FAQ",
    "Сколько это стоит?": "How much does it cost?",
    "Локально — бесплатно (нужна видеокарта от 8 ГБ). Через облако — зависит от провайдера, обычно $1–5 за весь роман на хорошей модели.":
        "Locally — free (you need a GPU with 8+ GB of VRAM). Via the cloud — depends on the provider, usually $1–5 for a whole novel on a good model.",
    "Можно перегенерировать только одну главу?": "Can I regenerate just one chapter?",
    "Да. Откройте главу и нажмите": "Yes. Open the chapter and press",
    "— текст перезапишется. Старый патч можно откатить через":
        "— the text will be overwritten. The old patch can be rolled back via",
    "Что делать, если аудит нашёл проблемы?": "What if the audit finds problems?",
    "См. раздел": "See the section",
    "«Работа с аудитом целостности»": "\"Working with the consistency audit\"",
    "выше. Коротко: если правка точечная —": "above. In short: for a targeted edit —",
    ". Если проблема структурная и слой не верхний —":
        ". If the problem is structural and the layer is not a top one —",
    ". Намеренные противоречия — оставить.": ". Intentional contradictions — leave them.",
    "Как переключиться на другую модель?": "How do I switch to a different model?",
    ". Все стадии берут модель из настроек в момент запуска. Можно вести мир на одной модели, а главы генерировать на другой.":
        ". All stages take the model from the settings at launch time. You can build the world on one model and generate chapters on another.",
    "Модель не возвращает валидный JSON. Что делать?":
        "The model does not return valid JSON. What do I do?",
    "Мелкие модели часто «срываются» на длинных структурированных ответах. Попробуйте: 1) перезапустить стадию — иногда проходит со второй попытки; 2) переключиться на более крупную модель; 3) уменьшить объём работы, разбив её на подзадачи через ❓ уточнения.":
        "Small models often break down on long structured answers. Try: 1) re-running the stage — it sometimes works on the second attempt; 2) switching to a larger model; 3) reducing the amount of work by splitting it into subtasks via ❓ clarifications.",
    "Что показывает панель размышлений модели?":
        "What does the model thinking panel show?",
    "Reasoning-модели (DeepSeek-R1, Qwen с thinking и подобные) сначала рассуждают, потом пишут. Размышления видны на странице главы: моноширинный поток без рамки, затухающий к краям. Когда модель переходит к прозе, панель сворачивается в кнопку":
        "Reasoning models (DeepSeek-R1, Qwen with thinking, and the like) reason first and write afterwards. The thinking is visible on the chapter page: a monospaced stream without a frame, fading out at the edges. When the model switches to prose, the panel collapses into a button",
    "Размышления": "Thinking",
    " — клик разворачивает полный текст мыслей. Приложение читает и поле":
        " — clicking it expands the full train of thought. The app reads both the",
    ", и инлайновые": " field and inline",
    ". Отключить рассуждения можно в настройках":
        ". You can disable reasoning in the settings",
    ") — или использовать не-reasoning модель для генерации глав.":
        ") — or use a non-reasoning model for chapter generation.",

    # ── Кнопка 🤖 и варианты стадии
    "Кнопка 🤖: стадию пишет сильная модель":
        "The 🤖 button: the strong model writes the stage",
    ": стадию пишет сильная модель": ": the strong model writes the stage",
    "Каждый способ сборки стадии оставляет свой вариант: «Локальная модель» (кнопка":
        "Each way of building a stage leaves its own variant: 'Local model' (the",
    "), «Сильная модель» (": ", 'Strong model' (the",
    "), «Вставка вручную» (": ", 'Manual paste' (the",
    "). В окне вариантов можно:": "). In the variants window you can:",
    "Пока собирается план (кнопки": "While the outline is being built (the",
    "), над логом работает тот же «голографический экран», что и при написании глав: фаза («пакет 2/4 · главы 6–10»), прогресс-бар по главам, счётчик символов и хвост размышлений модели, если модель их отдаёт (Qwen, облачные reasoning-модели). Если модель думает молча (Gemma и др.) — экран показывает фазы и объём, а мыслей просто не появляется.":
        "), the same 'holographic screen' as in chapter writing runs above the log: the phase ('batch 2/4 · chapters 6–10'), a per-chapter progress bar, a character counter, and the tail of the model's reasoning when the model emits it (Qwen, cloud reasoning models). If the model thinks silently (Gemma etc.), the screen shows phases and volume — there are simply no thoughts to show.",
    "Если в": "If the",
    "Настройках": "Settings",
    "заполнен раздел": "section",
    "«Провайдер»": "'Provider'",
    "«Проверить сильную модель»": "'Test the strong model'",
    "🗂 Варианты стадии": "🗂 Stage variants",
    "«Сильная модель (облако)»": "'Strong model (cloud)'",
    "(base_url, token, имя модели — любой OpenAI-совместимый API), у стадий":
        "(base_url, token, model name — any OpenAI-compatible API) is filled in, the stages",
    "появляется кнопка": "get the",
    "Она сама отправляет промпт стадии в облачную модель, валидирует ответ и сохраняет его как вариант «Сильная модель» — без копирования через чат.":
        "button. It sends the stage's prompt to the cloud model itself, validates the response, and saves it as a 'Strong model' variant — no copying through a chat.",
    "Ответ стримится в лог пайплайна; при ошибках валидации делается одна повторная попытка со списком ошибок.":
        "The response streams into the pipeline log; on validation errors one retry is made with the error list.",
    "Результат НЕ заменяет активный слой — он ждёт в":
        "The result does NOT replace the active layer — it waits in",
    "«Варианты стадии»": "'Stage variants'",
    "Кнопка": "The",
    "в настройках проверяет токен и связь до запуска.":
        "button in Settings checks the token and connection before a run.",
    "Каждый способ сборки стадии оставляет свой вариант: «Локальная модель» (кнопка ▶), «Сильная модель» (🤖), «Вставка вручную» (📥). В окне вариантов можно:":
        "Each way of building a stage leaves its own variant: 'Local model' (the ▶ button), 'Strong model' (🤖), 'Manual paste' (📥). In the variants window you can:",
    "структурный дифф с текущим слоем: число глав, POV, локации, tension_target, объёмы и сцены каждой главы + свежая валидация варианта против текущей библии (id-шники могли измениться).":
        "A structural diff against the current layer: chapter count, POVs, locations, tension_target, lengths, and each chapter's scenes, plus a fresh validation of the variant against the current bible (ids may have changed).",
    "заменить активный слой вариантом (с повторной валидацией). Стадии, собранные после, могут потребовать пересборки.":
        "Replace the active layer with the variant (re-validated first). Stages built after it may need rebuilding.",
    "Локальная модель и большие романы": "The local model and long novels",
    "План глав нового формата (5 объектов-сцен на главу) для романа в 15–20 глав — это большой JSON. Настройка":
        "A chapter outline in the new format (5 scene objects per chapter) for a 15–20-chapter novel is a large JSON. The",
    "Адрес можно не вводить вручную: у обоих профилей есть селектор":
        "You don't have to type the address by hand: both profiles have a",
    "(Anthropic, OpenAI, OpenRouter, DeepSeek, Groq, Gemini, z.ai, Kimi, xAI, aiai.by) — выбор подставляет base_url. Кнопка":
        "selector (Anthropic, OpenAI, OpenRouter, DeepSeek, Groq, Gemini, z.ai, Kimi, xAI, aiai.by) — picking one fills in the base_url. The",
    "подтягивает живой список моделей прямо с сайта провайдера (по текущим значениям base_url и токена из формы) — начните вводить имя и выберите из подсказок; ручной ввод при этом остаётся доступен.":
        "button pulls the live model list straight from the provider's site (using the current base_url and token from the form) — start typing a name and pick from the suggestions; manual entry remains available.",
    "«Пакетная генерация (глав в пакете)»": "'Batched generation (chapters per batch)'",
    "делит работу: пусто — авто (романы ≥10 глав собираются пакетами по 5 глав), 0 — одним вызовом, 3–10 — размер пакета. Пакет проверяется сразу, ошибки уходят модели на исправление до перехода к следующему; в конце весь план проходит полную валидацию.":
        "setting splits the work: empty — auto (novels of ≥10 chapters are built in batches of 5), 0 — a single call, 3–10 — the batch size. Each batch is validated immediately and errors are fed back to the model before the next batch; the merged plan then passes full validation.",
    "Живой экран стадии": "Live stage screen",
    "Пока собирается план (кнопки ▶ и 🤖), над логом работает тот же «голографический экран», что и при написании глав: фаза («пакет 2/4 · главы 6–10»), прогресс-бар по главам, счётчик символов и хвост размышлений модели, если модель их отдаёт (Qwen, облачные reasoning-модели). Если модель думает молча (Gemma и др.) — экран показывает фазы и объём, а мыслей просто не появляется.":
        "While the outline is being built (▶ and 🤖 buttons), the same 'holographic screen' as in chapter writing runs above the log: the phase ('batch 2/4 · chapters 6–10'), a per-chapter progress bar, a character counter, and the tail of the model's reasoning when the model emits it (Qwen, cloud reasoning models). If the model thinks silently (Gemma etc.), the screen shows phases and volume — there are simply no thoughts to show.",

    # ── Шаг 2. Создание проекта (обновлённые поля и новые графы)
    "заполните поля и выберите формат:":
        "fill in the fields and pick a format:",
    "1. Тема": "1. Theme",
    "2. Жанр / Категория": "2. Genre / Category",
    "— жанр книги: фантастика, детектив, драма, исторический роман и др. В RPG-режиме жанр меняет смысл — он описывает игровой мир или Систему (см.":
        "— the book's genre: SF, detective, drama, historical fiction, etc. In RPG mode the genre changes meaning — it describes the game world or the System (see",
    "«Режимы: RPG и историческая»": "'Modes: RPG and historical'",
    "3. Место и эпоха (основная локация книги)":
        "3. Setting and era (the book's primary location)",
    "— где разворачивается главная история: «Лондон, 1888 год», «Аргентум Онлайн — фэнтезийный мир» (для ЛитРПГ), «Царицын, 1890 год» (для исторической прозы).":
        "— where the main story unfolds: 'London, 1888', 'Argentum Online — a fantasy world' (for LitRPG), 'Tsaritsyn, 1890' (for historical prose).",
    "3б. Начальная локация (откуда герой)":
        "3b. Starting location (where the hero comes from)",
    "— необязательно. Заполняйте, когда герой начинает в другом месте или времени: для ЛитРПГ — реальный мир, где он живёт («Современная Москва»), для попаданца — откуда перенёсся («Москва, 2024»). Для обычных книг оставьте пустым.":
        "— optional. Fill it in when the hero starts in another place or time: for LitRPG — the real world they live in ('modern Moscow'), for a displaced hero — where they came from ('Moscow, 2024'). Leave empty for ordinary books.",
    "6. Язык книги": "6. Book language",
    "— русский или английский.": "— Russian or English.",
    "7. Жанровый режим (модификатор)": "7. Genre mode (modifier)",
    "— Обычный / ЛитРПГ / РеалРПГ / Бояръ-анимэ. Заменяет промпты всех стадий на жанровые: в ЛитРПГ и РеалРПГ — прокачка с ценой, лестница врагов, кривые силы и угрозы; в Бояръ-анимэ — рост по ступеням дара и статуса, лестница эскалации и узлы давления. Фиксируется при создании проекта. Подробно —":
        "— Standard / LitRPG / RealRPG / Boyar Anime. Replaces every stage's prompts with genre ones: in LitRPG and RealRPG — paid progression, the enemy ladder, power and threat curves; in Boyar Anime — growth through the steps of the gift and of status, the escalation ladder and pressure nodes. Fixed at project creation. Details —",
    "Реальные события и лица из справки входят в книгу":
        "Real events and people from the reference enter the book",
    "— хроника становится историей мира; князь, воевода или купец из справки становятся персонажами со своими настоящими должностями и деяниями, а события из справки могут стать вехами сюжета (catalyst, midpoint, all_is_lost). Герой-попаданец остаётся вымышленным; реальным лицам не приписываются вымышленные ключевые поступки сверх источника, а их реальные деяния не сдвигаются во времени.":
        "— the chronicle becomes the world's history; a prince, a voivode or a merchant from the reference becomes a character with their real offices and deeds, and events from the reference may become plot milestones (catalyst, midpoint, all_is_lost). A displaced hero stays fictional; no invented key actions are attributed to real people beyond the source, and their real deeds are not shifted in time.",
    "Справка — посевной материал, а не замена пайплайна:":
        "The reference is seed material, not a replacement for the pipeline:",
    "персонажей и сюжет строит пайплайн на основе справки и библии, а вы утверждаете результат (Approve #2–#3).":
        "the pipeline builds the characters and the plot from the reference and the bible, and you approve the result (Approve #2–#3).",
    "— между книгами она не переезжает.":
        "— it does not travel between books.",
    "в разделе режимов": "in the modes section",
    "в разделе базы знаний": "in the knowledge base section",
    "— необязательная справка: вставьте текст о мире или эпохе — факты будут приоритетнее догадок модели, а реальные события и лица войдут в лор и сюжет. Подробно —":
        "— an optional reference: paste text about the world or era — facts from it take priority over the model's guesses, and real events and people enter the lore and the plot. Details —",
    "«Режимы: жанровые и историческая»": "“Modes: genre and historical”",
    "База знаний мира": "World knowledge base",
    "5. Тональность": "5. Tone",
    "— необязательная справка: вставьте текст о мире или эпохе, и факты из него будут приоритетнее догадок модели. Подробно —":
        "— an optional reference: paste text about the world or era, and facts from it take priority over the model's guesses. Details —",
    "— мир эпохи из «Места и эпохи» собирается из реальной истории, а не выдумывается. Жанр книги остаётся жанром (детектив, драма). Подробно —":
        "— the era world from 'Setting and era' is assembled from real history, not invented. The book's genre stays a genre (detective, drama). Details —",
    "9. База знаний мира/эпохи": "9. World/era knowledge base",
    "— необязательная справка: вставьте текст о мире или эпохе, выдержки из краеведческой книги, справочника, вики по готовой вселенной — и сохраните. Лимит — 60000 знаков.":
        "— an optional reference: paste text about the world or era — excerpts from a local-history book, a reference, a wiki for an existing universe — and save. Limit: 60000 characters.",

    # ── Режимы книги: RPG и историческая проза
    "Режимы книги: жанровые и историческая проза":
        "Book modes: genre and historical prose",
    "Два модификатора на главной странице меняют то, как строится мир. Режим фиксируется при создании проекта и не комбинируются: при выбранном жанровом режиме (ЛитРПГ, РеалРПГ, Бояръ-анимэ) действует он.":
        "Two modifiers on the start page change how the world is built. A mode is fixed at project creation and the modes do not combine: if a genre mode is selected (LitRPG, RealRPG, Boyar Anime), it takes precedence.",
    "Режим RPG: ЛитРПГ и РеалРПГ": "RPG mode: LitRPG and RealRPG",
    "ЛитРПГ — двухслойный мир.": "LitRPG — a two-layer world.",
    "Слой «реальность» берётся из поля «Начальная локация» (где живёт герой), слой «игры» — из поля «Место и эпоха», а «Жанр» описывает игровой мир (например, «фэнтези» — магия, расы, данжи). В географии у каждой локации появляется пометка layer: reality|game; между слоями возможны переходы (например, клуб капсул → стартовая зона).":
        "The 'reality' layer comes from 'Starting location' (where the hero lives), the 'game' layer from 'Setting and era', and 'Genre' describes the game world (e.g., 'fantasy' — magic, races, dungeons). In geography each location gets a layer: reality|game tag; transitions between layers are possible (e.g., a capsule club → the starting zone).",
    "РеалРПГ — один слой.": "RealRPG — a single layer.",
    "Система (уровни, навыки, квесты) приходит в обычный мир из «Места и эпохи»; респавна нет, гринд отнимает время у работы, семьи и сна.":
        "The System (levels, skills, quests) arrives in the ordinary world from 'Setting and era'; there is no respawn, and grinding eats into work, family and sleep.",
    "Все мировые стадии, структура, план глав и генерация сцен работают по жанровым промптам: закон прогрессии («ничего бесплатно»), правило трёх касаний (навык получен → применён с ошибкой → решает), лестница врагов, непрерывность состояния механики, системные сообщения одной формы.":
        "All world-building stages, the structure, the chapter outline and scene generation run on genre prompts: the law of progression ('nothing for free'), the rule of three touches (skill gained → applied with a cost → decisive), the enemy ladder, continuous state of the mechanics, and system messages in one fixed form.",
    "Главу можно писать как одним вызовом, так и по-сценно — оба пути используют жанровые промпты.":
        "A chapter can be written in a single call or scene by scene — both paths use the genre prompts.",
    "Режим «Бояръ-анимэ»": "Mode “Boyar Anime”",
    "Каркас сюжета: «Спасти кота» и «Путешествие героя»": "Plot framework: “Save the Cat” and “Hero's Journey”",
    "Переключатель вверху первой страницы задаёт каркас, по которому строится структура сюжета и план глав. «Спасти кота» — 15 битов, обычный каркас программы. «Путешествие героя» — 12 стадий пути героя: обычный мир, зов, отказ, наставник, порог, испытания, главное испытание, награда, дорога назад, возрождение, возвращение.":
        "The switch at the top of the first page sets the framework used to build the plot structure and the chapter outline. “Save the Cat” is 15 beats, the program's standard framework. “Hero's Journey” is 12 stages of the hero's path: ordinary world, call, refusal, mentor, threshold, tests, ordeal, reward, road back, resurrection, return.",
    "Действует только при жанровом режиме «Обычный» (с исторической прозой сочетается). Выбор фиксируется при создании проекта.":
        "It works only with the “Normal” genre mode (it combines with historical prose). The choice is fixed at project creation.",
    "В структуре сюжет записан стадиями; технические биты программа достраивает сама, чтобы план и главы строились как раньше. На экране структуры отображаются они.":
        "In the structure the plot is recorded as stages; the program derives the technical beats itself, so the outline and chapters are built as before. The structure screen shows those beats.",
    "Что это.": "What it is.",
    "Русская адаптация уся: путь воина в мире боярских родов. Герой растёт по ступеням дара и статуса, и каждая ступень оплачивается временем, телом и долгом роду.":
        "A Russian adaptation of wuxia: a warrior's path in a world of boyar clans. The hero grows through the steps of the gift and of status, and every step is paid for with time, the body, and a debt to the clan.",
    "Мир.": "The world.",
    "Рода и дома (честь, данное слово, закон рода, который ограничивает прямую силу), разломы и карантинные зоны, экзамены, смотрины и турниры, теневые фракции. Все мировые стадии, структура, план глав и писатели работают по жанровым промптам.":
        "Clans and houses (honor, a given word, clan law that limits direct force), rifts and quarantine zones, exams, bride-shows and tournaments, shadow factions. All world-building stages, the structure, the chapter outline and the writers run on genre prompts.",
    "Два каркаса напряжения.": "Two tension frameworks.",
    "«Лестница эскалации»: каждый шаг вверх поднимает ставки и сужает манёвр героя. «Узел давления»: три-четыре стороны с разными целями там, где нельзя решить силой. Модель выбирает каркас для каждой главы и помечает его в плане (поле frame).":
        "The “escalation ladder”: every step up raises the stakes and narrows the hero's room to maneuver. The “pressure node”: three or four sides with different goals where force cannot decide. The model picks a framework for each chapter and marks it in the plan (the frame field).",
    "Поля плана.": "Plan fields.",
    "У главы появляются цена успеха и внешнее давление, у сцены — стороны с интересами, внутреннее трение и то, что открывает победа. Поля необязательные и ничем не проверяются: валидатор план из-за них не блокирует.":
        "A chapter gains the cost of success and external pressure; a scene gains the sides with their interests, the inner friction, and what the victory opens up. The fields are optional and unchecked: the validator never blocks a plan because of them.",
    "«Жанр» остаётся жанром книги (приключения, детектив, драма) — тип сюжетной линии поверх жанрового каркаса. С «Исторической прозой» режим не сочетается: жанровые промпты сильнее.":
        "“Genre” stays the book's genre (adventure, detective, drama) — the type of plot line over the genre framework. The mode does not combine with “Historical prose”: genre prompts take precedence.",
    "Режим исторической прозы": "Historical prose mode",
    "Мир эпохи из «Места и эпохи» (например, «Царицын, 1890 год») строится из":
        "The era world from 'Setting and era' (e.g., 'Tsaritsyn, 1890') is built from",
    "реальной истории": "real history",
    "— хроника, институции, валюта, быт, нравы — а не выдумывается. Жанр книги задаёт сюжетную линию поверх эпохи: детектив в 1890-м остаётся детективом.":
        "— the chronicle, institutions, currency, everyday life, mores — and is not invented. The book's genre lays a plot line over the era: a detective in 1890 stays a detective.",
    "Попаданец:": "A displaced hero (popadanets):",
    "заполните «Начальную локацию» («Москва, 2024») — герой станет пришельцем из другого времени, а стартовый мир войдёт в географию книги с пометкой layer: start: главы-пролог ставятся в него, после переноса — в локации эпохи (layer: era). Это работает и вне исторического режима: попаданец в выдуманный мир (фэнтези, фантастика) — тот же слой start в географии. Знание будущего — свойство персонажа, а не факт мира: оно не меняет хронику и ограничено тем, что человек его происхождения мог бы знать. Аудитор дополнительно проверяет анахронизмы и границы знания героя.":
        "fill in 'Starting location' ('Moscow, 2024') — the hero becomes a stranger from another time, and the starting world enters the book's geography tagged layer: start: prologue chapters are placed there, and after the transfer — in the era's locations (layer: era). This works outside historical mode too: a displaced hero into a fictional world (fantasy, SF) gets the same start layer in geography. Their knowledge of the future is a character trait, not a fact of the world: it does not change the chronicle and is limited to what a person of their background could know. The auditor additionally checks for anachronisms and the limits of the hero's knowledge.",
    "Реальная хроника неприкосновенна: тайны и конфликты раскрываются в закулисье эпохи, а не через «на самом деле историю писали марсиане». Допускается максимум две вымышленные микролокации героя (помечаются в справочнике локаций).":
        "The real chronicle is untouchable: secrets and conflicts unfold in the era's back rooms, not through 'actually aliens wrote history'. At most two fictional micro-locations of the hero are allowed (they are marked in the locations reference).",
    "Честное ограничение: знание модели о периоде неравномерно, точные цены и даты она может галлюцинировать. Подстрахуйтесь «Базой знаний мира» (ниже) и ручной проверкой мира на Approve #1.":
        "An honest limitation: the model's knowledge of a period is uneven, and it may hallucinate exact prices and dates. Protect yourself with the 'World knowledge base' (below) and a manual review of the world at Approve #1.",

    # ── База знаний мира/эпохи (справка)
    "База знаний мира/эпохи (справка)":
        "World/era knowledge base (reference)",
    "«Открыть справочник»": "'Open the reference'",
    "на главной странице (поле 9) открывает окно: вставьте текст о мире или эпохе — выдержки из краеведческой книги, справочника, вики по готовой вселенной — и сохраните. Лимит — 60000 знаков.":
        "button on the start page (field 9) opens a window: paste text about the world or era — excerpts from a local-history book, a reference, a wiki for an existing universe — and save. Limit: 60000 characters.",
    "Справка работает во всех режимах: в обычном это канон вымышленного мира, в ЛитРПГ / РеалРПГ — лор игры, Системы и реальности героя, в исторической прозе — справка о реальной эпохе, в Бояръ-анимэ — рода, дар и его ступени, закон рода, разломы.":
        "The reference works in every mode: in Standard mode it is the canon of a fictional world; in LitRPG / RealRPG it is the lore of the game, the System and the hero's reality; in historical prose it is a reference about the real era; in Boyar Anime it is the clans, the gift and its steps, clan law, and the rifts.",
    "Что происходит со справкой:": "What happens to the reference:",
    "Она целиком передаётся модели на": "It is passed to the model in full on",
    "всех мировых стадиях": "all world-building stages",
    "(ядро мира, правила, хроника, институции, география, экономика, общество, культура, конфликты, тайны) и у":
        "(world core, rules, chronicle, institutions, geography, economy, society, culture, conflicts, secrets) and at the",
    "аудитора целостности": "integrity auditor",
    "— он сверяет мир со справкой.": "— it checks the world against the reference.",
    "Факты справки приоритетнее догадок модели":
        "Facts from the reference take priority over the model's guesses",
    "— цены, названия, расстояния и даты берутся из неё, а не из общей памяти модели. Это главный способ удержать историческую прозу от анахронизмов.":
        "— prices, names, distances and dates are taken from it, not from the model's general memory. This is the main way to keep historical prose free of anachronisms.",
    "Сюжет и персонажей из справки модель":
        "The model does not take plot or characters from the reference",
    "не берёт": "at all",
    "— это знания о мире; героев, события романа и тайны строит пайплайн.":
        "— it is world knowledge only; the pipeline builds the heroes, the events of the novel and the secrets.",
    "Справка переживает пересоздание проекта:": "The reference survives project re-creation:",
    "стирается только кнопкой «Очистить» в окне справочника": "it is wiped only by the Clear button in the reference dialog",
    "— между книгами она не переезжает. Сюжетные стадии (структура, план, главы) её не получают: там работает уже построенная библия.":
        "— it does not travel between books. The plot stages (structure, outline, chapters) never see it: there the already-built bible is at work.",
    "Что вставлять: хроника периода, институции и должности, валюта и цены, транспорт и связь, названия улиц и районов, быт и нравы, а также реальные лица и события, которые должны быть в книге (князь, дружина, битвы). Чего не вставлять: «на самом деле всё было иначе» — факты мира только.":
        "What to paste: the period's chronicle, institutions and offices, currency and prices, transport and communication, street and district names, everyday life and mores, as well as real people and events that should appear in the book (a prince, a retinue, battles). What not to paste: 'actually it all happened differently' — world facts only.",

    # ── Параметры моделей и кэш Anthropic (#h-genparams)
    "Параметры и кэш": "Parameters and cache",
    "Параметры моделей и кэш Anthropic": "Model parameters and the Anthropic cache",
    "Три переключателя живут в": "Three switches live in",
    "— внизу карточек моделей. Вместо температуры они управляют «характером» генерации.":
        "— at the bottom of the model cards. Instead of temperature they shape the «character» of generation.",
    "— уровень размышлений для обычной модели. Работает, когда в Model name указана модель Gemini 4 (Argon, Carbon, Hydrogen, Neon): low — короче и дешевле, high — глубже, xhigh — только Hydrogen/Neon. medium — значение по умолчанию, параметр не отправляется.":
        "— the thinking depth for the main model. Applies when the Model name is a Gemini 4 model (Argon, Carbon, Hydrogen, Neon): low — shorter and cheaper, high — deeper, xhigh — Hydrogen/Neon only. medium is the default; the parameter is not sent.",
    "— то же для сильной модели: работает, когда в Strong model name указан Opus. Уровни low/medium/high/xhigh/max; medium — по умолчанию, параметр не отправляется.":
        "— the same for the strong model: applies when the Strong model name is an Opus. Levels low/medium/high/xhigh/max; medium is the default; the parameter is not sent.",
    "— для по-сценной генерации глав на моделях Claude. Системный промпт, лор и библия персонажей почти не меняются от сцены к сцене: они помечаются cache_control, первая сцена записывает их в кэш, а все следующие сцены главы читают со скидкой — итоговая цена главы падает в несколько раз. В биллинге провайдера это видно как «из них кэш N». Кэш живёт 5 минут: пауза между сценами дольше — и кэш просто пересоберётся на следующей сцене. Попадания пишутся в":
        "— for scene-by-scene chapter generation on Claude models. The system prompt, the lore and the character bible barely change from scene to scene: they get a cache_control mark, the first scene writes them into the cache, and every following scene of the chapter reads them at a discount — the chapter's total price drops several-fold. In the provider's billing this shows as «of which cached N». The cache lives 5 minutes: a longer pause between scenes simply makes it rebuild on the next scene. Hits are logged to",
    "строками «prompt cache». Переключатель включён по умолчанию.":
        "via «prompt cache» lines. The toggle is on by default.",
    "Если генерация оборвалась на лимите размышлений провайдера (ошибка «JSON оборван»), приложение само повторит стадию с заниженным уровнем размышлений.":
        "If generation stops at the provider's thinking limit (the «JSON truncated» error), the app retries the stage on its own with a lower thinking level.",

    # ── Правка стадии: выгрузка chapter_outline (#h-stage-edit)
    "Скачать .txt / Скачать JSON": "Download .txt / Download JSON",
    "— только у": "— only for",
    ": выгружают весь активный план глав в файл (читаемый текст или точный JSON) — для подробного анализа внешней моделью; файл попадает в «Загрузки». Кнопки видны в окне правки, когда открыта именно эта стадия.":
        ": they export the whole active chapter outline to a file (readable text or exact JSON) — for detailed analysis by an external model; the file lands in Downloads. The buttons appear in the edit dialog when that exact stage is open.",

    # ── FAQ (новые вопросы)
    "Как писать историческую прозу или попаданца?":
        "How do I write historical prose or a displaced-hero story?",
    "Выберите «8. Историческая проза — позиция 2», а в «Месте и эпохе» укажите реальное место и период («Царицын, 1890 год»). Жанр книги остаётся обычным — детектив, драма. Мир эпохи модель собирает из реальной истории, а не выдумывает. Для попаданца заполните «Начальную локацию» («Москва, 2024») — знание будущего станет свойством героя, но не фактом мира. Подробно —":
        "Select '8. Historical prose — position 2' and put a real place and period into 'Setting and era' ('Tsaritsyn, 1890'). The book's genre stays ordinary — a detective, a drama. The model assembles the era world from real history instead of inventing it. For a displaced hero fill in 'Starting location' ('Moscow, 2024') — knowledge of the future becomes a trait of the hero, not a fact of the world. Details —",
    "Модель путает цены, даты и названия эпохи. Что делать?":
        "The model mixes up period prices, dates and names. What can I do?",
    "Заполните «Базу знаний мира/эпохи» на главной: вставьте справку о периоде (краеведение, справочник, вики) — факты из неё будут приоритетнее догадок модели на всех мировых стадиях, а аудитор будет сверять мир со справкой. Это работает в любом режиме, не только историческом. См.":
        "Fill in the 'World/era knowledge base' on the start page: paste a reference for the period (local history, a reference book, a wiki) — facts from it take priority over the model's guesses on all world-building stages, and the auditor checks the world against it. This works in any mode, not only historical. See",
    "«База знаний мира»": "'World knowledge base'",
    "Пишу ЛитРПГ: где указать мир игры и реальный город героя?":
        "I'm writing LitRPG: where do I put the game world and the hero's real city?",
    "«Место и эпоха» — основная локация книги, то есть мир игры («Аргентум Онлайн — фэнтезийный мир»); «Начальная локация» — реальный мир героя («Современная Москва»); «Жанр» — жанр игрового мира (например, «фэнтези»). География построится с пометками layer: reality|game и переходами между слоями. См.":
        "'Setting and era' is the book's primary location — the game world ('Argentum Online — a fantasy world'); 'Starting location' is the hero's real world ('modern Moscow'); 'Genre' is the genre of the game world (e.g., 'fantasy'). Geography will be built with layer: reality|game tags and transitions between the layers. See",
}
