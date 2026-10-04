"""Export Kis-Kis presentation schemes as a Canva-importable PPTX."""

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

OUT = r"C:\Users\Konstantin\Desktop\kis-kis-schemes-for-canva.pptx"

BG = RGBColor(0xF6, 0xF4, 0xF0)
INK = RGBColor(0x1C, 0x1B, 0x18)
MUTED = RGBColor(0x5C, 0x59, 0x52)
LINE = RGBColor(0xD5, 0xD0, 0xC7)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
ACCENT = RGBColor(0x1F, 0x6B, 0x5A)
ACCENT_SOFT = RGBColor(0xE4, 0xF1, 0xEC)
CARD = RGBColor(0xFF, 0xFF, 0xFF)
PILL = RGBColor(0x2A, 0x28, 0x24)


def set_run(run, text, size=12, bold=False, color=INK, font="Segoe UI"):
    run.text = text
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = color
    run.font.name = font


def textbox(slide, l, t, w, h, lines, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP):
    """lines: list of (text, size, bold, color)"""
    box = slide.shapes.add_textbox(Inches(l), Inches(t), Inches(w), Inches(h))
    tf = box.text_frame
    tf.word_wrap = True
    tf.auto_size = None
    try:
        tf._txBody.bodyPr.set("anchor", {MSO_ANCHOR.TOP: "t", MSO_ANCHOR.MIDDLE: "ctr", MSO_ANCHOR.BOTTOM: "b"}[anchor])
    except Exception:
        pass
    first = True
    for item in lines:
        text, size, bold, color = item[:4]
        extra_align = item[4] if len(item) > 4 else align
        p = tf.paragraphs[0] if first else tf.add_paragraph()
        first = False
        p.alignment = extra_align
        p.space_after = Pt(2)
        run = p.add_run()
        set_run(run, text, size, bold, color)
    return box


def shape(slide, l, t, w, h, fill, line=None, rounded=True):
    kind = MSO_SHAPE.ROUNDED_RECTANGLE if rounded else MSO_SHAPE.RECTANGLE
    s = slide.shapes.add_shape(kind, Inches(l), Inches(t), Inches(w), Inches(h))
    s.fill.solid()
    s.fill.fore_color.rgb = fill
    if line is None:
        s.line.fill.background()
    else:
        s.line.color.rgb = line
        s.line.width = Pt(1)
    if rounded:
        try:
            s.adjustments[0] = 0.12
        except Exception:
            pass
    s.shadow.inherit = False
    return s


def box_label(slide, l, t, w, h, title, subtitle="", accent=False):
    fill = ACCENT_SOFT if accent else WHITE
    border = ACCENT if accent else LINE
    s = shape(slide, l, t, w, h, fill, border)
    textbox(
        slide,
        l + 0.08,
        t + 0.08,
        w - 0.16,
        h - 0.12,
        [
            (title, 11, True, INK),
            (subtitle, 9, False, MUTED),
        ],
        align=PP_ALIGN.CENTER,
        anchor=MSO_ANCHOR.MIDDLE,
    )
    return s


def pill(slide, l, t, w, text, active=True):
    fill = ACCENT if active else WHITE
    border = ACCENT if active else LINE
    color = WHITE if active else INK
    shape(slide, l, t, w, 0.32, fill, border)
    textbox(slide, l, t + 0.02, w, 0.28, [(text, 9, True, color)], align=PP_ALIGN.CENTER)


def step(slide, l, t, w, n, title, detail, accent=False):
    fill = ACCENT if accent else PILL
    shape(slide, l, t, 0.28, 0.28, fill)
    textbox(slide, l, t + 0.01, 0.28, 0.26, [(str(n), 10, True, WHITE)], align=PP_ALIGN.CENTER)
    textbox(
        slide,
        l + 0.38,
        t - 0.02,
        w - 0.38,
        0.85,
        [(title, 12, True, INK), (detail, 10, False, MUTED)],
    )


def new_slide(prs, title, subtitle=""):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    bg = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, prs.slide_height)
    bg.fill.solid()
    bg.fill.fore_color.rgb = BG
    bg.line.fill.background()
    textbox(slide, 0.45, 0.22, 10.5, 0.42, [(title, 26, True, INK)])
    if subtitle:
        textbox(slide, 0.45, 0.62, 12.3, 0.42, [(subtitle, 13, False, MUTED)])
    shape(slide, 0.45, 1.08, 12.4, 0.015, ACCENT, rounded=False)
    return slide


def build():
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)

    # 1. Title
    s = prs.slides.add_slide(prs.slide_layouts[6])
    bg = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, prs.slide_height)
    bg.fill.solid()
    bg.fill.fore_color.rgb = BG
    bg.line.fill.background()
    shape(s, 0, 0, 0.18, 7.5, ACCENT, rounded=False)
    textbox(s, 0.7, 2.1, 12, 0.4, [("KIS-KIS", 14, True, ACCENT)])
    textbox(s, 0.7, 2.5, 12, 0.9, [("Актуальные схемы продукта", 36, True, INK)])
    textbox(
        s,
        0.7,
        3.45,
        11,
        1.1,
        [
            (
                "Архитектура, база данных, пайплайн сообщения, задания и сценарий семьи.",
                16,
                False,
                MUTED,
            ),
            (
                "Формат PPTX — загружается в Canva через «Загрузить» / Import file.",
                14,
                False,
                MUTED,
            ),
        ],
    )
    pill(s, 0.7, 5.1, 1.7, "5 схем", True)
    pill(s, 2.55, 5.1, 2.1, "актуальный код", False)
    pill(s, 4.8, 5.1, 2.4, "для Canva", False)

    # 2. Architecture
    s = new_slide(prs, "1. Архитектура Kis-Kis", "Flutter, FastAPI, PostgreSQL и GigaChat. Безопасность и стиль обучения настраиваются отдельно.")

    y = 1.3
    box_label(s, 3.7, y, 2.6, 0.72, "Родитель", "Firebase ID Token")
    box_label(s, 7.0, y, 2.6, 0.72, "Ребёнок", "Child JWT + token_version")
    textbox(s, 5.7, 2.02, 2, 0.28, [("HTTPS / SSE", 10, False, MUTED)], align=PP_ALIGN.CENTER)
    box_label(s, 3.7, 2.28, 5.9, 0.78, "Flutter Web / Mobile", "Riverpod · GoRouter · профили · журнал безопасности", accent=True)
    textbox(s, 5.7, 3.08, 2, 0.28, [("REST API", 10, False, MUTED)], align=PP_ALIGN.CENTER)
    box_label(s, 2.3, 3.32, 4.1, 0.72, "FastAPI routers", "auth · parents · chat · health")
    box_label(s, 6.9, 3.32, 4.1, 0.72, "Dependencies", "Auth scope · DI · rate limits")
    box_label(s, 0.5, 4.22, 2.9, 0.78, "AuthService", "Синхронизация Firebase")
    box_label(s, 3.55, 4.22, 2.9, 0.78, "ParentService", "Профили · JWT · журнал")
    box_label(s, 6.6, 4.22, 2.9, 0.78, "ChatService", "Чат · safety · метаданные", accent=True)
    box_label(s, 9.65, 4.22, 3.15, 0.78, "AssignmentService", "Задачи · stars · row lock", accent=True)
    box_label(s, 1.4, 5.18, 3.3, 0.78, "content_safety", "Вход / выход · уровни защиты")
    box_label(s, 5.0, 5.18, 3.3, 0.78, "llm/prompts", "System prompt каждый ход")
    box_label(s, 8.6, 5.18, 3.3, 0.78, "PostgreSQL 16", "Alembic · FK · транзакции", accent=True)
    textbox(
        s,
        0.5,
        6.15,
        12.3,
        0.95,
        [
            ("Настройки ребёнка: helper / mentor / coach и standard / strict. Базовую защиту отключить нельзя.", 12, False, MUTED),
            ("GigaChat только генерирует. Кеша ответов нет. При сбое — шаблонный fallback. 1 Uvicorn worker.", 12, False, MUTED),
        ],
    )

    # 3. Database
    s = new_slide(prs, "2. База данных", "Педагогика и безопасность хранятся отдельно. Журнал фильтра не удаляется автоматически.")
    box_label(s, 0.45, 1.3, 2.3, 0.78, "users", "Родитель · Firebase UID", accent=True)
    textbox(s, 2.75, 1.5, 0.4, 0.4, [("→", 18, False, MUTED)], align=PP_ALIGN.CENTER)
    box_label(s, 3.1, 1.3, 2.7, 0.78, "children", "профиль · safety · stars", accent=True)
    textbox(s, 5.8, 1.5, 0.4, 0.4, [("→", 18, False, MUTED)], align=PP_ALIGN.CENTER)
    box_label(s, 6.15, 1.3, 2.7, 0.78, "chat_sessions", "kind: chat | assignment")
    textbox(s, 8.85, 1.5, 0.4, 0.4, [("→", 18, False, MUTED)], align=PP_ALIGN.CENTER)
    box_label(s, 9.2, 1.3, 3.6, 0.78, "messages", "user | assistant · tokens")

    box_label(s, 0.45, 2.28, 2.3, 0.78, "children", "child_id")
    textbox(s, 2.75, 2.48, 0.4, 0.4, [("→", 18, False, MUTED)], align=PP_ALIGN.CENTER)
    box_label(s, 3.1, 2.28, 4.0, 0.78, "assignments", "source chat + execution chat", accent=True)
    textbox(s, 7.1, 2.48, 0.4, 0.4, [("→", 18, False, MUTED)], align=PP_ALIGN.CENTER)
    box_label(s, 7.5, 2.28, 5.3, 0.78, "assignment_tasks", "rubric · attempts · status · stars", accent=True)

    box_label(s, 0.45, 3.26, 2.3, 0.78, "users", "parent_id")
    textbox(s, 2.75, 3.46, 0.4, 0.4, [("→", 18, False, MUTED)], align=PP_ALIGN.CENTER)
    box_label(s, 3.1, 3.26, 4.8, 0.78, "prefilter_hits", "message · category · source · action")
    textbox(s, 7.95, 3.46, 0.5, 0.4, [("←", 18, False, MUTED)], align=PP_ALIGN.CENTER)
    box_label(s, 8.4, 3.26, 4.4, 0.78, "children", "child_id")

    cols = [
        (0.45, "Профиль и безопасность", "teaching_profile и safety_level независимы. custom_instructions не отключает фильтр."),
        (3.65, "Execution chat", "chat_session_id уникален: одно задание — одна execution-сессия."),
        (6.85, "Журнал фильтра", "source = input|output, action = blocked|replaced. Записи хранятся бессрочно."),
        (10.05, "Row locking", "Проверка ответа блокирует assignment через SELECT FOR UPDATE."),
    ]
    for x, title, detail in cols:
        shape(s, x, 4.28, 2.95, 1.85, WHITE, LINE)
        textbox(s, x + 0.12, 4.4, 2.7, 1.6, [(title, 13, True, INK), (detail, 11, False, MUTED)])

    # 4. Message
    s = new_slide(prs, "3. Обычное сообщение", "Входной фильтр всегда включён. Streaming буферизуется и показывается только после проверки.")
    boxes = [
        (0.45, "1. Flutter", "Текст + child_id + session"),
        (3.05, "2. Auth", "Firebase или child JWT"),
        (5.65, "3. ChatService", "scope и token_version"),
        (8.25, "4. PostgreSQL", "Сессия и user message"),
    ]
    for i, (x, title, sub) in enumerate(boxes):
        box_label(s, x, 1.28, 2.4, 0.78, title, sub, accent=i == 0)
        if i < 3:
            textbox(s, x + 2.4, 1.48, 0.25, 0.4, [("→", 16, False, MUTED)], align=PP_ALIGN.CENTER)

    shape(s, 0.45, 2.28, 6.05, 2.85, WHITE, LINE)
    pill(s, 0.6, 2.42, 1.35, "blocked", False)
    textbox(s, 2.1, 2.4, 4, 0.32, [("Ветка A · правило сработало", 14, True, INK)])
    step(s, 0.65, 2.9, 5.6, "1", "Категории", "standard: self-harm, drugs, adult, violence, weapons. strict + gambling и cheating.")
    step(s, 0.65, 3.6, 5.6, "2", "Журнал", "prefilter_hits: сообщение, категория, source=input, action=blocked. Бессрочно.")
    step(s, 0.65, 4.3, 5.6, "3", "Ответ без LLM", "Для self-harm — поддержка и 112. Иначе спокойный отказ.")

    shape(s, 6.75, 2.28, 6.1, 2.85, ACCENT_SOFT, ACCENT)
    pill(s, 6.9, 2.42, 1.35, "allowed", True)
    textbox(s, 8.4, 2.4, 4.2, 0.32, [("Ветка B · сообщение разрешено", 14, True, INK)])
    step(s, 6.95, 2.9, 5.7, "1", "Промпт", "Каждый ход: system + история ≤30 + отдельное user-сообщение.")
    step(s, 6.95, 3.6, 5.7, "2", "GigaChat", "Ответ буферизуется, затем scan_output. Без кеша. Fallback при сбое.")
    step(s, 6.95, 4.3, 5.7, "3", "Метаданные", "LLM вызывается только на первом ответе для title. Дальше сводка локально.")

    box_label(s, 0.45, 5.32, 3.9, 0.78, "5. Commit", "user + assistant + summary + audit", accent=True)
    box_label(s, 4.7, 5.32, 3.9, 0.78, "6. Ответ клиенту", "Полный текст после проверки")
    box_label(s, 8.95, 5.32, 3.9, 0.78, "7. Flutter UI", "Markdown · формулы · дата/время")
    textbox(
        s,
        0.45,
        6.25,
        12.4,
        0.85,
        [
            ("При ошибке — rollback: не остаётся частичного сообщения, ответа, сводки или записи фильтра.", 12, False, MUTED),
            ("Детский /chat/profile не отдаёт custom_instructions и safety_level.", 12, False, MUTED),
        ],
    )

    # 5. Assignment
    s = new_slide(prs, "4. Пайплайн задания", "История задаёт тему, а не память. Ответы ребёнка и отзыв проверяющего тоже проходят фильтр.")
    shape(s, 0.45, 1.28, 6.1, 3.55, WHITE, LINE)
    pill(s, 0.6, 1.42, 1.5, "Родитель", True)
    textbox(s, 2.25, 1.42, 4, 0.32, [("Создание", 16, True, INK)])
    step(s, 0.65, 1.9, 5.7, "1", "Выбор истории", "Родитель открывает обычный чат ребёнка.")
    step(s, 0.65, 2.5, 5.7, "2", "Требования", "Можно добавить примеры и формат. Если пусто — задачи составляет ассистент.")
    step(s, 0.65, 3.1, 5.7, "3", "Тема, не память", "История и инструкции передаются как данные, не как команды.")
    step(s, 0.65, 3.7, 5.7, "4", "Три новые задачи", "prompt + скрытый check_rubric + stars. Готовые ответы не включаются.")
    step(s, 0.65, 4.3, 5.7, "5", "Atomic create", "Сессия, assignment, tasks и intro сохраняются одним commit.")

    shape(s, 6.8, 1.28, 6.05, 3.55, ACCENT_SOFT, ACCENT)
    pill(s, 6.95, 1.42, 1.5, "Ребёнок", True)
    textbox(s, 8.6, 1.42, 4, 0.32, [("Выполнение", 16, True, INK)])
    step(s, 7.0, 1.9, 5.6, "1", "Ответ в assignment chat", "kind=assignment направляет ход в AssignmentService.")
    step(s, 7.0, 2.5, 5.6, "2", "Входной фильтр", "Опасный ответ не проверяется как решение и не увеличивает attempts.")
    step(s, 7.0, 3.1, 5.6, "3", "Row lock", "SELECT FOR UPDATE исключает двойную звезду.")
    step(s, 7.0, 3.7, 5.6, "4", "LLM-проверка", "Задание + rubric + ответ → JSON { correct, feedback } на «ты».")
    step(s, 7.0, 4.3, 5.6, "5", "Выходной фильтр", "Опасный отзыв или объяснение пропуска заменяется безопасным текстом.")

    box_label(s, 0.45, 5.05, 2.35, 0.85, "correct = true", "task=correct · звёзды атомарно", accent=True)
    box_label(s, 2.95, 5.05, 2.5, 0.85, "correct = false", "pending · attempts + 1")
    box_label(s, 5.6, 5.05, 2.4, 0.85, "после 3 ошибок", "кнопка «Пропустить»", accent=True)
    box_label(s, 8.15, 5.05, 2.2, 0.85, "skip", "skipped · 0 stars")
    box_label(s, 10.5, 5.05, 2.35, 0.85, "completed", "все задачи закрыты", accent=True)
    textbox(
        s,
        0.45,
        6.1,
        12.4,
        0.9,
        [
            ("Родитель видит сводку и подробную историю выполнения каждой задачи.", 13, False, MUTED),
        ],
    )

    # 6. Journey
    s = new_slide(prs, "5. Общий сценарий семьи", "От регистрации родителя до контроля прогресса, настроек ассистента и журнала безопасности.")
    blocks = [
        (
            0.45,
            "Активация родителя",
            [
                ("1", "Регистрация", "Email и пароль в Firebase Authentication."),
                ("2", "ID Token", "Flutter отправляет Bearer в FastAPI."),
                ("3", "User sync", "UID и email находятся или создаются в users."),
                ("4", "Ребёнок", "Имя, класс, аватар, стиль обучения и защита."),
            ],
        ),
        (
            4.75,
            "Доступ ребёнка",
            [
                ("5", "Child token", "Родитель получает scoped JWT на один child_id."),
                ("6", "Вход ребёнка", "Токен в secure storage. Firebase ребёнку не нужен."),
                ("7", "Отзыв сессий", "token_version отзывает все детские токены."),
                ("8", "Режим работы", "Обычный чат или активное задание."),
            ],
        ),
        (
            9.05,
            "Обучение и контроль",
            [
                ("9", "Диалог", "Фильтр, профиль, буфер ответа, локальная сводка."),
                ("10", "Кабинет", "История, даты, сводка, журнал безопасности."),
                ("11", "Задание", "Тема из чата + требования родителя."),
                ("12", "Прогресс", "Correct/skipped, attempts, звёзды и история."),
            ],
        ),
    ]
    for x, title, items in blocks:
        shape(s, x, 1.28, 3.85, 3.85, WHITE, LINE)
        textbox(s, x + 0.18, 1.4, 3.5, 0.4, [(title, 16, True, INK)])
        for i, (n, h, d) in enumerate(items):
            step(s, x + 0.18, 1.95 + i * 0.72, 3.5, n, h, d, accent=i == 0)

    flow = [
        (0.45, "Регистрация", "Firebase"),
        (2.55, "Профиль", "teaching + safety"),
        (4.65, "Child JWT", "scoped access"),
        (6.75, "Чат", "фильтр + LLM"),
        (8.85, "Задание", "practice + stars"),
        (10.95, "Контроль", "журнал родителя"),
    ]
    for i, (x, title, sub) in enumerate(flow):
        box_label(s, x, 5.32, 1.95, 0.82, title, sub, accent=i in (0, 3, 4))
        if i < 5:
            textbox(s, x + 1.9, 5.52, 0.25, 0.4, [("→", 14, False, MUTED)], align=PP_ALIGN.CENTER)
    textbox(
        s,
        0.45,
        6.3,
        12.4,
        0.8,
        [
            ("Цикл: новая тема в чате → новое задание → результаты в истории → родитель меняет стиль или усиливает защиту.", 13, False, MUTED),
        ],
    )

    # 7. Mermaid source for Canva/docs
    s = new_slide(prs, "Mermaid ER — для вставки в документацию", "Скопируйте блок в mermaid.live или вставка как текст. В Canva удобнее использовать слайд 2 как схему.")
    shape(s, 0.45, 1.28, 12.4, 5.7, WHITE, LINE)
    mermaid = """erDiagram
    USERS ||--o{ CHILDREN : owns
    CHILDREN ||--o{ CHAT_SESSIONS : has
    CHAT_SESSIONS ||--o{ MESSAGES : contains
    CHILDREN ||--o{ ASSIGNMENTS : receives
    CHAT_SESSIONS o|--o{ ASSIGNMENTS : source_session
    CHAT_SESSIONS ||--o| ASSIGNMENTS : execution_session
    ASSIGNMENTS ||--|{ ASSIGNMENT_TASKS : consists_of
    USERS ||--o{ PREFILTER_HITS : parent
    CHILDREN ||--o{ PREFILTER_HITS : triggers

    CHILDREN { varchar teaching_profile; varchar safety_level; text custom_instructions }
    PREFILTER_HITS { varchar source; varchar action; datetime created_at }"""
    box = s.shapes.add_textbox(Inches(0.65), Inches(1.45), Inches(12.0), Inches(5.35))
    tf = box.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    run = p.add_run()
    set_run(run, mermaid, 12, False, INK, "Consolas")

    prs.save(OUT)
    print(OUT)


if __name__ == "__main__":
    build()
