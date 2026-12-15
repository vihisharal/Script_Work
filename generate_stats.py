import os
import re
from datetime import datetime

def generate_arkaprakasha_stats(input_file="after_marge/A.md", output_stats="after_marge/stats.md"):
    if not os.path.exists(input_file):
        print(f"Error: '{input_file}' ही फाईल सापडली नाही.")
        return

    with open(input_file, "r", encoding="utf-8") as f:
        content = f.read()

    # देवनागरी अंकांना इंग्रजी अंकांमध्ये रूपांतरित करणे
    devanagari_to_eng = str.maketrans("०१२३४५६७८९", "0123456789")

    # १० शतकांची नावे
    shatak_names = [
        "१. प्रथम शतक",
        "२. द्वितीय शतक",
        "३. तृतीय शतक",
        "४. चतुर्थ शतक",
        "५. पञ्चम शतक",
        "६. षष्ठ शतक",
        "७. सप्तम शतक",
        "८. अष्टम शतक",
        "९. नवम शतक",
        "१०. दशम शतक"
    ]

    # सर्व शीर्षके (Headings) शोधणे
    heading_pattern = re.compile(
        r'^##\s+(?:(?:प्रथमं|द्वितीयं|तृतीयं|चतुर्थं|पञ्चमं|षष्ठं|सप्तमं|अष्टमं|नवमं|दशमं)\s+शतकम्\s*—\s*)?([०-९0-9]+)(?:\s*[-–—]\s*([०-९0-9]+))?\s*:',
        flags=re.MULTILINE
    )

    # समाप्ती वाक्य (Colophon) शोधण्यासाठी पॅटर्न
    colophon_pattern = re.compile(r'शतकं\s+समाप्तम्\s*॥([०-९0-9]+)॥')

    stats = {name: {"headings": 0, "shlokas": 0, "first": None, "last": None} for name in shatak_names}
    current_shatak_idx = 0
    prev_start = 0

    lines = content.splitlines()
    for line in lines:
        # १. समाप्ती वाक्य आल्यास शतक क्रमांक पुढे नेणे
        col_match = colophon_pattern.search(line)
        if col_match:
            end_num = int(col_match.group(1).translate(devanagari_to_eng))
            if end_num < len(shatak_names):
                current_shatak_idx = end_num
                prev_start = 0
            continue

        # २. शीर्षक तपासणे
        h_match = heading_pattern.match(line.strip())
        if h_match:
            start_num = int(h_match.group(1).translate(devanagari_to_eng))
            end_num = int(h_match.group(2).translate(devanagari_to_eng)) if h_match.group(2) else start_num

            # जर समाप्ती वाक्य नसले आणि श्लोक क्रमांक पुन्हा १ पासून सुरू झाला (उदा. ९९ नंतर १), तर पुढील शतक धरणे
            if prev_start > 50 and start_num <= 10 and current_shatak_idx + 1 < len(shatak_names):
                current_shatak_idx += 1

            prev_start = start_num
            shatak_label = shatak_names[current_shatak_idx]

            # सकसंध (एकत्र) श्लोकांची स्वतंत्र बेरीज करणे
            count = (end_num - start_num + 1) if end_num >= start_num else 1

            stats[shatak_label]["headings"] += 1
            stats[shatak_label]["shlokas"] += count

            if stats[shatak_label]["first"] is None:
                stats[shatak_label]["first"] = start_num
            stats[shatak_label]["last"] = end_num

    # मराठी अंकांत रूपांतर करण्यासाठी फंक्शन
    eng_to_devanagari = str.maketrans("0123456789", "०१२३४५६७८९")
    def to_mr(num):
        return str(num).translate(eng_to_devanagari) if num is not None else "-"

    # stats.md रिपोर्ट तयार करणे
    total_headings = sum(v["headings"] for v in stats.values())
    total_shlokas = sum(v["shlokas"] for v in stats.values())
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M")

    report_lines = [
        "# अर्कप्रकाश — श्लोक व शीर्षक मोजणी अहवाल (Stats)",
        "",
        f"> **शेवटचे अद्यतन (Last Updated):** `{now_str}`  ",
        f"> **एकूण शीर्षके (विभाग):** **{to_mr(total_headings)}** | **एकूण स्वतंत्र श्लोक:** **{to_mr(total_shlokas)}**",
        "",
        "| प्रकरण (शतक) | एकूण शीर्षके | स्वतंत्र श्लोकांची संख्या | उपलब्ध श्लोक व्याप्ती (सुरुवात - शेवट) |",
        "| :--- | :---: | :---: | :---: |"
    ]

    for name in shatak_names:
        data = stats[name]
        if data["headings"] > 0:
            range_str = f"{to_mr(data['first'])} ते {to_mr(data['last'])}"
            report_lines.append(
                f"| **{name}** | {to_mr(data['headings'])} | **{to_mr(data['shlokas'])}** | {range_str} |"
            )
        else:
            report_lines.append(f"| {name} | ० | ० | *अद्याप उपलब्ध नाही* |")

    report_lines.append(
        f"| **एकूण बेरीज** | **{to_mr(total_headings)}** | **{to_mr(total_shlokas)}** | **संपूर्ण फाईलमधील एकत्रित संख्या** |"
    )

    os.makedirs(os.path.dirname(output_stats), exist_ok=True)
    with open(output_stats, "w", encoding="utf-8") as out:
        out.write("\n".join(report_lines) + "\n")

    print(f"यशस्वी! '{output_stats}' तयार झाली आहे. (एकूण शीर्षके: {total_headings}, एकूण श्लोक: {total_shlokas})")

if __name__ == "__main__":
    generate_arkaprakasha_stats()
