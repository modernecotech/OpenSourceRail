"""Render the December 2026 English and Arabic partner comparison.

Run at repository root after the Iraq publication. Supply a directory with
IBMPlexSansArabic-{Regular,Medium,Bold}.ttf and SourceSerif4-Regular.ttf.
Dependencies are ReportLab, arabic-reshaper, python-bidi and CairoSVG.
Use --output build/Baghdad-and-Hillah-partner-review.pdf to proof a draft.
The optional --partner checks the local Hillah example against the reviewed
edition. The two languages use the same published numbers. Review both after changing
service or funding.

The previous edition is in this folder at commit f413fd871e.
"""

import argparse
import csv
import hashlib
import json
import re
from functools import lru_cache
from io import BytesIO
from pathlib import Path

import arabic_reshaper
import cairosvg
from bidi.algorithm import get_display
from reportlab import rl_config
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas


def inputs():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fonts", type=Path, required=True)
    parser.add_argument(
        "--output",
        type=Path,
        default=Path(__file__).with_name("Baghdad-and-Hillah-partner-review.pdf"),
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="Compare the rendered bytes with the specified PDF",
    )
    parser.add_argument(
        "--partner", type=Path, help="Local FAY English reference for verification"
    )
    args = parser.parse_args()
    if (
        args.partner
        and hashlib.sha256(args.partner.read_bytes()).hexdigest()
        != "815b5aee5b212f56b721fb89fd5504c3dc9599630d1da681078886ba3ba4bd3c"
    ):
        raise ValueError(
            "Recheck the FAY page numbers and Hillah calculation against this edition"
        )
    return args


ROOT = Path("cities/Iraq")
P = ROOT / "First-lines"
G = ROOT / "Baghdad-stages"
V = ROOT / "Reserves"


def read(source):
    with source.open(encoding="utf-8-sig") as stream:
        return list(csv.DictReader(stream))


def preferred(source, case):
    (row,) = (
        r
        for r in read(V / source)
        if r["configuration"] == "resilient" and r["network"] == case
    )
    return {k: float(v) for k, v in row.items() if re.fullmatch(r"-?[\d.]+", v)}


def opening(case):
    (row,) = (
        r
        for r in read(V / "opening-fares.csv")
        if r["configuration"] == "resilient"
        and r["network"] == case
        and r["roads"] == "Return"
        and r["plan"] == "Single"
        and float(r["rail_fare"]) == 2
        and int(r["headway"]) == 240
    )
    return {k: float(v) for k, v in row.items() if re.fullmatch(r"-?[\d.]+", v)}


def render(args):
    y = idx = 0
    plan = json.loads((G / "plan.json").read_bytes())
    bid = plan["first"]["terms"]
    full = plan["primary"]
    one, two = full["facilities"]
    stage = plan["orders"]["300"][0]
    labour = stage["delivery"]["installation"]
    sites = stage["programme_bid"]
    early = plan["first"]["annual"][0]
    works = preferred("train-works.csv", "Order1")
    power = preferred("configurations.csv", "Order1")
    solo, both = opening("First"), opening("Together")
    dates = {r["line"]: r["earn_month"] for r in read(G / "routes.csv")}
    wage = read(V / "installation-basis.csv")[0]
    if (
        one["order"] != plan["first"]["facilities"][0]["order"]
        or one["total"] != bid["all_in"]
        or plan["financial_close"]
        or two["incremental_cover"] >= 1.30
        or not solo["cover"] >= 1.30 > both["cover"]
        or float(wage["guarantee"]) != 2
        or one["first_unfunded"] != 3
        or not 0.849999 < one["buyer"] / one["contract"] < 0.850001
    ):
        raise ValueError(
            "Refresh the loan, wage and coverage discussion against the changed terms"
        )
    peak = max(full["annual"], key=lambda x: x["equity"])
    if peak["year"] != 2 or float(wage["unsocial_share"]) != 0.25:
        raise ValueError(
            "Refresh the cash call year or shift schedule in both languages"
        )
    F = args.fonts
    for n, file in [("rg", "Regular"), ("md", "Medium"), ("bd", "Bold")]:
        pdfmetrics.registerFont(
            TTFont(n, str(F / ("IBMPlexSansArabic-" + file + ".ttf")))
        )
    pdfmetrics.registerFont(TTFont("ser", str(F / "SourceSerif4-Regular.ttf")))
    section = ImageReader(
        BytesIO(cairosvg.svg2png(url=str(P / "network.svg"), output_width=1500))
    )
    rl_config.useA85 = 0
    data = BytesIO()
    book = canvas.Canvas(data, pagesize=A4, pageCompression=1, invariant=1)
    book.setTitle(
        "Iraqi Railway Company | Comparing the first corridors in Baghdad and Hillah"
    )
    book.setAuthor("Iraqi Railway Company | Founding discussion")

    W, H = A4
    L = 39
    A = W - 2 * L
    R = W - L
    navy = "#102F3D"
    teal = "#006D61"
    light = "#DBEEE9"
    grey = "#466068"
    warm = "#F6F4ED"
    white = "#FFFFFF"
    ochre = "#AB4F19"

    def _(en, ar):
        return ar if rtl else en

    @lru_cache(None)
    def vis(t):
        if not re.search("[\u0600-\u08ff]", t):
            return t
        txt = arabic_reshaper.reshape(t)
        txt = re.sub(
            r"([A-Za-z]+[0-9]*|[0-9][0-9.,]*(?:[%×])?)",
            lambda m: "\u200e" + m[1] + "\u200e",
            txt,
        )
        return get_display(txt, base_dir="R").replace("\u200e", "")

    def pt(i, width=0):
        return R - i - width if rtl else L + i

    def box(i, y, width, h, color):
        book.setFillColor(HexColor(color))
        book.rect(pt(i, width), H - y - h, width, h, fill=1, stroke=0)

    def width(t, face, fs):
        return pdfmetrics.stringWidth(vis(t), face, fs)

    def draw(i, y, t, fs=11, face="rg", fill=navy, w=A, where="start"):
        text = vis(t)
        dx = width(t, face, fs)
        if dx > w + 0.5:
            raise ValueError(f"overflow {idx} {dx} {w} {t}")
        book.setFont(face, fs)
        book.setFillColor(HexColor(fill))
        xx = pt(i, w)
        if where == "centre":
            xx += (w - dx) / 2
        elif (where == "start") == rtl:
            xx += w - dx
        book.drawString(xx, H - y, text)

    def lines(t, max_width, face, sz):
        current = ""
        for w in t.split():
            temp = (current + " " + w).strip()
            if width(temp, face, sz) > max_width:
                yield current
                current = w
            else:
                current = temp
        if current:
            yield current

    def para(t, sz=11.1, leading=15.5, col=navy, face="rg", pad=8):
        nonlocal y
        if sz > 10:
            sz += 1.5 if rtl else 0.9
            leading += 3 if rtl else 2
        for line in lines(t, A, face, sz):
            y += leading
            draw(0, y, line, sz, face, col)
        y += pad

    def sub(t):
        nonlocal y
        y += 21
        draw(0, y, t, 14, "bd", teal)
        y += 3

    def call(t):
        nonlocal y
        body = list(lines(t, A - 29, "md", 11.2))
        h = 15.5 * len(body) + 22
        box(0, y + 5, A, h, light)
        box(0, y + 5, 3, h, teal)
        for i, line in enumerate(body):
            draw(14, y + 26 + i * 15.5, line, 11.2, "md", navy, A - 28)
        y += h + 10

    def table(header, values, ws, dy=27, sz=10.3):
        nonlocal y
        assert abs(sum(ws) - A) < 0.01
        y += 6
        for j, row in enumerate([header] + values):
            box(0, y, A, dy, navy if j == 0 else (warm if j % 2 else "#F0F6F5"))
            pos = 0
            for k, (t, wid) in enumerate(zip(row, ws, strict=True)):
                draw(
                    pos + 6,
                    y + dy / 2 + 3.8,
                    str(t),
                    sz,
                    "md" if j == 0 or k == 0 else "rg",
                    white if j == 0 else navy,
                    wid - 12,
                    "centre" if k else "start",
                )
                pos += wid
            y += dy
        y += 4

    def page(i, title, top):
        nonlocal y, idx
        idx = i + (6 if rtl else 0)
        book.bookmarkPage(str(idx))
        book.addOutlineEntry(vis(title), str(idx), level=0)
        box(0, 28, A, 2.5, teal)
        draw(
            0,
            50,
            _("IRAQI RAILWAY COMPANY", "الشركة العراقية للسكك الحديدية"),
            10,
            "bd",
            teal,
            A / 2,
        )
        draw(A / 2, 50, top, 10, "md", grey, A / 2, "end")
        draw(0, 92, title, 24, "bd" if rtl else "ser", navy)
        y = 103

    def close(ref, slug):
        i = (idx - 1) % 6 + 1
        if y > 747:
            raise ValueError("body below rule")
        draw(0, 764, ref, 8.9, "rg", grey)
        draw(
            0,
            778,
            _("Open the supporting study", "الاطلاع على الدراسة المساندة"),
            9,
            "md",
            teal,
            A / 2,
        )
        url = (
            slug
            if slug.startswith("https")
            else "https://github.com/modernecotech/OpenSourceRail/blob/main/cities/Iraq/"
            + slug
        )
        book.linkURL(
            url,
            (pt(0, A / 2), H - 784, pt(0, A / 2) + A / 2, H - 766),
            relative=0,
            thickness=0,
        )
        draw(
            A / 2,
            778,
            _(f"العربية   /   {i+6:02d}", f"English   /   {i:02d}"),
            9,
            "md",
            teal,
            A / 2,
            "end",
        )
        book.linkRect(
            "",
            (str(i) if rtl else str(i + 6)),
            (pt(A / 2, A / 2), H - 784, pt(A / 2, A / 2) + A / 2, H - 766),
            relative=0,
            thickness=0,
        )
        box(0, 789, A, 0.65, "#AABFC0")
        draw(
            0,
            805,
            _(
                "PRELIMINARY STUDY     /     29 DECEMBER 2026",
                "دراسة أولية     /     29 كانون الأول 2026",
            ),
            9,
            "bd",
            grey,
            A * 0.78,
        )
        draw(A * 0.78, 805, f"{idx:02d}   /   12", 9, "md", grey, A * 0.22, "end")
        book.showPage()

    def compare(title, rows):
        nonlocal y
        sub(title)
        max_v = max(x[1] for x in rows)
        y += 8
        for n, amount, col, caption in rows:
            draw(0, y + 11, n, 10.8, "md", navy, 167)
            box(175, y + 1, A - 251, 11, "#E1EAE7")
            box(175, y + 1, (A - 251) * amount / max_v, 11, col)
            draw(A - 69, y + 11, caption, 10.5, "bd", col, 69, "end")
            y += 20
        y += 4

    for rtl in [False, True]:
        page(
            1,
            _("Where should the first survey start?", "أين نبدأ المسح الميداني؟"),
            _("Founding decision", "قرار المؤسسين"),
        )
        para(
            _(
                "Invite the Iraqi sponsor group and the city to survey two connecting lines in eastern Baghdad. Keep Hillah as a comparison for a surface railway. Seek a written mandate for 90 days and limit the first release to $150,000 within a $1.5m development budget.",
                "ندعو المستثمرين والبلدية إلى مسح خطين متقاطعين في شرق بغداد، ودراسة خط سطحي في الحلة للمقارنة. نقترح تفويضا خطيا لمدة 90 يوما ودفعة أولى لا تتجاوز 150 ألف دولار، ضمن سقف تطوير قدره 1.5 مليون دولار.",
            ),
            11.6,
            16,
        )
        h = 325
        wid = h * 1272 / 865
        book.drawImage(
            section, (W - wid) / 2, H - y - h, width=wid, height=h, mask="auto"
        )
        y += h + 2
        para(
            _(
                "East Baghdad. The transfer joins the fourth stop on M09 and fifth on T03. Map © OpenStreetMap contributors.",
                "شرق بغداد. يلتقي الخطان عند المحطة الرابعة على M09 والخامسة على T03. الخريطة من مساهمي OpenStreetMap.",
            ),
            9.5,
            13,
            grey,
            "md",
            1,
        )
        sub(_("What the maps tell us", "ماذا تبين الخرائط؟"))
        para(
            _(
                "Among 1,599 short sections, M09 reaches 320,016 residents within an 800 m street walk. Adding T03 raises this to 504,334 after counting the overlap once. Another pairing is only 477 residents behind. Walk both alignments and check the building conflicts before choosing.",
                "من بين 1,599 مقطعا قصيرا يخدم M09 نحو 320,016 ساكنا ضمن مسافة مشي قدرها 800 متر عبر الشوارع. ومع T03 يرتفع العدد إلى 504,334 بعد حذف التكرار. البديل التالي يقل بمقدار 477 ساكنا فقط. نفحص المسارين ميدانيا ونتحقق من تعارض المباني قبل الاختيار.",
            )
        )
        call(
            _(
                "Ask both teams to measure paid trips, peak direction, door-to-door time and fares on ordinary days. Retain the better bus option in the comparison. A nearby resident may never board.",
                "نطلب من الفريقين قياس الرحلات المدفوعة واتجاه الذروة ووقت التنقل من الباب إلى الباب والأجور في الأيام الاعتيادية. وتشمل المقارنة تحسين الحافلات. فالسكن قرب المحطة لا يضمن استخدام القطار.",
            )
        )
        close(
            _(
                "FAY, pp. 5–6 and 28–29. OpenSourceRail, Baghdad opening study, 29 December 2026.",
                "دراسة فاي، الصفحات 5 و6 و28 و29. دراسة الخطوط الأولى في بغداد، 29 كانون الأول 2026.",
            ),
            "First-lines/README.md",
        )
        page(
            2,
            _("Two rounds for one Baghdad network", "تمويل شبكة بغداد على مرحلتين"),
            _("First order", "الطلبية الأولى"),
        )
        para(
            _(
                f"Start M09, T03 and M15 together. A founder putting in ${one['anchor']:.0f}m would need partners to provide another ${early['partner']:.1f}m in year one. Without partners the money runs out in quarter three. Secure commitments through opening before starting construction.",
                f"نبدأ العمل على الخطوط M09 وT03 وM15 معا. يحتاج المؤسس إلى {early['partner']:.1f} مليون دولار إضافية في السنة الأولى فوق مساهمته البالغة {one['anchor']:.0f} مليون دولار. ينفد رأس المال في الربع الثالث دون شركاء. نطلب التزامات تغطي التمويل حتى الافتتاح قبل بدء البناء.",
            )
        )
        table(
            [
                _("USD millions unless stated", "ملايين الدولارات ما لم يذكر غير ذلك"),
                _("First order", "الطلبية الأولى"),
                _("Addition", "الإضافة"),
            ],
            [
                [label, *(format(t[key], fmt) for t in (one, two))]
                for label, key, fmt in [
                    (
                        _("Route added, km", "طول المسار المضاف بالكيلومترات"),
                        "km",
                        ",.1f",
                    ),
                    (_("New stations", "المحطات الجديدة"), "sites", ",.0f"),
                    (_("Installed cost", "الكلفة مع التركيب"), "installed", ",.1f"),
                    (_("Lead subscription", "المساهمة الرئيسية"), "anchor", ",.1f"),
                    (_("Other investors", "المستثمرون الآخرون"), "partner", ",.1f"),
                    (
                        _("Proposed buyer credit", "ائتمان المشتري المقترح"),
                        "buyer",
                        ",.1f",
                    ),
                    (_("Proposed Iraqi loan", "القرض العراقي المقترح"), "bank", ",.1f"),
                    (
                        _("Total through opening", "إجمالي التمويل حتى الافتتاح"),
                        "total",
                        ",.1f",
                    ),
                    (
                        _("Above the $2bn limit", "الزيادة على سقف الملياري دولار"),
                        "gap",
                        ",.1f",
                    ),
                ]
            ],
            [243, 132, A - 375],
            22.5,
            10.6,
        )
        sub(_("A second decision after a year", "قرار ثان بعد سنة"))
        para(
            _(
                f"Only add M16, T01 and U01 if the next funding closes. Including a second ${two['anchor']:.0f}m subscription, the largest annual call is ${peak['equity']:.1f}m in year {peak['year']}. In its weakest year the extension covers only {two['incremental_cover']:.3f}× of its own debt service. Lenders must agree to use the first lines’ earnings or reduce that loan.",
                f"لا نضيف الخطوط M16 وT01 وU01 إلا بعد إتمام التمويل الثاني. تبلغ أكبر دفعة سنوية {peak['equity']:.1f} مليون دولار في السنة الثانية، وتشمل مساهمة جديدة بقيمة {two['anchor']:.0f} مليون دولار. تغطي إيرادات التوسعة وحدها {two['incremental_cover']:.3f} من خدمة الدين في أضعف سنة. نحتاج إلى موافقة المقرضين على استخدام إيرادات المرحلة الأولى أو تخفيض القرض.",
            )
        )
        para(
            _(
                f"Over 35 years the model gives {bid['irr']:.2%} a year on Stage 1 equity. The founder pays earlier and could earn {bid['lead_irr']:.2%} on the first ${one['anchor']:.0f}m, or {full['terms']['lead_irr']:.2%} with both orders at equal share prices. These are nominal pre-tax estimates.",
                f"يبلغ العائد السنوي التقديري على رأس المال المدفوع للمرحلة الأولى {bid['irr']:.2%} على مدى 35 سنة. يدفع المؤسس مبكرا، فيبلغ عائده على أول {one['anchor']:.0f} مليون دولار {bid['lead_irr']:.2%} للمرحلة الأولى أو {full['terms']['lead_irr']:.2%} للمرحلتين بسعر سهم موحد. العوائد اسمية قبل الضريبة.",
            )
        )
        para(
            _(
                f"At $2 a journey the first order covers annual debt service at least {bid['coverage']:.3f}×. The installed cost is ${one['installed']/one['km']:.2f}m per km with stations and trains. Test these figures against traffic counts, soil tests and supplier offers.",
                f"بسعر دولارين للرحلة تغطي المرحلة الأولى خدمة الدين السنوية بما لا يقل عن {bid['coverage']:.3f} مرة. تبلغ الكلفة مع التركيب والمحطات والقطارات {one['installed']/one['km']:.2f} مليون دولار لكل كيلومتر. نتحقق منها بعد حصر الركاب وفحص التربة وتلقي عروض الموردين.",
            )
        )
        call(
            _(
                f"Seek UKEF support on a ${one['contract']:.1f}m export package with ${one['uk']:.1f}m in UK content. The loan ceiling is 85% of eligible contract value. Confirm the buyer’s contribution, origin and Iraqi bank terms separately.",
                f"نطلب دعم وكالة تمويل الصادرات البريطانية لعقد بقيمة {one['contract']:.1f} مليون دولار منها {one['uk']:.1f} مليون بريطانية المنشأ. يطبق سقف 85% على العقود المؤهلة. نتحقق من مساهمة المشتري والمنشأ وشروط المصرف العراقي.",
            )
        )
        close(
            _(
                "Baghdad funding study. Neither loans nor concessions have been approved.",
                "دراسة تمويل بغداد. لم تصدر موافقة على القروض أو الامتيازات.",
            ),
            "Baghdad-stages/README.md",
        )

        page(
            3,
            _("What the Hillah example tests", "ماذا يختبر نموذج الحلة؟"),
            _("A like-for-like service test", "مقارنة مستوى الخدمة"),
        )
        para(
            _(
                "FAY describes an illustrative 8 km surface route. Its 10 stations and 200-place trains would connect homes, the university, the market and the centre. The separate 10.76 km H2 map covers different stops. Price the same alignment and passenger service before comparing offers.",
                "تطرح فاي مثالا لخط سطحي بطول 8 كم يربط الأحياء والجامعة والسوق والمركز عبر 10 محطات بقطارات تتسع لـ 200 راكب. مسار H2 المرسوم بطول 10.76 كم يخدم محطات مختلفة. لا يمكن مقارنة الأسعار قبل توحيد المسار ومستوى الخدمة.",
            )
        )
        table(
            [
                _("FAY illustration", "مثال فاي"),
                _("Calculation", "طريقة الحساب"),
                _("Result", "النتيجة"),
            ],
            [
                [
                    _("Route cost", "كلفة الخط"),
                    _("8 km at $30m per km", "8 كم بسعر 30 مليون دولار للكم"),
                    "USD 240m",
                ],
                [
                    _("First train order", "القطارات المطلوبة"),
                    _(
                        "54 min cycle, 6 min between trains",
                        "دورة 54 دقيقة وتقاطر كل 6 دقائق",
                    ),
                    _("9 + 2 spare", "9 واحتياط 2"),
                ],
                [
                    _("Tickets per year", "الإيراد السنوي"),
                    "30,000 × 350 × 0.75",
                    "USD 7.875m",
                ],
                [
                    _("Running costs", "التشغيل"),
                    "896,000 × 6.50 + 1,600,000",
                    "USD 7.424m",
                ],
                [_("Renewal reserve", "احتياطي التجديد"), "1% × 240m", "USD 2.400m"],
                [
                    _("Gap before debt", "العجز قبل خدمة الدين"),
                    "7.875 − 7.424 − 2.400",
                    "USD −1.949m",
                ],
            ],
            [156, 224, A - 380],
            29,
            10.4,
        )
        compare(
            _(
                "Places per peak hour in one direction",
                "السعة في ساعة الذروة باتجاه واحد",
            ),
            [
                (_("Six-minute service", "تقاطر كل ست دقائق"), 2000, teal, "2,000"),
                (_("Required in the test", "الطلب المفترض"), 2400, ochre, "2,400"),
            ],
        )
        para(
            _(
                "At 8% of daily trips in the busiest direction and hour, 30,000 trips require 2,400 places. Ten trains an hour offer 2,000. A five-minute interval just meets 2,400 before disruption, requiring at least 11 trains in service plus spares. Reprice the fleet, energy and crew before counting the extra sales.",
                "إذا تركزت 8% من الرحلات في اتجاه الذروة خلال ساعة، فإن 30,000 رحلة تحتاج إلى 2,400 مكان. توفر عشرة قطارات في الساعة 2,000 فقط. تقاطر كل خمس دقائق يوفر 2,400 بلا هامش للأعطال، ويتطلب 11 قطارا عاملا على الأقل عدا الاحتياط. نعيد تسعير الأسطول والطاقة والطواقم قبل احتساب المبيعات الإضافية.",
            )
        )
        para(
            _(
                "At $0.75 the original service needs 37,425 paid trips a day to fund operations and renewals alone. Even if government paid half the capital cost and the company borrowed $72m at 7% over 20 years, the annual gap would be $8.75m at 30,000 trips.",
                "بأجرة 0.75 دولار يحتاج النموذج الأصلي إلى 37,425 رحلة مدفوعة يوميا للتشغيل والتجديد وحدهما. حتى لو مولت الدولة نصف الإنشاء واقترضت الشركة 72 مليون دولار بفائدة 7% على 20 سنة، يبقى العجز السنوي 8.75 مليون دولار عند 30,000 رحلة.",
            )
        )
        call(
            _(
                "Keep the surface option for less crowded corridors. In central Baghdad, test protected elevated tracks against the cost and delay of clearing busy crossings at street level.",
                "ندرس المسار السطحي للمحاور الأقل ازدحاما. وفي بغداد نقارن المسار المرتفع المحمي بكلفة تأمين التقاطعات المزدحمة على سطح الأرض وتأثيرها في زمن الرحلة.",
            )
        )
        close(
            _(
                "FAY, pp. 18–26. These figures belong to the Hillah illustration alone.",
                "دراسة فاي، الصفحات 18 إلى 26. هذه الأرقام خاصة بمثال الحلة وحده.",
            ),
            "First-lines/Field-book.pdf",
        )
        page(
            4,
            _(
                "Can a shorter opening repay its loans?",
                "هل تكفي إيرادات افتتاح أقصر لسداد القروض؟",
            ),
            _("Baghdad alternatives", "بدائل بغداد"),
        )
        para(
            _(
                "Test M09 alone or with T03 as alternative openings. Run every four minutes at peak. Allow $2 per paid journey and 350 equivalent sales days a year. The model excludes operating grants and shop income.",
                "ندرس افتتاح الخط M09 بمفرده أو مع الخط T03 بفاصل أربع دقائق في الذروة. نفترض دولارين للرحلة المدفوعة و350 يوما مكافئا للمبيعات في السنة دون دعم تشغيلي أو دخل من المتاجر.",
            )
        )
        table(
            [_("Each option stands alone", "كل بديل مستقل"), "M09", "M09 + T03"],
            [
                [label, *(format(t[key], fmt) for t in (solo, both))]
                for label, key, fmt in [
                    (_("Stations", "المحطات"), "sites", ",.0f"),
                    (
                        _("Stations with a mapped return", "محطات لها مسار عودة مرسوم"),
                        "active_sites",
                        ",.0f",
                    ),
                    (
                        _("Annual feeder budget, $m", "نقل مغذ سنوي بملايين الدولارات"),
                        "bus_cost_m",
                        ",.3f",
                    ),
                    (
                        _(
                            "Daily paid trips including feeders",
                            "الرحلات المدفوعة يوميا مع النقل المغذي",
                        ),
                        "paid_total",
                        ",.0f",
                    ),
                    (
                        _(
                            "Of which new trips from feeders",
                            "منها رحلات إضافية بفضل النقل المغذي",
                        ),
                        "new_paid",
                        ",.0f",
                    ),
                    (
                        _("Installed, $m", "الكلفة مع التركيب بملايين الدولارات"),
                        "installed_m",
                        ",.1f",
                    ),
                    (
                        _(
                            "Through opening, $m",
                            "التمويل حتى الافتتاح بملايين الدولارات",
                        ),
                        "all_in_m",
                        ",.1f",
                    ),
                    (
                        _(
                            "Equity paid through opening, $m",
                            "رأس المال المدفوع بملايين الدولارات",
                        ),
                        "through_opening_m",
                        ",.1f",
                    ),
                    (
                        _(
                            "Minimum annual debt cover",
                            "أدنى نسبة سنوية لتغطية خدمة الدين",
                        ),
                        "cover",
                        ".3f",
                    ),
                    (
                        _(
                            "Annual pre-tax equity return",
                            "العائد السنوي على رأس المال قبل الضريبة",
                        ),
                        "irr",
                        ".2%",
                    ),
                    (
                        _(
                            "Daily trips needed for financial tests",
                            "الرحلات اليومية اللازمة للمعايير المالية",
                        ),
                        "minimum",
                        ",.0f",
                    ),
                ]
            ],
            [257, 126, A - 383],
            21.8,
            10.6,
        )
        compare(
            _("Two lines at $2 per journey", "الخطان بسعر دولارين للرحلة"),
            [
                (
                    _("Paid trips per day", "الرحلات المدفوعة يوميا"),
                    both["paid_total"],
                    teal,
                    f"{both['paid_total']:,.0f}",
                ),
                (
                    _("Required per day", "المطلوب يوميا"),
                    both["minimum"],
                    ochre,
                    f"{both['minimum']:,.0f}",
                ),
            ],
        )
        para(
            _(
                f"M09 clears the 1.30× repayment test. The pair falls short by {both['minimum']-both['paid_total']:,.0f} paid trips a day. Survey the second line before borrowing for it. The return uses shareholder contributions and distributions after debt service.",
                f"يتجاوز الخط M09 شرط تغطية خدمة الدين البالغ 1.30 مرة. يحتاج الخطان معا إلى {both['minimum']-both['paid_total']:,.0f} رحلة مدفوعة إضافية في اليوم. نمسح الخط الثاني قبل الاقتراض له. يحسب العائد من مساهمات المستثمرين الفعلية وتوزيعاتهم بعد خدمة الدين.",
            )
        )
        para(
            _(
                "Keep the calculation separate from the larger order. Test driverless trains, one security officer per station and a railway-run shop with automated checkout. Budget staff for relief, assistance and emergencies.",
                "نفصل هذين البديلين عن الطلبية الكبرى. ندرس تشغيل قطارات بلا سائق وحارس واحد في كل محطة ومتجر تديره الشركة بالدفع الآلي. نخصص كوادر لتغطية الاستراحات ومساعدة الركاب والطوارئ.",
            )
        )
        call(
            _(
                f"Allow ${both['duty_price']:.0f} per station per day for minibuses. Check streets in both directions. At $2, 44 trips cost $88 a month. Test lower fares and family discounts in dinars against shared taxis and buses.",
                f"نخصص {both['duty_price']:.0f} دولار يوميا لكل محطة للحافلات الصغيرة. نتحقق من طرق الذهاب والعودة. تكلف 44 رحلة بسعر دولارين 88 دولارا شهريا. نختبر أجورا أقل وتخفيضات عائلية بالدينار ونقارنها بسيارات الأجرة المشتركة والحافلات.",
            )
        )
        close(
            _(
                "35-year alternatives with four years of construction. Route and demand studies remain open.",
                "بدائل لمدة 35 سنة منها أربع سنوات للبناء. يلزم التحقق من المسارات والطلب.",
            ),
            "Reserves/opening-fares.csv",
        )

        page(
            5,
            _(
                "Build in parallel and open in stages",
                "البناء بالتوازي والافتتاح على مراحل",
            ),
            _("Delivery and jobs", "التنفيذ وفرص العمل"),
        )
        para(
            _(
                f"Start the casting yards, factory, depots, power and station works together. Open each line only after independent tests and approval. Engineers still need to resolve {sites['held']} spans. Delays in obtaining land or proving equipment could move these dates.",
                f"نبدأ معا بساحات الصب والمصنع والمستودعات وأعمال الكهرباء والمحطات. نفتتح كل خط بعد اختبارات مستقلة والحصول على الموافقات. لا يزال {sites['held']} مجازا إنشائيا قيد الدراسة. قد تتأخر المواعيد بسبب تخصيص الأرض أو اختبارات المعدات.",
            )
        )
        table(
            [_("First order", "الطلبية الأولى"), _("M09", "M09"), "T03", "M15"],
            [
                [
                    _("Earliest opening after month", "أقرب افتتاح بعد الشهر"),
                    *[dates[k] for k in ("M09", "T03", "M15")],
                ]
            ],
            [220, 99, 99, A - 418],
            23,
            10.6,
        )
        sub(
            _(
                "Keep skilled people through handover",
                "الاحتفاظ بالعمال المهرة حتى التسليم",
            )
        )
        para(
            _(
                f"Budget twice the Baghdad day rate, plus {float(wage['retention']):.0%} retention and {float(wage['extra_shift_premium']):.0%} extra for one shift in four. Price {labour['active_hours']/1e6:.2f} million hours of work at ${labour['all_in_pay_m']:.1f}m with employer and site costs. Credit ${labour['covered_m']:.1f}m already priced and add ${labour['transport_m']:.1f}m for moving cars. The direct increase is ${labour['direct_m']:.1f}m.",
                f"نقترح ضعف الأجر اليومي في بغداد مع مكافأة بقاء {float(wage['retention']):.0%} وعلاوة {float(wage['extra_shift_premium']):.0%} لوردية من كل أربع ورديات. تبلغ كلفة {labour['active_hours']/1e6:.2f} مليون ساعة عمل مع أعباء المشغل والموقع {labour['all_in_pay_m']:.1f} مليون دولار. نخصم {labour['covered_m']:.1f} مليونا محسوبة سابقا ونضيف {labour['transport_m']:.1f} مليون لنقل العربات. الزيادة المباشرة {labour['direct_m']:.1f} مليون دولار.",
            )
        )
        table(
            [
                _("Equipment and space", "التجهيزات والمساحات"),
                _("Stage 1", "المرحلة الأولى"),
            ],
            [
                [
                    _("Precast yards and moulds", "ساحات الصب والقوالب"),
                    f"{sites['yards']}  /  {sites['forms']}",
                ],
                [
                    _("Active trains and spares", "القطارات العاملة والاحتياطية"),
                    f"{power['active']:.0f}  +  {power['spare']:.0f}",
                ],
                [
                    _("Vehicles and assembly bays", "العربات ومواقع التجميع"),
                    f"{stage['cars']}  /  {works['assembly_bays']:.0f}",
                ],
                [
                    _("Factory land and indoor floor", "أرض المصنع والمساحة المغطاة"),
                    f"{works['land_m2']/1e4:.1f} ha  /  {works['floor_m2']:,.0f} m²",
                ],
                [
                    _("Factory supply and peak demand", "تغذية المصنع والطلب الأقصى"),
                    f"{works['installed_mva']:.0f} MVA  /  {works['estimated_peak_kw']/1000:.2f} MW",
                ],
                [
                    _(
                        "Solar and stationary batteries",
                        "الطاقة الشمسية والبطاريات الثابتة",
                    ),
                    f"{power['pv_mwp']:.1f} MWp  /  {power['stationary_mwh']:.1f} MWh",
                ],
            ],
            [285, A - 285],
            21.5,
            10.5,
        )
        para(
            _(
                f"Allow ${works['direct_m']:.1f}m for the works before additional labour and project costs. Plan a roster of {works['roster']:.0f} people. Have Iraqi teams make standard components, check the commercial drives and maintain the open control software.",
                f"نقدر كلفة المصنع بنحو {works['direct_m']:.1f} مليون دولار قبل العمالة الإضافية وتكاليف المشروع. نخطط لفريق من {works['roster']:.0f} شخصا. تتولى فرق عراقية صنع القطع الموحدة وفحص أنظمة الدفع التجارية وصيانة برمجيات التحكم المفتوحة.",
            )
        )
        para(
            _(
                f"Test factory capacity for {works['capacity_sets']:.0f} trains in {works['days']:.0f} working days against an order for {stage['fleet']}. Allow space for {works['storage_cars']:.0f} car kits and {works['storage_sets']:.0f} complete trains. Ask suppliers to price delivery, installation, training and testing.",
                f"نختبر قدرة المصنع على إنتاج {works['capacity_sets']:.0f} قطارا في {works['days']:.0f} يوم عمل لتلبية طلبية من {stage['fleet']} قطارا. نخصص مساحة لمكونات {works['storage_cars']:.0f} عربة و{works['storage_sets']:.0f} قطارات كاملة. نطلب أسعار النقل والتركيب والتدريب والفحص.",
            )
        )
        call(
            _(
                f"The model assumes {bid['daily']:,.0f} paid journeys a day. Keep shop and advertising income outside the loan test. Verify the opening timetable, summer cooling and emergency power before committing.",
                f"يفترض نموذج المرحلة الأولى {bid['daily']:,.0f} رحلة مدفوعة يوميا. نستبعد إيرادات المتاجر والإعلانات من اختبار القروض ونتحقق من الجدول والتبريد صيفا وطاقة الطوارئ قبل الالتزام.",
            )
        )
        close(
            _(
                "Baghdad delivery and reserve study. Allowances still require local offers.",
                "دراسة التنفيذ والاحتياطي في بغداد. تتطلب التقديرات عروضا محلية.",
            ),
            "Reserves/Reserve-review.pdf",
        )

        page(
            6,
            _("What to decide in the first 90 days", "ما الذي نقرره خلال 90 يوما؟"),
            _("Work programme", "برنامج العمل"),
        )
        para(
            _(
                "Retain FAY’s phased approach. Ask the board to approve independent feasibility work only after the city, investors and engineers have tested these points. A successful review could still lead to a better bus service or a smaller opening.",
                "نأخذ بمقترح فاي للتنفيذ المرحلي. يبت المجلس في تمويل دراسة جدوى مستقلة بعد أن تتحقق البلدية والمستثمرون والمهندسون من النقاط التالية. وقد ترجح النتائج تطوير الحافلات أو افتتاح مقطع أصغر.",
            )
        )
        sub(_("1   Investor group and the authority", "١   المستثمرون والجهة الحكومية"))
        para(
            _(
                "Name a qualified lead. Agree voting rights, spending authority, disclosures and exit terms. Request route and survey access in writing. Seek 35-year land rights for the railway, feeder access, depots, factories, solar sites and shops. Price government works, relocation and utility risks separately. Record the public cost of guarantees.",
                "نحدد مستثمرا قائدا ونتفق على التصويت والصرف والإفصاح والتخارج. نطلب إذنا خطيا بالمسح وحقوق انتفاع لمدة 35 سنة للمسار والنقل المغذي والمستودعات والمصانع والطاقة الشمسية والمتاجر. نحسب على حدة كلفة أعمال الدولة ونقل الشاغلين وتعارض الخدمات وكلفة الضمانات على المال العام.",
            )
        )
        sub(
            _(
                "2   Transport team and local communities",
                "٢   فريق النقل والمجتمعات المحلية",
            )
        )
        para(
            _(
                "Score each route on recurring demand (30%), time and household cost (20%), land and utilities (20%), operations and finance (15%), connections (10%) and readiness (5%). Leave missing scores open. Survey schools, jobs, clinics and markets. Check accessible crossings and emergency access before ranking.",
                "نقيم كل مسار بحسب الطلب المتكرر 30% وزمن الرحلة وكلفتها على الأسرة 20% والأرض والخدمات 20% والتشغيل والتمويل 15% والربط 10% وجاهزية المؤسسات 5%. نترك البنود المجهولة مفتوحة. نزور المدارس وأماكن العمل والمراكز الصحية والأسواق ونفحص المعابر ووصول ذوي الإعاقة والطوارئ قبل المفاضلة.",
            )
        )
        sub(
            _(
                "3   Iraqi industry and safety reviewers",
                "٣   الصناعة العراقية ومراجعو السلامة",
            )
        )
        para(
            _(
                f"Compare bus-derived hardware with supplier offers for six-car trains and charging at {power['stations_charged']:.0f} Stage 1 sites. Solar could cover {stage['delivery']['supply']['solar_fraction']:.1%} of annual electricity. Prove braking, fire protection and cooling in heat. Train local repair crews before committing to series production.",
                f"نقارن تجهيزات الحافلات بعروض قطارات من ست عربات وشحن في {power['stations_charged']:.0f} موقعا في المرحلة الأولى. قد تغطي الشمس {stage['delivery']['supply']['solar_fraction']:.1%} من الكهرباء السنوية. نختبر الكبح والحماية من الحريق والتبريد في الحر وندرب فرق الصيانة المحلية قبل الإنتاج المتسلسل.",
            )
        )
        sub(_("4   Lenders and procurement", "٤   المصارف والمشتريات"))
        para(
            _(
                "Ask the proposed UK engineering partner and Chinese suppliers for the same quantities. Request bank terms directly, separate from equipment prices. Compare origin, fees, warranty and lifetime replacements. Pay construction interest and test both loans from opening. Keep retail earnings outside the first lending case.",
                "نطلب الكميات نفسها من الشريك الهندسي المقترح في بريطانيا والمجهزين الصينيين. نأخذ شروط المصارف مباشرة وبمعزل عن أسعار المعدات. نقارن المنشأ والرسوم والضمان والاستبدال. نسدد فوائد الإنشاء ونختبر خدمة القرضين منذ الافتتاح. نستبعد أرباح المتاجر من حالة الإقراض الأولى.",
            )
        )
        call(
            _(
                "Return to the board on day 90 with evidence, gaps and a capped next budget. Check the conditions for the second financing at month 12. No route, award or public guarantee is presumed.",
                "نعود إلى المجلس في اليوم التسعين بالأدلة والنواقص وسقف للمرحلة التالية. نراجع شروط تمويل المرحلة الثانية بعد سنة دون افتراض منح مسار أو عقد أو ضمان حكومي.",
            )
        )
        para(
            _(
                "Review the investment terms on day 90. The illustrative export loan charges 7.5% for 15 years and the bank loan 9% for 20 years. Costs and approved fares rise 3% a year. Test flat fares and currency losses separately.",
                "نراجع شروط الاستثمار في اليوم التسعين. نفترض فائدة 7.5% لائتمان التصدير على 15 سنة و9% للقرض المصرفي على 20 سنة. ترتفع النفقات والأجور المصرح بها 3% سنويا. ونختبر أثر ثبات الأجرة وخسائر الصرف كل على حدة.",
            ),
            10,
            14,
            grey,
        )
        close(
            _(
                "FAY, pp. 6–17 and 25–29. Equipment prices, land availability and lender interest require confirmation.",
                "دراسة فاي، الصفحات 6 إلى 17 و25 إلى 29. أسعار المعدات وتوفر الأرض وموافقة المقرضين بحاجة إلى التحقق.",
            ),
            "First-lines/Procurement-and-finance.pdf",
        )
    book.save()
    if args.check:
        if args.output.read_bytes() != data.getvalue():
            raise ValueError(
                "Partner comparison differs. Check inputs, fonts and renderer versions."
            )
    else:
        args.output.write_bytes(data.getvalue())


if __name__ == "__main__":
    render(inputs())
