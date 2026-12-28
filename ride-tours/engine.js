/* Ride engine: decides which clip plays when. No browser calls, so it can be replayed in tests.
   Feed it fix() on every location, tick() every second, ended() when a clip finishes.
   It answers with actions: {play:id, why} or {fade:true, then:id}. */
(function (root) {
  const R = Math.PI / 180, KY = 111200;
  const kx = lat => 111320 * Math.cos(lat * R);
  function dist(a, b) { return Math.hypot((a[1] - b[1]) * kx(a[0]), (a[0] - b[0]) * KY); }
  function bearing(a, b) { return (Math.atan2((b[1] - a[1]) * kx(a[0]), (b[0] - a[0]) * KY) / R + 360) % 360; }
  function turn(a, b) { const d = Math.abs(a - b) % 360; return d > 180 ? 360 - d : d; }
  // where a point falls on a line: distance off it, distance along it, and which way the line runs there
  function project(pts, p) {
    let best = { off: Infinity }, run = 0;
    for (let i = 0; i < pts.length - 1; i++) {
      const a = pts[i], b = pts[i + 1], x = kx(a[0]);
      const bx = (b[1] - a[1]) * x, by = (b[0] - a[0]) * KY, px = (p[1] - a[1]) * x, py = (p[0] - a[0]) * KY;
      const L = Math.hypot(bx, by) || 1, f = Math.max(0, Math.min(1, (px * bx + py * by) / (L * L)));
      const off = Math.hypot(px - f * bx, py - f * by);
      if (off < best.off) best = { off, along: run + f * L, dir: bearing(a, b), end: (i === 0 && f === 0) || (i === pts.length - 2 && f === 1) };
      run += L;
    }
    return best;
  }

  class Ride {
    constructor(ride) {
      this.ride = ride; this.done = new Set(); this.playing = null; this.waiting = null;
      this.track = {}; this.last = null; this.trail = []; this.v = 0; this.head = null;
      this.slowSince = null; this.route = null; this.endedAt = {}; this.lastPlayed = null; this.paused = false;
      ride.sights.forEach((s, i) => { this.track[i] = { hits: 0, along: null, t: 0 }; });
    }
    isExtra(id) { return this.ride.extras.includes(id); }
    _play(id, why, t) {
      this.playing = id; this.done.add(id); this.lastPlayed = id;
      if (this.waiting && this.waiting.clip === id) this.waiting = null;
      const s = this.ride.sights.find(s => s.clip === id && s.routes);
      if (s && why !== 'you' && !s.routes.includes(this.route)) this.route = s.routes[0];
      return [{ play: id, why }];
    }
    manual(id, t) { return this._play(id, 'you', t); }

    fix(f) {
      if (!(f.acc <= 150)) return [];
      const p = [f.lat, f.lon];
      this.trail.push({ p, t: f.t }); while (this.trail.length > 2 && f.t - this.trail[0].t > 12) this.trail.shift();
      const old = this.trail.find(o => f.t - o.t >= 2 && f.t - o.t <= 12);
      const num = x => typeof x === 'number' && x >= 0 ? x : undefined;   // phones send null or -1 when they don't know
      let v = num(f.speed), h = num(f.heading);
      if (old) {
        const d = dist(old.p, p), dt = f.t - old.t;
        if (!(v >= 0)) v = d / dt;
        if (!(h >= 0) && d > Math.max(12, f.acc * 0.5)) h = bearing(old.p, p);
      }
      if (v >= 0) this.v = v; if (h >= 0 && this.v > 1.5) this.head = h;
      this.last = { p, t: f.t, acc: f.acc };
      if (this.v < 2.2) { if (this.slowSince === null) this.slowSince = f.t; } else this.slowSince = null;

      this.ride.sights.forEach((s, i) => {
        const k = this.track[i]; let on = false;
        if (s.zone) {
          const d = dist(s.zone, p); on = d <= s.r; k.along = d;
        } else {
          const q = project(s.line, p);
          on = q.off <= Math.max(60, Math.min(120, f.acc)) && !q.end && this.head !== null && turn(this.head, q.dir) <= 50;
          if (on) { k.along = q.along; }
        }
        if (on) { k.hits++; k.miss = 0; k.t = f.t; k.v = this.v; }
        else { k.miss = (k.miss || 0) + 1; if (s.zone || f.acc < 60 || k.miss >= 3) k.hits = 0; }
      });
      return this._decide(f.t);
    }
    // distance still to go. With no signal, keep rolling at the last speed for up to 75 seconds.
    _left(i, t) {
      const s = this.ride.sights[i], k = this.track[i];
      if (k.hits < 2 || s.zone) return null;
      const gap = Math.max(0, t - k.t); if (gap > 75) return null;
      return s.pass - (k.along + (gap > 3 ? k.v * gap : 0));
    }
    _live(i, t) {   // can this sight still be talked about?
      const s = this.ride.sights[i];
      if (s.zone) return this.track[i].hits >= 2 && t - this.track[i].t < 30;
      const L = this._left(i, t); return L !== null && L > -s.late;
    }
    _ready(i, t) {
      const s = this.ride.sights[i];
      if (this.done.has(s.clip)) return false;
      if (s.after) { const e = this.endedAt[s.after]; if (e === undefined || t - e < (s.wait || 0)) return false; }
      if (!this._live(i, t)) return false;
      if (s.zone) return true;
      return this._left(i, t) <= Math.max(s.min || 80, this.track[i].v * s.lead);
    }
    _decide(t) {
      let pick = null;
      this.ride.sights.forEach((s, i) => { if (this._ready(i, t) && s.clip !== this.playing && (!pick || (s.rank || 0) > (pick.rank || 0))) pick = Object.assign({ i }, s); });
      if (this.paused) return [];
      if (pick) {
        if (!this.playing) return this._play(pick.clip, 'here', t);
        if (this.isExtra(this.playing)) { this._play(pick.clip, 'here', t); return [{ fade: true, then: pick.clip }]; }
        this.waiting = pick; return [];
      }
      this.waiting = null;
      if (this.playing) return [];
      // stuck in traffic, nothing coming up: tell a longer story
      if (this.last && t - this.last.t < 20 && this.slowSince !== null && t - this.slowSince >= 45 && t - (this.quietSince || 0) >= 25 && this.done.has(this.ride.start)) {
        const near = this.ride.sights.some((s, i) => { if (this.done.has(s.clip) || s.zone) return false; const L = this._left(i, t); return L !== null && L > 0 && L < 350; });
        const x = this.ride.extras.find(id => !this.done.has(id));
        if (!near && x) return this._play(x, 'traffic', t);
      }
      return [];
    }
    tick(t) { return this._decide(t); }
    ended(t) { if (this.playing) this.endedAt[this.playing] = t; this.playing = null; this.quietSince = t; return this._decide(t); }
    // what the Next button should play
    upNext(t) {
      if (this.waiting) return this.waiting.clip;
      let best = null;
      this.ride.sights.forEach((s, i) => { if (this.done.has(s.clip) || s.zone) return; const L = this._left(i, t); if (L !== null && L > 0 && (!best || L < best.L)) best = { L, clip: s.clip }; });
      if (best) return best.clip;
      const way = this.route || this.ride.likely, o = this.ride.order, from = o.reduce((m, id, n) => this.done.has(id) && !this.isExtra(id) ? n : m, -1);
      const ok = id => { if (this.done.has(id)) return false; const s = this.ride.sights.find(s => s.clip === id && s.routes); return !s || s.routes.includes(way); };
      return o.slice(from + 1).find(ok) || this.ride.extras.find(id => !this.done.has(id)) || null;
    }
  }
  root.Ride = Ride; root.rideMath = { dist, bearing, project, turn };
})(typeof window === 'undefined' ? module.exports : window);
