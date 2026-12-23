/* The launcher (launcher_window.h). Sizes are in units of its own (U): the
 * menus' (View > Menu size, a phone's density) or larger ones, as far as the
 * window has room for everything without scrolling (grow). What a finger taps is
 * at least Menu_TouchTarget tall. */
#include "launcher_window.h"
#include "button_layout.h"
#include "settings.h"
#include "update_check.h"
#include "pc/cards/ai_levels.h"
#include "pc/cards/tables.h"
#include "pc/mods/mods.h"
#include "pc/text/language.h"
#include "pc/text/ui_text.h"
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define U(n) ((n) * unit / 100)
#define HAIR max((unit + 50) / 100, 1)

typedef struct { int x, y, w, h; } Rect;

/* What can be chosen. Two-part ones say which of their buttons with it. */
enum {
    IT_NONE, IT_PLAY,
    IT_LEVEL,                       /* 0 its name (opens the list), 1 the one before, 2 the next */
    IT_DROPS, IT_SPEED,             /* which of their choices */
    IT_LANGUAGE, IT_SHOW, IT_INTRO, IT_FUSION, IT_MODS, IT_CONTROLS, IT_QUIT,
    IT_ENTRY,                       /* an open list's, by its place */
    IT_CLOSE,                       /* the list's */
    IT_COVERED                      /* under an open list: nothing */
};
typedef struct { int item, part; } Target;

static const unsigned char drops[] = {1, 3, 5};
static const short speeds[] = {50, 100, 150, 200, 300, 400, -1};
static const char *const speed_names[] = {"0.5x", "1x", "1.5x", "2x", "3x", "4x", "Max"};
#define DROPS ((int)(sizeof(drops) / sizeof(drops[0])))
#define SPEEDS ((int)(sizeof(speeds) / sizeof(speeds[0])))

typedef struct { int item, setting; const char *name; } Check;
static const Check checks[] = {{IT_SHOW, SET_LAUNCHER, "Show at start"},
                               {IT_INTRO, SET_SKIP_INTRO, "Skip the intro"},
                               {IT_FUSION, SET_FUSION_HELPER, "Fusion helper"}};
#define CHECKS ((int)(sizeof(checks) / sizeof(checks[0])))

static const uint32_t GOLD = 0xE9B949, GOLD_LIGHT = 0xFFE08A, GOLD_DARK = 0x8A5E16, INK = 0x1C1204, WHITE = 0xF6F3EA,
                      DIM = 0xB9B7CB, PANE = 0x0D1026, EDGE = 0x4A4470, CHIP = 0x262A50, CHIP_HOT = 0x363B6E;

/* `unit`: the size of one, in hundredths of a pixel. */
static int width, height, unit = 100, touch;
static int before_game;
/* `keys`: the focus is drawn, a key or a controller moved it last; a pointer
 * hides it. `asked`: Escape was pressed once with no game behind. */
static int focus = IT_PLAY, keys, asked;
static Target hover, pressed;
static int scroll;
/* The open list: 0, IT_LEVEL or IT_LANGUAGE. */
static int list, list_scroll, list_focus;
static int languages[LANGUAGE_COUNT], language_count;
static LauncherAction action;
static int redraws;

static int max(int a, int b) { return a > b ? a : b; }
static int min(int a, int b) { return a < b ? a : b; }
static int within(int value, int low, int high) { return value < low ? low : value > high ? high : value; }
static Rect rect(int x, int y, int w, int h)
{
    Rect r = {x, y, w, h};
    return r;
}
static int inside(Rect r, int x, int y) { return x >= r.x && y >= r.y && x < r.x + r.w && y < r.y + r.h; }
static int same(Target a, Target b) { return a.item == b.item && a.part == b.part; }

/* --- drawing ----------------------------------------------------------- */

static MenuCanvas *to;

static void blend(uint32_t *at, uint32_t color, unsigned alpha)
{
    uint32_t under = *at;
    unsigned rest = 255 - alpha;
    unsigned r = ((color >> 16 & 255) * alpha + (under >> 16 & 255) * rest + 127) / 255;
    unsigned g = ((color >> 8 & 255) * alpha + (under >> 8 & 255) * rest + 127) / 255;
    unsigned b = ((color & 255) * alpha + (under & 255) * rest + 127) / 255;
    *at = 0xFF000000u | r << 16 | g << 8 | b;
}
static void put(int x, int y, uint32_t color, float cover, unsigned alpha)
{
    unsigned a;
    if (cover <= 0 || x < 0 || y < 0 || x >= to->width || y >= to->height) return;
    a = cover >= 1 ? alpha : (unsigned)(cover * (float)alpha + 0.5f);
    if (a) blend(to->pixels + (size_t)y * (size_t)to->stride + x, color, a);
}

/* How far a pixel's middle is outside a box with rounded corners (negative:
 * inside). */
static float corner_distance(Rect r, int radius, int x, int y)
{
    float qx = fabsf((float)(2 * (x - r.x) + 1 - r.w) * 0.5f) - (float)r.w * 0.5f + (float)radius;
    float qy = fabsf((float)(2 * (y - r.y) + 1 - r.h) * 0.5f) - (float)r.h * 0.5f + (float)radius;
    float ax = qx > 0 ? qx : 0, ay = qy > 0 ? qy : 0, in = qx > qy ? qx : qy;
    return sqrtf(ax * ax + ay * ay) + (in < 0 ? in : 0) - (float)radius;
}
/* A box, whole (`thick` 0) or only its edge. */
static void box(Rect r, int radius, int thick, uint32_t color, unsigned alpha)
{
    int x, y, left = max(r.x, 0), right = min(r.x + r.w, to->width), top = max(r.y, 0), low = min(r.y + r.h, to->height);
    radius = min(radius, min(r.w, r.h) / 2);
    for (y = top; y < low; y++) {
        int plain = y >= r.y + max(radius, thick) && y < r.y + r.h - max(radius, thick);
        for (x = left; x < right; x++) {
            float d, cover;
            if (plain && x >= r.x + max(radius, thick) && x < r.x + r.w - max(radius, thick)) {
                if (thick) x = r.x + r.w - max(radius, thick) - 1; /* nothing in the middle of a row */
                else put(x, y, color, 1, alpha);
                continue;
            }
            d = corner_distance(r, radius, x, y);
            cover = within((int)((0.5f - d) * 256), 0, 256) / 256.0f;
            if (thick) cover -= within((int)((0.5f - d - (float)thick) * 256), 0, 256) / 256.0f;
            put(x, y, color, cover, alpha);
        }
    }
}
/* The same from one color at the top to another at the bottom. */
static void shaded_box(Rect r, int radius, uint32_t top_color, uint32_t low_color)
{
    int x, y;
    radius = min(radius, min(r.w, r.h) / 2);
    for (y = max(r.y, 0); y < min(r.y + r.h, to->height); y++) {
        unsigned part = (unsigned)((y - r.y) * 255 / max(r.h - 1, 1));
        uint32_t color = 0xFF000000u | top_color;
        blend(&color, low_color, part);
        for (x = max(r.x, 0); x < min(r.x + r.w, to->width); x++)
            put(x, y, color, 0.5f - corner_distance(r, radius, x, y), 255);
    }
}
static void triangle(float ax, float ay, float bx, float by, float cx, float cy, uint32_t color, unsigned alpha)
{
    float xs[3] = {ax, bx, cx}, ys[3] = {ay, by, cy}, turn = (bx - ax) * (cy - ay) - (by - ay) * (cx - ax);
    int x, y, i, x0 = (int)floorf(fminf(ax, fminf(bx, cx))), x1 = (int)ceilf(fmaxf(ax, fmaxf(bx, cx)));
    int y0 = (int)floorf(fminf(ay, fminf(by, cy))), y1 = (int)ceilf(fmaxf(ay, fmaxf(by, cy)));
    float nx[3], ny[3];
    if (turn == 0) return;
    for (i = 0; i < 3; i++) {
        float dx = xs[(i + 1) % 3] - xs[i], dy = ys[(i + 1) % 3] - ys[i], length = sqrtf(dx * dx + dy * dy);
        nx[i] = (turn > 0 ? -dy : dy) / length;
        ny[i] = (turn > 0 ? dx : -dx) / length;
    }
    for (y = max(y0, 0); y < min(y1, to->height); y++)
        for (x = max(x0, 0); x < min(x1, to->width); x++) {
            float cover = 1;
            for (i = 0; i < 3 && cover > 0; i++) {
                float d = ((float)x + 0.5f - xs[i]) * nx[i] + ((float)y + 0.5f - ys[i]) * ny[i] + 0.5f;
                if (d < cover) cover = d;
            }
            put(x, y, color, cover, alpha);
        }
}
static void stroke(float ax, float ay, float bx, float by, float thick, uint32_t color)
{
    float dx = bx - ax, dy = by - ay, squared = dx * dx + dy * dy;
    int x, y;
    for (y = (int)(fminf(ay, by) - thick) - 1; y <= (int)(fmaxf(ay, by) + thick) + 1; y++)
        for (x = (int)(fminf(ax, bx) - thick) - 1; x <= (int)(fmaxf(ax, bx) + thick) + 1; x++) {
            float px = (float)x + 0.5f - ax, py = (float)y + 0.5f - ay;
            float at = squared > 0 ? fmaxf(0, fminf(1, (px * dx + py * dy) / squared)) : 0;
            float ex = px - at * dx, ey = py - at * dy;
            put(x, y, color, thick * 0.5f + 0.5f - sqrtf(ex * ex + ey * ey), 255);
        }
}

static int text_w(const char *text, int px) { return Menu_TextWidthScaled(text, MENU_TEXT_PX(px)); }
static void text_at(int x, int middle, const char *text, int px, uint32_t color)
{
    Menu_DrawTextScaled(to, x, middle, text, color, MENU_TEXT_PX(px));
}
/* The size of `text` that fits `room`, `px` at most and never too small to
 * read; and the text cut, with an ellipsis, when even that is too long. */
static int fitted(const char *text, int px, int room)
{
    while (px > U(9) && text_w(text, px) > room) px--;
    return px;
}
static const char *cut(const char *text, int px, int room)
{
    static char out[200];
    size_t length;
    if (text_w(text, px) <= room) return text;
    length = Menu_TextFit(text, sizeof(out) - 4);
    do {
        memcpy(out, text, length);
        memcpy(out + length, "...", 4);
    } while (length && text_w(out, px) > room && (length = Menu_TextBack(text, length), 1));
    return out;
}
static void centred(Rect r, const char *text, int px, uint32_t color)
{
    int room = r.w - U(8);
    px = fitted(text, px, room);
    text = cut(text, px, room);
    text_at(r.x + (r.w - text_w(text, px)) / 2, r.y + r.h / 2, text, px, color);
}
/* Wrapped at spaces to `room`; the lines it took. Only measured with no `ink`
 * (a color of its own bit: black text is not used here). */
static int wrapped(int x, int y, int room, const char *text, int px, int line, uint32_t ink)
{
    int lines = 0;
    while (*text) {
        char out[256];
        size_t length = 0, end = 0;
        for (;;) {
            size_t next = end;
            while (text[next] == ' ') next++;
            while (text[next] && text[next] != ' ') next++;
            if (next == end || next >= sizeof(out)) break;
            memcpy(out, text, next);
            out[next] = '\0';
            if (length && text_w(out, px) > room) break;
            length = end = next;
        }
        if (!length) length = Menu_TextFit(text, sizeof(out) - 1);
        memcpy(out, text, length);
        out[length] = '\0';
        if (ink) text_at(x, y + lines * line + line / 2, cut(out, px, room), px, ink);
        lines++;
        text += length;
        while (*text == ' ') text++;
    }
    return lines;
}

/* --- the scene --------------------------------------------------------- */

static uint32_t mixed(uint32_t from, uint32_t into, float part)
{
    uint32_t color = 0xFF000000u | from;
    blend(&color, into, (unsigned)(fmaxf(0, fminf(1, part)) * 255 + 0.5f));
    return color & 0xFFFFFFu;
}
static float noise(unsigned x, unsigned y)
{
    unsigned n = x * 374761393u + y * 668265263u;
    n = (n ^ n >> 13) * 1274126177u;
    return (float)((n ^ n >> 16) & 1023) / 1023.0f - 0.5f;
}
static void pyramid(float apex_x, float apex_y, float half, float ground, uint32_t lit, uint32_t dark)
{
    /* The ridge between its two faces comes down a little toward the light. */
    float ridge = apex_x - half * 0.28f;
    triangle(apex_x, apex_y, apex_x - half, ground, ridge, ground, lit, 255);
    triangle(apex_x, apex_y, ridge, ground, apex_x + half, ground, dark, 255);
}
/* The sun going down behind two pyramids. Made once for a size: it is every
 * pixel of the window, and the launcher draws itself again at each touch. */
static void make_scene(uint32_t *pixels, int w, int h)
{
    static const struct { float at; uint32_t color; } sky[] = {
        {0, 0x070A22}, {0.45f, 0x1D1748}, {0.78f, 0x5B2A5C}, {1, 0xC9693B}};
    MenuCanvas canvas = {pixels, w, w, h, 1};
    MenuCanvas *was = to;
    int across = w > h, x, y, i, ground = h * 74 / 100;
    float sun_x = (float)w * (across ? 0.20f : 0.5f), size = (float)min(w, h);
    float radius = size * 0.15f, sun_y = (float)ground - radius * 0.55f;
    unsigned star = 20011017;
    to = &canvas;
    for (y = 0; y < h; y++) {
        float down = (float)y / (float)max(ground, 1);
        for (i = 0; i < 2 && down > sky[i + 1].at; i++) {}
        for (x = 0; x < w; x++) {
            float soft = noise((unsigned)x, (unsigned)y) / 255.0f * 3, dx = (float)x - sun_x, dy = (float)y - sun_y;
            float far = sqrtf(dx * dx + dy * dy) / radius, glow = far > 1 ? 1 / (far * far) : 1;
            uint32_t color;
            if (y < ground) {
                color = mixed(sky[i].color, sky[i + 1].color, (down - sky[i].at) / (sky[i + 1].at - sky[i].at) + soft);
                color = mixed(color, 0xFFC56B, glow * 0.62f + soft);
                if (far < 1.02f)
                    color = mixed(color, mixed(0xFFF0B8, 0xF7A541, (dy / radius + 1) * 0.5f + soft), (1.02f - far) * radius);
            } else {
                color = mixed(0x3A2027, 0x0B0712, (float)(y - ground) / (float)max(h - ground, 1) * 1.15f + soft);
                color = mixed(color, 0xE08A46, glow * 0.22f + soft);
            }
            pixels[(size_t)y * (size_t)w + (size_t)x] = 0xFF000000u | color;
        }
    }
    for (i = 0; i < 150; i++) {
        unsigned bright;
        star = star * 1664525u + 1013904223u;
        x = (int)((star >> 8) % (unsigned)max(w, 1));
        star = star * 1664525u + 1013904223u;
        y = (int)((star >> 8) % (unsigned)max(ground * 6 / 10, 1));
        star = star * 1664525u + 1013904223u;
        bright = 60 + (star >> 8) % 150;
        box(rect(x, y, max(1, (int)(size / 500)), max(1, (int)(size / 500))), 0, 0, 0xFFF6DD, bright);
    }
    pyramid(sun_x + size * 0.62f, (float)ground - size * 0.30f, size * 0.42f, (float)ground + 1, 0x6B3A3C, 0x23152B);
    pyramid(sun_x + size * 0.16f, (float)ground - size * 0.42f, size * 0.55f, (float)ground + 1, 0x8C4F3B, 0x2B1830);
    to = was;
}
void LauncherWindow_DrawScene(MenuCanvas *window)
{
    static uint32_t *scene;
    static int scene_w, scene_h;
    int y;
    if (window->width < 1 || window->height < 1) return;
    if (!scene || scene_w != window->width || scene_h != window->height) {
        free(scene);
        scene = malloc((size_t)window->width * (size_t)window->height * sizeof(*scene));
        scene_w = window->width;
        scene_h = window->height;
        if (scene) make_scene(scene, scene_w, scene_h);
    }
    for (y = 0; y < window->height; y++) {
        uint32_t *row = window->pixels + (size_t)y * (size_t)window->stride;
        if (scene) memcpy(row, scene + (size_t)y * (size_t)scene_w, (size_t)scene_w * sizeof(*scene));
        else for (int x = 0; x < window->width; x++) row[x] = 0xFF000000u | PANE;
    }
}

/* --- what it says and sets ---------------------------------------------- */

static int setting(SettingId id) { return Settings_GetPending(id); } /* what the menus show too */
static void set(SettingId id, int value)
{
    if (setting(id) == value) return;
    Settings_Set(id, value);
    Settings_Save();
}
/* A mod that locks the cards a win gives (notes/card-drops.md). Known once
 * the game's tables are read, so not on the launcher before the game. */
static int drops_lock(const char **name)
{
    const char *id = NULL;
    int i, lock = Tables_CardDropsLock(&id);
    if (!lock) return 0;
    *name = id ? id : Ui_Text("a mod");
    for (i = 0; id && i < Mods_Count(); i++)
        if (!strcmp(Mods_Id(i), id)) *name = Mods_Name(i);
    return lock;
}
static int level_place(void)
{
    int at, level;
    for (at = 0; (level = AiLevels_Listed(at)) >= 0; at++)
        if (level == setting(SET_DIFFICULTY)) return at;
    return 0;
}
static int levels(void)
{
    int count = 0;
    while (AiLevels_Listed(count) >= 0) count++;
    return count;
}
static const char *row_name(int item)
{
    return Ui_Text(item == IT_LEVEL ? "Difficulty" : item == IT_DROPS ? "Cards per win" : item == IT_SPEED ? "Game speed"
                                                                                                          : "Language");
}
static const char *row_help(int item)
{
    static char said[160];
    const char *name = NULL;
    if (item == IT_LEVEL) return Ui_Text(before_game ? "How the opponents play." : "Changes from the next duel on.");
    if (item == IT_DROPS && drops_lock(&name)) {
        snprintf(said, sizeof(said), Ui_Text("Set by %.80s."), name);
        return said;
    }
    if (item == IT_DROPS) return Ui_Text("Balanced for 1 card.");
    if (item == IT_SPEED) return Ui_Text("The music keeps its tempo.");
    return Ui_Text(before_game ? "Menus and the game's text." : "The game's text changes when it starts again.");
}
static int list_count(void) { return list == IT_LEVEL ? levels() : language_count; }
static const char *entry_name(int at)
{
    return list == IT_LEVEL ? Ui_Text(AiLevels_Name(AiLevels_Listed(at))) : Language_Label(languages[at]);
}
static const char *entry_about(int at)
{
    if (list == IT_LEVEL) return Ui_Text(AiLevels_About(AiLevels_Listed(at)));
    return Ui_HasLanguage(languages[at]) ? "" : Ui_Text("The game's text only: the menus stay in English.");
}
static int entry_chosen(int at)
{
    return list == IT_LEVEL ? at == level_place() : languages[at] == setting(SET_LANGUAGE);
}

/* --- where everything is ------------------------------------------------ */

typedef struct {
    int wide;                     /* two columns: the title and Play, then the choices */
    int side;                     /* a choice's name is beside it, not over it */
    Rect title, play, mods, controls, quit;
    int foot;                     /* the middle of the last line */
    Rect room;                    /* the choices' place, which an open list takes whole */
    Rect pane, view;              /* the choices' box, as tall as they need, and what scrolls in it */
    int content, label_w;
    /* These are where the scrolled view has them, and may be outside it. */
    Rect rows[4], level[3], drop[DROPS], speed[SPEEDS], language, check[CHECKS];
    int control_x, control_w, about_y;
} Layout;

enum { ROW_LEVEL, ROW_DROPS, ROW_SPEED, ROW_LANGUAGE };
#define LINE U(15)
#define SMALL U(11)
#define BODY U(13)
static int control_h(void) { return max(touch, U(30)); }

static void split(Rect whole, int count, Rect *out)
{
    int i, gap = U(5);
    for (i = 0; i < count; i++) {
        int x = whole.x + i * (whole.w + gap) / count, next = whole.x + (i + 1) * (whole.w + gap) / count;
        out[i] = rect(x, whole.y, next - gap - x, whole.h);
    }
}

/* The lines the longest level's own words take, so that nothing moves as the
 * levels go by. Measured once for a size and a language. */
static int about_lines(int room)
{
    static int lines, for_room = -1, for_px, for_language;
    int language = setting(SET_LANGUAGE), i, level;
    if (room == for_room && SMALL == for_px && language == for_language) return lines;
    for (lines = i = 0; (level = AiLevels_Listed(i)) >= 0; i++)
        lines = max(lines, wrapped(0, 0, room, Ui_Text(AiLevels_About(level)), SMALL, LINE, 0));
    for_room = room;
    for_px = SMALL;
    for_language = language;
    return lines;
}
static void arrange(Layout *l)
{
    int pad = U(12), gap = U(8), h = control_h(), i, y, x, low, left, room;
    memset(l, 0, sizeof(*l));
    l->wide = width >= U(560) && width * 4 >= height * 5;
    left = l->wide ? width * 38 / 100 : width;
    l->foot = height - U(11);
    low = height - U(22) - h;
    {
        Rect three[3];
        split(rect(pad, low, left - 2 * pad, h), 3, three);
        l->mods = three[0];
        l->controls = three[1];
        l->quit = three[2];
    }
    i = max(h * 5 / 4, U(44));
    if (!l->wide && height < U(420)) i = h;
    low -= gap + i;
    l->play = rect(pad, low, left - 2 * pad, i);
    if (l->wide) {
        l->title = rect(pad, pad, left - 2 * pad, max(U(40), min(U(100), low - 2 * pad)));
        l->pane = rect(left, pad, width - left - pad, height - 2 * pad);
    } else {
        l->title = rect(pad, pad / 2, left - 2 * pad, height >= U(560) ? U(92) : height >= U(420) ? U(56) : U(34));
        y = l->title.y + l->title.h + gap / 2;
        l->pane = rect(pad, y, left - 2 * pad, max(low - gap - y, U(40)));
    }
    l->room = l->pane;
    l->view = rect(l->pane.x + U(12), l->pane.y + U(10), l->pane.w - U(24), l->pane.h - U(20));
    room = l->view.w;
    l->side = room >= U(400);
    l->label_w = l->side ? room * 33 / 100 : room;
    l->control_x = l->view.x + (l->side ? l->label_w + U(12) : 0);
    l->control_w = l->view.x + room - l->control_x;
    y = l->view.y - scroll;
    for (i = 0; i < 4; i++) {
        int item = i == ROW_LEVEL ? IT_LEVEL : i == ROW_DROPS ? IT_DROPS : i == ROW_SPEED ? IT_SPEED : IT_LANGUAGE;
        int about = i == ROW_LEVEL ? about_lines(l->control_w) * LINE + U(5) : 0;
        int help = wrapped(0, 0, l->label_w, row_help(item), SMALL, LINE, 0) * LINE;
        int at = l->side ? y : y + U(20);
        Rect control = rect(l->control_x, at, l->control_w, h);
        if (i == ROW_LEVEL) {
            l->level[1] = rect(control.x, at, h, h);
            l->level[2] = rect(control.x + control.w - h, at, h, h);
            l->level[0] = rect(control.x + h + U(5), at, control.w - 2 * (h + U(5)), h);
            l->about_y = at + h + U(5);
        } else if (i == ROW_DROPS) split(control, DROPS, l->drop);
        else if (i == ROW_SPEED) split(control, SPEEDS, l->speed);
        else l->language = control;
        /* Under a name over its choice, the help is after it, and Difficulty's gives way to the level's own words. */
        x = l->side ? max(h + about, U(20) + help) : U(20) + h + (i == ROW_LEVEL ? about : help + U(3));
        l->rows[i] = rect(l->view.x, y, room, x);
        y += x + U(10);
    }
    x = 0;
    i = 0;
    for (h = max(touch, U(26)); i < CHECKS; i++) {
        int w = U(18 + 7 + 12) + text_w(Ui_Text(checks[i].name), BODY);
        if (x && x + w > room + U(12)) {
            x = 0;
            y += h;
        }
        l->check[i] = rect(l->view.x + x, y, min(w, room), h);
        x += w;
    }
    l->content = y + h - (l->view.y - scroll);
    if (l->content < l->view.h) { /* no taller than what it says, in the middle of its place */
        int down = (l->view.h - l->content) / 2;
        l->pane.y += down;
        l->view.y += down;
        l->about_y += down;
        l->pane.h -= l->view.h - l->content;
        l->view.h = l->content;
        for (i = 0; i < 4; i++) l->rows[i].y += down;
        for (i = 0; i < 3; i++) l->level[i].y += down;
        for (i = 0; i < DROPS; i++) l->drop[i].y += down;
        for (i = 0; i < SPEEDS; i++) l->speed[i].y += down;
        for (i = 0; i < CHECKS; i++) l->check[i].y += down;
        l->language.y += down;
    }
}
static int most_scroll(const Layout *l) { return max(0, l->content - l->view.h); }

/* The unit for this window: the menus', or up to twice it while everything is
 * in sight and stays where it was (two columns, each name beside its choice). */
static void grow(void)
{
    const int least = Menu_Scale() * 100;
    Layout l;
    int wide, side;
    scroll = 0;
    unit = least;
    if (width < 1 || height < 1) return;
    arrange(&l);
    wide = l.wide;
    side = l.side;
    for (unit = 2 * least; unit > least; unit -= 5) {
        arrange(&l);
        if (l.wide == wide && l.side == side && l.content <= l.view.h && l.title.h >= U(l.wide ? 84 : 56)) break;
    }
}

typedef struct { Rect box, view, close; int content; } ListLayout;
static int entry_height(const ListLayout *l, int at)
{
    const char *about = entry_about(at);
    int lines = *about ? wrapped(0, 0, l->view.w - U(38), about, SMALL, LINE, 0) : 0;
    return max(max(touch, U(30)), U(24) + lines * LINE + (lines ? U(8) : 0));
}
static void arrange_list(const Layout *l, ListLayout *out)
{
    int i, h = control_h();
    out->box = l->wide ? l->room : rect(U(8), U(8), width - U(16), height - U(16));
    out->close = rect(out->box.x + out->box.w - h - U(6), out->box.y + U(6), h, h);
    out->view = rect(out->box.x + U(8), out->box.y + h + U(12), out->box.w - U(16), out->box.h - h - U(20));
    out->content = 0;
    for (i = 0; i < list_count(); i++) out->content += entry_height(out, i) + U(4);
}
static Rect entry_rect(const ListLayout *l, int at)
{
    int i, y = l->view.y - list_scroll;
    for (i = 0; i < at; i++) y += entry_height(l, i) + U(4);
    return rect(l->view.x, y, l->view.w, entry_height(l, at));
}
static int most_list_scroll(const ListLayout *l) { return max(0, l->content - U(4) - l->view.h); }

static Target target(int item, int part)
{
    Target t = {item, part};
    return t;
}
static Target target_at(int x, int y)
{
    Layout l;
    int i;
    arrange(&l);
    if (list) {
        ListLayout all;
        arrange_list(&l, &all);
        if (inside(all.close, x, y)) return target(IT_CLOSE, 0);
        if (inside(all.view, x, y))
            for (i = 0; i < list_count(); i++)
                if (inside(entry_rect(&all, i), x, y)) return target(IT_ENTRY, i);
        return target(inside(all.box, x, y) ? IT_COVERED : IT_CLOSE, 0);
    }
    if (inside(l.play, x, y)) return target(IT_PLAY, 0);
    if (inside(l.mods, x, y)) return target(IT_MODS, 0);
    if (inside(l.controls, x, y)) return target(IT_CONTROLS, 0);
    if (inside(l.quit, x, y)) return target(IT_QUIT, 0);
    if (!inside(l.view, x, y)) return target(IT_NONE, 0);
    for (i = 0; i < 3; i++) if (inside(l.level[i], x, y)) return target(IT_LEVEL, i);
    for (i = 0; i < DROPS; i++) if (inside(l.drop[i], x, y)) return target(IT_DROPS, i);
    for (i = 0; i < SPEEDS; i++) if (inside(l.speed[i], x, y)) return target(IT_SPEED, i);
    if (inside(l.language, x, y)) return target(IT_LANGUAGE, 0);
    for (i = 0; i < CHECKS; i++) if (inside(l.check[i], x, y)) return target(checks[i].item, 0);
    return target(IT_NONE, 0);
}

/* --- the picture -------------------------------------------------------- */

static int hot(int item, int part) { return same(hover, target(item, part)) || same(pressed, target(item, part)); }
static void ring(Rect r, int radius)
{
    box(rect(r.x - U(3), r.y - U(3), r.w + U(6), r.h + U(6)), radius + U(3), max(U(2), 2), GOLD_LIGHT, 255);
}
static void chip(Rect r, const char *text, int chosen, int off, int is_hot)
{
    if (chosen) shaded_box(r, U(6), off ? 0x8E8B9A : GOLD_LIGHT, off ? 0x6E6B7A : GOLD);
    else {
        box(r, U(6), 0, is_hot && !off ? CHIP_HOT : CHIP, off ? 130 : 235);
        box(r, U(6), HAIR, EDGE, 255);
    }
    centred(r, text, BODY, chosen ? INK : off ? 0x86849A : WHITE);
}
static void arrow(Rect r, int right, uint32_t color)
{
    float x = (float)r.x + (float)r.w * 0.5f, y = (float)r.y + (float)r.h * 0.5f, s = (float)U(6), way = right ? 1 : -1;
    stroke(x - way * s * 0.45f, y - s, x + way * s * 0.45f, y, (float)U(2), color);
    stroke(x + way * s * 0.45f, y, x - way * s * 0.45f, y + s, (float)U(2), color);
}
static void opens_list(Rect r, uint32_t color)
{
    float x = (float)(r.x + r.w - U(16)), y = (float)r.y + (float)r.h * 0.5f, s = (float)U(5);
    stroke(x - s, y - s * 0.4f, x, y + s * 0.5f, (float)U(2), color);
    stroke(x, y + s * 0.5f, x + s, y - s * 0.4f, (float)U(2), color);
}
static void tick(Rect r, uint32_t color)
{
    float x = (float)r.x, y = (float)r.y, s = (float)r.w;
    stroke(x + s * 0.22f, y + s * 0.52f, x + s * 0.42f, y + s * 0.72f, s * 0.14f, color);
    stroke(x + s * 0.42f, y + s * 0.72f, x + s * 0.78f, y + s * 0.30f, s * 0.14f, color);
}
static void scrollbar(Rect view, int at, int most, int edge)
{
    int bar = view.h * view.h / max(view.h + most, 1), y;
    if (most <= 0) return;
    bar = max(bar, U(20));
    y = view.y + (view.h - bar) * at / most;
    box(rect(edge, y, U(3), bar), U(2), 0, GOLD, 170);
}

/* The part of the canvas inside r, to draw in with nothing outside it. */
static MenuCanvas window_on(MenuCanvas *whole, Rect r)
{
    MenuCanvas part = *whole;
    int x = within(r.x, 0, whole->width), y = within(r.y, 0, whole->height);
    part.pixels += (size_t)y * (size_t)whole->stride + (size_t)x;
    part.width = within(r.x + r.w, x, whole->width) - x;
    part.height = within(r.y + r.h, y, whole->height) - y;
    return part;
}
static Rect moved(Rect r, Rect from) { return rect(r.x - from.x, r.y - from.y, r.w, r.h); }

static void draw_title(Rect r)
{
    static const char *const name = "Yu-Gi-Oh!", *const game = "FORBIDDEN MEMORIES";
    int big = fitted(name, min(r.h * 44 / 100, U(40)), r.w), next = fitted(game, big / 2, r.w), y = r.y + big * 6 / 10;
    int x = r.x + (width >= height ? 0 : (r.w - text_w(name, big)) / 2);
    int drop = max(1, big / 18);
    text_at(x + drop, y + drop, name, big, 0x140A1E);
    text_at(x, y, name, big, GOLD);
    text_at(x + 1, y, name, big, GOLD); /* a little heavier */
    y += big / 2 + next * 7 / 10;
    x = r.x + (width >= height ? 0 : (r.w - text_w(game, next)) / 2);
    text_at(x + max(1, drop / 2), y + max(1, drop / 2), game, next, 0x140A1E);
    text_at(x, y, game, next, WHITE);
    y += next / 2 + SMALL;
    if (y + SMALL / 2 <= r.y + r.h) {
        const char *edition = Ui_Text("Recompiled edition");
        text_at(r.x + (width >= height ? 0 : (r.w - text_w(edition, SMALL)) / 2), y, edition, SMALL, DIM);
    }
}

/* What the rows are drawn in: the view and a little of the pane around it, so
 * that the ring around a row at its edge is whole. */
static Rect seen(const Layout *l) { return rect(l->view.x - U(5), l->view.y - U(5), l->view.w + U(10), l->view.h + U(10)); }

static void draw_rows(const Layout *l)
{
    static const int items[] = {IT_LEVEL, IT_DROPS, IT_SPEED, IT_LANGUAGE};
    const Rect from = seen(l);
    const char *locked_by;
    int i, lock = drops_lock(&locked_by);
    for (i = 0; i < 4; i++) {
        Rect row = moved(l->rows[i], from);
        const char *name = row_name(items[i]);
        text_at(row.x, row.y + U(9), cut(name, BODY, l->label_w), BODY, GOLD_LIGHT);
        if (l->side) wrapped(row.x, row.y + U(20), l->label_w, row_help(items[i]), SMALL, LINE, DIM);
        else if (i != ROW_LEVEL)
            wrapped(row.x, row.y + U(20) + control_h() + U(3), l->label_w, row_help(items[i]), SMALL, LINE, DIM);
    }
    for (i = 0; i < 3; i++) {
        Rect r = moved(l->level[i], from);
        if (i) {
            chip(r, "", 0, 0, hot(IT_LEVEL, i));
            arrow(r, i == 2, WHITE);
        } else {
            box(r, U(6), 0, hot(IT_LEVEL, 0) ? CHIP_HOT : CHIP, 235);
            box(r, U(6), HAIR, GOLD, 255);
            r.w -= U(22);
            centred(r, Ui_Text(AiLevels_Name(setting(SET_DIFFICULTY))), U(14), WHITE);
            r.w += U(22);
            opens_list(r, GOLD);
        }
    }
    wrapped(l->control_x - from.x, l->about_y - from.y, l->control_w, Ui_Text(AiLevels_About(setting(SET_DIFFICULTY))),
            SMALL, LINE, DIM);
    for (i = 0; i < DROPS; i++) {
        char text[40];
        int count = drops[i], shown = lock ? lock : setting(SET_CARD_DROPS);
        snprintf(text, sizeof(text), "%s", Ui_Text(count == 1 ? "1 card" : count == 3 ? "3 cards" : "5 cards"));
        chip(moved(l->drop[i], from), text, shown == count, lock != 0, hot(IT_DROPS, i));
    }
    for (i = 0; i < SPEEDS; i++)
        chip(moved(l->speed[i], from), Ui_Text(speed_names[i]), setting(SET_SPEED) == speeds[i], 0, hot(IT_SPEED, i));
    {
        Rect r = moved(l->language, from);
        box(r, U(6), 0, hot(IT_LANGUAGE, 0) ? CHIP_HOT : CHIP, 235);
        box(r, U(6), HAIR, EDGE, 255);
        r.w -= U(22);
        centred(r, Language_Label(setting(SET_LANGUAGE)), BODY, WHITE);
        r.w += U(22);
        opens_list(r, DIM);
    }
    for (i = 0; i < CHECKS; i++) {
        Rect r = moved(l->check[i], from), mark = rect(r.x, r.y + (r.h - U(18)) / 2, U(18), U(18));
        int on = setting((SettingId)checks[i].setting) != 0;
        if (on) shaded_box(mark, U(4), GOLD_LIGHT, GOLD);
        else {
            box(mark, U(4), 0, hot(checks[i].item, 0) ? CHIP_HOT : CHIP, 235);
            box(mark, U(4), HAIR, EDGE, 255);
        }
        if (on) tick(mark, INK);
        text_at(r.x + U(25), r.y + r.h / 2, cut(Ui_Text(checks[i].name), BODY, r.w - U(25)), BODY, WHITE);
    }
    if (keys && !list) {
        Rect r = rect(0, 0, 0, 0);
        if (focus == IT_LEVEL) r = l->level[0];
        else if (focus == IT_LANGUAGE) r = l->language;
        else if (focus == IT_DROPS) r = rect(l->drop[0].x, l->drop[0].y, l->control_w, l->drop[0].h);
        else if (focus == IT_SPEED) r = rect(l->speed[0].x, l->speed[0].y, l->control_w, l->speed[0].h);
        for (i = 0; i < CHECKS; i++)
            if (focus == checks[i].item) r = rect(l->check[i].x, l->check[i].y + (l->check[i].h - U(24)) / 2, l->check[i].w - U(8), U(24));
        if (r.w) ring(moved(r, from), U(6));
    }
}

static void draw_list(MenuCanvas *canvas, const Layout *l)
{
    ListLayout all;
    MenuCanvas part;
    int i;
    arrange_list(l, &all);
    list_scroll = within(list_scroll, 0, most_list_scroll(&all));
    box(all.box, U(10), 0, PANE, 246);
    box(all.box, U(10), HAIR, GOLD_DARK, 255);
    text_at(all.box.x + U(14), all.close.y + all.close.h / 2,
            cut(Ui_Text(list == IT_LEVEL ? "Choose the difficulty" : "Choose the language"), U(15), all.close.x - all.box.x - U(20)),
            U(15), GOLD_LIGHT);
    chip(all.close, "", 0, 0, hot(IT_CLOSE, 0));
    {
        float x = (float)all.close.x + (float)all.close.w * 0.5f, y = (float)all.close.y + (float)all.close.h * 0.5f;
        float s = (float)U(5);
        stroke(x - s, y - s, x + s, y + s, (float)U(2), WHITE);
        stroke(x + s, y - s, x - s, y + s, (float)U(2), WHITE);
    }
    part = window_on(canvas, all.view);
    to = &part;
    for (i = 0; i < list_count(); i++) {
        Rect whole = entry_rect(&all, i), r = moved(whole, all.view), mark = rect(r.x + U(9), r.y + U(5), U(18), U(18));
        const char *about = entry_about(i);
        int chosen = entry_chosen(i);
        if (r.y + r.h < 0 || r.y > part.height) continue;
        box(r, U(6), 0, chosen ? 0x3B3560 : hot(IT_ENTRY, i) ? CHIP_HOT : CHIP, 235);
        box(r, U(6), HAIR, chosen ? GOLD : EDGE, 255);
        if (!*about) mark.y = r.y + (r.h - mark.h) / 2;
        if (chosen) tick(mark, GOLD_LIGHT);
        text_at(r.x + U(32), mark.y + mark.h / 2, cut(entry_name(i), U(14), r.w - U(38)), U(14), chosen ? GOLD_LIGHT : WHITE);
        if (*about) wrapped(r.x + U(32), r.y + U(24), r.w - U(38), about, SMALL, LINE, DIM);
        if (keys && i == list_focus) box(r, U(6), max(U(2), 2), GOLD_LIGHT, 255);
    }
    to = canvas;
    scrollbar(all.view, list_scroll, most_list_scroll(&all), all.view.x + all.view.w + U(2));
}

void LauncherWindow_Draw(MenuCanvas *canvas)
{
    Layout l;
    MenuCanvas part;
    if (width < 1 || height < 1) return;
    arrange(&l);
    if (scroll != within(scroll, 0, most_scroll(&l))) {
        scroll = within(scroll, 0, most_scroll(&l));
        arrange(&l);
    }
    to = canvas;
    draw_title(l.title);
    shaded_box(l.play, U(10), hot(IT_PLAY, 0) ? 0xFFEFC0 : GOLD_LIGHT, hot(IT_PLAY, 0) ? GOLD_LIGHT : GOLD);
    box(l.play, U(10), HAIR, GOLD_DARK, 255);
    /* In capitals also to be words of its own: a replay's "Play" is another one in Portuguese. */
    centred(l.play, Ui_Text(before_game ? "PLAY" : "CONTINUE"), U(20), INK);
    if (keys && !list && focus == IT_PLAY) ring(l.play, U(10));
    chip(l.mods, Ui_Text("Mods"), 0, 0, hot(IT_MODS, 0));
    chip(l.controls, Ui_Text("Controls"), 0, 0, hot(IT_CONTROLS, 0));
    chip(l.quit, Ui_Text("Quit"), 0, 0, hot(IT_QUIT, 0));
    if (keys && !list && focus >= IT_MODS && focus <= IT_QUIT)
        ring(focus == IT_MODS ? l.mods : focus == IT_CONTROLS ? l.controls : l.quit, U(6));
    {
        const char *line = Ui_Text(asked ? "Press again to quit" : Update_VersionLabel());
        text_at(l.mods.x, l.foot, cut(line, asked ? BODY : U(10), l.quit.x + l.quit.w - l.mods.x), asked ? BODY : U(10),
                asked ? GOLD_LIGHT : DIM);
    }
    if (list) {
        draw_list(canvas, &l);
        return;
    }
    box(l.pane, U(10), 0, PANE, 205);
    box(l.pane, U(10), HAIR, EDGE, 200);
    part = window_on(canvas, seen(&l));
    to = &part;
    draw_rows(&l);
    to = canvas;
    scrollbar(l.view, scroll, most_scroll(&l), l.pane.x + l.pane.w - U(6));
}

/* --- choosing ----------------------------------------------------------- */

static void open_list(int which)
{
    Layout l;
    ListLayout all;
    Rect r;
    int i;
    list = which;
    list_scroll = 0;
    language_count = 0;
    for (i = 0; i < LANGUAGE_COUNT; i++)
        if (Language_Available(i)) languages[language_count++] = i;
    list_focus = 0;
    for (i = 0; i < list_count(); i++)
        if (entry_chosen(i)) list_focus = i;
    /* The chosen one in sight, in the middle where there is room. */
    arrange(&l);
    arrange_list(&l, &all);
    r = entry_rect(&all, list_focus);
    list_scroll = within(r.y - all.view.y - (all.view.h - r.h) / 2, 0, most_list_scroll(&all));
}
static void step_level(int way)
{
    int count = levels();
    set(SET_DIFFICULTY, AiLevels_Listed((level_place() + way + count) % count));
}
static void step(int item, int way)
{
    int i, at = 0;
    const char *name;
    if (item == IT_LEVEL) step_level(way);
    else if (item == IT_DROPS && !drops_lock(&name)) {
        /* From a number of the player's own (settings.txt takes 1 to 99) to the nearest of these. */
        for (i = 0; i < DROPS; i++) if (drops[i] <= setting(SET_CARD_DROPS)) at = i;
        set(SET_CARD_DROPS, drops[within(at + way, 0, DROPS - 1)]);
    } else if (item == IT_SPEED) {
        for (i = 0; i < SPEEDS; i++) if (speeds[i] == setting(SET_SPEED)) at = i;
        set(SET_SPEED, speeds[within(at + way, 0, SPEEDS - 1)]);
    }
}
static void choose_entry(int at)
{
    if (at < 0 || at >= list_count()) return;
    if (list == IT_LEVEL) set(SET_DIFFICULTY, AiLevels_Listed(at));
    else if (before_game) set(SET_LANGUAGE, languages[at]); /* no text of the game's is read yet */
    else Menu_ChooseLanguage(languages[at]);                /* asks about the restart, over the launcher */
    list = 0;
}
static void activate(Target t)
{
    const char *name;
    int i;
    switch (t.item) {
    case IT_PLAY: action = LAUNCHER_PLAY; break;
    case IT_MODS: action = LAUNCHER_MODS; break;
    case IT_CONTROLS: action = LAUNCHER_CONTROLS; break;
    case IT_QUIT: action = LAUNCHER_QUIT; break;
    case IT_LEVEL:
        if (t.part) step_level(t.part == 1 ? -1 : 1);
        else open_list(IT_LEVEL);
        break;
    case IT_DROPS: if (!drops_lock(&name)) set(SET_CARD_DROPS, drops[t.part]); break;
    case IT_SPEED: set(SET_SPEED, speeds[t.part]); break;
    case IT_LANGUAGE: open_list(IT_LANGUAGE); break;
    case IT_ENTRY: choose_entry(t.part); break;
    case IT_CLOSE: list = 0; break;
    default:
        for (i = 0; i < CHECKS; i++)
            if (checks[i].item == t.item) set((SettingId)checks[i].setting, !setting((SettingId)checks[i].setting));
        break;
    }
}

/* The focus's row in sight. */
static void show_focus(void)
{
    Layout l;
    Rect r;
    int i;
    arrange(&l);
    if (list) {
        ListLayout all;
        arrange_list(&l, &all);
        r = entry_rect(&all, list_focus);
        if (r.y < all.view.y) list_scroll -= all.view.y - r.y;
        else if (r.y + r.h > all.view.y + all.view.h) list_scroll += r.y + r.h - all.view.y - all.view.h;
        list_scroll = within(list_scroll, 0, most_list_scroll(&all));
        return;
    }
    if (focus >= IT_LEVEL && focus <= IT_LANGUAGE) r = l.rows[focus - IT_LEVEL];
    else {
        for (i = 0; i < CHECKS && checks[i].item != focus; i++) {}
        if (i == CHECKS) return;
        r = l.check[i];
    }
    if (r.y < l.view.y || r.h > l.view.h) scroll -= l.view.y - r.y;
    else if (r.y + r.h > l.view.y + l.view.h) scroll += r.y + r.h - l.view.y - l.view.h;
    scroll = within(scroll, 0, most_scroll(&l));
}
/* Up and Down go through everything in the order it is on the screen. */
static void move_focus(int way)
{
    static const unsigned char across[] = {IT_PLAY, IT_LEVEL, IT_DROPS, IT_SPEED, IT_LANGUAGE, IT_SHOW, IT_INTRO,
                                           IT_FUSION, IT_MODS, IT_CONTROLS, IT_QUIT};
    static const unsigned char down[] = {IT_LEVEL, IT_DROPS, IT_SPEED, IT_LANGUAGE, IT_SHOW, IT_INTRO, IT_FUSION,
                                         IT_PLAY, IT_MODS, IT_CONTROLS, IT_QUIT};
    const unsigned char *order;
    Layout l;
    int i, count = (int)sizeof(down), at = 0;
    arrange(&l);
    order = l.wide ? across : down;
    for (i = 0; i < count; i++) if (order[i] == focus) at = i;
    focus = order[(at + way + count) % count];
}
static void press_key(MenuKey key)
{
    int was = asked;
    /* The first key after a pointer shows where the focus is; it does not move it. */
    int shows = !keys && (key == MENU_KEY_UP || key == MENU_KEY_DOWN || key == MENU_KEY_LEFT || key == MENU_KEY_RIGHT);
    keys = 1;
    asked = 0;
    if (list) {
        ListLayout all;
        Layout l;
        int count = list_count(), page;
        arrange(&l);
        arrange_list(&l, &all);
        page = max(1, all.view.h * count / max(all.content, 1) - 1);
        if (key == MENU_KEY_ESCAPE) { list = 0; return; }
        if (key == MENU_KEY_ENTER) { choose_entry(list_focus); return; }
        if (key == MENU_KEY_UP) list_focus = (list_focus + count - 1) % count;
        else if (key == MENU_KEY_DOWN || key == MENU_KEY_TAB) list_focus = (list_focus + 1) % count;
        else if (key == MENU_KEY_PAGE_UP) list_focus = max(0, list_focus - page);
        else if (key == MENU_KEY_PAGE_DOWN) list_focus = min(count - 1, list_focus + page);
        else if (key == MENU_KEY_HOME) list_focus = 0;
        else if (key == MENU_KEY_END) list_focus = count - 1;
        show_focus();
        return;
    }
    if (key == MENU_KEY_ESCAPE) {
        if (!before_game) action = LAUNCHER_PLAY; /* back to the game */
        else if (was) action = LAUNCHER_QUIT;
        else {
            asked = 1;
            focus = IT_QUIT;
        }
        return;
    }
    if (shows) { show_focus(); return; }
    if (key == MENU_KEY_ENTER) {
        if (focus == IT_DROPS || focus == IT_SPEED) { /* round and round */
            int before = setting(focus == IT_DROPS ? SET_CARD_DROPS : SET_SPEED);
            step(focus, 1);
            if (setting(focus == IT_DROPS ? SET_CARD_DROPS : SET_SPEED) == before) {
                const char *name;
                if (focus == IT_SPEED) set(SET_SPEED, speeds[0]);
                else if (!drops_lock(&name)) set(SET_CARD_DROPS, drops[0]);
            }
        } else activate(target(focus, 0));
        return;
    }
    if (key == MENU_KEY_UP) move_focus(-1);
    else if (key == MENU_KEY_DOWN || key == MENU_KEY_TAB) move_focus(1);
    else if (key == MENU_KEY_LEFT || key == MENU_KEY_RIGHT) {
        int way = key == MENU_KEY_RIGHT ? 1 : -1;
        if (focus >= IT_LEVEL && focus <= IT_SPEED) step(focus, way);
        else move_focus(way);
    }
    show_focus();
}

/* --- as the panel has it ------------------------------------------------ */

void LauncherWindow_SetBeforeGame(int before) { before_game = before != 0; }

void LauncherWindow_Init(void)
{
    touch = Menu_TouchTarget();
    grow();
    hover = pressed = target(IT_NONE, 0);
    list = asked = 0;
    action = LAUNCHER_NOTHING;
    redraws = 1;
}
void LauncherWindow_Resize(int w, int h)
{
    touch = Menu_TouchTarget();
    width = w;
    height = h;
    grow();
    redraws = 1;
}
int LauncherWindow_Redraws(void) { return redraws; }

static int closing(void) { return action != LAUNCHER_NOTHING; }

int LauncherWindow_Event(const MenuEvent *event)
{
    Target at;
    redraws = 1;
    switch (event->type) {
    case MENU_EVENT_MOTION:
        at = target_at(event->x, event->y);
        redraws = !same(at, hover);
        hover = at;
        break;
    case MENU_EVENT_LEAVE:
        redraws = hover.item != IT_NONE;
        hover = target(IT_NONE, 0);
        break;
    case MENU_EVENT_BUTTON_DOWN:
        if (event->button != 1) break;
        keys = asked = 0;
        pressed = hover = target_at(event->x, event->y);
        break;
    case MENU_EVENT_BUTTON_UP:
        if (event->button != 1) break;
        at = target_at(event->x, event->y);
        if (at.item && same(at, pressed)) {
            if (at.item != IT_ENTRY && at.item != IT_CLOSE && at.item != IT_COVERED) focus = at.item;
            activate(at);
        }
        pressed = target(IT_NONE, 0);
        hover = target_at(event->x, event->y);
        break;
    case MENU_EVENT_WHEEL:
        LauncherWindow_Drag(event->x, event->y, event->wheel * U(40));
        break;
    case MENU_EVENT_KEY_DOWN:
        if (event->key == MENU_KEY_OTHER) redraws = 0;
        else press_key(event->key);
        break;
    default:
        redraws = 0;
        break;
    }
    return closing();
}

int LauncherWindow_Pad(uint16_t bits)
{
    static const struct { uint16_t bit; MenuKey key; } keyed[] = {
        {0x0010, MENU_KEY_UP}, {0x0020, MENU_KEY_RIGHT}, {0x0040, MENU_KEY_DOWN}, {0x0080, MENU_KEY_LEFT},
        {BUTTON_LAYOUT_CROSS, MENU_KEY_ENTER}, {BUTTON_LAYOUT_CIRCLE, MENU_KEY_ESCAPE}};
    unsigned i;
    bits = ButtonLayout_Apply(bits, 0, Settings_Get(SET_JP_BUTTONS));
    redraws = bits != 0;
    for (i = 0; i < sizeof(keyed) / sizeof(keyed[0]) && !closing(); i++)
        if (bits & keyed[i].bit) press_key(keyed[i].key);
    if (bits & 0x0008 && !list && !closing()) action = LAUNCHER_PLAY; /* Start */
    return closing();
}

void LauncherWindow_Drag(int x, int y, int dy)
{
    Layout l;
    int before = list ? list_scroll : scroll;
    arrange(&l);
    if (list) {
        ListLayout all;
        arrange_list(&l, &all);
        list_scroll = within(list_scroll - dy, 0, most_list_scroll(&all));
    } else if (inside(l.pane, x, y)) scroll = within(scroll - dy, 0, most_scroll(&l));
    pressed = target(IT_NONE, 0);
    redraws = before != (list ? list_scroll : scroll);
}

int LauncherWindow_RequestClose(void)
{
    action = before_game ? LAUNCHER_QUIT : LAUNCHER_PLAY;
    return 1;
}

LauncherAction LauncherWindow_TakeAction(void)
{
    LauncherAction taken = action;
    action = LAUNCHER_NOTHING;
    return taken;
}

int LauncherWindow_Locate(int id, int *x, int *y)
{
    Layout l;
    Rect r = {0, 0, 0, 0}, in;
    arrange(&l);
    in = l.view;
    if (list) {
        ListLayout all;
        arrange_list(&l, &all);
        in = all.view;
        if (id == LAUNCHER_UI_LIST_CLOSE) r = in = all.close;
        else if (id >= LAUNCHER_UI_ENTRY && id < LAUNCHER_UI_ENTRY + list_count()) r = entry_rect(&all, id - LAUNCHER_UI_ENTRY);
    } else if (id == LAUNCHER_UI_PLAY) r = in = l.play;
    else if (id == LAUNCHER_UI_MODS) r = in = l.mods;
    else if (id == LAUNCHER_UI_CONTROLS) r = in = l.controls;
    else if (id == LAUNCHER_UI_QUIT) r = in = l.quit;
    else if (id >= LAUNCHER_UI_LEVEL && id <= LAUNCHER_UI_LEVEL_NEXT) r = l.level[id - LAUNCHER_UI_LEVEL];
    else if (id >= LAUNCHER_UI_DROPS && id < LAUNCHER_UI_SPEED) r = l.drop[id - LAUNCHER_UI_DROPS];
    else if (id >= LAUNCHER_UI_SPEED && id < LAUNCHER_UI_LANGUAGE) r = l.speed[id - LAUNCHER_UI_SPEED];
    else if (id == LAUNCHER_UI_LANGUAGE) r = l.language;
    else if (id >= LAUNCHER_UI_SHOW && id <= LAUNCHER_UI_FUSION) r = l.check[id - LAUNCHER_UI_SHOW];
    *x = r.x + r.w / 2;
    *y = r.y + r.h / 2;
    return r.w > 0 && inside(in, *x, *y);
}
