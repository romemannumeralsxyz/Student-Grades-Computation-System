/* Student Grades Computation System: front end.
 * This file only gathers the typed scores, sends them to Django, and shows
 * the answer. Every grade is computed by the Python OOP classes on the server. */
(function () {
  "use strict";

  var cfg = JSON.parse(document.getElementById("config").textContent);
  var csrf = document.querySelector('meta[name="csrf-token"]').content;
  var TERMS = 3;
  var FIELDS = ["WW", "PT", "EX"];
  var MAX_ROWS = 40;

  function $(id) { return document.getElementById(id); }
  function esc(s) {
    return String(s).replace(/[&<>"']/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
    });
  }
  function blankScores() { return [["", "", ""], ["", "", ""], ["", "", ""]]; }

  var rows = cfg.layout.map(function (r) {
    var row = Object.assign({}, r);
    row.basePolicy = r.policy;
    row.scores = blankScores();
    return row;
  });
  var nextId = rows.length + 1;
  var seq = 0, timer = null, canPdf = false;

  var grid = $("grid");

  /* ---------- table ---------- */
  function weightsText(policy) {
    var p = cfg.policies[policy];
    if (!p) return "";
    var w = p.weights;
    return "WW " + w.WW + " \u00b7 PT " + w.PT + (w.EX ? " \u00b7 EX " + w.EX : " \u00b7 no EX");
  }

  function slotSelect(r) {
    var html = '<select class="slot" data-row="' + esc(r.id) + '" aria-label="' + esc(r.slot) + '">';
    html += '<option value="">Choose elective</option>';
    cfg.electives.forEach(function (c) {
      html += '<optgroup label="' + esc(c.label + (c.scope === "other" ? " (other track)" : "")) + '">';
      c.items.forEach(function (it) {
        html += '<option value="' + esc(it.name) + '" data-policy="' + esc(it.policy) + '"' +
          (r.name === it.name ? " selected" : "") + ">" + esc(it.name) + "</option>";
      });
      html += "</optgroup>";
    });
    return html + "</select>";
  }

  function nameCell(r, isKid) {
    var html = '<td class="la' + (isKid ? " kid" : "") + '">';
    if (r.slot) {
      html += '<span class="slot-label">' + esc(r.slot) + "</span>" + slotSelect(r);
    } else {
      html += '<span class="subj">' + esc(r.name) + "</span>";
      if (r.removable) {
        html += ' <button type="button" class="rm" data-row="' + esc(r.id) +
          '" title="Remove this subject" aria-label="Remove ' + esc(r.name) + '">&times;</button>';
      }
    }
    return html + '<span class="w">' + esc(weightsText(r.policy)) + "</span></td>";
  }

  function cellHtml(r, t) {
    if (!r.terms[t]) return '<td class="off" aria-hidden="true"></td>';
    var w = cfg.policies[r.policy].weights;
    var html = '<td class="cell" data-term="' + t + '"><div class="cin">';
    FIELDS.forEach(function (f, i) {
      if (!w[f]) return;
      html += '<input class="sc" type="number" step="any" inputmode="decimal" autocomplete="off" '  +
        'spellcheck="false" maxlength="8" placeholder="' + f + '" data-row="' + esc(r.id) +
        '" data-term="' + t + '" data-f="' + i + '" aria-label="' + esc(r.name + " T" + (t + 1) + " " + f) +
        '" value="' + esc(r.scores[t][i]) + '">';
    });
    return html + '<span class="tg" data-tg>\u2013</span></div></td>';
  }

  function renderGrid() {
    var html = '<table class="grades"><thead><tr><th rowspan="2" class="th-la">Learning Areas</th>' +
      '<th colspan="3">Term</th><th rowspan="2" class="th-fin">Final</th></tr><tr>' +
      '<th>T1</th><th>T2</th><th>T3</th></tr></thead><tbody>';
    var seen = {};
    rows.forEach(function (r) {
      if (r.group && !seen[r.group]) {
        seen[r.group] = true;
        html += '<tr class="grp" data-group="' + esc(r.group) + '"><td class="la">' + esc(r.group) + "</td>";
        for (var t = 0; t < TERMS; t++) html += '<td class="gt" data-gt="' + t + '">\u2013</td>';
        html += '<td class="fin" data-gfinal>\u2013</td></tr>';
      }
      html += '<tr data-id="' + esc(r.id) + '"' + (r.group ? ' class="kidrow"' : "") + ">" + nameCell(r, !!r.group);
      for (var k = 0; k < TERMS; k++) html += cellHtml(r, k);
      html += '<td class="fin" data-final>\u2013</td></tr>';
    });
    grid.innerHTML = html + "</tbody></table>";
  }

  function findRow(id) { return rows.filter(function (r) { return r.id === id; })[0]; }

  /* ---------- talking to Django ---------- */
  function payload() {
    return {
      level: cfg.level,
      track: cfg.track,
      grade_level: cfg.gradeLevel,
      mode: $("mode").value,
      student: { name: $("stName").value, section: $("stSection").value },
      rows: rows.map(function (r) {
        return { id: r.id, name: r.name, policy: r.policy, group: r.group, terms: r.terms, scores: r.scores };
      }),
      ex_helper: { st1: $("st1").value, st2: $("st2").value, te: $("st3").value }
    };
  }

  function schedule() {
    clearTimeout(timer);
    timer = setTimeout(compute, 220);
  }

  function compute() {
    var mine = ++seq;
    fetch(cfg.computeUrl, {
      method: "POST",
      headers: { "Content-Type": "application/json", "X-CSRFToken": csrf },
      body: JSON.stringify(payload())
    }).then(function (res) {
      return res.json().then(function (data) { return { ok: res.ok, data: data }; });
    }).then(function (out) {
      if (mine !== seq) return; // an older answer arrived late
      if (!out.ok) { showProblem(out.data.error || "Something went wrong."); return; }
      apply(out.data);
    }).catch(function () {
      if (mine === seq) showProblem("Cannot reach the server. Is runserver still running?");
    });
  }

  function showProblem(message) {
    canPdf = false;
    $("pdfBtn").disabled = true;
    $("errCount").textContent = "";
    $("errList").innerHTML = "<li>" + esc(message) + "</li>";
    $("result").classList.add("has-errors");
  }

  function gradeClass(g) { return g === null || g === undefined ? "" : (g >= 75 ? "ok" : "low"); }
  function show(el, g, partial) {
    el.textContent = g === null || g === undefined ? "\u2013" : g;
    el.className = el.className.replace(/\b(ok|low|part)\b/g, "").trim();
    if (gradeClass(g)) el.classList.add(gradeClass(g));
    if (partial && g !== null && g !== undefined) el.classList.add("part");
  }

  function apply(res) {
    grid.querySelectorAll(".sc").forEach(function (i) { i.classList.remove("bad"); i.removeAttribute("title"); });

    res.rows.forEach(function (rr) {
      var tr = grid.querySelector('tr[data-id="' + rr.id.replace(/"/g, '\\"') + '"]');
      if (!tr) return;
      tr.querySelectorAll("td.cell").forEach(function (td) {
        var t = +td.getAttribute("data-term");
        show(td.querySelector("[data-tg]"), rr.term_grades[t], false);
      });
      show(tr.querySelector("[data-final]"), rr.final, !rr.complete);
      rr.errors.forEach(function (e) {
        var input = tr.querySelector('.sc[data-term="' + e.term + '"][data-f="' + FIELDS.indexOf(e.field) + '"]');
        if (input) { input.classList.add("bad"); input.title = e.message; }
      });
    });

    Object.keys(res.groups).forEach(function (name) {
      var tr = grid.querySelector('tr.grp[data-group="' + name.replace(/"/g, '\\"') + '"]');
      if (!tr) return;
      var g = res.groups[name];
      tr.querySelectorAll("[data-gt]").forEach(function (td) {
        show(td, g.term_grades[+td.getAttribute("data-gt")], false);
      });
      show(tr.querySelector("[data-gfinal]"), g.final, !g.complete);
    });

    var ga = res.general;
    $("gaValue").textContent = ga.average === null ? "\u2013" : ga.average;
    var st = $("gaStatus");
    st.textContent = ga.status === "EMPTY" ? "\u2013" : ga.status;
    st.className = "status " + (ga.status === "PASSED" ? "ok" : ga.status === "FAILED" ? "low" : "");
    $("gaDesc").textContent = ga.descriptor;
    $("gaNote").textContent = ga.note;

    $("errCount").textContent = res.errors.length ? res.errors.length + " to fix" : "";
    $("errList").innerHTML = res.errors.map(function (m) { return "<li>" + esc(m) + "</li>"; }).join("");
    $("result").classList.toggle("has-errors", res.errors.length > 0);

    var ex = res.ex_helper;
    var out = $("exOut");
    out.textContent = ex.error ? ex.error : (ex.value ? "EX = " + ex.value + "%" : "EX = \u2013");
    out.classList.toggle("bad", !!ex.error);

    canPdf = !res.has_errors && res.has_grades;
    $("pdfBtn").disabled = !canPdf;
  }

  /* ---------- events ---------- */
  grid.addEventListener("input", function (e) {
    var el = e.target;
    if (!el.classList.contains("sc")) return;
    var r = findRow(el.getAttribute("data-row"));
    if (!r) return;
    r.scores[+el.getAttribute("data-term")][+el.getAttribute("data-f")] = el.value;
    schedule();
  });

  grid.addEventListener("change", function (e) {
    var el = e.target;
    if (!el.classList.contains("slot")) return;
    var r = findRow(el.getAttribute("data-row"));
    if (!r) return;
    var opt = el.options[el.selectedIndex];
    r.name = el.value;
    r.policy = el.value ? opt.getAttribute("data-policy") : r.basePolicy;
    renderGrid();
    compute();
  });

  grid.addEventListener("click", function (e) {
    var btn = e.target.closest(".rm");
    if (!btn) return;
    var id = btn.getAttribute("data-row");
    rows = rows.filter(function (r) { return r.id !== id; });
    renderGrid();
    compute();
  });

  grid.addEventListener("keydown", function (e) {
    if (e.key !== "Enter" || !e.target.classList.contains("sc")) return;
    e.preventDefault();
    var all = Array.prototype.slice.call(grid.querySelectorAll(".sc"));
    var next = all[all.indexOf(e.target) + 1];
    if (next) { next.focus(); next.select(); }
  });

  ["stName", "stSection"].forEach(function (id) { $(id).addEventListener("input", function () {}); });
  ["mode", "st1", "st2", "st3"].forEach(function (id) {
    $(id).addEventListener("input", schedule);
    $(id).addEventListener("change", schedule);
  });

  /* ---------- add subject ---------- */
  var electiveSelect = $("addElective");
  if (electiveSelect) {
    electiveSelect.addEventListener("change", function () {
      var opt = electiveSelect.options[electiveSelect.selectedIndex];
      if (electiveSelect.value) {
        $("addPolicy").value = opt.getAttribute("data-policy");
        $("addName").value = "";
      }
    });
  }

  function addMessage(text) { $("addMsg").textContent = text || ""; }

  $("addBtn").addEventListener("click", function () {
    var name = $("addName").value.trim() || (electiveSelect ? electiveSelect.value : "");
    var terms = [$("addT1").checked, $("addT2").checked, $("addT3").checked];
    if (!name) { addMessage("Choose an elective or type a subject name."); return; }
    if (name.length > 120) { addMessage("Keep the name under 120 characters."); return; }
    if (!terms.some(Boolean)) { addMessage("Pick at least one term."); return; }
    if (rows.length >= MAX_ROWS) { addMessage("That is the most subjects this sheet can hold."); return; }
    rows.push({
      id: "r" + nextId++, name: name, policy: $("addPolicy").value, group: "",
      terms: terms, slot: "", removable: true, basePolicy: $("addPolicy").value, scores: blankScores()
    });
    $("addName").value = "";
    if (electiveSelect) electiveSelect.value = "";
    addMessage("");
    renderGrid();
    compute();
    var wrap = $("gridWrap");
    wrap.scrollTop = wrap.scrollHeight;
  });

  /* ---------- PDF ---------- */
  $("pdfBtn").addEventListener("click", function () {
    if (!canPdf) return;
    $("pdfPayload").value = JSON.stringify(payload());
    $("pdfForm").submit();
  });

  renderGrid();
  compute();
})();
