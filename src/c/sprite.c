// The conversation sprite is the selected bot's silhouette.
#include "app.h"

GBitmap *sprite_frame(SpriteFrame frame) {
  (void)frame;
  return bots_shape_bitmap();
}

void sprite_release(void) {
  bots_shape_release();
}
