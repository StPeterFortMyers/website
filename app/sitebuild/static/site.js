// The menu on phones, photographs opened large, a note to the parish, the audio player,
// searching a list, copy buttons, the Calendar page's List or Month, the Live page and an episode's video.
// Every page reads fine without this file; it only adds these.
(() => {
  "use strict";
  const $ = (selector, root = document) => root.querySelector(selector);
  const $$ = (selector, root = document) => [...root.querySelectorAll(selector)];
  // what a form's Worker is sent, with how long this page has been open (by the browser's stopwatch, never its clock)
  const timed = body => { body.set("ms", Math.round(performance.now())); return body; };

  // the menu on phones
  // (the Menu at the top and the Menu in the bar at the bottom open the same list; without this file, the bar's
  // Menu goes to the list of pages in the footer)
  const menuButton = $(".menu-btn"), menu = $("#menu"), barMenu = $(".bar-menu");
  if (menuButton && menu) {
    const show = open => {
      menu.classList.toggle("open", open);
      for (const b of [menuButton, barMenu]) if (b) b.setAttribute("aria-expanded", open);
    };
    menuButton.addEventListener("click", () => show(!menu.classList.contains("open")));
    if (barMenu) barMenu.addEventListener("click", event => {
      event.preventDefault();
      show(!menu.classList.contains("open"));
      if (menu.classList.contains("open")) menu.querySelector("a")?.focus({ preventScroll: true });
    });
    menu.addEventListener("click", event => { if (event.target.closest("a")) show(false); });
    document.addEventListener("keydown", event => { if (event.key === "Escape") show(false); });
    // a tap anywhere else on the page closes it
    document.addEventListener("click", event => {
      if (menu.classList.contains("open") && !event.target.closest("#menu, .menu-btn, .bar-menu")) show(false);
    });
  }

  // an issue's printable format (decision 0066): the Print button opens the browser's own print window
  for (const button of $$("[data-print]")) {
    button.hidden = false;
    button.addEventListener("click", () => window.print());
  }

  // photographs: a [data-zoom] link opens its picture large; arrows move between them, Esc or a click closes
  const zooms = $$("[data-zoom]");
  if (zooms.length) {
    const box = document.createElement("dialog"), picture = box.appendChild(new Image());
    box.className = "lightbox";
    document.body.append(box);
    let at = 0;
    const show = index => {
      at = (index + zooms.length) % zooms.length;
      picture.src = zooms[at].href;
      picture.alt = $("img", zooms[at]).alt;
    };
    zooms.forEach((link, index) => link.addEventListener("click", event => {
      event.preventDefault();
      show(index);
      box.showModal();
    }));
    box.addEventListener("click", () => box.close());
    box.addEventListener("keydown", event => {
      if (event.key === "ArrowRight") show(at + 1);
      if (event.key === "ArrowLeft") show(at - 1);
    });
  }

  // a note to the parish: written here, sent from the reader's own messages or mail; this page sends nothing
  // With data-endpoint (decision 0062), the note is posted to the contact Worker, which emails it to the parish; if that
  // fails, the note stays on the page and the second button hands it to the reader's own mail.
  const compose = $("form.compose[data-email]");
  if (compose) {
    compose.hidden = false;
    const { sms, email, endpoint } = compose.dataset, status = $(".status", compose);
    const send = $('[value="send"]', compose), own = $('[value="email"]', compose);
    if (compose.elements.t) compose.elements.t.value = Date.now();
    const say = (text, bad) => { status.textContent = text; status.hidden = false; status.classList.toggle("bad", !!bad); };
    const mail = () => {
      const { name, topic, note } = compose.elements;
      return `mailto:${email}?subject=${encodeURIComponent(topic.value)}&body=${encodeURIComponent(`${note.value.trim()}\n\n${name.value.trim()}`)}`;
    };
    compose.addEventListener("submit", async event => {
      event.preventDefault();
      const how = event.submitter?.value;
      if (how === "email") return void (location.href = mail());
      if (how === "sms") {
        const { name, topic, note } = compose.elements;
        return void (location.href = `sms:${sms}?&body=${encodeURIComponent(`${topic.value}: ${note.value.trim()}\n\n${name.value.trim()}`)}`);
      }
      send.disabled = true;
      let result = "unavailable";
      try {
        const reply = await fetch(endpoint, { method: "POST", body: timed(new URLSearchParams(new FormData(compose))) });
        result = (await reply.json()).result || result;
      } catch { /* offline, blocked or down: the reader's own mail */ }
      if (result === "sent") {
        for (const field of $$("label, .cf-turnstile, .actions, .note", compose)) field.hidden = true;
        return say(status.dataset.thanks);
      }
      window.turnstile?.reset();                          // a token works once
      send.disabled = false;
      if (result === "check") return say(status.dataset.retry, true);
      say(status.dataset.fallback, true);
      own.hidden = false;
    });
  }

  // Ask for Prayers (decision 0067): names, each marked living or reposed (0069) and Orthodox or non-Orthodox, posted to the prayers
  // Worker, which encrypts them for the Church Studio and answers with the four Sundays. The page then shows Fr.
  // Hans's thanks, the Sundays and the names as they were typed here (they don't come back from the server). If it
  // can't be sent, the page asks the reader to email info@ instead.
  const pray = $("form.pray");
  if (pray) {
    const list = $(".who-list", pray), row = $(".who-row", pray), add = $(".add", pray), status = $(".status", pray);
    const fallback = $(".pray-fallback"), done = $(".pray-done"), send = $('[value="send"]', pray);
    const max = Number(pray.dataset.max) || 10;
    pray.hidden = false;
    fallback.hidden = true;
    pray.elements.t.value = Date.now();
    const rows = () => $$(".who", list);
    const say = (text, bad) => { status.textContent = text; status.hidden = !text; status.classList.toggle("bad", !!bad); };
    // a name typed means its living / reposed and Orthodox / non-Orthodox must be chosen (no default, 0067 and 0069)
    const need = who => {
      const name = $('[name="name"]', who), first = who === rows()[0];
      for (const radio of $$('[type="radio"]', who)) radio.required = first || !!name.value.trim();
    };
    list.addEventListener("input", event => need(event.target.closest(".who")));
    add.addEventListener("click", () => {
      const n = rows().length;
      if (n >= max) return;
      const who = row.content.firstElementChild.cloneNode(true);
      const label = `${pray.dataset.name} ${n + 1}`;
      $('[name="name"]', who).setAttribute("aria-label", label);
      $(".orth", who).setAttribute("aria-label", `${label}: ${pray.dataset.or}`);
      $(".state", who).setAttribute("aria-label", `${label}: ${pray.dataset.state}`);
      for (const radio of $$(".orth [type=radio]", who)) radio.name = `faith-${n}`;
      for (const radio of $$(".state [type=radio]", who)) radio.name = `state-${n}`;
      list.append(who);
      $('[name="name"]', who).focus();
      add.hidden = n + 1 >= max;
    });
    const sunday = day => new Date(`${day}T12:00:00Z`).toLocaleDateString("en-US", { weekday: "long", month: "long", day: "numeric", year: "numeric", timeZone: "UTC" });
    const fill = (ul, items) => ul.replaceChildren(...items.map(text => Object.assign(document.createElement("li"), { textContent: text })));
    pray.addEventListener("submit", async event => {
      event.preventDefault();
      const names = rows().map(who => [$('[name="name"]', who).value.trim(), $(".orth :checked", who)?.value || "",
        $(".state :checked", who)?.value || ""]).filter(([name]) => name);
      if (names.some(([, faith, state]) => !faith || !state)) return say(status.dataset.choose, true);
      const body = new URLSearchParams();
      for (const [name, faith, state] of names) { body.append("name", name); body.append("faith", faith); body.append("state", state); }
      for (const key of ["from", "email", "website", "t", "cf-turnstile-response"]) body.set(key, pray.elements[key]?.value ?? "");
      send.disabled = true;
      say("");
      let answer = { result: "unavailable" };
      try {
        const reply = await fetch(pray.dataset.endpoint, { method: "POST", body: timed(body) });
        answer = await reply.json();
      } catch { /* offline, blocked or down: email info@ instead */ }
      if (answer.result === "stored" && Array.isArray(answer.sundays)) {
        fill($(".sundays", done), answer.sundays.map(sunday));
        for (const group of $$(".group", done)) {
          const mine = names.filter(([, faith, state]) => `${state}-${faith}` === group.dataset.group).map(([name]) => name);
          fill($("ul", group), mine);
          group.hidden = !mine.length;
        }
        pray.hidden = true;
        done.hidden = false;
        done.focus();
        return;
      }
      window.turnstile?.reset();                          // a token works once
      send.disabled = false;
      if (answer.result === "check") return say(status.dataset.retry, true);
      if (answer.result === "invalid") return say(status.dataset.invalid, true);
      fallback.hidden = false;
      fallback.scrollIntoView({ block: "nearest" });
    });
  }

  // Online giving (decision 0068): the fund, amount and how often go to the giving Worker, which answers with the key to a
  // Stripe form; that form opens here, in Stripe's own frame, so card and bank numbers never touch this page.
  const give = $("form.give-form");
  if (give) {
    const pay = $(".give-pay"), done = $(".give-done"), status = $(".status", give), send = $(".btn", give);
    let checkout = null, gift = "";
    const fresh = () => { give.elements.t.value = Date.now(); };
    const say = text => { status.textContent = text; status.hidden = !text; status.classList.toggle("bad", !!text); };
    const close = () => { checkout?.destroy(); checkout = null; pay.hidden = true; };
    const again = () => { close(); give.hidden = false; send.disabled = false; window.turnstile?.reset(); fresh(); };   // a token works once
    const money = cents => (cents / 100).toLocaleString("en-US", { style: "currency", currency: "USD" });
    const chosen = name => $$(`[name="${name}"]`, give).find(r => r.checked);
    // The gift with Stripe's fee on top, as the giving Worker works it out (worker.js, covered); the Worker's is charged.
    const { cover } = give.elements, ask = cover.nextElementSibling, asking = ask.textContent;
    const fees = JSON.parse(cover.dataset.fees), often = JSON.parse(cover.dataset.often);
    const covered = (gift, { percent, fixed, most = Infinity }) => {
      const fee = total => Math.min(Math.round(total * percent / 100) + fixed, most);
      let total = Math.min(Math.floor((gift + fixed) / (1 - percent / 100)) - 2, gift + most);
      while (total - fee(total) < gift) total++;
      return total;
    };
    const quote = () => {
      const m = /^\$?\s*(\d{1,3}(?:,\d{3})+|\d{1,7})(?:\.(\d{1,2}))?$/.exec(give.elements.amount.value.trim());
      const amount = m ? Number(m[1].replace(/,/g, "")) * 100 + Number((m[2] || "").padEnd(2, "0")) : 0;
      const total = amount >= 500 && amount <= 250000 ? covered(amount, fees[chosen("pay").value]) : 0;
      ask.textContent = total ? cover.dataset.text.replace("{fee}", money(total - amount)).replace("{total}", money(total))
        .replace("{often}", often[chosen("every").value]) : asking;
    };
    give.addEventListener("input", quote);
    quote();
    give.hidden = false;
    fresh();
    $(".give-sum .btn", pay).addEventListener("click", () => { again(); give.elements.amount.focus(); });
    give.addEventListener("submit", async event => {
      event.preventDefault();
      const body = new URLSearchParams(new FormData(give));
      send.disabled = true;
      say("");
      let answer = { result: "unavailable" };
      if (window.Stripe) {
        try {
          answer = await (await fetch(give.dataset.endpoint, { method: "POST", body: timed(body) })).json();
        } catch { /* offline, blocked or down: by mail instead */ }
      }
      if (answer.result === "ready") {
        gift = [give.elements.fund.selectedOptions[0].textContent, money(answer.total), chosen("every").parentElement.textContent.trim()].join(" · ");
        try {
          checkout = await window.Stripe(give.dataset.stripe).createEmbeddedCheckoutPage({
            fetchClientSecret: async () => answer.clientSecret,
            onComplete: () => {
              close();
              $(".give-gift", done).textContent = gift;
              $(".note", done).hidden = chosen("pay").value !== "bank";
              done.hidden = false;
              done.focus();
            },
          });
          $(".give-sum strong", pay).textContent = gift;
          give.hidden = true;
          pay.hidden = false;
          checkout.mount($(".give-stripe", pay));
          pay.focus();
          return;
        } catch { /* Stripe's form wouldn't open */ }
      }
      again();
      say(status.dataset[answer.result] || status.dataset.fallback);
    });
  }

  // the audio player: any [data-play] button plays its episode in the bar at the bottom
  const player = $("#player"), audio = $("#player-audio"), title = $("#player-title");
  if (player) {
    document.addEventListener("click", event => {
      const button = event.target.closest("[data-play]");
      if (!button) return;
      const { play, title: name, show, art, url } = button.dataset;
      if (audio.getAttribute("src") !== play) audio.src = play;
      title.textContent = name;
      title.href = url;
      player.hidden = false;
      document.body.classList.add("playing");
      audio.play().catch(() => {});                // the browser may want a second press; the controls are there
      if ("mediaSession" in navigator) {
        navigator.mediaSession.metadata = new MediaMetadata({ title: name, artist: show, artwork: art ? [{ src: art }] : [] });
      }
    });
    $("#player-close").addEventListener("click", () => {
      audio.pause();
      player.hidden = true;
      document.body.classList.remove("playing");
    });
  }

  // search within a list: <input data-filter="id"> hides the <li data-text> of #id that don't match. Every word typed
  // must be found, in any order. With data-index, the words of each item (by its data-slug) are fetched the first time
  // someone types, and the place a word was found is shown under the item.
  const fold = s => s.normalize("NFD").replace(/[\u0300-\u036f]/g, "").replace(/[\u2018\u2019]/g, "'").toLowerCase();
  const foldEach = s => s.split("").map(c => { const f = fold(c); return f.length === 1 ? f : c; }).join("");   // same length, for showing where
  for (const input of $$("[data-filter]")) {
    const items = $$(`#${input.dataset.filter} > li`), none = $(`[data-empty="${input.dataset.filter}"]`);
    let index = null, asked = false;
    const show = () => {
      const words = fold(input.value).split(/\s+/).filter(Boolean);
      let shown = 0;
      for (const item of items) {
        const full = index?.[item.dataset.slug], text = full ? foldEach(full) : item.dataset.text;
        item.hidden = !words.every(w => text.includes(w));
        if (!item.hidden) shown++;
        const hit = $(".hit", item);
        if (!hit) continue;
        hit.hidden = true;
        if (item.hidden || !words.length || !full) continue;
        const at = text.indexOf(words[0]);
        const from = at > 70 ? full.indexOf(" ", at - 70) + 1 : 0;                         // whole words either side
        const end = full.indexOf(" ", at + words[0].length + 90), to = end < 0 ? full.length : end;
        if (at < 0) continue;
        hit.replaceChildren((from ? "…" : "") + full.slice(from, at), Object.assign(document.createElement("mark"),
          { textContent: full.slice(at, at + words[0].length) }), full.slice(at + words[0].length, to) + (to < full.length ? "…" : ""));
        hit.hidden = false;
      }
      if (none) none.hidden = shown > 0;
    };
    input.addEventListener("input", () => {
      show();
      if (input.dataset.index && !asked) {
        asked = true;
        fetch(input.dataset.index).then(r => r.ok ? r.json() : null).then(found => { index = found; show(); }).catch(() => {});
      }
    });
  }

  // long show notes: four lines, then "Read more"
  for (const button of $$("[data-unclamp]")) {
    const notes = document.getElementById(button.dataset.unclamp);
    notes.classList.add("clamp");
    if (notes.scrollHeight <= notes.clientHeight + 8) {
      notes.classList.remove("clamp");
      continue;
    }
    button.hidden = false;
    button.addEventListener("click", () => { notes.classList.remove("clamp"); button.hidden = true; });
  }

  // copy an address (a podcast feed, the calendar)
  // the Calendar page: List or Month, remembered in this browser; a day in the month view opens it in the list
  const views = $("[data-views]");
  if (views && $(".views", views)) {
    const show = (name, remember) => {
      for (const b of $$("[data-view]", views)) b.setAttribute("aria-pressed", String(b.dataset.view === name));
      for (const p of $$("[data-panel]", views)) p.hidden = p.dataset.panel !== name;
      if (remember) { try { localStorage.setItem("calendar-view", name); } catch { /* private browsing: fine */ } }
      if (nav && !nav.hidden) tuck();
    };
    $(".views", views).hidden = false;
    // one month at a time, the same month in both views, opening on this month; the arrows turn back two months and
    // ahead a year (Fr. Hans, 2026-12-12 and 2026-12-15)
    const nav = $(".month-nav", views), names = $$('[data-panel="list"] .mo', views).map(m => m.dataset.name);
    let at = 0;
    // In the list, this month starts at today: its earlier days are tucked away until the back arrow shows them, and
    // tucked away again when you come back to it (Fr. Hans, 2026-12-15). The month view always shows the whole month.
    const now = nav ? Math.min(Number(nav.dataset.now) || 0, names.length - 1) : 0;
    const thisMonth = $(`[data-panel="list"] .mo[data-mo="${now}"]`, views);
    const tucks = !!thisMonth && $$("li.past", thisMonth).length > 0 && $$("li:not(.past)", thisMonth).length > 0;
    let earlier = false;                       // this month's earlier days are showing in the list
    const listShown = () => !$('[data-panel="list"]', views).hidden;
    const tuck = () => {
      if (thisMonth) thisMonth.classList.toggle("from-today", tucks && !earlier);
      const back = $('[data-step="-1"]', nav), backShows = tucks && !earlier && at === now && listShown();
      back.disabled = at === 0 && !backShows;
      back.setAttribute("aria-label", backShows ? "Earlier this month" : "Previous month");
    };
    const turn = i => {
      at = Math.max(0, Math.min(names.length - 1, i));
      if (at !== now) earlier = false;
      for (const m of $$(".mo", views)) m.hidden = Number(m.dataset.mo) !== at;
      $(".month-now", nav).textContent = names[at];
      $('[data-step="1"]', nav).disabled = at === names.length - 1;
      tuck();
    };
    const showEarlier = () => { earlier = true; tuck(); };
    if (nav && names.length) {
      views.classList.add("paged");
      nav.hidden = false;
      for (const b of $$("[data-step]", nav)) b.addEventListener("click", () => {
        if (b.dataset.step === "-1" && at === now && tucks && !earlier && listShown()) {
          showEarlier();
          nav.scrollIntoView({ block: "start" });
        } else turn(at + Number(b.dataset.step));
      });
      const asked = location.hash.startsWith("#d-") && document.getElementById(location.hash.slice(1));
      if (asked && asked.classList.contains("past")) earlier = true;   // a link to an earlier day shows it
      turn(asked ? Number(asked.closest(".mo").dataset.mo) : now);   // a link to a day opens its month
      if (asked) asked.scrollIntoView({ block: "start" });
    }
    let start = "list";
    try { start = localStorage.getItem("calendar-view") || "list"; } catch { /* fine */ }
    if (location.hash === "#month") start = "month";
    show(start === "month" ? "month" : "list", false);
    for (const b of $$("[data-view]", views)) b.addEventListener("click", () => show(b.dataset.view, true));
    views.addEventListener("click", event => {
      const cell = event.target.closest(".cal a.cell");
      if (!cell) return;
      event.preventDefault();
      const day = document.getElementById(cell.getAttribute("href").slice(1));
      if (day && day.classList.contains("past")) showEarlier();
      show("list", false);
      if (day) { day.scrollIntoView({ block: "start" }); day.classList.add("picked"); setTimeout(() => day.classList.remove("picked"), 2000); }
    });
  }

  for (const button of $$("[data-copy]")) {
    button.addEventListener("click", async () => {
      try { await navigator.clipboard.writeText(button.dataset.copy); } catch { return; }
      const label = button.textContent;
      button.textContent = "Copied";
      setTimeout(() => { button.textContent = label; }, 1800);
    });
  }

  // Live: the service that is live or next is in the page already (its player loads with it); a recent service opens
  // in its place when pressed
  const stage = $("#stage");
  if (stage) {
    document.addEventListener("click", event => {
      const link = event.target.closest("[data-video]");
      if (!link || !link.dataset.video.startsWith("https://www.youtube-nocookie.com/embed/")) return;
      event.preventDefault();
      const frame = document.createElement("iframe");
      frame.src = link.dataset.video;
      frame.title = "Live stream";
      frame.allow = "autoplay; encrypted-media; picture-in-picture; fullscreen";
      stage.replaceChildren(frame);
      stage.scrollIntoView({ block: "nearest" });
    });

    // Recent services (decision 0061): eight at first, the rest with "Show more"; without the script, all of them
    const replays = $("[data-replays]"), more = $("[data-more-replays]");
    if (replays && more && replays.children.length > 8) {
      replays.classList.add("folded");
      more.hidden = false;
      more.addEventListener("click", () => { replays.classList.remove("folded"); more.hidden = true; });
    }

    // Follow the Publisher's status each minute, and load the page again when another service is up. It works once
    // both are on the same address; elsewhere the browser may refuse, and the page keeps what it was built with.
    if (stage.dataset.status) {
      setInterval(async () => {
        const frame = $("iframe", stage);
        if (frame && !("featured" in frame.dataset)) return;   // a recent service chosen by the reader: leave it alone
        try {
          const response = await fetch(stage.dataset.status, { cache: "no-store" });
          const id = response.ok && (await response.json()).hero?.video_id;
          if (!id || id === stage.dataset.current || sessionStorage.getItem("live") === id) return;
          sessionStorage.setItem("live", id);      // once per service, in case the page isn't rebuilt yet
          location.reload();
        } catch { /* not reachable from here */ }
      }, 60000);
    }
  }

  // An episode's video (decision 0057): its screen is on the page; pressing it opens YouTube's player there, only then.
  // Listen and the video don't play over each other: the video pauses the audio, Listen pauses the video.
  const screen = $("#screen");
  if (screen) {
    const origin = "https://www.youtube-nocookie.com";
    const tell = func => $("iframe", screen)?.contentWindow?.postMessage(JSON.stringify({ event: "command", func, args: [] }), origin);
    document.addEventListener("click", event => {
      if (event.target.closest("[data-play]")) { tell("pauseVideo"); return; }
      const link = event.target.closest("[data-watch]");
      if (!link || !link.dataset.watch.startsWith(origin + "/embed/")) return;
      event.preventDefault();
      $("#player-audio")?.pause();
      if ($("iframe", screen)) tell("playVideo");
      else {
        const frame = document.createElement("iframe");
        frame.src = link.dataset.watch;
        frame.title = link.closest("article")?.querySelector("h1")?.textContent.trim() || "Video";
        frame.allow = "autoplay; encrypted-media; picture-in-picture; fullscreen";
        frame.allowFullscreen = true;
        $(".stage", screen).replaceChildren(frame);
      }
    });
  }

  // The newsletter's subscribe form (0063). Mailchimp's signup address answers with a short JSON-with-callback reply
  // when given `c`, so the reader stays here; its words are shown as text only. No answer: Mailchimp's own page.
  const subscribe = $(".subscribe");
  if (subscribe) {
    subscribe.hidden = false;
    $(".sub-link")?.remove();
    const note = $(".sub-note", subscribe), button = $("button", subscribe);
    subscribe.addEventListener("submit", event => {
      event.preventDefault();
      button.disabled = true;
      const name = `mc${Date.now()}`, script = document.createElement("script");
      const away = () => { cleanup(); location.href = subscribe.dataset.fallback; };
      const timer = setTimeout(away, 8000);
      const cleanup = () => { clearTimeout(timer); delete window[name]; script.remove(); button.disabled = false; };
      window[name] = reply => {
        cleanup();
        const ok = reply?.result === "success", already = /already subscribed/i.test(reply?.msg || "");
        note.textContent = ok ? note.dataset.ok : already ? note.dataset.already : note.dataset.error;
        note.classList.toggle("done", ok || already);
        if (ok || already) for (const el of subscribe.querySelectorAll("input, button")) el.hidden = true;
      };
      script.onerror = away;
      script.src = `${subscribe.dataset.action}&${new URLSearchParams(new FormData(subscribe))}&c=${name}`;
      document.head.append(script);
    });
  }
})();
