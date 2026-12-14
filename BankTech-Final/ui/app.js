"use strict";
const $ = (id) => document.getElementById(id),
  snapshot = window.BANKTECH_PREVIEW,
  local = !snapshot;
if (location.protocol === "file:" && local) {
  document.querySelector("main").innerHTML =
    '<h1 class="stack">BankTech</h1><p>Yerel modeli başlatmak için BankTech-Final klasöründeki BankTech.cmd dosyasını açın.</p>';
  document.querySelector("header").hidden = true;
} else {
  const paths = {
    home: "M3 3h7v7H3zM14 3h7v7h-7zM3 14h7v7H3zM14 14h7v7h-7z",
    clock: "M3 12a9 9 0 1 1 2.6 6.4M3 5v7h6m3-5v5l3 2",
    menu: "M3 6h18M3 12h18M3 18h18",
    moon: "M20 15A9 9 0 0 1 9 3a9 9 0 1 0 11 12Z",
    plus: "M12 5v14M5 12h14",
    calc: "M5 3h14v18H5zM8 7h8M9 11h.1M15 11h.1M9 15h.1M15 15h.1",
    pie: "M10 3a9 9 0 1 0 11 11H10zM14 2v8h8a9 9 0 0 0-8-8Z",
    user: "M16 7a4 4 0 1 1-8 0 4 4 0 0 1 8 0M4 21v-2a5 5 0 0 1 5-5h6a5 5 0 0 1 5 5v2",
    users:
      "M13 7a4 4 0 1 1-8 0 4 4 0 0 1 8 0M2 21v-2a5 5 0 0 1 5-5h4a5 5 0 0 1 5 5v2M17 4a4 4 0 0 1 0 7m1 4q4 1 4 6",
    chart: "M3 3v18h18M8 16v-5m5 5V5m5 11V9",
    layers: "m12 3 10 5-10 5L2 8zM2 12l10 5 10-5M2 16l10 5 10-5",
    help: "M22 12a10 10 0 1 1-20 0 10 10 0 0 1 20 0M9 9a3 3 0 1 1 4 3q-1 .5-1 2m0 3h.01",
    info: "M22 12a10 10 0 1 1-20 0 10 10 0 0 1 20 0M12 11v5m0-9h.01",
    x: "M6 6l12 12M18 6 6 18",
    down: "m6 9 6 6 6-6",
    profiles: "M3 4h18v16H3zM6 16q3-5 6 0M11 10a2 2 0 1 1-4 0 2 2 0 0 1 4 0m4-1h3m-3 5h3",
    reset: "M3 3v6h6M3 9a9 9 0 1 1 1 9",
    spark: "M10 3Q9 11 2 12q7 1 8 9 1-8 8-9-7-1-8-9M19 2v6m-3-3h6m-2 12v4m-2-2h4",
    file: "M5 3h9l5 5v13H5zM14 3v6h5M9 13h6m-6 4h6",
    upload: "M12 16V3m-6 6 6-6 6 6M3 15v5h18v-5",
    download: "M12 3v13m-6-6 6 6 6-6M3 15v5h18v-5",
    shield: "M12 2 3 6v5q0 7 9 11 9-4 9-11V6zM8 12l3 3 5-6",
    wallet: "M19 8V3L5 6Q3 6 3 9v10q0 2 2 2h16V8H3m18 5h-6v4h6",
    meg: "M3 9h6l11-5v16L9 15H3zM9 9v6m-4 0 2 6h4l-2-6",
    target: "M21 12a9 9 0 1 1-9-9m5 9a5 5 0 1 1-5-5m0 5 9-9m-4 0v4h4",
    sliders: "M3 6h4m4 0h10M3 18h10m4 0h4M11 6a2 2 0 1 1-4 0 2 2 0 1 1 4 0M17 18a2 2 0 1 1-4 0 2 2 0 1 1 4 0",
    pulse: "M2 12h5l3-9 4 18 3-9h5",
    computer: "M3 3h18v13H3zM12 16v5m-5 0h10",
    list: "M4 6h1m4 0h11M4 12h1m4 0h11M4 18h1m4 0h11",
  };
  const ic = (k) =>
    '<svg aria-hidden="true" class="ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="' +
    paths[k] +
    '"/></svg>';
  const safe = (s) => String(s).replace(/[&<>"']/g, (v) => "&#" + v.charCodeAt(0) + ";");
  const fmt = (n, d = 1) =>
      Number(n).toLocaleString("tr-TR", { minimumFractionDigits: d, maximumFractionDigits: d }),
    pct = (n, d = 1) => "%" + fmt(n * 100, d);
  const heading = (i, t) => '<h2><span class="sym">' + ic(i) + "</span>" + t + "</h2>";
  let threshold,
    base,
    serial = 0;
  const yn = { no: "Hayır", yes: "Evet" },
    unk = "Bilinmiyor";
  const fields = {
    age: ["Yaş", [18, 95]],
    job: [
      "Meslek",
      {
        "admin.": "İdari personel",
        "blue-collar": "Mavi yaka",
        entrepreneur: "Girişimci",
        housemaid: "Ev hizmetleri",
        management: "Yönetici",
        retired: "Emekli",
        "self-employed": "Serbest meslek",
        services: "Hizmet sektörü",
        student: "Öğrenci",
        technician: "Teknisyen",
        unemployed: "İşsiz",
        unknown: unk,
      },
    ],
    marital: ["Medeni durum", { married: "Evli", single: "Bekâr", divorced: "Boşanmış" }],
    education: [
      "Eğitim düzeyi",
      { primary: "İlköğretim", secondary: "Ortaöğretim", tertiary: "Yükseköğretim", unknown: unk },
    ],
    default: ["Kredi temerrüdü", yn],
    balance: ["Ort. bakiye (€)", [-8019, 102127]],
    housing: ["Konut kredisi", yn],
    loan: ["Bireysel kredi", yn],
    contact: ["İletişim türü", { cellular: "Cep telefonu", telephone: "Sabit telefon", unknown: unk }],
    day: ["Ayın günü", [1, 31]],
    month: [
      "Ay",
      {
        jan: "Ocak",
        feb: "Şubat",
        mar: "Mart",
        apr: "Nisan",
        may: "Mayıs",
        jun: "Haziran",
        jul: "Temmuz",
        aug: "Ağustos",
        sep: "Eylül",
        oct: "Ekim",
        nov: "Kasım",
        dec: "Aralık",
      },
    ],
    campaign: ["Arama sayısı", [1, 63]],
    pdays: ["Son aramadan beri (gün)", [-1, 871]],
    previous: ["Önceki arama sayısı", [0, 275]],
    poutcome: [
      "Önceki kampanya",
      { unknown: unk, success: "Başarılı", failure: "Başarısız", other: "Diğer" },
    ],
  };
  const keys = Object.keys(fields),
    first = {
      age: 40,
      job: "management",
      marital: "married",
      education: "secondary",
      default: "no",
      balance: 500,
      housing: "yes",
      loan: "no",
      contact: "cellular",
      day: 15,
      month: "may",
      campaign: 1,
      pdays: -1,
      previous: 0,
      poutcome: "unknown",
    };
  const profiles = local ? [first] : snapshot.profiles;
  const demoNames = ["Düşük", "Orta", "Yüksek"];
  const tests = local ? [] : snapshot.predictions;
  const label = (k) =>
    ({
      campaign: "Kampanyadaki arama sayısı",
      balance: "Yıllık ortalama bakiye",
      pdays: "Son aramadan beri geçen gün",
      poutcome: "Önceki kampanya sonucu",
    })[k] || fields[k][0];
  const band = (p) => (p >= threshold ? 2 : p >= base ? 1 : 0);
  function badge(p) {
    const n = band(p);
    return '<span class="tag ' + ["low", "mid", "high"][n] + '">' + demoNames[n] + " olasılık</span>";
  }
  function field(k) {
    const [name, vals] = fields[k],
      attrs = 'id="f_' + k + '" name="' + k + '" aria-label="' + name + '"';
    if (vals === yn)
      return (
        '<div class="field"><span>' +
        name +
        '</span><span class="seg" role="group" aria-label="' +
        name +
        '"><input type="hidden" ' +
        attrs +
        ">" +
        ["yes", "no"]
          .map(
            (v) => '<button type="button" data-key="' + k + '" data-value="' + v + '">' + yn[v] + "</button>",
          )
          .join("") +
        "</span></div>"
      );
    return (
      '<label class="field"><span>' +
      name +
      "</span>" +
      (Array.isArray(vals)
        ? '<input required type="number" ' + attrs + ' min="' + vals[0] + '" max="' + vals[1] + '">'
        : "<select " +
          attrs +
          ">" +
          Object.entries(vals)
            .map(([k, v]) => '<option value="' + k + '">' + v + "</option>")
            .join("") +
          "</select>") +
      "</label>"
    );
  }
  const grid = (names, id = "") =>
    '<div class="grid" id="' + id + '">' + names.map(field).join("") + "</div>";
  const group = (icon, name, names, extra = "") =>
    '<div class="group">' + heading(icon, name) + grid(names) + extra + "</div>";
  $("fields").innerHTML =
    group("user", "Müşteri bilgileri", keys.slice(0, 4)) +
    group("wallet", "Finansal durum", ["balance", "housing", "loan", "default"]) +
    group(
      "meg",
      "Kampanya bilgileri",
      ["contact", "month", "day", "campaign"],
      '<label class="history"><input type="checkbox" id="historyCheck" role="switch">Önceki kampanyalarda arandı</label>' +
        grid(keys.slice(-3), "past"),
    );
  $("mode").textContent = local ? "Yerel model" : "Önizleme";
  $("foot").textContent = local
    ? "Veriler bu bilgisayarda işlenir."
    : "Önizleme · Hazır örnekler · Kişisel bilgi girmeyin.";
  document
    .querySelectorAll("[data-ic]")
    .forEach((el) => el.insertAdjacentHTML("afterbegin", ic(el.dataset.ic)));
  function modal(title, html) {
    $("modalTitle").textContent = title;
    $("body").innerHTML = html;
    $("modal").showModal();
  }
  $("close").onclick = () => $("modal").close();
  $("modal").onclick = (e) => {
    if (e.target === $("modal") && !e.target.matches(":hover")) $("modal").close();
  };
  const demoText =
    "<p>Önizlemedeki tahminler, projenin ayarlarıyla eğitilen XGBoost modelinin önceden hesapladığı örnek sonuçlardır. Test metrikleri GitHub’daki final raporundan gelir. Yeni müşteri bilgileri için yerel uygulamayı açın.</p>";
  function setYN(k, v) {
    $("f_" + k).value = v;
    document
      .querySelectorAll('[data-key="' + k + '"]')
      .forEach((b) => b.setAttribute("aria-pressed", b.dataset.value === v));
  }
  function past() {
    const yes = $("historyCheck").checked;
    $("past").hidden = !yes;
    for (const k of keys.slice(-3)) $("f_" + k).disabled = !yes;
    $("f_pdays").min = yes ? 0 : -1;
    $("f_previous").min = yes ? 1 : 0;
    if (yes) {
      if (+$("f_pdays").value < 0) $("f_pdays").value = 30;
      if (+$("f_previous").value < 1) $("f_previous").value = 1;
    }
  }
  function setForm(row) {
    keys.forEach((k) => (fields[k][1] === yn ? setYN(k, row[k]) : ($("f_" + k).value = row[k])));
    $("historyCheck").checked = row.pdays >= 0 || row.previous > 0;
    past();
  }
  function getRow() {
    const row = { ...first };
    for (const [k, v] of new FormData($("customer"))) row[k] = Array.isArray(fields[k][1]) ? Number(v) : v;
    return row;
  }
  function dirty(reset = false) {
    serial++;
    $("run").disabled = false;
    $("error").textContent = "";
    $("result").innerHTML =
      '<div class="panel pad waiting">' +
      heading("pulse", "Tahmin bekleniyor") +
      "<p>" +
      (reset === true ? "Form sıfırlandı. " : "Bilgiler değişti. ") +
      (local
        ? "Yeni sonuç için Analiz et düğmesini kullanın."
        : "Örnek müşteri seçin veya başlangıç profilini analiz edin.") +
      "</p></div>";
    $("scenarios").innerHTML = "";
  }
  $("customer").oninput = dirty;
  $("historyCheck").onchange = past;
  document.querySelectorAll("[data-key]").forEach(
    (b) =>
      (b.onclick = () => {
        setYN(b.dataset.key, b.dataset.value);
        dirty();
      }),
  );
  async function api(path, data) {
    const res = await fetch("/api/" + path, {
      method: "POST",
      headers: { "Content-Type": "application/json", "X-BankTech": "1" },
      body: JSON.stringify(data),
    });
    const value = await res.json();
    if (!res.ok) throw Error(value.error || "İşlem tamamlanamadı.");
    return value;
  }
  function demo(row) {
    const index = profiles.findIndex((x) => keys.every((k) => x[k] === row[k]));
    if (index < 0)
      throw Error("Önizlemede üç hazır profilden birini seçin. Yeni bilgiler için yerel uygulamayı açın.");
    return tests[index];
  }
  let waves = 0;
  function wave() {
    const gid = "wave" + ++waves;
    return (
      '<svg class="wave" viewBox="0 0 400 210" preserveAspectRatio="none" aria-hidden="true"><defs><linearGradient id="' +
      gid +
      '" x1="0" x2="1" y1="0" y2=".2"><stop stop-color="#3d85ff" stop-opacity="0"/><stop offset=".42" stop-color="#4b99ff" stop-opacity=".24"/><stop offset="1" stop-color="#6cfde5" stop-opacity=".84"/></linearGradient></defs>' +
      Array.from(
        { length: 36 },
        (_, i) =>
          '<path d="M-30 ' +
          (120 + i * 3) +
          " C 150 " +
          (195 - i * 4) +
          " 190 " +
          (-65 + i * 6) +
          " 302 " +
          (50 + i * 2) +
          " S 490 " +
          (-80 + i * 6) +
          ' 540 25" fill="none" stroke="url(#' +
          gid +
          ')"  stroke-width=".9"/>',
      ).join("") +
      "</svg>"
    );
  }
  function effectList(f) {
    const max = Math.max(0.001, ...f.map((x) => Math.abs(x[1])));
    return (
      f
        .map(
          ([k, v]) =>
            '<div class="effect"><div class="line"><span>' +
            label(k) +
            '</span><strong class="' +
            (v > 0 ? "positive" : "negative") +
            '">' +
            (v > 0 ? "+" : "−") +
            fmt(Math.abs(v) * 100) +
            ' puan</strong></div><div class="effectbar"><b class="' +
            (v < 0 ? "neg" : "") +
            '" style="' +
            (v < 0 ? "right" : "left") +
            ":50%;width:" +
            (Math.abs(v) / max) * 48 +
            '%"></b></div></div>',
        )
        .join("") || "<p>Referans değerlere göre ölçülebilir bir fark yok.</p>"
    );
  }
  function renderScore(data, row) {
    const { p, c, a, f } = data;
    $("result").innerHTML =
      '<div class="score">' +
      wave() +
      '<div class="row"><h2>' +
      ic("target") +
      ' Kabul olasılığı</h2><button class="icon" id="scorehelp" aria-label="Eşik bilgisi">' +
      ic("info") +
      '</button></div><div class="flex"><strong class="big">' +
      pct(p) +
      "</strong>" +
      badge(p) +
      "</div><p>" +
      (p >= threshold ? "Öncelikli arama grubunda." : "Öncelikli arama eşiğinin altında.") +
      '</p><div class="scale"><div class="fill" style="width:' +
      p * 100 +
      '%"></div><b class="mark" style="left:' +
      threshold * 100 +
      '%"></b><b class="pin" style="left:' +
      p * 100 +
      '%"></b></div><div class="refs"><div><small>Karar eşiği</small><b>' +
      pct(threshold, 2) +
      "</b></div><div><small>Genel kabul oranı</small><b>" +
      pct(base) +
      '</b></div></div></div><div class="panel pad"><div class="row"><h2>' +
      ic("sliders") +
      ' En etkili faktörler</h2><button class="link plain" id="all">Ayrıntılar</button></div>' +
      effectList(f.slice(0, 3)) +
      '<div class="factorfoot sub">Değerler, her alanın tipik değerine göre tahmindeki farkı yüzde puan olarak gösterir.</div></div>';
    $("scorehelp").onclick = $("info").onclick;
    $("all").onclick = () =>
      modal(
        "Tahmini etkileyen faktörler",
        effectList(f) +
          '<p class="sub">Her özellik tek başına eğitim verisindeki tipik değeriyle karşılaştırılır. Etkisi sıfır olanlar gizlenir. Farklar toplanmaz.</p>',
      );
    const max = Math.min(1, Math.max(threshold, ...c, ...a) * 1.18);
    const bars = (arr, names, cur) =>
      arr
        .map(
          (v, i) =>
            '<div class="line"><span>' +
            names[i] +
            (i === cur ? " · Mevcut" : "") +
            "</span><b>" +
            pct(v) +
            '</b></div><div class="track"><b class="' +
            (cur === i ? "current" : "") +
            '" style="width:' +
            (v / max) * 100 +
            '%"></b><span class="mark" style="left:' +
            (threshold / max) * 100 +
            '%"></span></div>',
        )
        .join("");
    $("scenarios").innerHTML =
      '<div class="panel pad"><div class="row">' +
      heading("chart", "Senaryo analizi") +
      '<span class="sub">Dikey çizgi · Karar eşiği ' +
      pct(threshold, 2) +
      '</span></div><p class="sub">Diğer bilgiler sabitken tek bir alan değişir. Bu karşılaştırma neden-sonuç ilişkisi göstermez.</p><div class="dual"><div><h3>İletişim türü</h3>' +
      bars(c, Object.values(fields.contact[1]), Object.keys(fields.contact[1]).indexOf(row.contact)) +
      "</div><div><h3>Arama sayısı</h3>" +
      bars(
        a,
        a.map((_, i) => i + 1 + " arama"),
        row.campaign - 1,
      ) +
      "</div></div></div>";
  }
  async function run(move = true, log = true) {
    const id = ++serial,
      row = getRow();
    $("run").disabled = true;
    $("error").textContent = "";
    try {
      let v = local ? await api("predict", row) : demo(row);
      if (id !== serial) return;
      if (local) {
        threshold = v.threshold;
        base = v.base;
      }
      renderScore(v, row);
      $("scenarios").insertAdjacentHTML(
        "afterbegin",
        '<div class="row reportbar"><h2>Tahmin ayrıntıları</h2><button id="pdfone">' +
          ic("download") +
          " PDF raporu</button></div>",
      );
      $("pdfone").onclick = () =>
        printView("Müşteri tahmini", $("result").innerHTML + $("scenarios").lastElementChild.outerHTML);
      if (log) record("Müşteri analizi", [v.p]);
      if (move && innerWidth <= 910 && activePage === "analiz")
        $("result").scrollIntoView({ behavior: "smooth" });
    } catch (e) {
      if (id === serial) {
        dirty();
        $("error").textContent = e.message;
      }
    } finally {
      if (id === serial) $("run").disabled = false;
    }
  }
  $("customer").onsubmit = (e) => {
    e.preventDefault();
    run();
  };
  $("reset").onclick = () => {
    setForm(local ? first : profiles[0]);
    dirty(true);
  };
  $("examples").onclick = () => {
    $("pop").hidden = !$("pop").hidden;
    $("examples").setAttribute("aria-expanded", !$("pop").hidden);
  };
  document.addEventListener("click", (e) => {
    if (!e.target.closest(".picker") && !$("pop").hidden) $("examples").click();
  });
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape" && !$("pop").hidden) $("examples").click();
  });
  $("pop").innerHTML =
    "<small>" +
    (local ? "Test kümesinden" : "Hazır test profilleri") +
    "</small>" +
    demoNames
      .map((n, i) => '<button data-profile="' + i + '">' + n + " olasılıklı müşteri</button>")
      .join("");
  document.querySelectorAll("[data-profile]").forEach(
    (b) =>
      (b.onclick = async () => {
        $("examples").click();
        const n = +b.dataset.profile;
        const token = ++serial;
        try {
          if (local) {
            $("run").disabled = true;
            $("examples").disabled = true;
            $("error").textContent = "Test kümesinden örnek seçiliyor…";
            const item = await api("profile", { index: n });
            if (token !== serial) return;
            setForm(item);
          } else setForm(profiles[n]);
          dirty();
          run(false);
        } catch (e) {
          if (token === serial) $("error").textContent = e.message;
        } finally {
          $("examples").disabled = false;
          if (token === serial) $("run").disabled = false;
        }
      }),
  );
  setForm(local ? first : profiles[0]);

  const stat = (title, value, icon) =>
    '<div class="panel stat"><div class="sub">' +
    ic(icon) +
    title +
    "</div><strong>" +
    value +
    "</strong></div>";
  const table = (headers, body, cls = "") =>
    '<div class="scroll"><table class="' +
    cls +
    '"><thead><tr>' +
    headers.map((x) => "<th>" + x + "</th>").join("") +
    "</tr></thead><tbody>" +
    body +
    "</tbody></table></div>";
  const tr = (values, cls = "") =>
    '<tr class="' + cls + '">' + values.map((v) => "<td>" + v + "</td>").join("") + "</tr>";

  function csv(name, arr) {
    const lines = arr
      .map((r) =>
        r
          .map((x) => {
            let s = String(x ?? "");
            if (/^[=+@\-\t\r]/.test(s) && !Number.isFinite(Number(s))) s = "'" + s;
            return '"' + s.replace(/"/g, '""') + '"';
          })
          .join(";"),
      )
      .join("\r\n");
    const a = document.createElement("a");
    a.href = URL.createObjectURL(new Blob(["\ufeff", lines], { type: "text/csv;charset=utf-8" }));
    a.download = name;
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 5000);
  }
  $("template").onclick = () =>
    csv("BankTech-sablon.csv", [keys, ...profiles.map((r) => keys.map((k) => r[k]))]);
  $("spec").innerHTML = keys
    .map((k) => '<div class="line"><code>' + k + "</code><span>" + profiles[0][k] + "</span></div>")
    .join("");
  $("uploadNote").textContent = local
    ? "Dosya bu bilgisayarda işlenir."
    : "Önizlemede şablondaki profiller desteklenir. Diğer kayıtlar için yerel sürümü kullanın.";
  function parseFile(text) {
    const data = [];
    let line = [],
      v = "",
      q = false;
    text = text.replace(/^\uFEFF/, "").replace(/\r\n?/g, "\n") + "\n";
    for (let i = 0; i < text.length; i++) {
      const ch = text[i];
      if (ch === '"') {
        if (q && text[i + 1] === '"') {
          v += '"';
          i++;
        } else q = !q;
      } else if (!q && (ch === ";" || ch === "\n")) {
        line.push(v.trim());
        v = "";
        if (line.length > 64) throw Error("Dosyada çok fazla sütun var.");
        if (ch === "\n") {
          if (line.some(Boolean)) data.push(line);
          line = [];
        }
      } else v += ch;
      if (data.length > 50001) throw Error("Tek dosyada en fazla 50.000 kayıt kullanın.");
    }
    if (q) throw Error("CSV dosyasında kapanmamış tırnak var.");
    const header = data.shift() || [],
      missing = keys.filter((k) => !header.includes(k));
    if (missing.length)
      throw Error(
        "Eksik sütunlar veya hatalı ayırıcı. Noktalı virgül kullanın. Eksik alanlar — " + missing.join(", "),
      );
    if (!data.length || new Set(header).size !== header.length)
      throw Error("Başlıkları ve veri satırlarını kontrol edin.");
    const idx = keys.map((k) => header.indexOf(k));
    return data.map((r, i) => {
      const row = {};
      let error = r.length === header.length ? "" : "Sütun sayısı hatalı";
      for (let j = 0; j < keys.length; j++) {
        const k = keys[j],
          val = r[idx[j]] || "",
          spec = fields[k][1],
          numeric = Array.isArray(spec);
        row[k] = numeric && /^-?\d+$/.test(val) ? Number(val) : val;
        if (numeric ? !/^-?\d+$/.test(val) || +val < spec[0] || +val > spec[1] : !Object.hasOwn(spec, val))
          error ||= label(k) + " geçersiz";
      }
      return { id: i + 1, row, error };
    });
  }
  function sampleData() {
    return snapshot.sample.map((values, i) => ({
      id: i + 1,
      row: Object.fromEntries(keys.map((k, j) => [k, values[j]])),
      p: values.at(-1),
    }));
  }
  let rows = [],
    valid = [],
    page = 0,
    subset = [],
    source = "",
    busy = false;
  async function loadBatch(file) {
    if (busy) return;
    busy = true;
    $("uploadGrid").hidden = false;
    $("sample").disabled = $("choose").disabled = true;
    $("batchStatus").textContent = "Kayıtlar kontrol ediliyor…";
    $("rank").innerHTML = "";
    try {
      if (file) {
        if (!/\.csv$/i.test(file.name) || file.size > 20 * 1024 ** 2)
          throw Error("En fazla 20 MB boyutunda CSV dosyası seçin.");
        source = file.name + (local ? "" : " · Örnek sonuçlar");
        rows = parseFile(await file.text());
        const ok = rows.filter((r) => !r.error);
        if (local) {
          for (let i = 0; i < ok.length; i += 2000) {
            const chunk = ok.slice(i, i + 2000),
              data = await api(
                "batch",
                chunk.map((x) => x.row),
              );
            data.forEach((v, j) => Object.assign(chunk[j], v));
          }
        } else
          for (const r of ok) {
            const known = snapshot.sample.find((a) => keys.every((k, j) => r.row[k] === a[j]));
            if (known) r.p = known.at(-1);
            else
              try {
                r.p = demo(r.row).p;
              } catch {
                r.error = "Önizleme dışında · Yerel model gerekli";
              }
          }
      } else {
        rows = local ? await api("sample", {}) : sampleData();
        source = "Test kümesinden " + count(rows.length) + " müşteri" + (local ? "" : " · Önizleme");
      }
      rows.sort((a, b) => (b.p ?? -1) - (a.p ?? -1));
      valid = rows.filter((r) => !r.error && Number.isFinite(r.p));
      if (valid.length) {
        record(
          "Toplu analiz",
          valid.map((v) => v.p),
        );
      }
      $("batchStatus").textContent = "";
      drawList();
    } catch (e) {
      $("batchStatus").textContent = e.message;
    } finally {
      busy = false;
      $("sample").disabled = $("choose").disabled = false;
      $("file").value = "";
    }
  }
  $("sample").onclick = () => loadBatch();
  $("choose").onclick = () => $("file").click();
  $("file").onchange = (e) => {
    if (e.target.files[0]) loadBatch(e.target.files[0]);
  };
  $("drop").ondragover = (e) => {
    e.preventDefault();
    $("drop").classList.add("drag");
  };
  $("drop").ondragleave = () => $("drop").classList.remove("drag");
  $("drop").ondrop = (e) => {
    e.preventDefault();
    $("drop").ondragleave();
    if (e.dataTransfer.files[0]) loadBatch(e.dataTransfer.files[0]);
  };
  function drawList() {
    $("uploadGrid").hidden = true;
    $("rank").innerHTML =
      '<div class="row stack"><h2>' +
      safe(source) +
      '</h2><button id="newList">' +
      ic("upload") +
      ' Yeni liste</button><button class="compact" id="printbatch">' +
      ic("download") +
      " PDF raporu</button></div>" +
      '<div class="stats four stack">' +
      stat("Toplam müşteri", count(rows.length), "users") +
      stat("Yüksek olasılık", count(valid.filter((r) => r.p >= threshold).length), "target") +
      stat(
        "Ort. olasılık",
        valid.length ? pct(valid.reduce((a, b) => a + b.p, 0) / valid.length) : "—",
        "pulse",
      ) +
      stat("Geçersiz kayıt", count(rows.length - valid.length), "info") +
      "</div>" +
      '<div class="row stack scope"><label for="filter">Analiz grubu</label><select class="filter" id="filter" aria-label="Liste filtresi"><option>Tüm kayıtlar</option><option>Yüksek</option><option>Orta</option><option>Düşük</option><option>Geçersiz kayıtlar</option></select><span id="scopeSize" class="sub" role="status"></span></div>' +
      '<details class="panel pad stack planner" id="planner"><summary>Kampanya planlama<span id="cap"></span></summary><div id="planBody"><label for="limit" class="sub" id="pool"></label><input type="range" class="plan" id="limit" min="1" aria-label="Aranacak müşteri sayısı"><div id="planText" aria-live="polite"></div></div></details>' +
      '<div class="panel pad stack"><div class="row"><h2>Müşteri sıralaması</h2><button class="compact" id="export">' +
      ic("download") +
      ' CSV indir</button></div><div id="table"></div><div class="row pager"><span id="count" class="sub"></span><div class="flex"><button id="prev" class="compact">Önceki</button><button id="next" class="compact">Sonraki</button></div></div></div>';
    let selected = [],
      sums = [],
      capacity = null;
    const limit = $("limit");
    const groupName = () => $("filter").selectedOptions[0].textContent;
    $("printbatch").onclick = () =>
      printView(
        "Toplu analiz",
        "<p>" +
          safe(source) +
          " · Tüm liste</p>" +
          $("rank").querySelector(".stats").outerHTML +
          '<h3 class="stack">Seçilen grup · ' +
          safe(groupName()) +
          " · " +
          count(subset.length) +
          " kayıt</h3>" +
          (!$("planner").hidden
            ? "<p>" + safe($("cap").textContent) + "</p>" + $("planText").innerHTML
            : "") +
          '<h3 class="stack">İlk ' +
          Math.min(20, subset.length) +
          " kayıt</h3>" +
          table(
            ["Kayıt", "Kabul olasılığı", "Sonuç"],
            subset
              .slice(0, 20)
              .map((x) => tr([x.id, x.error ? "—" : pct(x.p), x.error ? safe(x.error) : badge(x.p)]))
              .join(""),
          ),
      );
    $("newList").onclick = () => {
      $("uploadGrid").hidden = false;
      $("rank").innerHTML = "";
      rows = [];
      valid = [];
      subset = [];
      page = 0;
    };
    function updatePlan() {
      const n = Number(limit.value),
        expected = sums[n],
        random = (sums.at(-1) * n) / selected.length;
      const card = (key, value) => "<div><span>" + key + "</span><strong>" + value + "</strong></div>";
      $("cap").textContent = "İlk " + count(n) + " kişi";
      $("planText").innerHTML =
        '<div class="planCards">' +
        card("Model sıralaması", fmt(expected)) +
        card("Rastgele seçim", fmt(random)) +
        card("Beklenen fark", (expected - random >= 0.05 ? "+" : "") + fmt(Math.max(0, expected - random))) +
        '</div><p class="sub">Beklenen kabul sayıları, seçili grupta ' +
        count(n) +
        " kişinin aranması için hesaplanır. Ondalık değerler tahmini ortalamaları gösterir.</p>";
    }
    limit.oninput = () => {
      capacity = Number(limit.value);
      updatePlan();
    };
    $("filter").onchange = () => {
      const n = $("filter").selectedIndex;
      subset = rows.filter((r) => n === 0 || (n === 4 ? !!r.error : !r.error && band(r.p) === 3 - n));
      selected = subset.filter((x) => !x.error && Number.isFinite(x.p));
      $("scopeSize").textContent =
        count(subset.length) +
        " / " +
        count(rows.length) +
        " kayıt · Plan, tablo ve indirmeler bu gruba ait.";
      $("printbatch").disabled = !subset.length;
      $("planner").hidden = !selected.length || !calibrated;
      if (!$("planner").hidden) {
        sums = [0];
        for (const row of selected) sums.push(sums.at(-1) + row.p);
        limit.max = selected.length;
        limit.value = Math.min(capacity ?? Math.ceil(selected.length * 0.2), selected.length);
        limit.disabled = selected.length === 1;
        $("pool").textContent =
          groupName() +
          " · " +
          count(selected.length) +
          " geçerli müşteri arasından kaç kişiyi arayacaksınız?";
        updatePlan();
      } else {
        $("planText").replaceChildren();
        $("cap").textContent = "";
      }
      page = 0;
      showPage();
    };
    $("filter").onchange();

    $("prev").onclick = () => {
      page--;
      showPage();
    };
    $("next").onclick = () => {
      page++;
      showPage();
    };
    $("export").onclick = () =>
      csv("BankTech-" + (local ? "sonuc" : "ornek") + ".csv", [
        ["kayit", ...keys, "probability", "will_accept", "band", "error"],
        ...subset.map((r) => [
          r.id,
          ...keys.map((k) => r.row[k]),
          r.p,
          r.error ? "" : r.p >= threshold,
          r.error ? "" : demoNames[band(r.p)],
          r.error,
        ]),
      ]);
  }
  function showPage() {
    const start = page * 10;
    $("table").innerHTML = table(
      ["Kayıt", "Yaş", "Meslek", "İletişim", "Olasılık", "Sonuç"],
      subset
        .slice(start, start + 10)
        .map((r) =>
          tr([
            "#" + r.id,
            safe(r.row.age),
            safe(Object.hasOwn(fields.job[1], r.row.job) ? fields.job[1][r.row.job] : "—"),
            safe(Object.hasOwn(fields.contact[1], r.row.contact) ? fields.contact[1][r.row.contact] : "—"),
            r.error ? "—" : "<b>" + pct(r.p) + "</b>",
            r.error ? safe(r.error) : badge(r.p),
          ]),
        )
        .join(""),
    );
    $("count").textContent = subset.length
      ? start + 1 + "–" + Math.min(start + 10, subset.length) + " / " + subset.length
      : "Eşleşen kayıt bulunamadı";
    $("prev").disabled = !page;
    $("next").disabled = start + 10 >= subset.length;
    $("export").disabled = !subset.length;
  }
  let calibrated = true,
    events = [],
    report = null,
    tabId = 0,
    activePage = "",
    modelName = "XGBoost",
    reportError = "";
  const count = (x) => fmt(x, 0),
    dateText = (t) =>
      new Date(t).toLocaleString("tr-TR", {
        day: "2-digit",
        month: "short",
        year: "numeric",
        hour: "2-digit",
        minute: "2-digit",
      });
  const intro = (name, desc, extra = "") =>
    '<div class="intro"><div><h1>' + name + "</h1><p>" + desc + "</p></div>" + extra + "</div>";
  const btn = (hash, i, t, primary = false) =>
    '<a href="#' + hash + '" class="btn ' + (primary ? "primary" : "") + '">' + ic(i) + t + "</a>";
  const pdfButton = '<button class="compact" id="pdf">' + ic("download") + " PDF raporu</button>";
  const pair = (a, b) => '<div class="line"><span class="muted">' + a + "</span><b>" + b + "</b></div>";
  const pairs = (vs) => '<div class="metaPairs">' + vs.map((v) => pair(...v)).join("") + "</div>";
  function printView(title, html) {
    if ($("modal").open) $("modal").close();
    $("printout").innerHTML =
      document.querySelector(".brand").outerHTML +
      "<h1>" +
      safe(title) +
      "</h1><p>" +
      dateText(Date.now()) +
      " · " +
      (local ? "Yerel rapor" : "Önceden hesaplanmış örnekler") +
      "</p>" +
      html +
      "<p>BankTech · " +
      safe(modelName) +
      " · Model çıktıları kesin sonuç garantisi vermez.</p>";
    document.body.classList.add("printing");
    window.print();
  }
  window.onafterprint = () => {
    document.body.classList.remove("printing");
    $("printout").innerHTML = "";
  };
  $("info").onclick = $("mode").onclick = () =>
    modal(
      "Model hakkında",
      "<h3>" +
        safe(modelName) +
        "</h3><p>Kabul olasılığı " +
        pct(base) +
        " altındaysa düşük, " +
        pct(threshold, 2) +
        " ve üstündeyse yüksek, aradaysa orta gruptadır.</p><p>Görüşme süresi ve gerçek müşteri yanıtı kullanılmaz. Model sonuçları yeni dönemlerde farklılık gösterebilir.</p>" +
        (!local ? demoText : ""),
    );
  function outline(kind, probs) {
    const bins = [0, 0, 0];
    let sum = 0;
    for (const p of probs) {
      bins[band(p)]++;
      sum += p;
    }
    return {
      kind,
      n: probs.length,
      avg: sum / probs.length,
      bins,
      at: Date.now(),
      id: Date.now() + "-" + Math.floor(Math.random() * 100000),
    };
  }

  function techView() {
    const d = report;
    if (!d) {
      $("model").innerHTML =
        intro("Model performansı", "Test sonuçları yüklenemedi.") +
        '<p class="notice">' +
        safe(reportError) +
        "</p>";
      return;
    }
    const [tn, fp, fn, tp] = d.matrix,
      x = d.thresholds[0];
    const tabs = ["Performans özeti", "Model analizi", "Teknik bilgiler"];
    $("model").innerHTML =
      intro(
        "Model performansı",
        safe(d.name) +
          " · " +
          count(d.n) +
          " test müşterisi · " +
          count(tp + fn) +
          " kabul · " +
          pct((tp + fn) / d.n) +
          " kabul oranı",
        '<div class="wraprow"><button id="guide" class="compact">' +
          ic("help") +
          " Metrik rehberi</button>" +
          pdfButton +
          "</div>",
      ) +
      '<div class="reportnav">' +
      tabs
        .map(
          (k, i) =>
            '<button class="' +
            (i === tabId ? "on" : "") +
            '" aria-pressed="' +
            (i === tabId) +
            '" data-tab="' +
            i +
            '">' +
            k +
            "</button>",
        )
        .join("") +
      '</div><div id="pane"></div>';
    $("guide").onclick = () =>
      modal(
        "Metrik rehberi",
        "<p><b>ROC-AUC</b> kabul edenleri diğerlerinden ayırt etme gücünü özetler.</p><p><b>PR-AUC</b> farklı eşiklerde kesinlik ile duyarlılığı birlikte değerlendirir.</p><p><b>Kesinlik</b> kabul tahminlerinin ne kadarının doğru olduğunu gösterir.</p><p><b>Duyarlılık</b> gerçekten kabul edenlerin ne kadarının bulunduğunu gösterir.</p><p><b>F1</b> kesinlik ve duyarlılığın harmonik ortalamasıdır.</p><p><b>Doğruluk</b> bütün doğru tahminlerin oranıdır. Dengesiz veride tek başına yanıltıcı olabilir.</p>",
      );
    $("model")
      .querySelectorAll("[data-tab]")
      .forEach(
        (b) =>
          (b.onclick = () => {
            tabId = +b.dataset.tab;
            techView();
          }),
      );
    $("pdf").onclick = () =>
      printView(
        "Model performansı · " + tabs[tabId],
        "<p>" +
          safe(d.name) +
          " · " +
          safe(d.time) +
          " · " +
          count(d.n) +
          " test müşterisi</p>" +
          $("pane").innerHTML,
      );
    const pane = $("pane");
    if (tabId === 0) {
      pane.innerHTML =
        '<div class="stats six">' +
        [
          ["ROC-AUC", fmt(d.roc, 3), "pulse"],
          ["PR-AUC", fmt(d.pr, 3), "chart"],
          ["Duyarlılık", pct(x[2]), "users"],
          ["Kesinlik", pct(x[1]), "target"],
          ["F1 skoru", fmt(x[3], 3), "sliders"],
          ["Doğruluk", pct(x[4]), "shield"],
        ]
          .map((m) => stat(...m))
          .join("") +
        '</div><p class="sub">Test raporu · Karar eşiği ' +
        pct(x[0], 2) +
        " · " +
        safe(d.time) +
        '</p><div class="dual stack"><div class="panel pad">' +
        heading("layers", "Karışıklık matrisi") +
        table(
          ["Gerçek yanıt", "Ret tahmini", "Kabul tahmini"],
          '<tr><td>Ret</td><td class="good">' +
            count(tn) +
            '</td><td class="bad">' +
            count(fp) +
            '</td></tr><tr><td>Kabul</td><td class="bad">' +
            count(fn) +
            '</td><td class="good">' +
            count(tp) +
            "</td></tr>",
          "heat",
        ) +
        '<p class="sub">' +
        count(tp + fp) +
        " kabul tahmininin " +
        count(tp) +
        " tanesi doğru çıktı. Model, teklifi kabul eden " +
        count(fn) +
        ' müşteriyi kaçırdı.</p></div><div class="panel pad"><div class="row">' +
        heading("chart", "Arama verimliliği") +
        '<select class="filter" id="coverage" aria-label="Aranan pay">' +
        d.gains.map((x) => "<option>İlk " + pct(x[0], 0) + "</option>").join("") +
        '</select></div><div id="lift"></div></div></div>';
      $("coverage").onchange = () => {
        const [share, n, found, rate, lift] = d.gains[$("coverage").selectedIndex];
        $("lift").innerHTML =
          '<h3 style="margin:14px 0">' +
          fmt(lift, 2) +
          " kat · Rastgele seçime göre</h3>" +
          [
            ["Model sıralaması", rate],
            ["Rastgele seçim", share],
          ]
            .map(
              ([title, v], i) =>
                '<div class="line">' +
                title +
                "<b>" +
                pct(v) +
                '</b></div><div class="track"><b class="' +
                (i ? "" : "current") +
                '" style="width:' +
                v * 100 +
                '%"></b></div>',
            )
            .join("") +
          '<p class="sub">Listenin ilk ' +
          count(n) +
          " kişisinde, kabul eden " +
          count(tp + fn) +
          " müşterinin " +
          count(found) +
          " tanesi bulunuyor.</p>";
      };
      $("coverage").onchange();
      pane.insertAdjacentHTML(
        "beforeend",
        '<p class="note">Zamana göre ayrılan testte ROC-AUC ' +
          fmt(d.timeTest[0], 3) +
          " oldu. Yeni kampanyalarda performans değişebilir.</p>",
      );
    } else if (tabId === 1) {
      pane.innerHTML =
        '<div class="panel pad">' +
        heading("chart", "Algoritma karşılaştırması") +
        '<p class="sub">5 katlı çapraz doğrulama · İlk karşılaştırmadaki ortalamalar · Final testinden ayrı ölçüldü.</p>' +
        (d.comparisons.length
          ? table(
              ["Algoritma", "PR-AUC", "ROC-AUC", "Duyarlılık", "Kesinlik", "F1"],
              d.comparisons
                .map(([name, pr, roc, r, p, f]) =>
                  tr(
                    [safe(name), fmt(pr, 4), fmt(roc, 4), pct(r, 2), pct(p, 2), fmt(f, 4)],
                    name === d.name ? "hl" : "",
                  ),
                )
                .join(""),
            ) +
            '<p class="note">En yüksek ortalama PR-AUC değerini ' +
            safe([...d.comparisons].sort((a, b) => b[1] - a[1])[0][0]) +
            " aldı. Eşik daha sonra eğitim verisinde seçildi.</p>"
          : "<p>Karşılaştırma için hafta5_ozet.json gerekli.</p>") +
        '</div><div class="panel pad stack">' +
        heading("sliders", "Karar eşiği karşılaştırması") +
        table(
          ["Strateji", "Eşik", "Kesinlik", "Duyarlılık", "F1", "Doğruluk", "Aranacak pay"],
          d.thresholds
            .map(([t, p, r, f, a, s], i) =>
              tr(
                [
                  ["En yüksek F1 · Seçilen", "Varsayılan", "Hedef duyarlılık"][i],
                  pct(t, 2),
                  pct(p),
                  pct(r),
                  fmt(f, 3),
                  pct(a),
                  pct(s),
                ],
                i ? "" : "hl",
              ),
            )
            .join(""),
        ) +
        '</div><div class="panel pad stack">' +
        heading("list", "Değişkenlerin önemi") +
        '<p class="sub">Değerler karıştırıldığında test PR-AUC skorundaki düşüş.</p>' +
        d.features
          .map(
            ([k, v], i) =>
              '<div class="feature"><span>' +
              safe(Object.hasOwn(fields, k) ? label(k) : k) +
              '</span><div class="track"><b class="' +
              (i < 3 ? "current" : "") +
              '" style="width:' +
              (Math.max(0, v) / Math.max(0.001, ...d.features.map((x) => x[1]))) * 100 +
              '%"></b></div><b>' +
              fmt(Math.abs(v) < 0.0005 ? 0 : v, 3) +
              "</b></div>",
          )
          .join("") +
        "</div>";
      pane.insertAdjacentHTML("beforeend", plots(d));
    } else {
      const [roc, pr, train, test] = d.timeTest;
      const training = [
        [
          "Veri hazırlığı",
          "Kategoriler sayılara dönüştürüldü. Yanıt (y) hedef olarak ayrıldı. Aramadan önce bilinmeyen görüşme süresi kullanılmadı.",
        ],
        [
          "Model seçimi",
          "Üç algoritma beş katlı çapraz doğrulamayla karşılaştırıldı. Kabul sayısı düşük olduğu için PR-AUC temel alındı.",
        ],
        [
          "Kalibrasyon ve eşik",
          (d.calibrated ? "Olasılıklar izotonik regresyonla kalibre edildi. " : "") +
            "Karar eşiği eğitim verisinde F1 skoruna göre seçildi.",
        ],
      ];
      pane.innerHTML =
        '<div class="dual"><div class="panel pad">' +
        heading("layers", "Model ve veri") +
        pairs([
          ["Algoritma", safe(d.name)],
          ["Kalibrasyon", d.calibrated ? "Uygulandı" : "Uygulanmadı"],
          ["Veri seti", "UCI Bank Marketing"],
          ["Girdi sayısı", "15"],
          ["Eğitim kümesi", d.total ? count(d.total - d.n) : "—"],
          ["Test kümesi", count(d.n)],
          ["Kaynak", safe(d.time)],
        ]) +
        '</div><div class="panel pad">' +
        heading("pulse", "Eğitim yöntemi") +
        training.map(([t, b]) => "<h3>" + t + "</h3><p>" + b + "</p>").join("") +
        '</div></div><div class="notice"><h3>Yeni dönemlerde performans değişebilir</h3><p>Zamana göre ayrılan testte ROC-AUC ' +
        fmt(roc, 3) +
        ", PR-AUC " +
        fmt(pr, 3) +
        " oldu. Kabul oranı eğitim döneminde " +
        pct(train) +
        ", test döneminde " +
        pct(test) +
        " olarak ölçüldü.</p>" +
        (d.unknown
          ? "<p>İletişim türü bilinmeyen grupta PR-AUC " +
            fmt(d.unknown[0], 3) +
            ", kabul oranı " +
            pct(d.unknown[1]) +
            ".</p>"
          : "") +
        "</div>";
    }
  }
  $("help").onclick = () =>
    modal(
      "Hızlı başlangıç",
      "<h3>Müşteri analizi</h3><p>Örnek müşteri seçerek tahminin hangi bilgilerle değiştiğini inceleyin. PDF almak için rapor düğmesini kullanıp yazdırma ekranında PDF olarak kaydedin.</p><h3>Toplu analiz</h3><p>Örnek listeyi açın veya şablona uygun CSV yükleyin. Filtreyi değiştirdiğinizde plan ve dışa aktarılan kayıtlar da değişir. Kampanya planlama bölümünde arama sayısını seçin. Listede kayıt numarası dosyadaki veri sırasını gösterir.</p><h3>Model performansı</h3><p>Test sonuçlarını, model karşılaştırmasını ve sınırlılıkları inceleyin. Tahminler test raporunu değiştirmez. Farklı çalıştırmalarda sonuçlar değişebilir.</p>" +
        (!local ? demoText : ""),
    );
  if (!local)
    $("caption").textContent = "Hazır test profillerini deneyin. Yeni girdiler için yerel modeli kullanın.";
  function setTheme(dark) {
    document.body.classList.toggle("dark", dark);
    $("theme").setAttribute("aria-pressed", String(dark));
    $("theme").innerHTML = dark ? ic("sun") : ic("moon");
  }
  paths.sun =
    "M16 12a4 4 0 1 1-8 0 4 4 0 1 1 8 0M12 2v2m0 16v2M2 12h2m16 0h2M5 5l1 1m12 12 1 1M5 19l1-1M18 6l1-1";
  $("theme").onclick = () => {
    const dark = !document.body.classList.contains("dark");
    setTheme(dark);
    try {
      localStorage.setItem("bt3.theme", dark ? "dark" : "light");
    } catch {
      /* Tarayıcı tema tercihini saklamaya izin vermeyebilir. */
    }
  };
  try {
    setTheme(localStorage.getItem("bt3.theme") === "dark");
  } catch {
    /* Tarayıcı tema tercihini saklamaya izin vermeyebilir. */
  }
  function record(kind, probs) {
    events.unshift(outline(kind, probs));
    events.length = Math.min(5, events.length);
    if (activePage === "genel") home();
  }
  function plots(d) {
    const img = (name, alt) => '<img class="reportplot" src="' + name + '.png" alt="' + alt + '">';
    const points = d.thresholds
      .map(([t, p, r], i) => {
        const [tn, fp, fn, tp] = d.matrix;
        const fpr = i === 0 ? fp / (tn + fp) : (r * (tp + fn) * (1 / p - 1)) / (tn + fp);
        return tr([pct(t, 2), pct(fpr), pct(r), pct(p)], i === 0 ? "hl" : "");
      })
      .join("");
    return (
      '<div class="panel pad stack">' +
      heading("pulse", "ROC ve kesinlik–duyarlılık (PR)") +
      (d.curves
        ? img("h8_test_pr_roc", "Projenin test verisindeki PR ve ROC eğrileri")
        : '<p class="sub">Üç karar eşiğindeki yaklaşık test değerleri. Yanlış pozitif oranı, yuvarlanmış metriklerden hesaplanır. Tam eğriler için yerel rapordaki h8_test_pr_roc.png dosyası gerekir.</p>' +
          table(["Karar eşiği", "Yanlış pozitif oranı", "Duyarlılık", "Kesinlik"], points)) +
      '</div><div class="panel pad stack">' +
      heading("chart", "Arama sırasının katkısı") +
      (d.gainfigure ? img("h8_kazanc", "Test kümesinde kümülatif kazanç") : "") +
      table(
        ["İlk grup", "Müşteri", "Kabul eden", "Toplam kabullerin payı", "Rastgeleye göre"],
        d.gains
          .map(([s, n, k, y, l]) => tr([pct(s, 0), count(n), count(k), pct(y), fmt(l, 2) + " kat"]))
          .join(""),
      ) +
      "</div>"
    );
  }
  function gainChart(data, selected) {
    const xm = Math.max(...data.map((a) => a[0])),
      X = (x) => 46 + (482 * x) / xm,
      Y = (y) => 196 - 170 * y;
    const pts = [[0, 0], ...data.map((a) => [a[0], a[3]])].map(([x, y]) => X(x) + "," + Y(y)).join(" ");
    const grid = [0, 0.25, 0.5, 0.75, 1]
      .map(
        (v) =>
          '<path d="M46 ' +
          Y(v) +
          'h482" stroke="#e2edff29"/><text x="37" y="' +
          (Y(v) + 4) +
          '" text-anchor="end">' +
          pct(v, 0) +
          "</text>",
      )
      .join("");
    const marks = data
      .map(
        ([x, , , y], i) =>
          '<g transform="translate(' +
          X(x) +
          ' 0)">' +
          (i === selected
            ? '<path stroke-dasharray="4 5" stroke="#86e6e5" d="M0 ' +
              Y(y) +
              ' V196"/><circle cy="' +
              Y(y) +
              '" r="12" fill="#45dec13b"/>'
            : "") +
          '<circle cy="' +
          Y(y) +
          '" r="5" stroke="#0f3365" stroke-width="2" fill="#51f3d9"/><text y="' +
          (Y(y) - 16) +
          '" fill="#acfff1" font-size="15" font-weight="700">' +
          pct(y) +
          '</text><text y="219">' +
          pct(x, 0) +
          "</text></g>",
      )
      .join("");
    return (
      '<svg class="plot" role="img" aria-label="Öncelik sırasındaki müşteri payına göre ulaşılan kabullerin oranı. ' +
      data.map(([x, , , y]) => pct(x, 0) + " için " + pct(y)).join(", ") +
      '" viewBox="0 0 560 230"><defs><linearGradient id="grad" x2="0" y2="1"><stop stop-color="#38e5c6" stop-opacity=".35"/><stop offset="1" stop-color="#38e5c6" stop-opacity=".025"/></linearGradient></defs><g fill="#d4e1f8" font-size="13" text-anchor="middle">' +
      grid +
      '<polygon fill="url(#grad)" points="' +
      pts +
      ' 528,196"/><path stroke="#becff7" stroke-width="2" stroke-dasharray="6 5" d="M46 196L528 ' +
      Y(xm) +
      '"/><polyline points="' +
      pts +
      '" fill="none" stroke="#58ead1" stroke-width="3.5" stroke-linejoin="round"/>' +
      marks +
      '<text x="46" y="219">%0</text></g></svg>'
    );
  }
  let selection = 0;
  function home() {
    const d = report,
      actions =
        '<div class="wraprow">' +
        btn("toplu", "users", "Toplu analiz") +
        btn("analiz", "plus", "Müşteri analizi", true) +
        "</div>";
    const head = intro(
      "Genel bakış",
      "Vadeli mevduat kampanyası · " + safe(d ? d.name : modelName) + " test sonuçları",
      actions,
    );
    if (!d) {
      $("genel").innerHTML =
        head +
        '<p class="notice">' +
        safe(reportError) +
        " Müşteri analizlerini üst menüden açabilirsiniz.</p>";
      return;
    }
    const [tn, fp, fn, tp] = d.matrix,
      yes = fn + tp,
      no = tn + fp,
      rate = yes / d.n;
    const stats =
      '<div class="stats four">' +
      stat("Veri setindeki kayıt", d.total ? count(d.total) : "—", "layers") +
      stat("Test müşterisi", count(d.n), "users") +
      stat("Kabul oranı", pct(rate), "target") +
      stat(
        'Test ROC-AUC <button type="button" id="rocHelp" class="icon explain" aria-label="ROC-AUC açıklaması">' +
          ic("help") +
          "</button>",
        fmt(d.roc, 3),
        "pulse",
      ) +
      "</div>";
    const dot = (c) => '<i class="dot" style="background:' + c + '"></i>';
    const dist =
      '<div class="panel pad dist">' +
      heading("pie", "Test kümesindeki yanıtlar") +
      '<div class="ring" style="background:conic-gradient(#12b9a6 ' +
      100 * rate +
      '%,#426fe3 0)"><div><b>' +
      count(d.n) +
      "</b><small>müşteri</small></div></div><div>" +
      [
        [yes, "Kabul etti", "#12b9a6"],
        [no, "Kabul etmedi", "#426fe3"],
      ]
        .map(
          ([v, t, c]) =>
            '<div class="line"><span>' +
            dot(c) +
            t +
            "</span><b>" +
            count(v) +
            "</b><small>" +
            pct(v / d.n) +
            "</small></div>",
        )
        .join("") +
      "</div></div>";
    const gains = d.gains.filter((a) => a[0] > 0 && a[0] <= 0.301).sort((a, b) => a[0] - b[0]);
    const graph =
      '<div class="score viz">' +
      wave() +
      '<div class="row"><h2>Arama önceliği</h2><div class="leg"><span>' +
      dot("#58ead1") +
      "Model sıralaması</span><span>" +
      dot("#becff7") +
      'Rastgele seçim</span></div></div><p class="sub">Teklifi kabul edenlerin ne kadarı seçilen grupta?</p><div id="gainPlot"></div><div class="prediction"><div class="switches">' +
      gains.map(([x], i) => '<button data-share="' + i + '">İlk ' + pct(x, 0) + "</button>").join("") +
      '</div><div id="gainNote" aria-live="polite"></div></div></div>';
    const recent = events.length
      ? '<div class="panel pad stack"><div class="row">' +
        heading("clock", "Bu oturumdaki son analizler") +
        '<button class="plain" id="clear">Temizle</button></div>' +
        table(
          ["Saat", "İşlem", "Kayıt", "Ort. olasılık", "Yüksek olasılık"],
          events
            .map((v) =>
              tr([
                new Date(v.at).toLocaleTimeString("tr-TR"),
                v.kind,
                count(v.n),
                pct(v.avg),
                count(v.bins[2]),
              ]),
            )
            .join(""),
        ) +
        "</div>"
      : "";
    $("genel").innerHTML = head + stats + '<div class="visuals stack">' + graph + dist + "</div>" + recent;
    $("rocHelp").onclick = () =>
      modal(
        "ROC-AUC neyi gösterir?",
        "<p>Modelin kabul eden müşterileri daha üst sıralara yerleştirme becerisini ölçer. 0,5 rastgele sıralama düzeyidir. 1,0 kusursuz ayrımdır.</p><p>Test sonucu <b>" +
          fmt(d.roc, 3) +
          "</b>. Bir kabul ve bir ret örneği seçildiğinde, model kabul eden müşteriyi yaklaşık " +
          pct(d.roc) +
          " olasılıkla öne sıralar. Eşit skorlar yarım puan sayılır.</p>",
      );
    if (events.length)
      $("clear").onclick = () => {
        events = [];
        home();
      };
    function highlight(i) {
      if (!gains.length) {
        $("gainNote").textContent = "Arama verimliliği raporu bulunamadı.";
        return;
      }
      selection = i;
      const [, n, k, , l] = gains[i];
      $("gainPlot").innerHTML = gainChart(gains, i);
      $("gainNote").innerHTML =
        "<strong>" +
        fmt(l, 2) +
        " kat</strong><span>İlk " +
        count(n) +
        " kişide " +
        count(k) +
        " kabul</span>";
      document.querySelectorAll("[data-share]").forEach((b) => {
        b.setAttribute("aria-pressed", String(+b.dataset.share === i));
        b.onclick = () => highlight(+b.dataset.share);
      });
    }
    highlight(selection);
  }
  function go() {
    const page = location.hash.slice(1);
    activePage = ["analiz", "toplu", "model"].includes(page) ? page : "genel";
    document.querySelectorAll("main>section").forEach((e) => (e.hidden = e.id !== activePage));
    document.querySelectorAll("nav a").forEach((e) => {
      const on = e.hash === "#" + activePage;
      e.classList.toggle("active", on);
      if (on) {
        e.setAttribute("aria-current", "page");
        document.title = "BankTech · " + e.textContent;
      } else e.removeAttribute("aria-current");
    });
    scrollTo(0, 0);
    if (activePage === "genel") home();
    if (activePage === "model") techView();
  }
  async function start() {
    if (local) {
      const s = await api("session", {});
      threshold = s.threshold;
      base = s.base;
      calibrated = s.calibrated;
      modelName = s.name;
      try {
        report = await api("report", {});
        calibrated = report.calibrated;
        modelName = report.name;
      } catch (e) {
        reportError = e.message;
      }
    } else {
      report = snapshot.report;
      threshold = snapshot.threshold;
      base = snapshot.base;
      calibrated = report.calibrated;
      modelName = report.name;
    }
    window.addEventListener("hashchange", go);
    go();
    run(false, false);
  }
  start().catch((e) => {
    $("genel").innerHTML = '<p class="notice">' + safe(e.message) + "</p>";
  });
}
