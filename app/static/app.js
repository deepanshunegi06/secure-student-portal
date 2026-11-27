// Secure Student Portal - client behaviour.
// Served as an external file because the Content-Security-Policy forbids
// inline script. All DOM updates use textContent / createElement - never
// innerHTML with data - so nothing returned by the server can become markup.
(function () {
  "use strict";
  var body = document.body;
  var CSRF = body.getAttribute("data-csrf");
  var ICONS = document.querySelector("link[rel=stylesheet]").href.replace(/style\.css.*$/, "icons.svg");

  function $(sel, root) { return (root || document).querySelector(sel); }
  function $all(sel, root) { return Array.prototype.slice.call((root || document).querySelectorAll(sel)); }
  function el(tag, cls, text) {
    var e = document.createElement(tag);
    if (cls) e.className = cls;
    if (text !== undefined && text !== null) e.textContent = text;
    return e;
  }
  function icon(name) {
    var ns = "http://www.w3.org/2000/svg";
    var svg = document.createElementNS(ns, "svg");
    svg.setAttribute("class", "icon");
    svg.setAttribute("aria-hidden", "true");
    var use = document.createElementNS(ns, "use");
    use.setAttribute("href", ICONS + "#i-" + name);
    svg.appendChild(use);
    return svg;
  }
  function api(url, data, opts) {
    opts = opts || {};
    var headers = { "Content-Type": "application/json" };
    if (opts.csrf !== false) headers["X-CSRFToken"] = CSRF;
    return fetch(url, { method: "POST", headers: headers, body: JSON.stringify(data || {}), credentials: "same-origin" })
      .then(function (r) {
        resetCountdown();
        return r.text().then(function (t) {
          var j = null; try { j = JSON.parse(t); } catch (e) { /* html error page */ }
          return { status: r.status, ok: r.ok, data: j };
        });
      });
  }
  function fmt(n) { return Number(n).toLocaleString("en-IN"); }
  function debounce(fn, ms) { var t; return function () { var a = arguments; clearTimeout(t); t = setTimeout(function () { fn.apply(null, a); }, ms); }; }

  // ---------------------------------------------------------------- tooltip
  var tip = $("#tooltip");
  document.addEventListener("mousemove", function (ev) {
    var t = ev.target.closest ? ev.target.closest("[data-tip]") : null;
    if (!t || !tip) { if (tip) tip.classList.remove("show"); return; }
    tip.textContent = t.getAttribute("data-tip");
    tip.style.left = Math.min(ev.clientX + 14, window.innerWidth - tip.offsetWidth - 8) + "px";
    tip.style.top = (ev.clientY + 14) + "px";
    tip.classList.add("show");
  });

  // ---------------------------------------------------------------- reveal password
  $all("[data-reveal]").forEach(function (b) {
    b.addEventListener("click", function () {
      var inp = b.parentNode.querySelector("input");
      var show = inp.type === "password";
      inp.type = show ? "text" : "password";
      b.setAttribute("aria-label", show ? "Hide password" : "Show password");
      b.replaceChild(icon(show ? "eye-off" : "eye"), b.firstElementChild);
    });
  });

  // ---------------------------------------------------------------- autosubmit
  $all("[data-autosubmit]").forEach(function (s) { s.addEventListener("change", function () { s.form.submit(); }); });

  // ---------------------------------------------------------------- password strength (server-checked)
  var LABELS = ["", "Weak", "Fair", "Strong", "Excellent"];
  $all("[data-pw-check]").forEach(function (inp) {
    var name = inp.getAttribute("data-pw-check");
    var meter = $('[data-meter-for="' + name + '"]');
    var label = $('[data-meter-label-for="' + name + '"]');
    var list = $('[data-checklist-for="' + name + '"]');
    var form = inp.form;
    function setRule(rule, ok) {
      var li = list.querySelector('[data-rule="' + rule + '"]');
      if (li) li.classList.toggle("ok", !!ok);
    }
    var check = debounce(function () {
      var pw = inp.value;
      if (!pw) { meter.setAttribute("data-score", "0"); label.textContent = "Use a passphrase: 15+ characters, e.g. four random words"; ["len", "common", "personal", "breach"].forEach(function (r) { setRule(r, false); }); return; }
      var email = form.querySelector("[name=email]"), nm = form.querySelector("[name=full_name]");
      api("/lab/api/password-strength", { password: pw, email: email ? email.value : "", name: nm ? nm.value : "" })
        .then(function (res) {
          if (!res.data) return;
          var d = res.data;
          setRule("len", d.rules.len); setRule("common", d.rules.common); setRule("personal", d.rules.personal);
          setRule("breach", d.rules.breach === true);
          meter.setAttribute("data-score", String(d.score));
          if (d.breached) label.textContent = "Found in " + fmt(d.breached) + " data breaches. Choose another password.";
          else label.textContent = LABELS[d.score] + (d.rules.breach === true ? " · not found in breach database" : "");
        });
    }, 450);
    inp.addEventListener("input", check);
  });

  // ---------------------------------------------------------------- session countdown
  var countdownTimer = null, remaining = 0, idleSeconds = parseInt(body.getAttribute("data-idle-seconds"), 10) || 900;
  var pill = $("#session-pill"), left = $("#session-left"), modal = $("#session-modal"), mcount = $("#session-modal-count");
  function resetCountdown() { remaining = idleSeconds; if (modal) modal.classList.remove("show"); }
  function tick() {
    remaining -= 1;
    var m = Math.max(0, Math.floor(remaining / 60)), s = Math.max(0, remaining % 60);
    if (left) left.textContent = m + ":" + (s < 10 ? "0" : "") + s;
    if (pill) pill.classList.toggle("warn", remaining <= 60);
    if (modal) {
      if (remaining <= 60 && remaining > 0) { modal.classList.add("show"); mcount.textContent = remaining; }
    }
    if (remaining <= 0) {
      clearInterval(countdownTimer);
      window.location.href = body.getAttribute("data-login-url");
    }
  }
  if (body.getAttribute("data-logged-in") === "1") {
    resetCountdown(); tick();
    countdownTimer = setInterval(tick, 1000);
    var stay = $("#stay-signed-in");
    if (stay) stay.addEventListener("click", function () { api(body.getAttribute("data-ping-url"), {}); });
  }

  // ================================================================ SECURITY LAB
  var lab = $("[data-lab]");
  if (!lab) return;

  function showTab(name) {
    $all(".lab-nav [data-tab]").forEach(function (b) { b.setAttribute("aria-selected", String(b.getAttribute("data-tab") === name)); });
    $all(".lab-panel").forEach(function (p) { p.classList.toggle("active", p.id === "tab-" + name); });
  }
  $all(".lab-nav [data-tab]").forEach(function (b) {
    b.addEventListener("click", function () { showTab(b.getAttribute("data-tab")); history.replaceState(null, "", "#" + b.getAttribute("data-tab")); });
  });
  function fromHash() { if (location.hash && $("#tab-" + location.hash.slice(1))) showTab(location.hash.slice(1)); }
  fromHash();
  window.addEventListener("hashchange", fromHash);

  // Lab inputs live in plain <div data-form> containers (not <form>s) so they can
  // never be submitted as a page request; field(f, "name") finds an input inside.
  function field(f, name) { return f.querySelector('[name="' + name + '"]'); }
  function busy(btn, on) { if (btn) btn.disabled = on; }
  function verdict(kind, iconName, title, sub) {
    var v = el("div", "verdict " + kind);
    v.appendChild(icon(iconName));
    var span = el("span", null, title);
    if (sub) span.appendChild(el("small", null, sub));
    v.appendChild(span);
    return v;
  }
  function clear(node) { while (node.firstChild) node.removeChild(node.firstChild); }
  function rowsTable(rows) {
    var t = el("table");
    var head = el("tr"); ["id", "username", "role"].forEach(function (h) { head.appendChild(el("th", null, h)); });
    var th = el("thead"); th.appendChild(head); t.appendChild(th);
    var tb = el("tbody");
    rows.forEach(function (r) { var tr = el("tr"); r.forEach(function (c) { tr.appendChild(el("td", "mono", String(c))); }); tb.appendChild(tr); });
    t.appendChild(tb);
    var w = el("div", "table-wrap stack-top"); w.appendChild(t); return w;
  }

  // ---- SQL injection
  var sqliForm = $('[data-form="sqli"]');
  $all("[data-sqli]").forEach(function (b) {
    b.addEventListener("click", function () {
      field(sqliForm, "username").value = b.getAttribute("data-u"); field(sqliForm, "password").value = b.getAttribute("data-p");
      runSqli();
    });
  });
  function runSqli(btn) {
    busy(btn, true);
    api("/lab/api/sqli", { username: field(sqliForm, "username").value, password: field(sqliForm, "password").value }).then(function (res) {
      busy(btn, false);
      var out = $('[data-out="sqli"]'); out.classList.remove("hidden");
      var d = res.data; if (!d) return;
      // vulnerable query with user input highlighted
      var vq = $("[data-sqli-vq]"); clear(vq);
      vq.appendChild(el("span", "cm", "-- query text sent to the database\n"));
      d.vulnerable.parts.forEach(function (p) { vq.appendChild(el("span", p.u ? "hl" : null, p.t)); });
      var vr = $("[data-sqli-vres]"); clear(vr);
      var v = d.vulnerable;
      var leaked = v.rows.some(function (r) { return String(r[1]).indexOf(" : ") > -1; });
      if (v.verdict === "bypassed" && leaked) vr.appendChild(verdict("bad", "circle-x", "Entire password table leaked!", "UNION injection appended every username and plaintext password to the result."));
      else if (v.verdict === "bypassed") vr.appendChild(verdict("bad", "circle-x", "Authentication bypassed!", "Logged in as '" + v.rows[0][1] + "' (role: " + v.rows[0][2] + ") without the password."));
      else if (v.verdict === "login") vr.appendChild(verdict("neutral", "info", "Legitimate login", "Correct credentials, so both versions accept them."));
      else if (v.verdict === "error") vr.appendChild(verdict("bad", "triangle-alert", "Database error leaked", v.error + " (the attacker learns about the database structure)"));
      else vr.appendChild(verdict("neutral", "info", "No rows matched", "This payload didn't work, but the query is still injectable."));
      if (v.rows.length) vr.appendChild(rowsTable(v.rows));
      // secure
      var sq = $("[data-sqli-sq]"); clear(sq);
      sq.appendChild(el("span", "cm", "-- structure and data are sent separately\n"));
      sq.appendChild(el("span", null, d.secure.query + "\n"));
      sq.appendChild(el("span", "hl-safe", "params = " + JSON.stringify(d.secure.params)));
      var sr = $("[data-sqli-sres]"); clear(sr);
      if (d.secure.verdict === "login") sr.appendChild(verdict("good", "circle-check", "Legitimate login accepted", "Correct credentials still work."));
      else sr.appendChild(verdict("good", "shield-check", "Attack blocked", "The payload was compared as plain text. No user is called that."));
    });
  }

  // ---- Hashing
  function runHash(btn) {
    busy(btn, true);
    api("/lab/api/hash", { password: field($('[data-form="hash"]'), "password").value }).then(function (res) {
      busy(btn, false);
      var d = res.data; if (!d || d.error) return;
      $('[data-out="hash"]').classList.remove("hidden");
      function set(k, v) { var n = $('[data-h="' + k + '"]'); if (n) n.textContent = v; }
      set("md5", d.md5); set("md5b", d.md5); set("argon1", d.argon1); set("argon2", d.argon2);
      set("md5_rate", fmt(d.md5_rate)); set("argon_rate", d.argon_rate + " (" + d.argon_ms + " ms each)");
      set("slowdown", d.slowdown ? fmt(d.slowdown) + "× slower" : "-");
    });
  }

  // ---- Brute force
  function runBrute(btn) {
    var guesses = $("[data-brute-list]").value.split("\n").map(function (s) { return s.trim(); }).filter(Boolean).slice(0, 8);
    busy(btn, true);
    var list = $('[data-out="brute"]'); clear(list);
    api("/lab/api/bruteforce", { guesses: guesses }).then(function (res) {
      busy(btn, false);
      if (!res.data) { list.appendChild(el("li", "locked", "Rate limited (HTTP " + res.status + "). Wait a minute and try again.")); list.lastChild.classList.add("in"); return; }
      res.data.timeline.forEach(function (a, i) {
        var li = el("li", a.outcome === "success" ? "success" : (a.outcome === "locked" || a.outcome === "blocked" ? "locked" : ""));
        li.appendChild(el("span", "n", "#" + a.n));
        li.appendChild(el("code", null, a.guess));
        var map = {
          failed: ["status status-warn", "triangle-alert", "Wrong password (" + a.failures + "/" + res.data.timeline.length + ")"],
          locked: ["status status-bad", "lock", "Wrong, ACCOUNT LOCKED"],
          blocked: ["status status-bad", "ban", "Refused: account is locked"],
          success: ["status status-good", "circle-check", "Logged in"]
        }[a.outcome];
        var st = el("span", map[0]); st.appendChild(icon(map[1])); st.appendChild(document.createTextNode(a.outcome === "failed" ? "Wrong password (fail " + a.failures + ")" : map[2]));
        li.appendChild(st);
        li.appendChild(el("span", "muted small mono", a.ms + " ms"));
        list.appendChild(li);
        setTimeout(function () { li.classList.add("in"); }, 180 * i);
      });
    });
  }

  // ---- Validation
  var valForm = $('[data-form="validate"]');
  var runValidate = debounce(function () {
    api("/lab/api/validate", { field: field(valForm, "field").value, value: field(valForm, "value").value }).then(function (res) {
      var out = $('[data-out="validate"]'); clear(out);
      var d = res.data; if (!d) return;
      out.appendChild(d.ok ? verdict("good", "circle-check", "Accepted", "Stored as: " + JSON.stringify(d.cleaned)) : verdict("bad", "circle-x", "Rejected: " + d.error, "Nothing reaches the database."));
      var rule = el("p", "small muted stack-top", "Allow-list rule: " + d.rule);
      out.appendChild(rule);
    });
  }, 250);
  field(valForm, "value").addEventListener("input", runValidate);
  field(valForm, "field").addEventListener("change", runValidate);
  $all("[data-val]").forEach(function (b) {
    b.addEventListener("click", function () {
      var i = b.getAttribute("data-val").indexOf("|");
      field(valForm, "field").value = b.getAttribute("data-val").slice(0, i);
      field(valForm, "value").value = b.getAttribute("data-val").slice(i + 1);
      runValidate();
    });
  });
  runValidate();

  // ---- XSS
  var xssForm = $('[data-form="xss"]');
  $all("[data-xss]").forEach(function (b) { b.addEventListener("click", function () { field(xssForm, "payload").value = b.getAttribute("data-xss"); runXss(); }); });
  function runXss(btn) {
    busy(btn, true);
    api("/lab/api/xss", { payload: field(xssForm, "payload").value }).then(function (res) {
      busy(btn, false);
      var d = res.data; if (!d) return;
      $('[data-out="xss"]').classList.remove("hidden");
      var l1 = $("[data-xss-l1]"); clear(l1);
      l1.appendChild(d.name_rule_ok ? verdict("neutral", "info", "Allowed as a name") : verdict("good", "circle-check", "Rejected as a name", "Names may only contain letters and spaces."));
      $("[data-xss-esc]").textContent = d.escaped;
      $("[data-xss-text]").textContent = field(xssForm, "payload").value;
      var f = $("[data-xss-found]"); clear(f);
      f.appendChild(icon("scan-search"));
      f.appendChild(el("span", null, d.findings.length ? "Detected attack techniques: " + d.findings.join(", ") + ". All neutralised." : "No known attack patterns detected."));
    });
  }

  // ---- CSRF (real requests)
  $all("[data-csrf-demo]").forEach(function (b) {
    b.addEventListener("click", function () {
      var forged = b.getAttribute("data-csrf-demo") === "forged";
      busy(b, true);
      api("/lab/api/csrf-probe", { action: "change-email", to: "attacker@evil.example" }, { csrf: !forged }).then(function (res) {
        busy(b, false);
        var list = $('[data-out="csrf"]');
        var li = el("li", res.ok ? "success" : "locked");
        li.appendChild(el("span", "n", "POST"));
        li.appendChild(el("code", null, forged ? "no X-CSRFToken header (cross-site forgery)" : "X-CSRFToken: " + CSRF.slice(0, 18) + "…"));
        var st = el("span", res.ok ? "status status-good" : "status status-bad");
        st.appendChild(icon(res.ok ? "circle-check" : "ban"));
        st.appendChild(document.createTextNode("HTTP " + res.status + (res.ok ? " Accepted" : " Rejected")));
        li.appendChild(st);
        list.insertBefore(li, list.firstChild);
        setTimeout(function () { li.classList.add("in"); }, 20);
      });
    });
  });

  // ---- Security headers (inspect a real response)
  var HEADERS = [
    ["content-security-policy", "Blocks injected scripts, plugins and framing: the main XSS safety net."],
    ["x-frame-options", "Stops clickjacking by forbidding the page inside frames."],
    ["x-content-type-options", "Stops the browser guessing content types (MIME sniffing)."],
    ["referrer-policy", "Never leaks URLs to other sites."],
    ["permissions-policy", "Disables camera, microphone, location and payment APIs."],
    ["cross-origin-opener-policy", "Isolates the window from cross-origin pop-ups."],
    ["cross-origin-resource-policy", "Other sites cannot embed our resources."],
    ["cache-control", "no-store: pages aren't cached, so the Back button can't show a profile after logout."],
    ["server", "Generic value: no framework or version disclosed to attackers."]
  ];
  function runHeaders(btn) {
    busy(btn, true);
    fetch("/", { cache: "no-store", credentials: "same-origin" }).then(function (r) {
      busy(btn, false);
      $('[data-out="headers"]').classList.remove("hidden");
      var list = $("[data-hlist]"); clear(list);
      var present = 0;
      HEADERS.forEach(function (h) {
        var v = r.headers.get(h[0]);
        var ok = !!v && !(h[0] === "server" && /werkzeug|python|nginx\/|apache\//i.test(v));
        if (ok) present++;
        var item = el("div", "header-item");
        var hn = el("div", "hn", h[0]);
        var st = el("span", ok ? "status status-good" : "status status-bad"); st.appendChild(icon(ok ? "circle-check" : "circle-x")); st.appendChild(document.createTextNode(ok ? "Present" : "Missing"));
        hn.appendChild(st); item.appendChild(hn);
        item.appendChild(el("div", "hv", v || "-"));
        item.appendChild(el("p", null, h[1]));
        list.appendChild(item);
      });
      $("[data-hscore]").textContent = present + " / " + HEADERS.length;
      $("[data-hgrade]").textContent = present === HEADERS.length ? "A+" : present >= 7 ? "A" : present >= 5 ? "B" : "C";
    });
  }

  var runners = { sqli: runSqli, hash: runHash, brute: runBrute, xss: runXss, headers: runHeaders };
  $all("[data-run]").forEach(function (b) {
    b.addEventListener("click", function (e) { e.preventDefault(); runners[b.getAttribute("data-run")](b); });
  });
  // Enter key inside a lab input runs that experiment
  $all("[data-form]").forEach(function (f) {
    f.addEventListener("keydown", function (e) {
      if (e.key === "Enter" && e.target.tagName === "INPUT") { e.preventDefault(); var k = f.getAttribute("data-form"); if (runners[k]) runners[k](); }
    });
  });
})();
