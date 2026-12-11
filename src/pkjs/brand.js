// Branding for the phone side: the name, the words you call it by and its app ID. The watch
// side's name and colours are in src/c/brand.h, the art in resources/images (sprite_*.png,
// menu_icon*.png), and the store name and UUID in package.json. A rebrand only touches those.

module.exports = {
  name: 'GrokBot',
  // Prefix for timeline pin IDs and plugin operation IDs, and the log tag.
  // Left as bucky so pins already on the watch stay the same id when the app updates.
  id: 'bucky',
  // This app's UUID; must match "uuid" in package.json. Used to leave this app out of
  // "open ..." matches.
  uuid: '375d3288-1b1b-454d-a25c-869139e2511c',
  // What you call it, as a regex alternation (lower case). Dropped from the start of what you say,
  // so "hey GrokBot, set a timer" works. The old names still count.
  wake: 'grokbot|ari|arie|bucky|buckie|buckey',
  // Extra spoken names for agent plugins, keyed by a word in the plugin's name,
  // like { muse: ['my assistant'] }. "Tell <name> ..." then goes to that agent.
  agentAliases: {},
  // The watch's own colours (THEME_BG and THEME_FG in brand.h) as GColor8 argb bytes,
  // for the settings page's preview.
  colors: { bg: 197, clock: 255 }
};
