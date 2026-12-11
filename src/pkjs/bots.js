// Grok Bot chats: order, icons, and the text read_grok_bot returns.
// No Pebble globals, so test/bots.test.js can run it under Node.

var SHAPES = [
  'blob', 'pebble', 'bean', 'egg', 'squircle', 'tablet', 'capsule', 'cylinder',
  'hex', 'gem', 'crystal', 'wedge', 'shield', 'dome', 'arch', 'cloud',
  'teardrop', 'leaf', 'square', 'sparkle', 'clover', 'flower', 'heart', 'house',
  'star', 'pumpkin', 'turkey'
];
// open-bot-avatar's plain body when the plugin sends no shape, or one we have no art for.
var FALLBACK_SHAPE = 'blob';
var MAX_BOTS = 10;
var ID_LEN = 48;
var NAME_LEN = 18;

function textOf(property) {
  if (!property) return '';
  if (property.shortText && property.shortText.text) return String(property.shortText.text);
  return '';
}

/** A shape name from agent/chats, or the blob when it is missing or not one we can draw. */
function shapeFor(shape) {
  return SHAPES.indexOf(String(shape || '')) >= 0 ? String(shape) : FALLBACK_SHAPE;
}

/** Favorites, when any are saved, else every bot. Hidden bots and, if asked, groups stay out. */
function visibleBots(bots, settings) {
  var prefs = settings || {};
  var hidden = {};
  var fav = {};
  (prefs.hidden || []).forEach(function (id) { hidden[id] = true; });
  (prefs.favorites || []).forEach(function (id) { fav[id] = true; });
  var wantFav = (prefs.favorites || []).length > 0;
  return (bots || []).filter(function (bot) {
    if (!bot || !bot.id || hidden[bot.id]) return false;
    if (prefs.hideGroups && bot.group) return false;
    if (wantFav && !fav[bot.id]) return false;
    return true;
  });
}

function flagOf(property) {
  return !!(property && property.boolean && property.boolean.value);
}

function parseChats(envelope) {
  return ((envelope && envelope.instances) || []).map(function (inst) {
    var props = (inst && inst.properties) || {};
    return {
      id: String(inst.instanceId || ''),
      name: textOf(props.name) || 'Bot',
      shape: textOf(props.shape) || textOf(props.avatarShape) || '',
      color: textOf(props.color) || textOf(props.avatarColor) || '',
      group: flagOf(props.group),
      unread: Number(textOf(props.unread)) || (flagOf(props.hasUnread) ? 1 : 0),
      hasUnread: flagOf(props.hasUnread),
      latestId: ''
    };
  }).filter(function (bot) { return bot.id && bot.id !== 'undefined'; });
}

function parseConfiguredName(envelope) {
  var inst = envelope && envelope.instances && envelope.instances[0];
  return textOf(inst && inst.properties && inst.properties.name);
}

/** The default bot (matched by name) is first. Everyone else keeps the plugin's order. */
function orderBots(bots, defaultName) {
  var list = (bots || []).slice();
  var want = String(defaultName || '').toLowerCase();
  if (!want) return list;
  var index = -1;
  for (var i = 0; i < list.length; i++) {
    if (String(list[i].name || '').toLowerCase() === want) { index = i; break; }
  }
  if (index > 0) list.unshift(list.splice(index, 1)[0]);
  return list;
}

function withIcons(bots) {
  return (bots || []).map(function (bot) {
    return {
      id: bot.id,
      name: bot.name,
      shape: shapeFor(bot.shape),
      color: bot.color || 'black',
      group: !!bot.group,
      unread: bot.unread | 0,
      hasUnread: !!bot.hasUnread,
      latestId: bot.latestId || ''
    };
  });
}

var REPLY_CAP = 1800;
var REPLY_CHUNK = 160;

/** Parts that fit in one AppMessage. `more` means the watch buffer was not enough. */
function chunkReply(text) {
  var body = String(text || '');
  var more = body.length > REPLY_CAP;
  if (more) body = body.slice(0, REPLY_CAP);
  var parts = [];
  if (!body) parts.push('');
  for (var i = 0; i < body.length; i += REPLY_CHUNK) parts.push(body.slice(i, i + REPLY_CHUNK));
  return { parts: parts, more: more };
}

/** Prefer the structured transcript. The text-only form is bot replies, oldest first. */
function turnsFrom(res) {
  var parsed = null;
  if (res && res.semanticResult) {
    try { parsed = JSON.parse(res.semanticResult); } catch (e) { parsed = null; }
  }
  if (parsed && parsed.type === 'TRANSCRIPT' && Array.isArray(parsed.turns)) {
    return parsed.turns.filter(function (t) { return t && (t.role === 'user' || t.role === 'bot') && t.text; });
  }
  return splitReplies(res && res.text).map(function (text) { return { role: 'bot', text: text, at: null, id: '' }; });
}

function packHistory(turns) {
  return (turns || []).slice(-8).map(function (turn) {
    var role = turn.role === 'user' ? 'u' : 'b';
    var at = turn.at ? Math.floor(Number(turn.at) / 1000) : 0;
    var text = String(turn.text || '').replace(/[\r\n\t]+/g, ' ').slice(0, 70);
    return role + '\t' + at + '\t' + text;
  }).join('\n');
}

function shownUnread(bot, seen) {
  if (!bot) return 0;
  seen = seen || {};
  var counts = seen.counts || {};
  var ids = seen.ids || {};
  var backend = bot.unread | 0;
  var seenCount = counts[bot.id] || 0;
  var fromBackend = backend > seenCount ? backend - seenCount : 0;
  if (!fromBackend && bot.hasUnread && !seenCount) fromBackend = 1;
  var latest = bot.latestId || '';
  var fromId = latest && ids[bot.id] !== latest ? 1 : 0;
  return Math.max(fromBackend, fromId);
}

function markSeen(seen, bot) {
  seen = seen || {};
  if (!seen.counts) seen.counts = {};
  if (!seen.ids) seen.ids = {};
  if (bot && bot.id) {
    seen.counts[bot.id] = bot.unread | 0;
    if (bot.latestId) seen.ids[bot.id] = bot.latestId;
  }
  return seen;
}

function clip(text, max) {
  text = String(text || '');
  return text.length > max ? text.slice(0, max) : text;
}

/** As many bots as fit in one app message, always keeping the selected id. */
function fitBots(bots, selectedId) {
  var chosen = null;
  var rest = [];
  (bots || []).forEach(function (bot) {
    if (!chosen && selectedId && bot.id === selectedId) chosen = bot;
    else rest.push(bot);
  });
  var ordered = chosen ? [chosen].concat(rest) : rest.slice();
  // Put the chosen bot back in its real position after we know who fits: keep list order,
  // but if the selected bot would be cut off, swap it into the last slot.
  var source = (bots || []).slice();
  var out = [];
  var used = 0;
  function lineOf(bot) {
    return clip(bot.id, ID_LEN) + '\t' + clip(bot.name, NAME_LEN) + '\t' + bot.shape + '\t' + (bot.unread | 0);
  }
  for (var i = 0; i < source.length && out.length < MAX_BOTS; i++) {
    var line = lineOf(source[i]);
    if (used + line.length + 1 > 700) break;
    out.push(source[i]);
    used += line.length + 1;
  }
  if (chosen && !out.some(function (bot) { return bot.id === chosen.id; })) {
    if (out.length === MAX_BOTS) out.pop();
    out.push(chosen);
  }
  return out.length ? out : ordered.slice(0, MAX_BOTS);
}

function packBots(bots) {
  return (bots || []).map(function (bot) {
    return clip(bot.id, ID_LEN) + '\t' + clip(bot.name, NAME_LEN) + '\t' + (bot.shape || FALLBACK_SHAPE) + '\t' + (bot.unread | 0);
  }).join('\n');
}

/**
 * read_grok_bot text is "<bot>: <reply>\n\n<reply>...".
 * "has no replies yet" is empty. The leading "<bot>: " is dropped from the first reply.
 */
function splitReplies(text) {
  var body = String(text || '').trim();
  if (!body || /has no replies yet\.?$/i.test(body)) return [];
  var parts = body.split(/\n\n+/);
  var first = parts[0];
  var colon = first.indexOf(': ');
  if (colon > 0 && colon < 40) parts[0] = first.slice(colon + 2);
  var out = [];
  parts.forEach(function (part) {
    var line = String(part || '').replace(/[\r\n\t]+/g, ' ').trim();
    if (line) out.push(line);
  });
  return out;
}

function pluginError(code) {
  if (code === 'AUTH_REQUIRED') return 'Sign in to Grok Bot in the Pebble app.';
  if (code === 'PLUGIN_UNAVAILABLE') return 'Grok Bot is unavailable. Check the plugin is installed.';
  if (code === 'PERMISSION_DENIED') return 'Allow GrokBot to use Grok Bot in the Pebble app.';
  if (code === 'INVALID_ARGS') return 'That bot is not available. Pick another.';
  return 'Grok Bot failed. Try again.';
}

module.exports = {
  SHAPES: SHAPES,
  FALLBACK_SHAPE: FALLBACK_SHAPE,
  shapeFor: shapeFor,
  visibleBots: visibleBots,
  parseChats: parseChats,
  parseConfiguredName: parseConfiguredName,
  orderBots: orderBots,
  withIcons: withIcons,
  fitBots: fitBots,
  packBots: packBots,
  chunkReply: chunkReply,
  turnsFrom: turnsFrom,
  packHistory: packHistory,
  shownUnread: shownUnread,
  markSeen: markSeen,
  splitReplies: splitReplies,
  pluginError: pluginError
};
