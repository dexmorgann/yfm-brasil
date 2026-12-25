/* The launcher (src/pc/platform/launcher_window.c) without a display: every choice by finger, mouse, keyboard and
 * controller, at the sizes of real windows and phones, in both languages of its words. The settings are an array, and a
 * letter is a little wider than the usual faces' on average (Inter 0.48 of its size, DejaVu Sans 0.51). */
#include "../../src/pc/platform/launcher_window.c"
#undef NDEBUG
#include <assert.h>

static int settings[SET_COUNT], saves, asked_language = -1, japanese;
int Settings_Get(SettingId id) { return id == SET_JP_BUTTONS ? japanese : settings[id]; }
int Settings_GetPending(SettingId id) { return settings[id]; }
void Settings_Set(SettingId id, int value) { settings[id] = value; }
int Settings_Save(void) { return ++saves; }

static int menu_scale = 1, finger, lock;
int Menu_Scale(void) { return menu_scale; }
int Menu_TouchTarget(void) { return finger; }
int Menu_TextWidthScaled(const char *text, int scale)
{
    int letters = 0;
    assert(scale & MENU_TEXT_PX_FLAG);
    for (; *text; text++) letters += (*text & 0xC0) != 0x80;
    return (letters * (scale & 0xFFFF) * 52 + 99) / 100;
}
static int texts, smallest;
void Menu_DrawTextScaled(MenuCanvas *canvas, int x, int y, const char *text, uint32_t color, int scale)
{
    (void)y;
    (void)color;
    if (!*text) return; /* an arrow's button */
    if (x < 0 || x + Menu_TextWidthScaled(text, scale) > canvas->width) { /* runs out of its place */
        fprintf(stderr, "%dx%d: \"%s\" at %d in %d\n", width, height, text, x, canvas->width);
        abort();
    }
    if ((scale & 0xFFFF) < smallest) smallest = scale & 0xFFFF;
    texts++;
}
void Menu_ChooseLanguage(int language) { asked_language = language; }
int Tables_CardDropsLock(const char **mod)
{
    if (lock) *mod = "rule-five";
    return lock;
}
int Mods_Count(void) { return 1; }
const char *Mods_Id(int mod) { return mod == 0 ? "rule-five" : ""; }
const char *Mods_Name(int mod) { return mod == 0 ? "Five a win" : ""; }
const char *Update_VersionLabel(void) { return "development build"; }
/* Two of the seven are not on this player's disc. */
int Language_Available(int language) { return language != LANGUAGE_DE && language != LANGUAGE_IT; }
const char *Language_Label(int language)
{
    static const char *const labels[LANGUAGE_COUNT] = {"English (US)", "English (Europe)", "Français", "Deutsch",
                                                       "Italiano", "Español", "Português (Brasil)"};
    return labels[language];
}

static MenuCanvas canvas;
static int quick; /* a large window: what is drawn at each choice was looked at in the smaller ones */

static void open_at(int w, int h, int scale, int touch_target, int before)
{
    menu_scale = scale;
    finger = touch_target;
    canvas.width = w;
    canvas.height = h;
    canvas.stride = w + 7;
    canvas.pixels = realloc(canvas.pixels, (size_t)canvas.stride * (size_t)(h + 1) * sizeof(*canvas.pixels));
    assert(canvas.pixels);
    keys = 0;
    focus = IT_PLAY;
    LauncherWindow_SetBeforeGame(before);
    LauncherWindow_Init();
    LauncherWindow_Resize(w, h);
    quick = 0;
}
/* Drawn within its canvas: the rows' ends and the one below keep what was there. */
static void draw(void)
{
    int x, y, was = texts;
    if (quick) return;
    for (y = 0; y <= canvas.height; y++)
        for (x = y < canvas.height ? canvas.width : 0; x < canvas.stride; x++)
            canvas.pixels[(size_t)y * (size_t)canvas.stride + (size_t)x] = 0x5AFE5AFE;
    LauncherWindow_Draw(&canvas);
    assert(texts > was);
    for (y = 0; y <= canvas.height; y++)
        for (x = y < canvas.height ? canvas.width : 0; x < canvas.stride; x++)
            assert(canvas.pixels[(size_t)y * (size_t)canvas.stride + (size_t)x] == 0x5AFE5AFE);
}
static int mouse(MenuEventType type, int x, int y)
{
    MenuEvent event = {.type = type, .button = 1, .x = x, .y = y};
    return LauncherWindow_Event(&event);
}
static int key(MenuKey which)
{
    MenuEvent event = {.type = MENU_EVENT_KEY_DOWN, .key = which};
    return LauncherWindow_Event(&event);
}
/* A tap on a part, brought into sight first as a finger would. */
static int tap(int id)
{
    int x, y, tries;
    for (tries = 0; tries < 80 && !LauncherWindow_Locate(id, &x, &y); tries++) {
        Layout l;
        int up;
        arrange(&l);
        up = list ? y > height / 2 : y > l.view.y + l.view.h / 2;
        LauncherWindow_Drag(l.pane.x + l.pane.w / 2, l.pane.y + l.pane.h / 2, up ? -U(20) : U(20));
    }
    assert(tries < 80);
    mouse(MENU_EVENT_BUTTON_DOWN, x, y);
    return mouse(MENU_EVENT_BUTTON_UP, x, y);
}

static void test_choices(void)
{
    static const int wanted[] = {50, 100, 150, 200, 300, 400, -1};
    int i, count = levels();
    assert(count == AI_LEVEL_COUNT);
    for (i = 0; i < 3; i++) {
        assert(!tap(LAUNCHER_UI_DROPS + i) && settings[SET_CARD_DROPS] == 2 * i + 1);
        draw();
    }
    for (i = 0; i < 7; i++) assert(!tap(LAUNCHER_UI_SPEED + i) && settings[SET_SPEED] == wanted[i]);
    /* Round every level with either arrow, and back. */
    settings[SET_DIFFICULTY] = AI_LEVEL_TOURNAMENT;
    for (i = 1; i <= count; i++) {
        assert(!tap(LAUNCHER_UI_LEVEL_NEXT) && settings[SET_DIFFICULTY] == AiLevels_Listed(i % count));
        draw();
    }
    assert(!tap(LAUNCHER_UI_LEVEL_PREVIOUS) && settings[SET_DIFFICULTY] == AiLevels_Listed(count - 1));
    /* Each from its list. */
    for (i = 0; i < count; i++) {
        assert(!tap(LAUNCHER_UI_LEVEL) && list == IT_LEVEL);
        draw();
        assert(!tap(LAUNCHER_UI_ENTRY + i) && !list && settings[SET_DIFFICULTY] == AiLevels_Listed(i));
    }
    /* The languages there are, and no other. */
    assert(!tap(LAUNCHER_UI_LANGUAGE) && list == IT_LANGUAGE && language_count == LANGUAGE_COUNT - 2);
    draw();
    assert(!tap(LAUNCHER_UI_ENTRY + language_count - 1) && !list);
    if (before_game) assert(settings[SET_LANGUAGE] == LANGUAGE_PT && asked_language < 0);
    else assert(settings[SET_LANGUAGE] == LANGUAGE_US && asked_language == LANGUAGE_PT); /* it asks about a restart */
    asked_language = -1;
    settings[SET_LANGUAGE] = LANGUAGE_US;
    /* A list closes with its button, or by a tap outside it, and nothing is chosen. */
    tap(LAUNCHER_UI_LEVEL);
    assert(!tap(LAUNCHER_UI_LIST_CLOSE) && !list && settings[SET_DIFFICULTY] == AiLevels_Listed(count - 1));
    tap(LAUNCHER_UI_LEVEL);
    mouse(MENU_EVENT_BUTTON_DOWN, 1, 1);
    assert(!mouse(MENU_EVENT_BUTTON_UP, 1, 1) && !list);
    for (i = 0; i < CHECKS; i++) {
        const int id = LAUNCHER_UI_SHOW + i, was = settings[checks[i].setting];
        assert(!tap(id) && settings[checks[i].setting] == !was && !tap(id) && settings[checks[i].setting] == was);
    }
    {
        static const struct { int id; LauncherAction why; } ways[] = {{LAUNCHER_UI_PLAY, LAUNCHER_PLAY},
            {LAUNCHER_UI_MODS, LAUNCHER_MODS}, {LAUNCHER_UI_CONTROLS, LAUNCHER_CONTROLS}, {LAUNCHER_UI_QUIT, LAUNCHER_QUIT}};
        for (i = 0; i < 4; i++) {
            assert(tap(ways[i].id) && LauncherWindow_TakeAction() == ways[i].why);
            assert(LauncherWindow_TakeAction() == LAUNCHER_NOTHING);
        }
    }
}

/* Every part is somewhere a finger can reach, as tall as one, and no two share a pixel's middle. */
static void test_places(int all_at_once)
{
    Layout l;
    int i, j, x[LAUNCHER_UI_LIST_CLOSE], y[LAUNCHER_UI_LIST_CLOSE];
    arrange(&l);
    if (all_at_once && most_scroll(&l)) {
        fprintf(stderr, "%dx%d: %d pixels of the choices are out of sight\n", width, height, most_scroll(&l));
        abort();
    }
    assert(l.play.h >= touch && l.mods.h >= touch && l.level[1].h >= touch && l.level[1].w >= touch && l.drop[0].h >= touch &&
           l.speed[0].h >= touch && l.language.h >= touch && l.check[0].h >= touch);
    if (most_scroll(&l)) return;
    for (i = 0; i < LAUNCHER_UI_LIST_CLOSE; i++) {
        Target at;
        assert(LauncherWindow_Locate(i, &x[i], &y[i]));
        at = target_at(x[i], y[i]);
        assert(at.item != IT_NONE);
        for (j = 0; j < i; j++) assert(!same(at, target_at(x[j], y[j])));
    }
}

static void test_sizes(void)
{
    /* PC windows, then phones and a tablet (2.75, 3.5 and 2 pixels a dp): the menus' scale and the height a finger
     * needs there, 48 dp (sdl.c, update_menu_scale). */
    static const struct { int w, h, scale, touch, at_once; } sizes[] = {
        {640, 480, 1, 0, 0}, {960, 746, 1, 0, 1}, {1280, 986, 1, 0, 1}, {1920, 1080, 1, 0, 1}, {2560, 1440, 2, 0, 1},
        {3840, 2160, 2, 0, 1}, {2400, 1080, 3, 132, 1}, {2340, 1080, 4, 168, 0}, {1280, 720, 2, 96, 0},
        {1600, 720, 2, 96, 0}, {2560, 1600, 2, 96, 1}, {1080, 2400, 3, 132, 0}, {320, 240, 1, 0, 0}};
    static const int tongues[] = {LANGUAGE_US, LANGUAGE_PT};
    unsigned i, language, before;
    for (i = 0; i < sizeof(sizes) / sizeof(sizes[0]); i++)
        for (language = 0; language < 2; language++) for (before = 0; before < 2; before++) {
            int level;
            Ui_SetLanguage(tongues[language]);
            settings[SET_LANGUAGE] = LANGUAGE_US;
            open_at(sizes[i].w, sizes[i].h, sizes[i].scale, sizes[i].touch, (int)before);
            smallest = 999;
            test_places(sizes[i].at_once);
            if (!language && !before) LauncherWindow_DrawScene(&canvas);
            quick = sizes[i].w * sizes[i].h > 1000000;
            for (level = 0; level < AI_LEVEL_COUNT; level++) {
                settings[SET_DIFFICULTY] = level;
                if (level == AI_LEVEL_LADDER && before) quick = 0; /* the longest words */
                draw();
                quick = sizes[i].w * sizes[i].h > 1000000;
            }
            if (before && sizes[i].h >= 480) assert(smallest >= 9 * sizes[i].scale); /* and all of it can be read */
            test_choices();
        }
    Ui_SetLanguage(LANGUAGE_US);
}

static void test_fingers(void)
{
    int x, y, to_x = 0, to_y = 0, was;
    open_at(1280, 720, 2, 96, 1);
    settings[SET_SPEED] = 100;
    settings[SET_CARD_DROPS] = 1;
    /* Down on one and up on another chooses neither. */
    assert(LauncherWindow_Locate(LAUNCHER_UI_PLAY, &x, &y) && LauncherWindow_Locate(LAUNCHER_UI_QUIT, &to_x, &to_y));
    mouse(MENU_EVENT_BUTTON_DOWN, x, y);
    assert(!mouse(MENU_EVENT_BUTTON_UP, to_x, to_y) && LauncherWindow_TakeAction() == LAUNCHER_NOTHING);
    /* A drag is never a tap, and moves the choices only so far. */
    assert(LauncherWindow_Locate(LAUNCHER_UI_DROPS + 1, &x, &y));
    was = saves;
    mouse(MENU_EVENT_BUTTON_DOWN, x, y);
    LauncherWindow_Drag(x, y, -5000);
    assert(LauncherWindow_Redraws() && scroll > 0);
    mouse(MENU_EVENT_BUTTON_UP, x, y);
    assert(saves == was && settings[SET_CARD_DROPS] == 1);
    LauncherWindow_Drag(x, y, -5);
    assert(!LauncherWindow_Redraws());
    LauncherWindow_Drag(x, y, 9999);
    assert(!scroll);
    /* The same choice again writes nothing. */
    tap(LAUNCHER_UI_DROPS + 1);
    was = saves;
    tap(LAUNCHER_UI_DROPS + 1);
    assert(saves == was && settings[SET_CARD_DROPS] == 3);
    /* A mouse over it is shown once. */
    mouse(MENU_EVENT_MOTION, x, y);
    mouse(MENU_EVENT_MOTION, x + 1, y);
    assert(!LauncherWindow_Redraws());
    assert(LauncherWindow_RequestClose() && LauncherWindow_TakeAction() == LAUNCHER_QUIT);
}

static void test_keys(void)
{
    int i;
    open_at(1280, 986, 1, 0, 1);
    settings[SET_CARD_DROPS] = 1;
    settings[SET_SPEED] = 100;
    settings[SET_DIFFICULTY] = AI_LEVEL_TOURNAMENT;
    assert(!key(MENU_KEY_DOWN) && keys && focus == IT_PLAY); /* the first one shows where it is */
    draw();
    key(MENU_KEY_DOWN);
    assert(focus == IT_LEVEL);
    key(MENU_KEY_RIGHT);
    assert(settings[SET_DIFFICULTY] == AiLevels_Listed(1));
    key(MENU_KEY_DOWN);
    key(MENU_KEY_RIGHT);
    assert(focus == IT_DROPS && settings[SET_CARD_DROPS] == 3);
    key(MENU_KEY_RIGHT);
    key(MENU_KEY_RIGHT);
    assert(settings[SET_CARD_DROPS] == 5); /* and no further... */
    key(MENU_KEY_ENTER);
    assert(settings[SET_CARD_DROPS] == 1); /* ...but Enter goes round */
    settings[SET_CARD_DROPS] = 4;          /* written by hand in settings.txt */
    draw();
    key(MENU_KEY_LEFT);
    assert(settings[SET_CARD_DROPS] == 1);
    key(MENU_KEY_DOWN);
    for (i = 0; i < 5; i++) key(MENU_KEY_RIGHT);
    assert(focus == IT_SPEED && settings[SET_SPEED] == -1);
    key(MENU_KEY_ENTER);
    assert(settings[SET_SPEED] == 50);
    /* A list has the keys to itself. */
    key(MENU_KEY_UP);
    key(MENU_KEY_UP);
    key(MENU_KEY_ENTER);
    assert(list == IT_LEVEL && list_focus == 1);
    key(MENU_KEY_END);
    draw();
    key(MENU_KEY_ESCAPE);
    assert(!list && settings[SET_DIFFICULTY] == AiLevels_Listed(1));
    key(MENU_KEY_ENTER);
    key(MENU_KEY_END);
    key(MENU_KEY_ENTER);
    assert(!list && settings[SET_DIFFICULTY] == AI_LEVEL_ORIGINAL);
    /* Every part, both ways round, and the focus is always in sight. */
    for (i = 0; i < 22; i++) {
        int was = focus;
        key(i < 11 ? MENU_KEY_DOWN : MENU_KEY_UP);
        assert(focus != was);
        draw();
    }
    assert(focus == IT_LEVEL);
    /* Escape asks before the program ends; any other key takes it back. */
    assert(!key(MENU_KEY_ESCAPE) && asked && focus == IT_QUIT);
    draw();
    key(MENU_KEY_UP);
    assert(!asked && !key(MENU_KEY_ESCAPE) && key(MENU_KEY_ESCAPE) && LauncherWindow_TakeAction() == LAUNCHER_QUIT);
    /* Over a game it goes back to it. */
    open_at(1280, 986, 1, 0, 0);
    assert(key(MENU_KEY_ESCAPE) && LauncherWindow_TakeAction() == LAUNCHER_PLAY);
    assert(LauncherWindow_RequestClose() && LauncherWindow_TakeAction() == LAUNCHER_PLAY);
}

static void test_pad(void)
{
    open_at(2400, 1080, 3, 132, 1);
    settings[SET_CARD_DROPS] = 1;
    assert(LauncherWindow_Pad(0x0008) && LauncherWindow_TakeAction() == LAUNCHER_PLAY); /* Start, from anywhere */
    LauncherWindow_Pad(0x0040); /* shown */
    LauncherWindow_Pad(0x0040);
    assert(focus == IT_LEVEL);
    LauncherWindow_Pad(BUTTON_LAYOUT_CROSS);
    assert(list == IT_LEVEL && !LauncherWindow_Pad(0x0008));
    LauncherWindow_Pad(BUTTON_LAYOUT_CIRCLE);
    assert(!list);
    japanese = 1; /* View > Japanese buttons: Circle chooses */
    LauncherWindow_Pad(BUTTON_LAYOUT_CIRCLE);
    assert(list == IT_LEVEL);
    LauncherWindow_Pad(BUTTON_LAYOUT_CROSS);
    assert(!list);
    japanese = 0;
    LauncherWindow_Pad(0);
    assert(!LauncherWindow_Redraws());
}

/* A mod that says how many cards a win gives: shown, named, and not to be changed here. */
static void test_lock(void)
{
    open_at(1280, 986, 1, 0, 0);
    settings[SET_CARD_DROPS] = 1;
    lock = 5;
    assert(!strcmp(row_help(IT_DROPS), "Set by Five a win."));
    draw();
    tap(LAUNCHER_UI_DROPS + 1);
    keys = 1;
    focus = IT_DROPS;
    key(MENU_KEY_RIGHT);
    key(MENU_KEY_ENTER);
    assert(settings[SET_CARD_DROPS] == 1);
    lock = 0;
}

int main(void)
{
    settings[SET_LAUNCHER] = 1;
    settings[SET_SPEED] = 100;
    settings[SET_CARD_DROPS] = 1;
    test_sizes();
    test_fingers();
    test_keys();
    test_pad();
    test_lock();
    free(canvas.pixels);
    puts("launcher: every choice by finger, keys and pad, at 13 sizes, passed");
    return 0;
}
