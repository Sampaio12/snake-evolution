/* Playtest for the HTML5 version (index.html).
 *
 * Extracts the <script> from index.html, stubs the browser just enough
 * that the UI layer skips itself (no canvas), and runs the pure SnakeGame
 * logic through the same scenarios the Python unit tests cover.
 *
 * Run:  node tests/playtest_html.js
 */
"use strict";

const fs = require("fs");
const path = require("path");
const assert = require("assert");

const html = fs.readFileSync(path.join(__dirname, "..", "index.html"), "utf8");
const match = html.match(/<script>([\s\S]*?)<\/script>/);
assert(match, "no <script> block found in index.html");
const script = match[1];

// Minimal browser stubs: getElementById returns null so initUI() bails out.
global.window = global;
global.document = {
  getElementById: () => null,
  querySelectorAll: () => [],
  addEventListener: () => {},
  createElement: () => ({ classList: { add: () => {} }, set innerHTML(v) {} }),
};
global.localStorage = { getItem: () => null, setItem: () => {} };

eval(script); // defines window.SnakeGame / window.STAGES
const { SnakeGame, STAGES } = global;
assert(typeof SnakeGame === "function", "SnakeGame not exposed");

// --- helpers (same steering idea as the Python tests) ---
function steer(g) {
  const [hx, hy] = g.head, [dx, dy] = g.direction;
  const nx = hx + dx, ny = hy + dy;
  const body = new Set(g.snake.map(([x, y]) => x + "," + y));
  const obs = g.obstacles;
  if (nx >= 0 && nx < g.cols && ny >= 0 && ny < g.rows &&
      !body.has(nx + "," + ny) && !obs.has(nx + "," + ny)) return;
  for (const [cx, cy] of [[0, -1], [0, 1], [-1, 0], [1, 0]]) {
    if (cx === -dx && cy === -dy) continue;
    const x = hx + cx, y = hy + cy;
    if (x >= 0 && x < g.cols && y >= 0 && y < g.rows &&
        !body.has(x + "," + y) && !obs.has(x + "," + y)) { g.setDirection(cx, cy); return; }
  }
}
function placeFoodAhead(g) {
  steer(g);
  const [hx, hy] = g.head, [dx, dy] = g._pending;
  g.food = [hx + dx, hy + dy];
}
function feed(g, n) {
  for (let i = 0; i < n; i++) {
    placeFoodAhead(g);
    const ev = g.step();
    assert(ev.ate, `expected to eat, got ${JSON.stringify(ev)}`);
  }
}

let checks = 0;
function check(cond, msg) { checks++; assert(cond, msg); }

// 1. Initial state + movement + eating.
{
  const g = new SnakeGame(20, 20, 1);
  check(g.status === "playing" && g.lives === 3 && g.score === 0, "initial state");
  check(g.stage.name === "Worm", "starts as Worm");
  check(g.food && !g.snake.some(([x, y]) => x === g.food[0] && y === g.food[1]), "food not on snake");
  const head = g.head;
  g.step();
  check(g.head[0] === head[0] + 1 && g.snake.length === 3, "moves right, no growth");
  placeFoodAhead(g);
  const ev = g.step();
  check(ev.ate && g.snake.length === 4 && g.score === 10, "eating grows + scores");
}

// 2. Evolution thresholds (same numbers as Python): a new animal every 5 foods.
{
  const g = new SnakeGame(20, 20, 2);
  check(JSON.stringify(STAGES.map((s) => s.minFoods)) === JSON.stringify([0, 5, 10, 15, 20]),
        "stage thresholds are 0/5/10/15/20");
  const cases = [[4, "Worm"], [5, "Caterpillar"], [10, "Lizard"], [15, "Serpent"], [20, "Dragon"]];
  let fed = 0;
  for (const [target, name] of cases) { feed(g, target - fed); fed = target; check(g.stage.name === name, `after ${target} foods -> ${name}, got ${g.stage.name}`); }
  check(g.speedMs < 160, "dragon is faster than worm");
  check(STAGES.map((s) => s.speedMs).every((v, i, a) => i === 0 || v < a[i - 1]), "stage speeds strictly decrease");
}

// 3. Levels + obstacles.
{
  const g = new SnakeGame(20, 20, 3);
  feed(g, 9);
  check(g.level === 1, "level 1 at 9 foods");
  placeFoodAhead(g);
  const ev = g.step();
  check(ev.levelUp === 2 && g.obstacles.size > 0, "level up at 10 foods adds obstacles");
  check(![...g.obstacles].some((k) => g.snake.some(([x, y]) => x + "," + y === k)), "obstacle not on snake");
}

// 4. Deaths, lives, game over, respawn.
{
  const g = new SnakeGame(20, 20, 4);
  for (let i = 0; i < 3; i++) {
    const [hx, hy] = g.head, [dx, dy] = g.direction;
    g.obstacles.add((hx + dx) + "," + (hy + dy));
    const ev = g.step();
    check(ev.died === "obstacle", `death ${i + 1} by obstacle`);
  }
  check(g.lives === 0 && g.status === "game_over", "game over at 0 lives");
  const head = g.head;
  g.step();
  check(g.head[0] === head[0] && g.head[1] === head[1], "no movement after game over");
}

// 5. Lizard shield bounces off the wall.
{
  const g = new SnakeGame(20, 20, 5);
  feed(g, 10);
  check(g.shieldAvailable, "lizard has shield");
  g.snake = [[19, 5], [18, 5], [17, 5]];
  g.direction = [1, 0]; g._pending = [1, 0];
  const ev = g.step();
  check(ev.shieldUsed && !ev.died && g.lives === 3, "shield saves from wall");
  check(g.direction[0] === -1, "shield bounces direction");
}

// 6. Dash (serpent) and fire (dragon).
{
  const g = new SnakeGame(20, 20, 6);
  check(!g.dash(), "worm cannot dash");
  feed(g, 15);
  check(g.dash() && g.isDashing(), "serpent dashes");
  check(!g.dash(), "dash cooldown blocks immediate re-dash");
  check(!g.fire(), "serpent cannot fire");
  feed(g, 5);
  check(g.stage.name === "Dragon", "dragon at 20 foods");
  const [hx, hy] = g.head, [dx, dy] = g.direction;
  check(!g.fire(), "fire with nothing ahead does nothing");
  g.obstacles.add((hx + dx) + "," + (hy + dy));
  check(g.fire(), "dragon burns obstacle ahead");
  check(!g.obstacles.has((hx + dx) + "," + (hy + dy)), "obstacle removed by fire");
}

// 7. Bonus food: golden, +50, expires.
{
  const g = new SnakeGame(20, 20, 8);
  feed(g, 5);
  const [hx, hy] = g.head, [dx, dy] = g.direction;
  g.bonusFood = [hx + dx, hy + dy];
  g._bonusExpires = g.steps + 60;
  const before = g.score;
  const ev = g.step();
  check(ev.ateBonus && g.score - before === 50, "bonus food worth 50");
  g.bonusFood = [5, 5];
  g._bonusExpires = g.steps + 1;
  g.step(); g.step();
  check(g.bonusFood === null, "bonus food expires");
}

// 8. Determinism with seed + no-reverse + pause.
{
  const a = new SnakeGame(20, 20, 42), b = new SnakeGame(20, 20, 42);
  for (let i = 0; i < 30; i++) { placeFoodAhead(a); placeFoodAhead(b); a.step(); b.step(); }
  check(a.score === b.score && JSON.stringify(a.snake) === JSON.stringify(b.snake), "seeded games identical");
  check(!a.setDirection(-a.direction[0], -a.direction[1]), "no 180-degree turn");
  a.togglePause();
  const head = a.head;
  a.step();
  check(a.head[0] === head[0] && a.head[1] === head[1], "paused game does not move");
}

// 9. Simulated full playthrough: random-ish play until game over or 500 steps.
{
  const g = new SnakeGame(20, 20, 99);
  let ate = 0;
  for (let i = 0; i < 500 && g.status !== "game_over"; i++) {
    // Greedy-ish: steer toward the food, avoid walls/body.
    const [hx, hy] = g.head, [fx, fy] = g.food;
    const prefs = [];
    if (fx > hx) prefs.push([1, 0]); if (fx < hx) prefs.push([-1, 0]);
    if (fy > hy) prefs.push([0, 1]); if (fy < hy) prefs.push([0, -1]);
    prefs.push([0, -1], [0, 1], [-1, 0], [1, 0]);
    for (const [dx, dy] of prefs) {
      if (dx === -g.direction[0] && dy === -g.direction[1]) continue;
      const nx = hx + dx, ny = hy + dy;
      const body = new Set(g.snake.map(([x, y]) => x + "," + y));
      if (nx < 0 || nx >= g.cols || ny < 0 || ny >= g.rows) continue;
      if (body.has(nx + "," + ny) || g.obstacles.has(nx + "," + ny)) continue;
      g.setDirection(dx, dy); break;
    }
    const ev = g.step();
    if (ev.ate) ate++;
  }
  check(ate > 0, `playthrough ate food (${ate})`);
  check(g.status === "game_over" || g.foodsEaten > 0, "playthrough progressed sanely");
  console.log(`  playthrough: ate=${ate} score=${g.score} stage=${g.stage.name} level=${g.level} status=${g.status}`);
}

// 10. HTML structure sanity.
check(html.includes('id="game"') && html.includes('id="overlay"'), "canvas + overlay present");
check(html.includes("Snake Evolution") && html.includes("Marcelo Sampaio"), "title + author present");
check(!html.includes("<audio") && !html.includes("http://"), "no audio, no http links");
check(html.includes("MIT License"), "license mentioned");

console.log(`HTML playtest OK: ${checks} checks passed.`);
