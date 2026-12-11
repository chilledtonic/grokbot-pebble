#pragma once
#include <pebble.h>

#define BOT_MAX 10
#define BOT_ID_LEN 48
#define BOT_NAME_LEN 20
#define BOT_SHAPE_LEN 12

void bots_init(void);
int bots_count(void);
int bots_index(void);
const char *bots_id(void);
const char *bots_name(void);
const char *bots_shape(void);
int bots_unread(void);
void bots_clear_unread(void);
const char *bots_error(void);
// Packed lines "id\tname\tshape". Replaces the list. force selects index; otherwise the saved id.
void bots_set_packed(const char *text, int index, bool force);
void bots_set_error(const char *text);
void bots_cycle(int delta);
void bots_select(int index);
void bots_list_push(void);
void bots_history_push(void);
void bots_set_history(const char *text);
// Small icon for a list row or the status line. Inverted is the highlighted row.
void bots_draw_icon(GContext *ctx, GRect rect, const char *shape, bool inverted);
// The large silhouette for the conversation sprite. One bitmap, reloaded when the bot changes.
GBitmap *bots_shape_bitmap(void);
void bots_shape_release(void);
