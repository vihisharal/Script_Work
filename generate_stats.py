import os
import re
from datetime import datetime

def generate_arkaprakasha_stats(input_file="after_marge/A.md", output_stats="after_marge/stats.md"):
    if not os.path.exists(input_file):
        print(f"Error: '{input_file}' ही फाईल सापडली नाही.")
        return

    with open(input_file, "r", encoding="utf-8") as f:
        content = f.read()

    devanagari_to_eng = str.maketrans("०१२३४५६७८९", "0123456789")
    eng_to_devanagari = str.maketrans("0123456789", "०१२३४५६७८९")

    def to_mr(num):
        return str(num).translate(eng_to_devanagari)

    # तुमच्या मूळ ग्रंथानुसार प्रत्येक शतकातील अपेक्षित अचूक श्लोक संख्या
    expected_counts = {
        "१. प्रथम शतक": 100,
        "२. द्वितीय शतक": 98,
        "३. तृतीय शतक": 98, # ९७ + १ बिना क्रमांकाचा पहिला श्लोक
        "४. चतुर्थ शतक": 99,
        "५. पञ्चम शतक": 101,
        "६. षष्ठ शतक": 99,
        "७. सप्तम शतक": 98,
        "८. अष्टम शतक": 92,
        "९. नवम शतक": 100,
        "१०. दशम शतक": 100
    }

    shatak_names = list(expected_counts.keys())
    stats = {name: {"headings": 0, "shlokas": 0} for name in shatak_names}

    heading_pattern = re.compile(
        r'^##\s+(?:(प्रथमं|द्वितीयं|तृतीयं|चतुर्थं|पञ्चमं|षष्ठं|सप्तमं|अष्टमं|नवमं|दशमं)\s+शतकम्\s*—\s*)?([०-९0-9]+)(?:\s*[-–—]\s*([०-९0-9]+))?\s*:',
        flags=re.MULTILINE
    )
    colophon_pattern = re.compile(r'शतकं\s+समाप्तम्\s*॥([०-९0-9]+)॥')

    shatak_word_map = {
        "प्रथमं": 0, "द्वितीयं": 1, "तृतीयं": 2, "चतुर्थं": 3, "पञ्चमं": 4,
        "षष्ठं": 5, "सप्तमं": 6, "अष्टमं": 7, "नवमं": 8, "दशमं": 9
    }

    current_shatak_idx = 0
    prev_end = 0

    for line in content.splitlines():
        line_clean = line.strip()

        # १. समाप्ती वाक्य तपासून शतक पुढे नेणे
        col_match = colophon_pattern.search(line_clean)
        if col_match:
            end_num = int(col_match.group(1).translate(devanagari_to_eng))
            if end_num < len(shatak_names):
                current_shatak_idx = end_num
                prev_end = 0
            continue

        # २. तृतीय शतकातील बिना क्रमांकाचा पहिला श्लोक तपासणे
        if "अथातः संप्रवक्ष्यामि" in line_clean and "केवलार्कगुणान्" in line_clean:
            stats["३. तृतीय शतक"]["shlokas"] += 1
            continue

        # ३. शीर्षक तपासणे
        h_match = heading_pattern.match(line_clean)
        if h_match:
            explicit_shatak = h_match.group(1)
            start_num = int(h_match.group(2).translate(devanagari_to_eng))
            end_num = int(h_match.group(3).translate(devanagari_to_eng)) if h_match.group(3) else start_num

            if explicit_shatak in shatak_word_map:
                current_shatak_idx = shatak_word_map[explicit_shatak]
            elif prev_end >= 80 and start_num <= 10 and current_shatak_idx + 1 < len(shatak_names):
                current_shatak_idx += 1

            prev_end = end_num
            shatak_label = shatak_names[current_shatak_idx]
            count = (end_num - start_num + 1) if end_num >= start_num else 1

            stats[shatak_label]["headings"] += 1
            stats[shatak_label]["shlokas"] += count

    # अहवाल तयार करणे
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M")
    total_headings = sum(v["headings"] for v in stats.values())
    total_found = sum(v["shlokas"] for v in stats.values())
    total_expected = sum(expected_counts.values())

    report_lines = [
        "# अर्कप्रकाश — अंतिम श्लोक मोजणी अहवाल (Stats)",
        "",
        f"> **शेवटचे अद्यतन:** `{now_str}`  ",
        f"> **एकूण शीर्षके:** **{to_mr(total_headings)}** | **फाईलमधील एकूण श्लोक:** **{to_mr(total_found)} / {to_mr(total_expected)}**",
        "",
        "| प्रकरण (शतक) | शीर्षके | फाईलमधील श्लोक | मूळ ग्रंथातील श्लोक | स्थिती (फरक) |",
        "| :--- | :---: | :---: | :---: | :--- |"
    ]

    for name in shatak_names:
        found = stats[name]["shlokas"]
        exp = expected_counts[name]
        diff = found - exp

        if diff == 0:
            status = "✅ पूर्ण"
        elif diff > 0:
            status = f"⚠️ +{to_mr(diff)} जास्त"
        else:
            status = f"❌ {to_mr(abs(diff))} कमी"

        report_lines.append(
            f"| **{name}** | {to_mr(stats[name]['headings'])} | **{to_mr(found)}** | {to_mr(exp)} | {status} |"
        )

    report_lines.append(
        f"| **एकूण बेरीज** | **{to_mr(total_headings)}** | **{to_mr(total_found)}** | **{to_mr(total_expected)}** | **संपूर्ण ग्रंथ तुलना** |"
    )

    os.makedirs(os.path.dirname(output_stats), exist_ok=True)
    with open(output_stats, "w", encoding="utf-8") as out:
        out.write("\n".join(report_lines) + "\n")

    print("यशस्वी! अंतिम अहवाल 'after_marge/stats.md' मध्ये सेव्ह झाला आहे.")

if __name__ == "__main__":
    generate_arkaprakasha_stats()
