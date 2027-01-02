(() => {
  const DATA = window.MOVIE_DATA;
  const video = document.getElementById("video");
  const audio = document.getElementById("audio");
  const stage = document.getElementById("stage");
  const bigPlay = document.getElementById("bigPlay");
  const buffering = document.getElementById("buffering");
  const bufText = document.getElementById("bufText");
  const errBanner = document.getElementById("errBanner");
  const errText = document.getElementById("errText");
  const retryBtn = document.getElementById("retryBtn");
  const subPill = document.getElementById("subPill");
  const playBtn = document.getElementById("playBtn");
  const prevBtn = document.getElementById("prevBtn");
  const nextBtn = document.getElementById("nextBtn");
  const seekBar = document.getElementById("seekBar");
  const chTime = document.getElementById("chTime");
  const globalTimeEl = document.getElementById("globalTime");
  const audioSel = document.getElementById("audioSel");
  const subSel = document.getElementById("subSel");
  const speedSel = document.getElementById("speedSel");
  const subSizeSel = document.getElementById("subSizeSel");
  const muteBtn = document.getElementById("muteBtn");
  const volSlider = document.getElementById("volSlider");
  const fsBtn = document.getElementById("fsBtn");
  const shareBtn = document.getElementById("shareBtn");
  const chList = document.getElementById("chList");
  const nowKicker = document.getElementById("nowKicker");
  const nowTitle = document.getElementById("nowTitle");
  const nowSub = document.getElementById("nowSub");
  const transcriptBox = document.getElementById("transcriptBox");
  const galleryBox = document.getElementById("galleryBox");
  const downloadsBox = document.getElementById("downloadsBox");

  let curChIdx = 0;
  let curAudioCode = localStorage.getItem("sc_audio") || "en";
  let curSubCode = localStorage.getItem("sc_sub") || "en";
  let curSubSize = localStorage.getItem("sc_sub_size") || "md";
  let curSpeed = parseFloat(localStorage.getItem("sc_speed") || "1");
  if (!Number.isFinite(curSpeed) || curSpeed < 0.5 || curSpeed > 2.5) curSpeed = 1;

  let cues = [];
  let cueStarts = [];
  let isSeeking = false;
  let wantPlay = false;
  let loadGen = 0;          // Cancels stale async callbacks across rapid chapter/lang switches
  let lastHardSeekMs = 0;   // Prevents seek oscillation storms
  let activeSceneIdx = -1;
  let sceneCards = [];
  const subCache = new Map();

  function safeStorageGet(k, fallback) {
    try { return localStorage.getItem(k) || fallback; } catch { return fallback; }
  }
  function safeStorageSet(k, v) {
    try { localStorage.setItem(k, v); } catch {}
  }

  function fmt(sec) {
    sec = Math.max(0, Math.floor(Number.isFinite(sec) ? sec : 0));
    const m = Math.floor(sec / 60);
    const s = sec % 60;
    return `${String(m).padStart(2, "0")}:${String(s).padStart(2, "0")}`;
  }

  function pad2(n) {
    return String(n).padStart(2, "0");
  }

  function showError(msg) {
    errText.textContent = msg;
    errBanner.classList.add("show");
  }
  function clearError() {
    errBanner.classList.remove("show");
  }
  function setBuffering(show, msg = "Loading…") {
    bufText.textContent = msg;
    buffering.classList.toggle("show", !!show);
  }

  function parseVttTime(str) {
    const parts = str.trim().replace(",", ".").split(":");
    if (parts.length === 3) return Number(parts[0]) * 3600 + Number(parts[1]) * 60 + Number(parts[2]);
    if (parts.length === 2) return Number(parts[0]) * 60 + Number(parts[1]);
    return 0;
  }

  function parseVtt(text) {
    const out = [];
    const blocks = text.replace(/\r\n/g, "\n").replace(/\r/g, "\n").split(/\n\n+/);
    for (const block of blocks) {
      const lines = block.trim().split("\n");
      if (lines.length < 2) continue;
      const ti = lines[0].includes("-->") ? 0 : (lines[1]?.includes("-->") ? 1 : -1);
      if (ti < 0) continue;
      const [sStr, eStr] = lines[ti].split("-->");
      const start = parseVttTime(sStr);
      const end = parseVttTime(eStr.trim().split(" ")[0]);
      const cueText = lines.slice(ti + 1).join(" ").trim();
      if (cueText && Number.isFinite(start) && Number.isFinite(end)) {
        out.push({ start, end, text: cueText });
      }
    }
    return out;
  }

  async function loadSubtitles(code) {
    curSubCode = code;
    safeStorageSet("sc_sub", code);
    subPill.textContent = "";
    if (code === "off") {
      cues = [];
      cueStarts = [];
      return;
    }
    const track = DATA.subtitleTracks.find((t) => t.code === code);
    if (!track || !track.file) return;
    if (!subCache.has(code)) {
      try {
        const res = await fetch(track.file);
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        const txt = await res.text();
        if (curSubCode !== code) return; // Stale fetch
        subCache.set(code, parseVtt(txt));
      } catch (err) {
        console.warn("Subtitle load error:", err);
        if (curSubCode === code) {
          cues = [];
          cueStarts = [];
        }
        return;
      }
    }
    if (curSubCode !== code) return;
    cues = subCache.get(code) || [];
    cueStarts = cues.map((c) => c.start);
    updateUI();
  }

  function findCue(t) {
    if (!cues.length) return "";
    let lo = 0, hi = cueStarts.length - 1, ans = -1;
    while (lo <= hi) {
      const mid = (lo + hi) >> 1;
      if (cueStarts[mid] <= t) { ans = mid; lo = mid + 1; }
      else { hi = mid - 1; }
    }
    return (ans >= 0 && t >= cues[ans].start && t <= cues[ans].end) ? cues[ans].text : "";
  }

  function applySubSize(sz) {
    curSubSize = sz;
    safeStorageSet("sc_sub_size", sz);
    subPill.classList.remove("size-sm", "size-lg");
    if (sz === "sm") subPill.classList.add("size-sm");
    if (sz === "lg") subPill.classList.add("size-lg");
  }

  function getChapterAudioUrl(langCode, chNum) {
    return `movies/audio_ch/${langCode}/ch${pad2(chNum)}.m4a`;
  }

  function populateSelects() {
    for (const t of DATA.audioTracks) {
      const opt = document.createElement("option");
      opt.value = t.code;
      opt.textContent = t.label;
      audioSel.appendChild(opt);
    }
    if (!DATA.audioTracks.some((t) => t.code === curAudioCode)) curAudioCode = "en";
    audioSel.value = curAudioCode;

    for (const t of DATA.subtitleTracks) {
      const opt = document.createElement("option");
      opt.value = t.code;
      opt.textContent = t.label;
      subSel.appendChild(opt);
    }
    if (!DATA.subtitleTracks.some((t) => t.code === curSubCode)) curSubCode = "en";
    subSel.value = curSubCode;

    speedSel.value = String(curSpeed);
    subSizeSel.value = curSubSize;
    applySubSize(curSubSize);
  }

  function renderChapters() {
    chList.textContent = "";
    DATA.chapters.forEach((ch, idx) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "ch-item" + (idx === curChIdx ? " active" : "");

      const num = document.createElement("span");
      num.className = "ch-num";
      num.textContent = pad2(ch.chapter);

      const meta = document.createElement("span");
      meta.className = "ch-meta";
      const strong = document.createElement("strong");
      strong.textContent = ch.title;
      const small = document.createElement("small");
      small.textContent = ch.subtitle;
      meta.append(strong, small);

      const dur = document.createElement("span");
      dur.className = "ch-dur";
      dur.textContent = fmt(ch.duration);

      btn.append(num, meta, dur);
      btn.addEventListener("click", () => loadChapter(idx, 0, true));
      chList.appendChild(btn);
    });
  }

  function renderTranscript(ch) {
    transcriptBox.textContent = "";
    sceneCards = [];
    activeSceneIdx = -1;
    ch.scenes.forEach((sc, i) => {
      const div = document.createElement("div");
      div.className = "scene-card";
      const head = document.createElement("div");
      head.className = "scene-head";
      const tSpan = document.createElement("span");
      tSpan.textContent = `${i + 1}. ${sc.title}`;
      const timeSpan = document.createElement("span");
      timeSpan.textContent = fmt(ch.start + sc.start);
      head.append(tSpan, timeSpan);
      const body = document.createElement("div");
      body.className = "scene-text";
      body.textContent = sc.text;
      div.append(head, body);
      div.addEventListener("click", () => seekToLocal(sc.start, true));
      transcriptBox.appendChild(div);
      sceneCards.push({ el: div, start: sc.start, end: sc.start + sc.duration });
    });
  }

  function renderGallery() {
    galleryBox.textContent = "";
    for (const g of DATA.gallery) {
      const card = document.createElement("div");
      card.className = "gallery-item";
      const img = document.createElement("img");
      img.src = g.img;
      img.loading = "lazy";
      img.alt = g.caption;
      const cap = document.createElement("span");
      cap.textContent = g.caption;
      card.append(img, cap);
      card.addEventListener("click", () => {
        loadChapter(g.ch - 1, 0, true);
        window.scrollTo({ top: 0, behavior: "smooth" });
      });
      galleryBox.appendChild(card);
    }
  }

  function renderDownloads() {
    const items = [
      { title: "All 10 Subtitles ZIP", sub: "20 files (.srt + .vtt)", href: "output/ink_to_intelligence_subtitles_10lang.zip" },
      { title: "Full Timestamped Screenplay", sub: "SCREENPLAY.md (60 KB)", href: "output/SCREENPLAY.md" },
      { title: "99s Highlight Preview Reel", sub: "MP4 (2.3 MB)", href: "output/ink_to_intelligence_preview_reel.mp4" },
      { title: "74-Language Dubbing Guide", sub: "USAGE_74_LANGUAGES.md", href: "output/USAGE_74_LANGUAGES.md" },
      ...DATA.audioTracks.map((a) => ({
        title: a.chapterOnly ? `Audio (Ch 01): ${a.label}` : `Full Audio: ${a.label}`,
        sub: a.chapterOnly ? `Per-chapter M4A (${a.voice})` : `58m 39s M4A (${a.voice})`,
        href: a.file,
      })),
      ...DATA.chapters.map((ch) => ({
        title: `Ch ${pad2(ch.chapter)}: ${ch.title}`,
        sub: `${fmt(ch.duration)} English MP4 (burned-in subs)`,
        href: ch.burnedVideo,
      })),
    ];
    downloadsBox.textContent = "";
    for (const it of items) {
      const a = document.createElement("a");
      a.className = "dl-card";
      a.href = it.href;
      a.download = "";
      const st = document.createElement("strong");
      st.textContent = it.title;
      const sm = document.createElement("small");
      sm.textContent = it.sub;
      a.append(st, sm);
      downloadsBox.appendChild(a);
    }
  }

  function updateHash() {
    const ch = DATA.chapters[curChIdx];
    const t = Math.floor(audio.currentTime || video.currentTime || 0);
    const params = new URLSearchParams({ ch: ch.chapter, t, audio: curAudioCode, sub: curSubCode });
    history.replaceState(null, "", `#${params.toString()}`);
  }

  function updatePlayButtons() {
    playBtn.textContent = wantPlay ? "❚❚ Pause" : "▶ Play";
    bigPlay.textContent = wantPlay ? "❚❚" : "▶";
    bigPlay.classList.toggle("hidden", wantPlay);
  }

  function currentTimeLocal() {
    // Audio is the master clock whenever loaded; video fallback if audio not ready yet
    if (audio.readyState >= 1 && Number.isFinite(audio.currentTime)) return audio.currentTime;
    return Number.isFinite(video.currentTime) ? video.currentTime : 0;
  }

  function updateUI() {
    const ch = DATA.chapters[curChIdx];
    const localT = currentTimeLocal();
    const globalT = ch.start + localT;
    const cue = findCue(globalT);
    if (subPill.textContent !== cue) subPill.textContent = cue;

    const ctText = `${fmt(localT)} / ${fmt(ch.duration)}`;
    const gtText = `${fmt(globalT)} / ${fmt(DATA.totalDuration)}`;
    if (chTime.textContent !== ctText) chTime.textContent = ctText;
    if (globalTimeEl.textContent !== gtText) globalTimeEl.textContent = gtText;

    if (!isSeeking && ch.duration > 0) {
      seekBar.value = String(Math.round((localT / ch.duration) * 1000));
    }

    for (let i = 0; i < sceneCards.length; i++) {
      const sc = sceneCards[i];
      if (localT >= sc.start && localT < sc.end) {
        if (activeSceneIdx !== i) {
          if (activeSceneIdx >= 0 && sceneCards[activeSceneIdx]) {
            sceneCards[activeSceneIdx].el.classList.remove("active");
          }
          sc.el.classList.add("active");
          activeSceneIdx = i;
        }
        break;
      }
    }
  }

  // Gentle, ONE-WAY drift correction: Audio is master clock, video adjusts smoothly!
  // NEVER pauses/seeks audio during playback -> zero stutter, zero feedback loops!
  function syncVideoToAudio() {
    if (!wantPlay || isSeeking) return;
    if (audio.readyState < 2 || video.readyState < 2) return;
    if (audio.paused && !audio.ended) return;

    const diff = audio.currentTime - video.currentTime; // + means video is behind
    const absDiff = Math.abs(diff);

    if (absDiff <= 0.14) {
      if (Math.abs(video.playbackRate - curSpeed) > 0.005) video.playbackRate = curSpeed;
    } else if (absDiff <= 0.80) {
      // Smooth micro-rate catch-up (inaudible because video is muted!)
      const nudge = diff > 0 ? 1.04 : 0.96;
      const targetRate = curSpeed * nudge;
      if (Math.abs(video.playbackRate - targetRate) > 0.005) video.playbackRate = targetRate;
    } else {
      const now = Date.now();
      if (now - lastHardSeekMs > 2500) {
        lastHardSeekMs = now;
        try {
          video.currentTime = Math.max(0, Math.min(audio.currentTime, (video.duration || audio.currentTime) - 0.1));
          video.playbackRate = curSpeed;
        } catch {}
      }
    }
    if (video.paused && !video.ended && !audio.paused) {
      video.play().catch(() => {});
    }
  }

  function startPlayback() {
    clearError();
    wantPlay = true;
    updatePlayButtons();
    const gen = loadGen;
    audio.playbackRate = curSpeed;
    video.playbackRate = curSpeed;

    const pA = audio.play();
    const pV = video.play();
    if (pA && typeof pA.catch === "function") {
      pA.catch((err) => {
        if (gen !== loadGen) return;
        console.warn("Audio play blocked/failed:", err);
        if (err.name === "NotAllowedError") {
          wantPlay = false;
          updatePlayButtons();
        }
      });
    }
    if (pV && typeof pV.catch === "function") {
      pV.catch(() => {});
    }
  }

  function pausePlayback() {
    wantPlay = false;
    setBuffering(false);
    video.pause();
    audio.pause();
    updatePlayButtons();
  }

  function togglePlay() {
    if (wantPlay) pausePlayback();
    else startPlayback();
  }

  function loadChapter(idx, startOffset = 0, autoplay = false) {
    loadGen++;
    const gen = loadGen;
    clearError();
    curChIdx = Math.max(0, Math.min(DATA.chapters.length - 1, idx));
    const ch = DATA.chapters[curChIdx];

    wantPlay = autoplay;
    updatePlayButtons();
    setBuffering(autoplay, `Loading Ch ${pad2(ch.chapter)}…`);

    video.pause();
    audio.pause();

    video.src = ch.video;
    video.muted = true;
    video.preload = autoplay ? "auto" : "metadata";
    video.playbackRate = curSpeed;

    audio.src = getChapterAudioUrl(curAudioCode, ch.chapter);
    audio.preload = autoplay ? "auto" : "metadata";
    audio.playbackRate = curSpeed;
    audio.volume = Number(volSlider.value);
    audio.muted = muteBtn.classList.contains("active");

    nowKicker.textContent = `CHAPTER ${pad2(ch.chapter)} • ACT ${ch.act} • ${ch.mood.toUpperCase()}`;
    nowTitle.textContent = ch.title;
    nowSub.textContent = ch.subtitle;
    renderChapters();
    renderTranscript(ch);
    chTime.textContent = `${fmt(startOffset)} / ${fmt(ch.duration)}`;
    globalTimeEl.textContent = `${fmt(ch.start + startOffset)} / ${fmt(DATA.totalDuration)}`;
    seekBar.value = String(ch.duration ? Math.round((startOffset / ch.duration) * 1000) : 0);

    let vReady = false;
    let aReady = false;
    let started = false;

    const tryReady = () => {
      if (gen !== loadGen) return;
      if (vReady && aReady && !started) {
        started = true;
        setBuffering(false);
        if (autoplay && wantPlay) startPlayback();
        updateUI();
      }
    };

    const onVReady = () => {
      if (gen !== loadGen) return;
      if (startOffset > 0) {
        try { video.currentTime = Math.min(startOffset, Math.max(0, (video.duration || startOffset) - 0.1)); } catch {}
      }
      vReady = true;
      tryReady();
    };
    const onAReady = () => {
      if (gen !== loadGen) return;
      if (startOffset > 0) {
        try { audio.currentTime = Math.min(startOffset, Math.max(0, (audio.duration || startOffset) - 0.1)); } catch {}
      }
      aReady = true;
      tryReady();
    };

    video.addEventListener("loadedmetadata", onVReady, { once: true });
    audio.addEventListener("loadedmetadata", onAReady, { once: true });

    video.load();
    audio.load();
  }

  function switchAudioLanguage(code) {
    loadGen++;
    const gen = loadGen;
    clearError();
    curAudioCode = code;
    safeStorageSet("sc_audio", code);
    const ch = DATA.chapters[curChIdx];
    const t = currentTimeLocal();
    const shouldPlay = wantPlay;

    setBuffering(shouldPlay, "Switching voice…");
    audio.pause();
    audio.src = getChapterAudioUrl(code, ch.chapter);
    audio.preload = "auto";
    audio.playbackRate = curSpeed;
    audio.volume = Number(volSlider.value);
    audio.muted = muteBtn.classList.contains("active");

    audio.addEventListener("loadedmetadata", () => {
      if (gen !== loadGen) return;
      try { audio.currentTime = Math.min(t, Math.max(0, (audio.duration || t) - 0.1)); } catch {}
      setBuffering(false);
      if (shouldPlay && wantPlay) {
        try { video.currentTime = audio.currentTime; } catch {}
        startPlayback();
      }
      updateUI();
    }, { once: true });
    audio.load();
    updateHash();
  }

  function seekToLocal(sec, forcePlay = false) {
    const ch = DATA.chapters[curChIdx];
    const clamped = Math.max(0, Math.min(Math.max(0, ch.duration - 0.15), sec));
    lastHardSeekMs = Date.now();
    try { audio.currentTime = clamped; } catch {}
    try { video.currentTime = clamped; } catch {}
    if (forcePlay && !wantPlay) startPlayback();
    updateUI();
    updateHash();
  }

  // Minimal, non-oscillating media status listeners
  audio.addEventListener("waiting", () => { if (wantPlay) setBuffering(true, "Buffering audio…"); });
  audio.addEventListener("playing", () => { setBuffering(false); clearError(); });
  audio.addEventListener("canplay", () => { if (!video.paused || !wantPlay) setBuffering(false); });
  audio.addEventListener("error", () => {
    if (!audio.getAttribute("src")) return;
    setBuffering(false);
    showError("Audio failed to load. Check your connection and retry.");
  });
  video.addEventListener("error", () => {
    if (!video.getAttribute("src")) return;
    setBuffering(false);
    showError("Video failed to load. Check your connection and retry.");
  });
  audio.addEventListener("ended", () => {
    if (!wantPlay) return;
    if (curChIdx < DATA.chapters.length - 1) {
      loadChapter(curChIdx + 1, 0, true);
    } else {
      pausePlayback();
    }
  });

  retryBtn.addEventListener("click", () => {
    loadChapter(curChIdx, currentTimeLocal(), true);
  });

  // Smooth UI tick + gentle video-follows-audio sync every 300 ms
  setInterval(() => {
    updateUI();
    if (wantPlay) syncVideoToAudio();
  }, 300);

  // Wire controls
  playBtn.addEventListener("click", togglePlay);
  bigPlay.addEventListener("click", togglePlay);
  video.addEventListener("click", togglePlay);
  prevBtn.addEventListener("click", () => loadChapter(Math.max(0, curChIdx - 1), 0, true));
  nextBtn.addEventListener("click", () => loadChapter(Math.min(DATA.chapters.length - 1, curChIdx + 1), 0, true));

  seekBar.addEventListener("input", () => {
    isSeeking = true;
    const ch = DATA.chapters[curChIdx];
    chTime.textContent = `${fmt((Number(seekBar.value) / 1000) * ch.duration)} / ${fmt(ch.duration)}`;
  });
  seekBar.addEventListener("change", () => {
    const ch = DATA.chapters[curChIdx];
    seekToLocal((Number(seekBar.value) / 1000) * ch.duration);
    isSeeking = false;
  });

  audioSel.addEventListener("change", () => switchAudioLanguage(audioSel.value));
  subSel.addEventListener("change", () => { loadSubtitles(subSel.value); updateHash(); });
  subSizeSel.addEventListener("change", () => applySubSize(subSizeSel.value));
  speedSel.addEventListener("change", () => {
    curSpeed = parseFloat(speedSel.value);
    safeStorageSet("sc_speed", String(curSpeed));
    audio.playbackRate = curSpeed;
    video.playbackRate = curSpeed;
  });

  volSlider.addEventListener("input", () => {
    audio.volume = Number(volSlider.value);
    if (audio.volume > 0 && muteBtn.classList.contains("active")) {
      audio.muted = false;
      muteBtn.classList.remove("active");
      muteBtn.textContent = "🔊";
    }
  });
  muteBtn.addEventListener("click", () => {
    audio.muted = !audio.muted;
    muteBtn.classList.toggle("active", audio.muted);
    muteBtn.textContent = audio.muted ? "🔇" : "🔊";
  });

  fsBtn.addEventListener("click", () => {
    if (!document.fullscreenElement) stage.requestFullscreen?.().catch(() => {});
    else document.exitFullscreen?.().catch(() => {});
  });

  shareBtn.addEventListener("click", async () => {
    updateHash();
    try {
      await navigator.clipboard.writeText(location.href);
      shareBtn.textContent = "✓ Link copied!";
      setTimeout(() => { shareBtn.textContent = "🔗 Share timestamp"; }, 1800);
    } catch {
      prompt("Copy this link:", location.href);
    }
  });

  document.querySelectorAll(".tab-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll(".tab-btn").forEach((b) => b.classList.remove("active"));
      document.querySelectorAll(".tab-panel").forEach((p) => p.classList.remove("active"));
      btn.classList.add("active");
      document.getElementById(btn.dataset.tab).classList.add("active");
    });
  });

  document.addEventListener("keydown", (e) => {
    if (["INPUT", "SELECT", "TEXTAREA"].includes(document.activeElement?.tagName)) return;
    if (e.code === "Space") { e.preventDefault(); togglePlay(); }
    else if (e.code === "ArrowRight") { e.preventDefault(); seekToLocal(currentTimeLocal() + 10); }
    else if (e.code === "ArrowLeft") { e.preventDefault(); seekToLocal(currentTimeLocal() - 10); }
    else if (e.key.toLowerCase() === "c") {
      const next = curSubCode === "off" ? "en" : "off";
      subSel.value = next;
      loadSubtitles(next);
    } else if (e.key.toLowerCase() === "f") fsBtn.click();
    else if (e.key.toLowerCase() === "m") muteBtn.click();
    else if (e.key.toLowerCase() === "n") nextBtn.click();
    else if (e.key.toLowerCase() === "p") prevBtn.click();
  });

  // Boot & honor deep-link URL hash (#ch=3&t=42&audio=hi&sub=hi)
  const hp = new URLSearchParams(location.hash.replace(/^#/, ""));
  if (hp.get("audio") && DATA.audioTracks.some((t) => t.code === hp.get("audio"))) curAudioCode = hp.get("audio");
  if (hp.get("sub") && DATA.subtitleTracks.some((t) => t.code === hp.get("sub"))) curSubCode = hp.get("sub");
  const startCh = Math.max(0, Math.min(DATA.chapters.length - 1, (parseInt(hp.get("ch") || "1", 10) || 1) - 1));
  const startT = Math.max(0, parseInt(hp.get("t") || "0", 10) || 0);

  populateSelects();
  renderGallery();
  renderDownloads();
  loadSubtitles(curSubCode);
  loadChapter(startCh, startT, false);
})();
