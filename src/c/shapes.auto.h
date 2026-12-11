#pragma once
#include <pebble.h>
typedef enum { SHAPE_SM = 0, SHAPE_LG = 1, SHAPE_INV = 2 } ShapeKind;
uint32_t shape_resource(const char *name, ShapeKind kind);
