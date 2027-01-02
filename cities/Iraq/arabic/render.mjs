// From repository root with npm dependencies, Google Chrome, DejaVu Sans and Poppler:
// node cities/Iraq/arabic/render.mjs
import { chromium } from "playwright";
import { execFileSync } from "node:child_process";
import { createHash } from "node:crypto";
import { readFileSync, writeFileSync } from "node:fs";
import { figure } from "./figures.mjs";

process.chdir(import.meta.dirname);
const pdf = "../Iraqi-Railway-Company/Investor-brief.pdf";
if (
  createHash("sha256").update(readFileSync(pdf)).digest("hex") !==
  "8007d4a0ebf835f5aeee9df4e1033db1106c2cab61d999bc9e12d1d81ae58c76"
)
  throw Error(
    "Review the translation and map labels against the new English brief before rebuilding.",
  );
const pages = ["01-10", "11-20", "21-30"].flatMap((name) => {
  const blocks = readFileSync(name + ".txt", "utf8")
    .trim()
    .split(/^# /m)
    .slice(1);
  if (blocks.length !== 10) throw Error(name);
  return blocks;
});
const section = (n) =>
  n <= 3
    ? "الاستثمار التأسيسي"
    : n <= 8
      ? "الركاب والإيرادات"
      : n <= 10
        ? "الاتفاق مع الدولة والتشغيل"
        : n <= 19
          ? "التنفيذ والتشغيل"
          : n <= 26
            ? "التكاليف والتمويل"
            : n === 29
              ? "الفرص الإقليمية"
              : "المخاطر والخطوات المقبلة";
function inline(s) {
  return s
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .split(/(\[[^\]]+\]\([^)]+\))/g)
    .map((t) => {
      const m = t.match(/^\[([^\]]+)\]\((https:\/\/[^)]+|\d+)\)$/);
      if (m)
        return `<a href="${/^\d+$/.test(m[2]) ? "#p" + Number(m[2]) : m[2]}">${inline(m[1])}</a>`;
      return t.replace(
        /[+−-]?\$?(?:[A-Za-z]+[\dA-Za-z]*|\d+(?:[,.]\d+)*%?)(?:[–/-][A-Za-z\d]+)?/g,
        '<bdi dir="ltr">$&</bdi>',
      );
    })
    .join("");
}
function sheet(block, n) {
  const [title, ...lines] = block
    .trim()
    .split("\n")
    .map((s) => s.trim())
    .filter(Boolean);
  let body = "";
  while (lines.length) {
    const line = lines.shift();
    if (line.includes("|")) {
      const rows = [line];
      while (lines[0]?.includes("|")) rows.push(lines.shift());
      body +=
        "<table>" +
        rows
          .map((row, i) => {
            const cells = row.split("|");
            if (cells.length !== rows[0].split("|").length)
              throw Error(n + " " + row);
            const tag = i ? "td" : "th";
            return (
              "<tr>" +
              cells
                .map((c) => `<${tag}>${inline(c.trim())}</${tag}>`)
                .join("") +
              "</tr>"
            );
          })
          .join("") +
        "</table>";
    } else if (line === "@image") body += figure(pdf, n);
    else if (line.startsWith("## "))
      body += "<h2>" + inline(line.slice(3)) + "</h2>";
    else if (line.startsWith("[")) body += "<nav>" + inline(line) + "</nav>";
    else body += "<p>" + inline(line) + "</p>";
  }
  return `<section id="p${n}"><header><span>${n === 29 ? "شركة السكك الحديدية العراقية" : "بغداد　 /　 المرحلة الأولى"}　 /　 ${section(n)}</span><a href="#p3">الدليل　 03</a></header><main><h1>${inline(title)}</h1>${body}</main><footer><span>شركة السكك الحديدية العراقية　 /　 دراسة جدوى أولية</span><span>30 كانون الأول 2026</span><strong>${String(n).padStart(2, "0")}　/　30</strong></footer></section>`;
}
const html = `<!doctype html><html lang="ar" dir="rtl"><meta charset="utf-8"><title>شركة السكك الحديدية العراقية | بغداد – موجز المستثمرين</title><style>
@page{size:595pt 842pt;margin:0}
*{box-sizing:border-box}
body{margin:0;font-family:"DejaVu Sans",sans-serif;background:#faf9f5;color:#102f43}
section{width:595pt;height:841pt;break-after:page;border-top:7pt solid #00716b;padding:19pt 37pt;position:relative}
header,footer{display:flex;align-items:center;justify-content:space-between;color:#006962;font-weight:bold;font-size:8.5pt}
header{border-bottom:1pt solid;padding-bottom:10pt;margin-bottom:14pt}
footer{position:absolute;bottom:20pt;right:37pt;left:37pt;border-top:.75pt solid;padding-top:10pt;color:#40586b;font-size:8pt}
strong{color:#006962;font-size:10pt;direction:ltr}
main{font-size:12pt;display:flow-root;line-height:1.65}
h1{margin:0 0 .65em;font-size:1.66em;line-height:1.45}
h2{color:#006962;font-size:1.14em;margin:.9em 0 .35em}
p,table,figure{margin:0 0 .8em}
p:last-of-type:not(:first-of-type){background:#e2efeb;border-right:3pt solid #00716b;padding:.65em .85em}
table{border-collapse:collapse;width:100%;font-size:.87em;line-height:1.46;background:white}
th,td{padding:.38em .52em;text-align:center}
th:first-child,td:first-child{text-align:right;font-weight:bold}
th{background:#112f42;color:white}
tr:nth-child(odd){background:#e2efeb}
#p3 nav{justify-content:start;padding:.24em .7em;margin:.12em 0;background:white}
#p3 nav:nth-of-type(odd){background:#e2efeb}
#p1 td,#p1 th{text-align:center;width:33.333%}
#p1 td{font-weight:bold;text-align:center;font-size:1.09em;color:#006962}
a{color:#006962;font-weight:bold;text-decoration:none}
nav{font-size:.84em;display:flex;gap:.45em;justify-content:space-around;flex-wrap:wrap;margin-top:.65em}
bdi{white-space:nowrap}
figure{position:relative;margin-inline:auto;container-type:inline-size}
img{display:block;width:100%}
figure span{position:absolute;display:grid;place-items:center;text-align:center;line-height:1.15;white-space:nowrap}
figure+p{font-size:.83em;color:#385469}
</style>${pages.map((s, i) => sheet(s, i + 1)).join("")}</html>`;
const browser = await chromium.launch({ channel: "chrome" });
try {
  const tab = await browser.newPage();
  await tab.emulateMedia({ media: "print" });
  await tab.setContent(html);
  await tab.evaluate(() => {
    for (const box of document.querySelectorAll("figure span")) {
      const b = box.firstChild;
      let size = 2.1;
      const minimum = 1.2;
      do {
        if (size < minimum) throw Error("Map label too long: " + b.textContent);
        b.style.fontSize = size + "cqw";
        size -= 0.05;
      } while (
        b.offsetWidth > box.clientWidth - 1 ||
        b.offsetHeight > box.clientHeight
      );
    }
    for (const main of document.querySelectorAll("main")) {
      const bottom = main.nextElementSibling.getBoundingClientRect().top - 16;
      for (let size = 12.5; size >= 8; size -= 0.125) {
        main.style.fontSize = size + "pt";
        if (main.getBoundingClientRect().bottom <= bottom) break;
      }
      if (
        main.getBoundingClientRect().bottom > bottom ||
        main.scrollWidth > main.clientWidth + 1
      )
        throw Error(main.parentNode.id + " overflow");
      for (const a of main.querySelectorAll('a[href^="#"]'))
        if (!document.querySelector(a.hash)) throw Error(a.hash);
    }
  });
  const result = await tab.pdf({
    preferCSSPageSize: true,
    printBackground: true,
    outline: true,
    tagged: true,
  });
  const urls = (file, input) =>
    execFileSync("pdfinfo", ["-url", file], { input, encoding: "utf8" }).trim();
  if (urls(pdf) !== urls("-", result))
    throw Error("External links differ from the original brief");
  if (
    !/^Pages:\s+30$/m.test(
      execFileSync("pdfinfo", ["-"], { input: result, encoding: "utf8" }),
    )
  )
    throw Error("Pagination changed");
  writeFileSync("Investor-brief-ar.pdf", result);
} finally {
  await browser.close();
}
