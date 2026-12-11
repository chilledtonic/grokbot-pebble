#include "app.h"
#include "bots.h"
#include "shapes.auto.h"

#define PERSIST_KEY_BOT_ID 10
#define HISTORY_MAX 8
#define HISTORY_LEN 72

typedef struct {
  char id[BOT_ID_LEN];
  char name[BOT_NAME_LEN];
  char shape[BOT_SHAPE_LEN];
  uint8_t unread;
} Bot;

typedef struct {
  char role;
  int32_t at;
  char text[HISTORY_LEN];
} HistLine;

static Bot s_bots[BOT_MAX];
static int s_count;
static int s_index;
static char s_saved_id[BOT_ID_LEN];
static char s_error[96];
static HistLine s_hist[HISTORY_MAX];
static int s_hist_count;
static bool s_hist_loading;

static Window *s_list;
static MenuLayer *s_list_menu;
static Window *s_hist_win;
static MenuLayer *s_hist_menu;

static void prv_copy(char *dst, size_t n, const char *src) {
  if (!src) src = "";
  snprintf(dst, n, "%s", src);
}

static void prv_persist(void) {
  persist_write_string(PERSIST_KEY_BOT_ID, bots_id());
}

static int prv_find(const char *id) {
  if (!id || !id[0]) return -1;
  for (int i = 0; i < s_count; i++) {
    if (strcmp(s_bots[i].id, id) == 0) return i;
  }
  return -1;
}

void bots_init(void) {
  s_saved_id[0] = '\0';
  if (persist_exists(PERSIST_KEY_BOT_ID)) {
    persist_read_string(PERSIST_KEY_BOT_ID, s_saved_id, sizeof(s_saved_id));
  }
}

int bots_count(void) { return s_count; }
int bots_index(void) { return s_count ? s_index : 0; }

const char *bots_id(void) {
  return s_count ? s_bots[s_index].id : s_saved_id;
}

const char *bots_name(void) {
  return s_count ? s_bots[s_index].name : "";
}

const char *bots_shape(void) {
  return s_count && s_bots[s_index].shape[0] ? s_bots[s_index].shape : "blob";
}

int bots_unread(void) {
  return s_count ? s_bots[s_index].unread : 0;
}

static void prv_seen(void) {
  if (s_count) s_bots[s_index].unread = 0;
  DictionaryIterator *iter;
  if (app_message_outbox_begin(&iter) != APP_MSG_OK) return;
  dict_write_cstring(iter, MESSAGE_KEY_SEEN, bots_id());
  app_message_outbox_send();
}

void bots_clear_unread(void) {
  prv_seen();
  if (s_list_menu) menu_layer_reload_data(s_list_menu);
  home_show_bot();
}

const char *bots_error(void) { return s_error; }

static void prv_tell_phone(void) {
  DictionaryIterator *iter;
  if (app_message_outbox_begin(&iter) != APP_MSG_OK) return;
  dict_write_cstring(iter, MESSAGE_KEY_BOT_ID, bots_id());
  app_message_outbox_send();
}

static void prv_choose(int index, bool tell) {
  if (!s_count) return;
  if (index < 0) index = s_count - 1;
  if (index >= s_count) index = 0;
  s_index = index;
  prv_copy(s_saved_id, sizeof(s_saved_id), s_bots[s_index].id);
  prv_persist();
  if (tell) prv_tell_phone();
  home_show_bot();
}

void bots_set_packed(const char *text, int index, bool force) {
  s_count = 0;
  s_error[0] = '\0';
  const char *p = text ? text : "";
  while (*p && s_count < BOT_MAX) {
    const char *nl = strchr(p, '\n');
    size_t len = nl ? (size_t)(nl - p) : strlen(p);
    char line[BOT_ID_LEN + BOT_NAME_LEN + BOT_SHAPE_LEN + 4];
    if (len >= sizeof(line)) len = sizeof(line) - 1;
    memcpy(line, p, len);
    line[len] = '\0';
    if (line[0]) {
      Bot *bot = &s_bots[s_count];
      char *tab = strchr(line, '\t');
      char *tab2 = tab ? strchr(tab + 1, '\t') : NULL;
      char *tab3 = tab2 ? strchr(tab2 + 1, '\t') : NULL;
      if (tab) *tab = '\0';
      if (tab2) *tab2 = '\0';
      if (tab3) *tab3 = '\0';
      prv_copy(bot->id, sizeof(bot->id), line);
      prv_copy(bot->name, sizeof(bot->name), tab ? tab + 1 : "Bot");
      prv_copy(bot->shape, sizeof(bot->shape), tab2 ? tab2 + 1 : "blob");
      bot->unread = tab3 ? (uint8_t)atoi(tab3 + 1) : 0;
      if (bot->id[0]) s_count++;
    }
    if (!nl) break;
    p = nl + 1;
  }
  if (force && index >= 0 && index < s_count) s_index = index;
  else {
    int saved = prv_find(s_saved_id);
    if (saved >= 0) s_index = saved;
    else if (index >= 0 && index < s_count) s_index = index;
    else s_index = 0;
  }
  if (s_count) {
    prv_copy(s_saved_id, sizeof(s_saved_id), s_bots[s_index].id);
    prv_persist();
  }
  if (s_list_menu) {
    menu_layer_reload_data(s_list_menu);
    if (s_count) menu_layer_set_selected_index(s_list_menu, (MenuIndex){0, s_index}, MenuRowAlignCenter, false);
  }
  home_show_bot();
}

void bots_set_error(const char *text) {
  prv_copy(s_error, sizeof(s_error), text);
  if (s_list_menu) menu_layer_reload_data(s_list_menu);
  if (s_hist_menu) menu_layer_reload_data(s_hist_menu);
  home_show_bot();
}

void bots_cycle(int delta) {
  if (s_count < 2) return;
  prv_choose(s_index + delta, true);
}

void bots_select(int index) {
  prv_choose(index, true);
}

static uint32_t prv_art(const char *shape, ShapeKind kind) {
  uint32_t res = shape_resource(shape && shape[0] ? shape : "blob", kind);
  if (!res) res = shape_resource("blob", kind);
  return res;
}

static GBitmap *s_shape_bmp;
static char s_shape_loaded[BOT_SHAPE_LEN];

GBitmap *bots_shape_bitmap(void) {
  const char *shape = bots_shape();
  if (s_shape_bmp && strcmp(s_shape_loaded, shape) == 0) return s_shape_bmp;
  if (s_shape_bmp) {
    gbitmap_destroy(s_shape_bmp);
    s_shape_bmp = NULL;
  }
  uint32_t res = prv_art(shape, SHAPE_LG);
  if (res) s_shape_bmp = gbitmap_create_with_resource(res);
  prv_copy(s_shape_loaded, sizeof(s_shape_loaded), shape);
  return s_shape_bmp;
}

void bots_shape_release(void) {
  if (s_shape_bmp) gbitmap_destroy(s_shape_bmp);
  s_shape_bmp = NULL;
  s_shape_loaded[0] = '\0';
}

void bots_draw_icon(GContext *ctx, GRect r, const char *shape, bool inverted) {
  uint32_t res = prv_art(shape, inverted ? SHAPE_INV : SHAPE_SM);
  if (!res) return;
  GBitmap *bmp = gbitmap_create_with_resource(res);
  if (!bmp) return;
  graphics_context_set_compositing_mode(ctx, GCompOpSet);
  graphics_draw_bitmap_in_rect(ctx, bmp, r);
  gbitmap_destroy(bmp);
}

static int16_t prv_list_height(MenuLayer *menu, MenuIndex *index, void *ctx) {
  (void)menu; (void)index; (void)ctx;
  return s_count ? 32 : 44;
}

static uint16_t prv_list_rows(MenuLayer *menu, uint16_t section, void *ctx) {
  (void)menu; (void)section; (void)ctx;
  return s_count ? s_count : 1;
}

static void prv_list_draw(GContext *ctx, const Layer *cell, MenuIndex *index, void *data) {
  (void)data;
  GRect bounds = layer_get_bounds(cell);
  if (!s_count) {
    graphics_draw_text(ctx, s_error[0] ? s_error : "No bots yet",
                       fonts_get_system_font(FONT_KEY_GOTHIC_14),
                       grect_inset(bounds, GEdgeInsets(2, 4)),
                       GTextOverflowModeWordWrap, GTextAlignmentCenter, NULL);
    return;
  }
  Bot *bot = &s_bots[index->row];
  bool on = menu_layer_is_index_selected(s_list_menu, index);
  bots_draw_icon(ctx, GRect(4, 6, 20, 20), bot->shape, on);
  graphics_draw_text(ctx, bot->name, fonts_get_system_font(FONT_KEY_GOTHIC_18_BOLD),
                     GRect(28, 4, bounds.size.w - 44, bounds.size.h - 6),
                     GTextOverflowModeTrailingEllipsis, GTextAlignmentLeft, NULL);
  if (bot->unread) {
    graphics_context_set_fill_color(ctx, on ? GColorWhite : GColorBlack);
    graphics_fill_circle(ctx, GPoint(bounds.size.w - 12, bounds.size.h / 2), 4);
  }
}

static void prv_list_select(MenuLayer *menu, MenuIndex *index, void *ctx) {
  (void)menu; (void)ctx;
  if (!s_count) return;
  bots_select(index->row);
  bots_clear_unread();
  window_stack_pop(true);
}

static void prv_list_long(MenuLayer *menu, MenuIndex *index, void *ctx) {
  (void)menu; (void)ctx;
  if (!s_count) return;
  bots_select(index->row);
  bots_history_push();
}

static void prv_list_load(Window *window) {
  Layer *root = window_get_root_layer(window);
  s_list_menu = menu_layer_create(layer_get_bounds(root));
  menu_layer_set_callbacks(s_list_menu, NULL, (MenuLayerCallbacks){
    .get_num_rows = prv_list_rows,
    .draw_row = prv_list_draw,
    .select_click = prv_list_select,
    .select_long_click = prv_list_long,
    .get_cell_height = prv_list_height,
  });
  menu_layer_set_click_config_onto_window(s_list_menu, window);
  if (s_count) menu_layer_set_selected_index(s_list_menu, (MenuIndex){0, s_index}, MenuRowAlignCenter, false);
  layer_add_child(root, menu_layer_get_layer(s_list_menu));
}

static void prv_list_unload(Window *window) {
  menu_layer_destroy(s_list_menu);
  s_list_menu = NULL;
  window_destroy(window);
  s_list = NULL;
}

void bots_list_push(void) {
  if (s_list) return;
  s_list = window_create();
  window_set_window_handlers(s_list, (WindowHandlers){ .load = prv_list_load, .unload = prv_list_unload });
  window_stack_push(s_list, true);
}

static uint16_t prv_hist_rows(MenuLayer *menu, uint16_t section, void *ctx) {
  (void)menu; (void)section; (void)ctx;
  if (s_hist_loading) return 1;
  return s_hist_count ? s_hist_count : 1;
}

static void prv_hist_refresh(void) {
  s_hist_loading = true;
  if (s_count) s_bots[s_index].unread = 0;
  if (s_hist_menu) menu_layer_reload_data(s_hist_menu);
  DictionaryIterator *iter;
  if (app_message_outbox_begin(&iter) != APP_MSG_OK) return;
  dict_write_cstring(iter, MESSAGE_KEY_BOT_ID, bots_id());
  dict_write_cstring(iter, MESSAGE_KEY_SEEN, bots_id());
  dict_write_int8(iter, MESSAGE_KEY_HISTORY_REQ, 1);
  app_message_outbox_send();
}

static void prv_hist_draw(GContext *ctx, const Layer *cell, MenuIndex *index, void *data) {
  (void)data;
  GRect bounds = layer_get_bounds(cell);
  char line[96];
  const char *text = "No replies yet";
  if (s_hist_loading) text = "Loading...";
  else if (!s_hist_count && s_error[0]) text = s_error;
  else if (s_hist_count) {
    HistLine *row = &s_hist[index->row];
    char when[8] = "";
    if (row->at > 0) {
      time_t at = row->at;
      strftime(when, sizeof(when), "%H:%M", localtime(&at));
    }
    snprintf(line, sizeof(line), "%s %s %s", row->role == 'u' ? "You" : "Bot", when, row->text);
    text = line;
  }
  graphics_draw_text(ctx, text, fonts_get_system_font(FONT_KEY_GOTHIC_14),
                     grect_inset(bounds, GEdgeInsets(2, 4)),
                     GTextOverflowModeTrailingEllipsis, GTextAlignmentLeft, NULL);
}

static void prv_hist_select(MenuLayer *menu, MenuIndex *index, void *ctx) {
  (void)menu; (void)index; (void)ctx;
  window_stack_pop(true);
  home_talk();
}

static void prv_hist_long(MenuLayer *menu, MenuIndex *index, void *ctx) {
  (void)menu; (void)index; (void)ctx;
  prv_hist_refresh();
}

static int16_t prv_hist_height(MenuLayer *menu, MenuIndex *index, void *ctx) {
  (void)menu; (void)index; (void)ctx;
  return 36;
}

static void prv_hist_load(Window *window) {
  Layer *root = window_get_root_layer(window);
  s_hist_menu = menu_layer_create(layer_get_bounds(root));
  menu_layer_set_callbacks(s_hist_menu, NULL, (MenuLayerCallbacks){
    .get_num_rows = prv_hist_rows,
    .draw_row = prv_hist_draw,
    .select_click = prv_hist_select,
    .select_long_click = prv_hist_long,
    .get_cell_height = prv_hist_height,
  });
  menu_layer_set_click_config_onto_window(s_hist_menu, window);
  layer_add_child(root, menu_layer_get_layer(s_hist_menu));
  prv_hist_refresh();
}

static void prv_hist_unload(Window *window) {
  menu_layer_destroy(s_hist_menu);
  s_hist_menu = NULL;
  window_destroy(window);
  s_hist_win = NULL;
}

void bots_history_push(void) {
  if (s_hist_win) return;
  s_hist_count = 0;
  s_hist_win = window_create();
  window_set_window_handlers(s_hist_win, (WindowHandlers){ .load = prv_hist_load, .unload = prv_hist_unload });
  window_stack_push(s_hist_win, true);
}

void bots_set_history(const char *text) {
  s_hist_loading = false;
  s_error[0] = '\0';
  s_hist_count = 0;
  const char *p = text ? text : "";
  while (*p && s_hist_count < HISTORY_MAX) {
    const char *nl = strchr(p, '\n');
    size_t len = nl ? (size_t)(nl - p) : strlen(p);
    char line[96];
    if (len >= sizeof(line)) len = sizeof(line) - 1;
    if (len) {
      memcpy(line, p, len);
      line[len] = '\0';
      HistLine *row = &s_hist[s_hist_count];
      char *tab = strchr(line, '\t');
      char *tab2 = tab ? strchr(tab + 1, '\t') : NULL;
      if (tab && tab2) {
        row->role = line[0] == 'u' ? 'u' : 'b';
        row->at = atoi(tab + 1);
        prv_copy(row->text, sizeof(row->text), tab2 + 1);
      } else {
        row->role = 'b';
        row->at = 0;
        prv_copy(row->text, sizeof(row->text), line);
      }
      if (row->text[0]) s_hist_count++;
    }
    if (!nl) break;
    p = nl + 1;
  }
  if (s_hist_menu) menu_layer_reload_data(s_hist_menu);
}
