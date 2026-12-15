#define _GNU_SOURCE
#include <dlfcn.h>
#include <string.h>

typedef void *(*IndicatorConstructor)(const char *, const char *, int);

void *app_indicator_new(const char *id, const char *icon, int category) {
    IndicatorConstructor create = (IndicatorConstructor)dlsym(RTLD_NEXT, "app_indicator_new");

    /* i3bar sorts XEmbed icons by class, which comes from the indicator ID. */
    return create(strcmp(id, "pasystray") == 0 ? "audio-output" : id, icon, category);
}
