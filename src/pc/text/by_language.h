#ifndef MEMORIES_PC_TEXT_BY_LANGUAGE_H
#define MEMORIES_PC_TEXT_BY_LANGUAGE_H
/* A text a mod gives once for every language, or once for each: "Mana", or
 * {"en": "Thief King Bakura", "pt": "Bakura, o Ladrão"}, by the codes of
 * Language_Code. A language it does not have reads the "en" one, else the
 * first. */
#include "language.h"
#include "pc/mods/json.h"

static inline const JsonValue *ByLanguage(const JsonValue *value)
{
    const JsonValue *mine;
    if (Json_TypeOf(value) != JSON_OBJECT) return value;
    mine = Json_Member(value, Language_Code(Language_Current()));
    if (!mine) mine = Json_Member(value, "en");
    return mine ? mine : Json_At(value, 0);
}

#endif
