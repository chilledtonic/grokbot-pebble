const test = require('node:test');
const assert = require('node:assert');
const B = require('../src/pkjs/bots');

test('default bot is listed first, others keep their order', () => {
  const bots = [
    { id: 'a', name: 'Alpha' },
    { id: 'b', name: 'Work' },
    { id: 'c', name: 'Home' }
  ];
  assert.deepEqual(B.orderBots(bots, 'Work').map((b) => b.id), ['b', 'a', 'c']);
  assert.deepEqual(B.orderBots(bots, '').map((b) => b.id), ['a', 'b', 'c']);
  assert.deepEqual(B.orderBots(bots, 'missing').map((b) => b.id), ['a', 'b', 'c']);
});

test('chats use instanceId and the short name', () => {
  const parsed = B.parseChats({
    instances: [
      { instanceId: 'bot-1', properties: { name: { shortText: { text: 'Example' } } } },
      { instanceId: 'bot-2', properties: {} }
    ]
  });
  assert.deepEqual(parsed, [
    { id: 'bot-1', name: 'Example', shape: '', color: '', group: false, unread: 0, hasUnread: false, latestId: '' },
    { id: 'bot-2', name: 'Bot', shape: '', color: '', group: false, unread: 0, hasUnread: false, latestId: '' }
  ]);
  assert.equal(B.parseConfiguredName({ instances: [{ properties: { name: { shortText: { text: 'Example' } } } }] }), 'Example');
});

test('the stock plugin falls back to a blob, bot-only history, and no unread dot', () => {
  const parsed = B.parseChats({
    instances: [{ instanceId: 'bot-1', properties: { name: { shortText: { text: 'Example' } } } }]
  });
  assert.equal(parsed[0].unread, 0);
  assert.equal(parsed[0].hasUnread, false);
  const shown = B.withIcons(parsed)[0];
  assert.equal(shown.shape, 'blob');
  assert.equal(B.shownUnread(shown, {}), 0);
  const turns = B.turnsFrom({ ok: true, text: 'Example: first reply\n\nsecond reply' });
  assert.deepEqual(turns.map((t) => t.role), ['bot', 'bot']);
  assert.equal(B.packHistory(turns), 'b\t0\tfirst reply\nb\t0\tsecond reply');
});

test('a live shape is drawn, and a missing or unknown shape is the blob', () => {
  assert.equal(B.shapeFor('star'), 'star');
  assert.equal(B.shapeFor(''), 'blob');
  assert.equal(B.shapeFor('not-a-shape'), 'blob');
  assert.equal(B.withIcons([{ id: '1', name: 'Example', shape: 'clover', color: '#abc' }])[0].shape, 'clover');
  assert.equal(B.withIcons([{ id: '1', name: 'Example' }])[0].shape, 'blob');
  assert.equal(B.withIcons([{ id: '1', name: 'Example', shape: 'nope' }])[0].shape, 'blob');
});

test('favorites narrow the cycle list, and hidden bots and groups stay out', () => {
  const bots = [
    { id: 'a', name: 'Example' },
    { id: 'b', name: 'Work', group: true },
    { id: 'c', name: 'Home' }
  ];
  assert.deepEqual(B.visibleBots(bots, {}).map((b) => b.id), ['a', 'b', 'c']);
  assert.deepEqual(B.visibleBots(bots, { hideGroups: true }).map((b) => b.id), ['a', 'c']);
  assert.deepEqual(B.visibleBots(bots, { favorites: ['c'] }).map((b) => b.id), ['c']);
  assert.deepEqual(B.visibleBots(bots, { favorites: ['a', 'c'], hidden: ['a'] }).map((b) => b.id), ['c']);
});

test('a long reply is chunked and only notes the phone past the buffer', () => {
  const short = B.chunkReply('hello');
  assert.deepEqual(short.parts, ['hello']);
  assert.equal(short.more, false);
  const long = 'x'.repeat(2000);
  const big = B.chunkReply(long);
  assert.ok(big.parts.length > 1);
  assert.ok(big.parts.every((p) => p.length <= 160));
  assert.equal(big.parts.join('').length, 1800);
  assert.equal(big.more, true);
});

test('history keeps both sides, in order, with timestamps', () => {
  const packed = B.packHistory([
    { role: 'user', text: 'ship it', at: 1700000000000 },
    { role: 'bot', text: 'shipped', at: 1700000060000, id: 'r1' }
  ]);
  assert.equal(packed, 'u\t1700000000\tship it\nb\t1700000060\tshipped');
  const fromText = B.turnsFrom({ ok: true, text: 'Ada: one\n\ntwo' });
  assert.deepEqual(fromText.map((t) => t.role), ['bot', 'bot']);
  const fromStruct = B.turnsFrom({ ok: true, text: 'Ada: one', semanticResult: JSON.stringify({
    type: 'TRANSCRIPT', turns: [{ role: 'user', text: 'hi', at: 5 }, { role: 'bot', text: 'yo', at: 9, id: 'a' }]
  }) });
  assert.equal(fromStruct[0].role, 'user');
  assert.equal(fromStruct[1].id, 'a');
});

test('unread uses the roster and the last reply id, and clears when seen', () => {
  const bot = { id: 'a', unread: 2, hasUnread: true, latestId: 'r9' };
  assert.equal(B.shownUnread(bot, {}), 2);
  const seen = B.markSeen({ counts: {}, ids: {} }, bot);
  assert.equal(B.shownUnread(bot, seen), 0);
  assert.equal(B.shownUnread({ id: 'a', unread: 2, latestId: 'r10' }, seen), 1);
});

test('replies split on blank lines and drop the bot prefix', () => {
  assert.deepEqual(B.splitReplies('Example: hello\n\nsecond reply'), ['hello', 'second reply']);
  assert.deepEqual(B.splitReplies('Example has no replies yet.'), []);
  assert.deepEqual(B.splitReplies(''), []);
});

test('plugin errors are short enough for the watch', () => {
  assert.match(B.pluginError('AUTH_REQUIRED'), /Sign in to Grok Bot/);
  assert.match(B.pluginError('PLUGIN_UNAVAILABLE'), /unavailable/);
  assert.match(B.pluginError('PERMISSION_DENIED'), /Allow GrokBot/);
});
