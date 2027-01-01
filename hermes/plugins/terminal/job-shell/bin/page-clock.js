// The clock of a page that render-film draws. The page asks for the time as in any browser and gets the film's, so a
// frame may take as long as it needs, and every drawing of the page comes out the same.
(() => {
  "use strict";
  const EPOCH = Date.UTC(2026, 0, 1);
  const EDGE_S = 0.002; // how far a length and a moment may lie apart and be the same, since both are rounded
  const CROWD = 5; // timers that ran at one moment, after which a new one waits, as in a browser
  const CROWDED_MS = 4;
  const HAS_PICTURE = HTMLMediaElement.HAVE_CURRENT_DATA; // the readyState from which a clip can show where it stands
  const later = window.setTimeout.bind(window);
  const timers = new Map();
  let frames = new Map();
  let now = 0; // milliseconds of the film
  let last = 0; // the last id given to a timer or a frame
  let ran = 0; // timers that ran at this moment

  const RealDate = Date;
  window.Date = class Date extends RealDate {
    constructor(...given) {
      if (given.length) super(...given);
      else super(EPOCH + now);
    }
    static now() {
      return EPOCH + now;
    }
  };
  Object.defineProperty(performance, "now", { value: () => now });

  // mulberry32: the same numbers in every drawing
  let seed = 1;
  Math.random = () => {
    seed = (seed + 0x6d2b79f5) | 0;
    let mixed = Math.imul(seed ^ (seed >>> 15), 1 | seed);
    mixed = (mixed + Math.imul(mixed ^ (mixed >>> 7), 61 | mixed)) ^ mixed;
    return ((mixed ^ (mixed >>> 14)) >>> 0) / 4294967296;
  };

  const run = (call, given) => {
    try {
      if (typeof call === "function") call(...given);
      else (0, eval)(call);
    } catch (error) {
      later(() => {
        throw error;
      });
    }
  };
  const wait = (value) => Math.max(ran > CROWD ? CROWDED_MS : 0, Number(value) || 0);
  window.setTimeout = (call, delay, ...given) => {
    timers.set(++last, { at: now + wait(delay), call, given });
    return last;
  };
  window.setInterval = (call, delay, ...given) => {
    const every = Math.max(1, wait(delay));
    timers.set(++last, { at: now + every, every, call, given });
    return last;
  };
  window.clearTimeout = window.clearInterval = (id) => {
    timers.delete(id);
  };
  window.requestAnimationFrame = (call) => {
    frames.set(++last, call);
    return last;
  };
  window.cancelAnimationFrame = (id) => {
    frames.delete(id);
  };
  window.requestIdleCallback = (call) => window.setTimeout(call, 1, { didTimeout: false, timeRemaining: () => 50 });
  window.cancelIdleCallback = window.clearTimeout;

  // The page is done with what it was told: its promises, and those that hang on them.
  const { port1, port2 } = new MessageChannel();
  const settled = () =>
    new Promise((done) => {
      port1.onmessage = done;
      port2.postMessage(null);
    });

  // A video or a sound plays by being sent to the moment the film is at, so what a page reads of its time is the
  // film's. One that a script made need not stand in the page: a canvas or a texture shows it.
  const made = new Set();
  const make = Document.prototype.createElement;
  Document.prototype.createElement = function createElement(...given) {
    const element = make.apply(this, given);
    if (element instanceof HTMLMediaElement) {
      made.add(element);
      // The document hears nothing of one that does not stand in it.
      element.addEventListener("emptied", (event) => element.isConnected || forget(event));
    }
    return element;
  };
  const playing = new Map(); // each one that plays, with the film's time since when and where it stood then
  const footage = () => [...new Set([...document.querySelectorAll("video, audio"), ...made, ...playing.keys()])];
  const media = HTMLMediaElement.prototype;
  const place = Object.getOwnPropertyDescriptor(media, "currentTime");
  const pace = Object.getOwnPropertyDescriptor(media, "playbackRate");
  const halt = media.pause;
  const begun = new WeakSet(); // those that play by themselves
  const starts = new WeakMap(); // where they begin: the page says so, or the address (clip.mp4#t=5)
  const over = new WeakSet(); // those that came to their end
  const sent = new WeakMap(); // the moment each was last sent to
  const announce = (clip, name) => clip.dispatchEvent(new Event(name));
  // Where one that plays stands now, and whether that is its end.
  const reached = (clip) => {
    const { since, from } = playing.get(clip);
    const time = from + ((now - since) / 1000) * clip.playbackRate;
    const end = clip.duration - EDGE_S;
    if (!(time > end)) return { time, ended: false }; // so it is as well while its length is not known
    if (!clip.loop) return { time: end, ended: true };
    const again = time % clip.duration;
    return { time: again > end ? 0 : again, ended: false };
  };
  const send = (clip, time) => {
    if (sent.get(clip) === time) return;
    sent.set(clip, time);
    place.set.call(clip, time + EDGE_S / 2); // just inside the frame, where rounding cannot show the one before
  };
  Object.defineProperty(media, "currentTime", {
    ...place,
    get() {
      return playing.has(this) ? reached(this).time : place.get.call(this);
    },
    set(time) {
      over.delete(this);
      starts.set(this, Number(time));
      if (playing.has(this)) playing.set(this, { since: now, from: Number(time) });
      place.set.call(this, time);
    },
  });
  Object.defineProperty(media, "playbackRate", {
    ...pace,
    set(rate) {
      if (playing.has(this)) playing.set(this, { since: now, from: this.currentTime });
      pace.set.call(this, rate);
    },
  });
  Object.defineProperty(media, "paused", {
    get() {
      return !playing.has(this);
    },
  });
  const noteStart = ({ target }) => {
    if (!starts.has(target)) starts.set(target, target.currentTime);
  };
  // It plays, or does so by itself once it has loaded. An empty address puts a clip away.
  const plays = (clip) => playing.has(clip) || (clip.autoplay && clip.getAttribute("src") !== "");
  const forget = ({ target }) => {
    halt.call(target); // or `autoplay` has the browser play the new one, by its own clock
    for (const known of [starts, over, sent]) known.delete(target);
    if (!plays(target)) return;
    playing.set(target, { since: now, from: 0 });
    announce(target, "play");
    announce(target, "playing");
  };
  document.addEventListener("loadedmetadata", noteStart, true);
  document.addEventListener("emptied", forget, true); // it was given another address
  media.play = function play() {
    if (!playing.has(this)) {
      playing.set(this, { since: now, from: over.delete(this) ? 0 : this.currentTime });
      announce(this, "play");
      announce(this, "playing");
    }
    return Promise.resolve();
  };
  media.pause = function pause() {
    if (playing.has(this)) {
      send(this, this.currentTime);
      playing.delete(this);
      announce(this, "pause");
    }
    halt.call(this);
  };

  const troubles = new Set(); // what could not be shown, for render-film to tell
  const loaded = async (clip) => {
    if (!clip.src && !clip.querySelector("source")) return;
    const fails = () => clip.error || clip.networkState === HTMLMediaElement.NETWORK_NO_SOURCE;
    if (clip.readyState < HAS_PICTURE && !fails()) clip.preload = "auto";
    while (clip.readyState < HAS_PICTURE && !fails()) await new Promise((done) => later(done, 10));
    if (!fails()) return;
    const address = clip.currentSrc || clip.src || clip.querySelector("source").src;
    troubles.add(`${address} (${clip.error?.message || "nothing in it that plays"})`);
  };
  const arrived = (clip) =>
    new Promise((done) => {
      const names = ["seeked", "error", "emptied"];
      const end = () => {
        for (const name of names) clip.removeEventListener(name, end);
        done();
      };
      for (const name of names) clip.addEventListener(name, end);
    });
  const showFootage = async () => {
    for (const clip of footage()) {
      if (clip.autoplay && !begun.has(clip)) {
        begun.add(clip);
        halt.call(clip);
        playing.set(clip, { since: now, from: starts.get(clip) ?? 0 });
      }
    }
    await Promise.all(footage().filter(plays).map(loaded));
    const ended = [];
    for (const clip of footage()) {
      if (clip.readyState < HAS_PICTURE) continue;
      // One that stands still is sent to where it stands, once: only then its picture is sure to be there.
      if (!playing.has(clip)) {
        if (!sent.has(clip)) send(clip, clip.currentTime);
        continue;
      }
      const at = reached(clip);
      send(clip, at.time);
      if (at.ended) ended.push(clip);
    }
    for (const clip of ended) {
      playing.delete(clip);
      over.add(clip);
    }
    await Promise.all(
      footage()
        .filter((clip) => clip.seeking && !clip.error)
        .map(arrived),
    );
    for (const clip of ended) announce(clip, "ended");
  };
  // What waits for the next picture of a video, a texture for one, gets it once the video shows another one.
  const pictures = new Map();
  const shown = new WeakMap();
  HTMLVideoElement.prototype.requestVideoFrameCallback = function requestVideoFrameCallback(call) {
    pictures.set(++last, [this, call]);
    return last;
  };
  HTMLVideoElement.prototype.cancelVideoFrameCallback = (id) => {
    pictures.delete(id);
  };
  const tellPictures = () => {
    const shows = (video) => video.readyState >= HAS_PICTURE && shown.get(video) !== video.currentTime;
    const due = [...pictures].filter(([, [video]]) => shows(video));
    for (const [id, [video, call]] of due) {
      pictures.delete(id);
      const { videoWidth: width, videoHeight: height, currentTime: mediaTime } = video;
      const about = { presentationTime: now, expectedDisplayTime: now, width, height, mediaTime, presentedFrames: id };
      run(call, [now, about]);
    }
    for (const [, [video]] of due) shown.set(video, video.currentTime);
  };

  // The page's own timeline stands still (render-film holds its rate at 0): an animation goes on by what is added here.
  const move = (by) => {
    for (const animation of document.getAnimations()) {
      if (animation.playState === "running" && typeof animation.currentTime === "number")
        animation.currentTime += by * animation.playbackRate;
    }
  };
  const advance = (time) => {
    if (time > now) {
      move(time - now);
      now = time;
      ran = 0;
    }
  };
  const next = (until) => {
    let due = null;
    for (const [id, timer] of timers) if (timer.at <= until && (!due || timer.at < due[1].at)) due = [id, timer];
    return due;
  };

  window.__film = {
    // Goes on to `time` in milliseconds: every timer at its own moment, then one frame.
    async to(time) {
      for (let due = next(time); due; due = next(time)) {
        const [id, timer] = due;
        advance(timer.at);
        ran += 1;
        if (timer.every) timer.at += timer.every;
        else timers.delete(id);
        run(timer.call, timer.given);
        await settled();
      }
      advance(time);
      await showFootage(); // before the frame, which may draw some of it
      tellPictures();
      const calls = frames;
      frames = new Map();
      for (const call of calls.values()) run(call, [now]);
      await settled();
      for (const drawing of document.querySelectorAll("svg")) {
        if (drawing.ownerSVGElement) continue;
        drawing.pauseAnimations();
        drawing.setCurrentTime(now / 1000);
      }
      await showFootage(); // again, for what the page has just done with it
      document.documentElement.getBoundingClientRect(); // a style is worked out now, and what it names begins to load
    },
    // The page has its fonts, its pictures and the first frame of its videos.
    async ready() {
      await document.fonts.ready;
      await Promise.all([...document.images].map((image) => image.decode().catch(() => {})));
      await Promise.all(footage().map(loaded));
    },
    troubles: () => [...troubles],
  };
})();
