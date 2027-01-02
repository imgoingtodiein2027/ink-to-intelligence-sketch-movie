(() => {
  const DATA = window.MOVIE_DATA;
  const video = document.getElementById("video");
  const audio = document.getElementById("audio");
  const stage = document.getElementById("stage");
  const bigPlay = document.getElementById("bigPlay");
  const buffering = document.getElementById("buffering");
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
  let cues = [];
  let cueStarts = [];
  let isSeeking = false;
  let wantPlay = false;

  const subCache = new Map();

  function fmt(sec) {
    sec = Math.max(0, Math.floor(sec || 0));
    const m = Math.floor(sec / 60);
    const s = sec % 60;
    return `${String(m).padStart(2, "0")}:${String(s).padStart(2, "0")}`;
  }

  function parseVttTime(str) {
    const parts = str.trim().replace(",", ".").split(":");
    if (parts.length === 3) {
      return Number(parts[0]) * 3600 + Number(parts[1]) * 60 + Number(parts[2]);
    }
    if (parts.length === 2) {
      return Number(parts[0]) * 60 + Number(parts[1]);
    }
    return 0;
  }

  function parseVtt(text) {
    const out = [];
    const blocks = text.replace(/\r\n/g, "\n").replace(/\r/g, "\n").split(/\n\n+/);
    for (const block of blocks) {
      const lines = block.trim().split("\n");
      if (lines.length < 2) continue;
      let ti = 0;
      if (!lines[0].includes("-->") && lines[1].includes("-->")) ti = 1;
      if (!lines[ti] || !lines[ti].includes("-->")) continue;
      const [sStr, eStr] = lines[ti].split("-->");
      const start = parseVttTime(sStr);
      const end = parseVttTime(eStr.trim().split(" ")[0]);
      const cueText = lines.slice(ti + 1).join(" ").trim();
      if (cueText) out.push({ start, end, text: cueText });
    }
    return out;
  }

  async function loadSubtitles(code) {
    curSubCode = code;
    localStorage.setItem("sc_sub", code);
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
        subCache.set(code, parseVtt(txt));
      } catch (err) {
        console.warn("Subtitle load error:", err);
        cues = [];
        cueStarts = [];
        return;
      }
    }
    cues = subCache.get(code) || [];
    cueStarts = cues.map((c) => c.start);
    updateSubtitleUI();
  }

  function findCue(t) {
    if (!cues.length) return "";
    let lo = 0, hi = cueStarts.length - 1, ans = -1;
    while (lo <= hi) {
      const mid = (lo + hi) >> 1;
      if (cueStarts[mid] <= t) {
        ans = mid;
        lo = mid + 1;
      } else {
        hi = mid - 1;
      }
    }
    if (ans >= 0 && t >= cues[ans].start && t <= cues[ans].end) {
      return cues[ans].text;
    }
    return "";
  }

  function applySubSize(sz) {
    curSubSize = sz;
    localStorage.setItem("sc_sub_size", sz);
    subPill.classList.remove("size-sm", "size-lg");
    if (sz === "sm") subPill.classList.add("size-sm");
    if (sz === "lg") subPill.classList.add("size-lg");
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
    chList.innerHTML = "";
    DATA.chapters.forEach((ch, idx) => {
      const btn = document.createElement("button");
      btn.className = "ch-item" + (idx === curChIdx ? " active" : "");
      btn.innerHTML = `
        <span class="ch-num">${String(ch.chapter).padStart(2, "0")}</span>
        <span class="ch-meta">
          <strong>${ch.title}</strong>
          <small>${ch.subtitle}</small>
        </span>
        <span class="ch-dur">${fmt(ch.duration)}</span>
      `;
      btn.addEventListener("click", () => loadChapter(idx, 0, true));
      chList.appendChild(btn);
    });
  }

  function renderTranscript(ch) {
    transcriptBox.innerHTML = "";
    ch.scenes.forEach((sc, i) => {
      const div = document.createElement("div");
      div.className = "scene-card";
      div.dataset.start = String(sc.start);
      div.dataset.end = String(sc.start + sc.duration);
      div.innerHTML = `
        <div class="scene-head">
          <span>${i + 1}. ${sc.title}</span>
          <span>${fmt(ch.start + sc.start)}</span>
        </div>
        <div class="scene-text">${sc.text}</div>
      `;
      div.addEventListener("click", () => {
        seekToLocal(sc.start);
        if (video.paused) togglePlay();
      });
      transcriptBox.appendChild(div);
    });
  }

  function renderGallery() {
    galleryBox.innerHTML = "";
    for (const g of DATA.gallery) {
      const card = document.createElement("div");
      card.className = "gallery-item";
      card.innerHTML = `<img src="${g.img}" loading="lazy" alt="${g.caption}"><span>${g.caption}</span>`;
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
        title: `Audio: ${a.label}`,
        sub: `58m 39s M4A (${a.voice})`,
        href: a.file,
      })),
      ...DATA.chapters.map((ch) => ({
        title: `Ch ${String(ch.chapter).padStart(2, "0")}: ${ch.title}`,
        sub: `${fmt(ch.duration)} English MP4 (burned-in subs)`,
        href: ch.burnedVideo,
      })),
    ];
    downloadsBox.innerHTML = items.map(
      (it) => `<a class="dl-card" href="${it.href}" download><strong>${it.title}</strong><small>${it.sub}</small></a>`
    ).join("");
  }

  function updateHash() {
    const ch = DATA.chapters[curChIdx];
    const t = Math.floor(video.currentTime || 0);
    const params = new URLSearchParams({ ch: ch.chapter, t, audio: curAudioCode, sub: curSubCode });
    history.replaceState(null, "", `#${params.toString()}`);
  }

  function syncAudioToVideo(force = false) {
    const ch = DATA.chapters[curChIdx];
    const target = ch.start + (video.currentTime || 0);
    if (audio.readyState < 1) return;
    if (force || Math.abs(audio.currentTime - target) > 0.28) {
      try {
        audio.currentTime = Math.min(Math.max(0, target), Math.max(0, audio.duration - 0.1));
      } catch {}
    }
  }

  function loadAudioTrack(code) {
    curAudioCode = code;
    localStorage.setItem("sc_audio", code);
    const track = DATA.audioTracks.find((t) => t.code === code) || DATA.audioTracks[0];
    const wasPlaying = wantPlay;
    audio.src = track.file;
    audio.playbackRate = curSpeed;
    audio.volume = Number(volSlider.value);
    audio.muted = muteBtn.classList.contains("active");
    audio.addEventListener("loadedmetadata", () => {
      syncAudioToVideo(true);
      if (wasPlaying) audio.play().catch(() => {});
    }, { once: true });
    audio.load();
  }

  function loadChapter(idx, startOffset = 0, autoplay = false) {
    curChIdx = Math.max(0, Math.min(DATA.chapters.length - 1, idx));
    const ch = DATA.chapters[curChIdx];
    wantPlay = autoplay;
    video.src = ch.video;
    video.muted = true; // Audio comes cleanly from the selectable <audio> track!
    video.playbackRate = curSpeed;
    nowKicker.textContent = `CHAPTER ${String(ch.chapter).padStart(2, "0")} • ACT ${ch.act} • ${ch.mood.toUpperCase()}`;
    nowTitle.textContent = ch.title;
    nowSub.textContent = ch.subtitle;
    renderChapters();
    renderTranscript(ch);
    chTime.textContent = `${fmt(startOffset)} / ${fmt(ch.duration)}`;
    globalTimeEl.textContent = `${fmt(ch.start + startOffset)} / ${fmt(DATA.totalDuration)}`;
    seekBar.value = String(ch.duration ? (startOffset / ch.duration) * 1000 : 0);

    video.addEventListener("loadedmetadata", () => {
      if (startOffset > 0) video.currentTime = Math.min(startOffset, video.duration - 0.1);
      syncAudioToVideo(true);
      if (autoplay) {
        video.play().catch(() => {});
        audio.play().catch(() => {});
      }
      updateSubtitleUI();
    }, { once: true });
    video.load();
    updatePlayButtons(!autoplay);
  }

  function seekToLocal(sec) {
    const ch = DATA.chapters[curChIdx];
    const clamped = Math.max(0, Math.min(ch.duration - 0.1, sec));
    video.currentTime = clamped;
    syncAudioToVideo(true);
    updateSubtitleUI();
    updateHash();
  }

  function updatePlayButtons(isPaused) {
    playBtn.textContent = isPaused ? "▶ Play" : "❚❚ Pause";
    bigPlay.textContent = isPaused ? "▶" : "❚❚";
    bigPlay.classList.toggle("hidden", !isPaused);
  }

  function togglePlay() {
    if (video.paused) {
      wantPlay = true;
      syncAudioToVideo(true);
      video.play().catch(() => {});
      audio.play().catch(() => {});
      updatePlayButtons(false);
    } else {
      wantPlay = false;
      video.pause();
      audio.pause();
      updatePlayButtons(true);
    }
  }

  function updateSubtitleUI() {
    const ch = DATA.chapters[curChIdx];
    const localT = video.currentTime || 0;
    const globalT = ch.start + localT;
    subPill.textContent = findCue(globalT);
    chTime.textContent = `${fmt(localT)} / ${fmt(ch.duration)}`;
    globalTimeEl.textContent = `${fmt(globalT)} / ${fmt(DATA.totalDuration)}`;
    if (!isSeeking && ch.duration > 0) {
      seekBar.value = String((localT / ch.duration) * 1000);
    }
    const cards = transcriptBox.querySelectorAll(".scene-card");
    for (const c of cards) {
      const s = Number(c.dataset.start);
      const e = Number(c.dataset.end);
      c.classList.toggle("active", localT >= s && localT < e);
    }
  }

  // Buffering synchronization so audio & video never drift apart on slow networks
  video.addEventListener("waiting", () => { buffering.classList.add("show"); audio.pause(); });
  video.addEventListener("playing", () => {
    buffering.classList.remove("show");
    syncAudioToVideo(true);
    if (wantPlay) audio.play().catch(() => {});
    updatePlayButtons(false);
  });
  audio.addEventListener("waiting", () => { buffering.classList.add("show"); if (!video.paused) video.pause(); });
  audio.addEventListener("canplay", () => {
    buffering.classList.remove("show");
    if (wantPlay && video.paused) {
      syncAudioToVideo(true);
      video.play().catch(() => {});
      audio.play().catch(() => {});
    }
  });
  video.addEventListener("pause", () => { if (!audio.paused && !buffering.classList.contains("show")) audio.pause(); updatePlayButtons(true); });
  video.addEventListener("ended", () => {
    if (curChIdx < DATA.chapters.length - 1) {
      loadChapter(curChIdx + 1, 0, true);
    } else {
      wantPlay = false;
      audio.pause();
      updatePlayButtons(true);
    }
  });

  setInterval(() => {
    if (!video.paused) {
      updateSubtitleUI();
      syncAudioToVideo(false);
    }
  }, 150);

  // Wire controls
  playBtn.addEventListener("click", togglePlay);
  bigPlay.addEventListener("click", togglePlay);
  video.addEventListener("click", togglePlay);
  prevBtn.addEventListener("click", () => loadChapter(Math.max(0, curChIdx - 1), 0, true));
  nextBtn.addEventListener("click", () => loadChapter(Math.min(DATA.chapters.length - 1, curChIdx + 1), 0, true));

  seekBar.addEventListener("input", () => { isSeeking = true; });
  seekBar.addEventListener("change", () => {
    const ch = DATA.chapters[curChIdx];
    seekToLocal((Number(seekBar.value) / 1000) * ch.duration);
    isSeeking = false;
  });

  audioSel.addEventListener("change", () => { loadAudioTrack(audioSel.value); updateHash(); });
  subSel.addEventListener("change", () => { loadSubtitles(subSel.value); updateHash(); });
  subSizeSel.addEventListener("change", () => applySubSize(subSizeSel.value));
  speedSel.addEventListener("change", () => {
    curSpeed = parseFloat(speedSel.value);
    localStorage.setItem("sc_speed", String(curSpeed));
    video.playbackRate = curSpeed;
    audio.playbackRate = curSpeed;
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
    if (!document.fullscreenElement) stage.requestFullscreen?.();
    else document.exitFullscreen?.();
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
    else if (e.code === "ArrowRight") { e.preventDefault(); seekToLocal((video.currentTime || 0) + 10); }
    else if (e.code === "ArrowLeft") { e.preventDefault(); seekToLocal((video.currentTime || 0) - 10); }
    else if (e.key.toLowerCase() === "c") {
      const next = curSubCode === "off" ? "en" : "off";
      subSel.value = next;
      loadSubtitles(next);
    } else if (e.key.toLowerCase() === "f") {
      fsBtn.click();
    } else if (e.key.toLowerCase() === "m") {
      muteBtn.click();
    } else if (e.key.toLowerCase() === "n") {
      nextBtn.click();
    } else if (e.key.toLowerCase() === "p") {
      prevBtn.click();
    }
  });

  // Boot & read optional URL hash (#ch=3&t=42&audio=hi&sub=hi)
  const hp = new URLSearchParams(location.hash.replace(/^#/, ""));
  if (hp.get("audio") && DATA.audioTracks.some((t) => t.code === hp.get("audio"))) curAudioCode = hp.get("audio");
  if (hp.get("sub") && DATA.subtitleTracks.some((t) => t.code === hp.get("sub"))) curSubCode = hp.get("sub");
  const startCh = Math.max(0, Math.min(DATA.chapters.length - 1, (parseInt(hp.get("ch") || "1", 10) || 1) - 1));
  const startT = Math.max(0, parseInt(hp.get("t") || "0", 10) || 0);

  populateSelects();
  renderGallery();
  renderDownloads();
  loadSubtitles(curSubCode);
  loadAudioTrack(curAudioCode);
  loadChapter(startCh, startT, false);
})();
