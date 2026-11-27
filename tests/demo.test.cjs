const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const { test } = require('node:test');

const template = fs.readFileSync(path.join(__dirname, '../skills/demo/template.html'), 'utf8');
const script = [...template.matchAll(/<script>([\s\S]*?)<\/script>/g)].at(-1)[1];

const THREE_STEPS = `
  const LESSON = { title: 'T', subtitle: 'S', sources: [] };
  const drawn = [];
  const STEPS = [0, 1, 2].map((n) => ({
    title: 'Step title ' + n,
    explain: 'Explanation ' + n,
    draw(ctx, progress) { drawn.push('draw' + n + '@' + progress); },
    drawResult() { drawn.push('result' + n); },
  }));
  window.drawn = drawn;
`;

// A small stand-in for the browser, so the shipped script runs unchanged.
function load({ stored = null, denied = false, pathname = '/lesson-a.html', content = null, extra = '' } = {}) {
  const writes = [];
  const elements = {};
  const frames = [];
  const documentListeners = {};

  const ctx = new Proxy({ measureText: () => ({ width: 20 }) }, {
    get: (target, name) => (name in target ? target[name] : () => {}),
    set: (target, name, value) => { target[name] = value; return true; },
  });

  function makeElement(id) {
    const listeners = {};
    const classes = new Set();
    return {
      id, textContent: '', style: {}, attributes: {}, children: [], disabled: false,
      classList: { toggle: (name, on) => (on ? classes.add(name) : classes.delete(name)), contains: (name) => classes.has(name) },
      setAttribute(name, value) { this.attributes[name] = value; },
      getAttribute(name) { return this.attributes[name]; },
      addEventListener(type, handler) { (listeners[type] ||= []).push(handler); },
      click() { (listeners.click || []).forEach((handler) => handler({})); },
      append(...items) { this.children.push(...items); },
      getBoundingClientRect: () => ({ width: 800 }),
      getContext: () => ctx,
      requestFullscreen: () => Promise.resolve(),
    };
  }

  const storage = {
    getItem(key) { if (denied) throw Error('Storage denied'); writes.push(['read', key]); return stored; },
    setItem(key, value) { if (denied) throw Error('Storage denied'); writes.push(['write', key, value]); },
  };
  const sandbox = {
    window: {
      location: { pathname }, devicePixelRatio: 1,
      matchMedia: () => ({ matches: true }), addEventListener() {},
    },
    localStorage: storage,
    document: {
      title: '', fullscreenElement: null,
      documentElement: makeElement('html'),
      getElementById: (id) => (elements[id] ||= makeElement(id)),
      createElement: (tag) => Object.assign(makeElement(tag), { tag }),
      addEventListener(type, handler) { (documentListeners[type] ||= []).push(handler); },
    },
    getComputedStyle: () => ({ getPropertyValue: () => '#abcdef' }),
    requestAnimationFrame: (callback) => frames.push(callback),
  };
  vm.createContext(sandbox);

  let source = script;
  if (content !== null) {
    source = source.replace(/\/\/ __CONTENT_START__[\s\S]*\/\/ __CONTENT_END__/, () => content + '\n// __CONTENT_END__');
  }
  source = source
    .replace('// __CONTENT_END__', () => extra + '\n// __CONTENT_END__')
    .replace('    })();', '    window.testHelpers = { readSavedStep, saveStep, state };\n    })();');
  vm.runInContext(source, sandbox);

  const press = (key, target = {}) => {
    const event = { key, target, prevented: false, preventDefault() { this.prevented = true; } };
    (documentListeners.keydown || []).forEach((handler) => handler(event));
    return event;
  };
  // Run queued animation frames, 50 ms apart, until the player goes idle.
  const play = (limit = 2000) => {
    let time = 0;
    while (frames.length && limit-- > 0) frames.shift()(time += 50);
    return limit;
  };
  return { api: sandbox.window, document: sandbox.document, element: (id) => elements[id], writes, press, play, frames };
}

const focusedButton = { closest: (selector) => (selector.includes('button') ? {} : null) };
const textField = { closest: (selector) => (selector.includes('input') ? {} : null) };

test('template inline JavaScript parses', () => {
  assert.doesNotThrow(() => new vm.Script(script));
});

test('the demo is one self-contained file with no downloads', () => {
  assert.equal([...template.matchAll(/<script/g)].length, 1);
  for (const pattern of [/<script[^>]+src=/i, /<link\b/i, /@import/i, /url\(/i, /\bfetch\(/, /XMLHttpRequest/, /\bimport\(/]) {
    assert.doesNotMatch(template, pattern);
  }
});

test('lesson text is inserted as text, never as markup or code', () => {
  for (const pattern of [/innerHTML/, /outerHTML/, /insertAdjacentHTML/, /document\.write/, /\beval\(/, /new Function/]) {
    assert.doesNotMatch(template, pattern);
  }
  const hostile = '<img src=x onerror=alert(1)>';
  const { element, document } = load({
    content: `const LESSON = { title: ${JSON.stringify(hostile)}, subtitle: ${JSON.stringify(hostile)},
      sources: [{ label: 'bad', url: 'javascript:alert(1)' }, { label: 'RFC', url: 'https://example.org/rfc' }] };
      const STEPS = [{ title: ${JSON.stringify(hostile)}, explain: ${JSON.stringify(hostile)}, draw() {} }];`,
  });
  assert.equal(document.title, hostile);
  for (const id of ['lesson-title', 'lesson-subtitle', 'step-title', 'step-explanation']) {
    assert.equal(element(id).textContent, hostile);
  }
  const links = element('sources').children.filter((item) => typeof item === 'object');
  assert.deepEqual(links.map((link) => link.href), ['https://example.org/rfc']);
});

test('denied local storage does not crash a local-file demo', () => {
  const { api } = load({ denied: true });
  assert.equal(api.testHelpers.readSavedStep(), 0);
  assert.doesNotThrow(() => api.testHelpers.saveStep(0));
});

test('each lesson persists its own step and rejects invalid stored indices', () => {
  const a = load({ pathname: '/lesson-a.html' });
  const b = load({ pathname: '/lesson-b.html' });
  assert.notEqual(a.writes[0][1], b.writes[0][1]);
  for (const stored of ['-1', '3', 'not-a-number', '0.5']) {
    assert.equal(load({ stored, content: THREE_STEPS }).api.testHelpers.readSavedStep(), 0);
  }
  assert.equal(load({ stored: '2', content: THREE_STEPS }).api.testHelpers.state.step, 2);
});

test('pills restore canvas state and honor opacity for both shape and text', () => {
  const { api } = load();
  const stack = [], alpha = [];
  const ctx = {
    font: 'original font', globalAlpha: 0.7,
    save() { stack.push({ font: this.font, globalAlpha: this.globalAlpha }); },
    restore() { Object.assign(this, stack.pop()); },
    measureText() { return { width: 20 }; },
    beginPath() {}, roundRect() {},
    fill() { alpha.push(this.globalAlpha); },
    fillText() { alpha.push(this.globalAlpha); },
  };
  api.drawPill(ctx, 'label', 0, 0, { opacity: 0.25 });
  assert.deepEqual(alpha, [0.25, 0.25]);
  assert.equal(ctx.font, 'original font');
  assert.equal(ctx.globalAlpha, 0.7);
  assert.equal(stack.length, 0);
});

test('named background and overlay callbacks remain available to the engine', () => {
  const { api } = load({ extra: "function drawBackground() { return 'background'; } function drawOverlay() { return 'overlay'; }" });
  assert.equal(api.drawBackground(), 'background');
  assert.equal(api.drawOverlay(), 'overlay');
});

test('arrow keys keep working after a control was clicked', () => {
  const { element, press, play } = load({ content: THREE_STEPS });
  assert.equal(element('step-counter').textContent, 'Step 1 of 3');
  // A clicked button keeps the focus, so later key presses arrive with it as target.
  assert.equal(press('ArrowRight', focusedButton).prevented, true);
  play();
  assert.equal(element('step-counter').textContent, 'Step 2 of 3');
  press('ArrowLeft', focusedButton);
  assert.equal(element('step-counter').textContent, 'Step 1 of 3');
  press('ArrowRight', focusedButton);
  press('R', focusedButton);
  assert.equal(element('step-counter').textContent, 'Step 1 of 3');
});

test('space plays from the page but is left to a focused button, and typing is ignored', () => {
  const { element, press, api } = load({ content: THREE_STEPS });
  assert.equal(press(' ', focusedButton).prevented, false);
  assert.equal(api.testHelpers.state.mode, 'idle');
  assert.equal(press('ArrowRight', textField).prevented, false);
  assert.equal(element('step-counter').textContent, 'Step 1 of 3');
  assert.equal(press(' ').prevented, true);
  assert.equal(api.testHelpers.state.mode, 'play');
  assert.equal(element('play-button').attributes['aria-pressed'], 'true');
  press(' ');
  assert.equal(api.testHelpers.state.mode, 'idle');
});

test('play runs every step to the end, then stops; finished steps show their result', () => {
  const { element, api, play } = load({ content: THREE_STEPS });
  element('play-button').click();
  assert.ok(play() > 0, 'the animation loop must stop by itself');
  assert.equal(element('step-counter').textContent, 'Step 3 of 3');
  assert.equal(api.testHelpers.state.mode, 'idle');
  assert.equal(element('progress-bar').style.width, '100%');
  assert.equal(element('next-button').disabled, true);
  // Copy out of the sandbox: its arrays have a different Array prototype.
  assert.deepEqual([...api.drawn.slice(-3)], ['result0', 'result1', 'draw2@1']);
  // Pressing play at the end starts again from the first step.
  element('play-button').click();
  assert.equal(element('step-counter').textContent, 'Step 1 of 3');
});

test('stepping forward plays that step once; stepping back shows it finished', () => {
  const { element, api, play, frames } = load({ content: THREE_STEPS });
  element('next-button').click();
  play();
  assert.deepEqual([api.testHelpers.state.step, api.testHelpers.state.progress, api.testHelpers.state.mode], [1, 1, 'idle']);
  element('previous-button').click();
  assert.deepEqual([api.testHelpers.state.step, api.testHelpers.state.progress], [0, 1]);
  assert.equal(frames.length, 0);
  element('previous-button').click();
  assert.equal(api.testHelpers.state.step, 0);
});
