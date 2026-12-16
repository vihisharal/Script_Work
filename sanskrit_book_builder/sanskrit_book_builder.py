import re
import os
import markdown
from weasyprint import HTML

def clean_leftover_stars(html_text):
    html_text = re.sub(r'\*{2,3}', '', html_text)
    return html_text

def apply_short_forms(text):
    # लिंग आणि वचन यांसाठी संक्षिप्त रूपे लागू करणे
    replacements = [
        ("पुल्लिंगी", "पु."),
        ("स्त्रीलिंगी", "स्त्री."),
        ("नपुंसकलिंगी", "नपुं."),
        ("एकवचनी", "ए.व."),
        ("द्विवचनी", "द्वि.व."),
        ("अनेकवचनी", "अ.व."),
        ("एकवचन", "ए.व."),
        ("द्विवचन", "द्वि.व."),
        ("अनेकवचन", "अ.व.")
    ]
    for full_word, short_word in replacements:
        text = text.replace(full_word, short_word)
    return text

def parse_vachan_to_row(raw_line):
    line = raw_line.lstrip('*').strip()
    
    # अर्थ वेगळा करणे
    meaning = ""
    meaning_match = re.search(r'\(?अर्थ\s*[:\-]?\s*(.*?)\)?$', line)
    if meaning_match:
        meaning = meaning_match.group(1).replace('*', '').replace('(', '').replace(')', '').strip()
        meaning = meaning.replace('->', ' ➔ ').replace('<-', ' ⬅ ')
        main_part = line[:meaning_match.start()].strip().rstrip('—').rstrip('-').strip()
    else:
        main_part = line

    # लिंग/प्रकार शोधणे आणि शॉर्ट फॉर्म देणे
    gender_match = re.search(r'\((पुल्लिंगी|स्त्रीलिंगी|नपुंसकलिंगी|विध्यर्थ|वर्तमानकाळ).*?\)', main_part)
    raw_gender = gender_match.group(1) if gender_match else ""
    
    gender_map = {
        "पुल्लिंगी": "पु.",
        "स्त्रीलिंगी": "स्त्री.",
        "नपुंसकलिंगी": "नपुं.",
        "विध्यर्थ": "विध्यर्थ",
        "वर्तमानकाळ": "वर्तमान"
    }
    gender_short = gender_map.get(raw_gender, "—")

    # बाणांनुसार (-> किंवा <-) शब्दांचे तुकडे करणे
    if '<-' in main_part:
        parts = [p.strip() for p in main_part.split('<-')]
        parts.reverse()
    else:
        parts = [p.strip() for p in main_part.split('->')]

    clean_words = []
    for p in parts:
        w = re.sub(r'\(.*?\)', '', p).replace('*', '').strip()
        if w:
            clean_words.append(w)

    ekvachan = clean_words[0] if len(clean_words) >= 1 else "—"
    dwivachan = clean_words[1] if len(clean_words) == 3 else "—"
    anekvachan = clean_words[-1] if len(clean_words) >= 2 else "—"

    return {
        "ek": ekvachan,
        "dwi": dwivachan,
        "anek": anekvachan,
        "gender": gender_short,
        "meaning": meaning if meaning else "—"
    }

def build_sanskrit_books():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    
    input_file = os.path.join(base_dir, "input.md")
    md_output = os.path.join(base_dir, "Sanskrit_Vyakaran_Book.md")
    pdf_output = os.path.join(base_dir, "Sanskrit_Vyakaran_Book.pdf")

    if not os.path.exists(input_file):
        print(f"त्रुटी: '{input_file}' ही फाईल सापडली नाही.")
        return

    with open(input_file, 'r', encoding='utf-8') as f:
        content = f.read()

    vachan_rows, sandhi_data, kriya_data = [], [], []
    seen_vachan, seen_sandhi, seen_kriya = set(), set(), set()

    sections = re.split(r'---|(?=##\s*थोडक्यात व्याकरण)', content)

    for sec in sections:
        if not sec.strip():
            continue

        # १. वचन बदल
        vachan_match = re.search(r'\*\s+\*\*वचन बदल.*?\n(.*?)(?=\*\s+\*\*संधी नियम|\Z)', sec, re.DOTALL)
        if vachan_match:
            for line in vachan_match.group(1).strip().split('\n'):
                clean = line.strip()
                if clean.startswith('*') and ('->' in clean or '<-' in clean):
                    row = parse_vachan_to_row(clean)
                    unique_key = f"{row['ek']}_{row['anek']}"
                    if unique_key not in seen_vachan and row['ek'] != "—":
                        seen_vachan.add(unique_key)
                        vachan_rows.append(row)

        # २. संधी नियम
        sandhi_match = re.search(r'\*\s+\*\*संधी नियम.*?\n(.*?)(?=\*\s+\*\*क्रियापदे|\Z)', sec, re.DOTALL)
        if sandhi_match:
            sandhi_text = sandhi_match.group(1).strip()
            blocks = re.split(r'\n(?=\s*\*\s+\*\*[^\*]+\*\*\s*\*\()', '\n' + sandhi_text)
            
            for block in blocks:
                block = block.strip()
                if not block:
                    continue
                
                lines = [l.strip() for l in block.split('\n') if l.strip()]
                if not lines:
                    continue

                first_line = lines[0]
                has_header = re.match(r'^\*\s+\*\*[^\*]+\*\*\s*\*\(.*?\)\*', first_line)
                has_meaning = any('एकत्र अर्थ' in l for l in lines)
                has_rule = any('सोपा नियम' in l for l in lines)

                if has_header and has_meaning and has_rule:
                    clean_block_lines = []
                    for i, l in enumerate(lines):
                        if i == 0:
                            clean_block_lines.append(l)
                        else:
                            clean_l = l.lstrip('*').strip()
                            clean_block_lines.append(f"  * {clean_l}")
                    
                    final_block = apply_short_forms("\n".join(clean_block_lines))
                    sandhi_key = re.sub(r'\s+', ' ', first_line)
                    if sandhi_key not in seen_sandhi:
                        seen_sandhi.add(sandhi_key)
                        sandhi_data.append(final_block)

        # ३. क्रियापदे व काळ
        kriya_match = re.search(r'\*\s+\*\*क्रियापदे व काळ.*?\n(.*?)(?=\Z)', sec, re.DOTALL)
        if kriya_match:
            for line in kriya_match.group(1).strip().split('\n'):
                clean = line.strip()
                if clean.startswith('*') and ':' in clean:
                    key = clean.split(':')[0].strip()
                    if key not in seen_kriya:
                        seen_kriya.add(key)
                        kriya_data.append(apply_short_forms(clean))

    # ४. सराव स्वाध्याय
    quiz_questions = []
    for row in vachan_rows[:10]:
        quiz_questions.append(f"**{row['ek']}** या शब्दाचे अ.व. रूप लिहा: ___________________")

    for block in sandhi_data[:10]:
        first_line = block.split('\n')[0]
        match = re.search(r'\*\*(.*?)\*\*\s*\*\((.*?)\)\*', first_line)
        if match:
            quiz_questions.append(f"संधी एकत्र करा: **{match.group(2)}** = ___________________")

    short_legend = "**संक्षिप्त रूपे:** **पु.** = पुल्लिंगी | **स्त्री.** = स्त्रीलिंगी | **नपुं.** = नपुंसकलिंगी | **ए.व.** = एकवचन | **द्वि.व.** = द्विवचन | **अ.व.** = अनेकवचन"

    # ५. Markdown (.md) टेबल तयार करणे
    md_table_lines = [
        "| ए.व. | द्वि.व. | अ.व. | लिंग | मराठी अर्थ |\n",
        "| :--- | :--- | :--- | :---: | :--- |\n"
    ]
    for r in vachan_rows:
        md_table_lines.append(f"| **{r['ek']}** | {r['dwi']} | **{r['anek']}** | **{r['gender']}** | {r['meaning']} |\n")

    md_lines = [
        "# सोपे संस्कृत व्याकरण (मराठीतून संस्कृत शिका)\n\n",
        "> **प्रस्तावना:** हे पुस्तक केवळ मराठी भाषा समजणाऱ्या वाचकांसाठी अत्यंत सोप्या पद्धतीने तयार केले आहे.\n",
        f"> {short_legend}\n\n",
        "## अनुक्रमणिका\n\n",
        "* **धडा १:** शब्दांचे वचन बदलणे (ए.व., द्वि.व. आणि अ.व.)\n",
        "* **धडा २:** जोडशब्द आणि संधीचे सोपे नियम\n",
        "* **धडा ३:** क्रियापदे, काळ आणि न बदलणारे शब्द\n",
        "* **धडा ४:** सराव स्वाध्याय (उजळणी प्रश्नसंच)\n\n---\n\n",
        "## धडा १: शब्दांचे वचन बदलणे (ए.व., द्वि.व. आणि अ.व.)\n\n",
        "संस्कृतमध्ये 'एक' (ए.व.), 'दोघे' (द्वि.व.) आणि 'अनेक' (अ.व.) असे तीन प्रकार असतात. खालील तक्त्यावरून शब्दांच्या शेवटी होणारा बदल पहा:\n\n"
    ]
    md_lines.extend(md_table_lines)
    md_lines.append(f"\n> {short_legend}\n")
    md_lines.extend(["\n---\n\n## धडा २: जोडशब्द आणि संधीचे सोपे नियम\n\n"])
    md_lines.extend([f"{block}\n\n" for block in sandhi_data])
    md_lines.extend(["\n---\n\n## धडा ३: क्रियापदे, काळ आणि न बदलणारे शब्द\n\n"])
    md_lines.extend([f"{line}\n" for line in kriya_data])
    md_lines.append(f"\n> {short_legend}\n")
    md_lines.extend(["\n---\n\n## धडा ४: सराव स्वाध्याय (तुमची उजळणी)\n\n"])
    md_lines.extend([f"1. {q}\n" for q in quiz_questions])

    full_md_text = "".join(md_lines)
    with open(md_output, 'w', encoding='utf-8') as f:
        f.write(full_md_text)

    # ६. PDF साठी HTML टेबल आणि प्रत्येक पानाच्या तळाशी (Footer) शॉर्ट फॉर्म अर्थ
    html_table_rows = []
    for r in vachan_rows:
        html_table_rows.append(f"""
        <tr>
            <td><strong>{r['ek']}</strong></td>
            <td>{r['dwi']}</td>
            <td><strong>{r['anek']}</strong></td>
            <td style="text-align: center;"><span class="badge">{r['gender']}</span></td>
            <td>{r['meaning']}</td>
        </tr>
        """)
    
    vachan_table_html = f"""
    <table>
        <thead>
            <tr>
                <th>ए.व.</th>
                <th>द्वि.व.</th>
                <th>अ.व.</th>
                <th style="text-align: center;">लिंग</th>
                <th>मराठी अर्थ</th>
            </tr>
        </thead>
        <tbody>
            {"".join(html_table_rows)}
        </tbody>
    </table>
    """

    kriya_html = markdown.markdown("\n".join(kriya_data))
    quiz_html = markdown.markdown("\n".join([f"1. {q}" for q in quiz_questions]))

    sandhi_cards_html = []
    for block in sandhi_data:
        card_inner_html = markdown.markdown(block)
        sandhi_cards_html.append(f"<div class='sandhi-card'>{card_inner_html}</div>")
    all_sandhi_html = "\n".join(sandhi_cards_html)

    styled_html = f"""
    <!DOCTYPE html>
    <html lang="mr">
    <head>
        <meta charset="UTF-8">
        <style>
            @page {{
                size: A4;
                margin: 1.8cm 1.5cm 2.2cm 1.5cm;
                @top-right {{
                    content: "सोपे संस्कृत व्याकरण";
                    font-family: 'Noto Sans Devanagari', sans-serif;
                    font-size: 9pt;
                    color: #7f8c8d;
                }}
                @bottom-left {{
                    content: "पु.=पुल्लिंगी | स्त्री.=स्त्रीलिंगी | नपुं.=नपुंसकलिंगी | ए.व.=एकवचन | द्वि.व.=द्विवचन | अ.व.=अनेकवचन";
                    font-family: 'Noto Sans Devanagari', sans-serif;
                    font-size: 7.5pt;
                    color: #5b2c6f;
                    background-color: #f4ecf7;
                    padding: 3px 6px;
                    border-radius: 3px;
                }}
                @bottom-right {{
                    content: "पान " counter(page);
                    font-family: 'Noto Sans Devanagari', sans-serif;
                    font-size: 8.5pt;
                    font-weight: bold;
                    color: #2c3e50;
                }}
            }}
            body {{
                font-family: 'Noto Sans Devanagari', sans-serif;
                line-height: 1.6;
                color: #2c3e50;
                font-size: 10.5pt;
            }}
            h1 {{
                text-align: center;
                color: #8e44ad;
                font-size: 24pt;
                border-bottom: 3px solid #8e44ad;
                padding-bottom: 15px;
            }}
            h2 {{
                background-color: #f4ecf7;
                color: #5b2c6f;
                padding: 10px 15px;
                border-left: 5px solid #8e44ad;
                font-size: 15pt;
                margin-top: 25px;
            }}
            blockquote {{
                background: #fef9e7;
                border-left: 4px solid #f1c40f;
                padding: 10px 15px;
                margin: 20px 0;
            }}
            table {{
                width: 100%;
                border-collapse: collapse;
                margin-top: 15px;
                font-size: 10pt;
            }}
            thead {{
                display: table-header-group;
            }}
            th {{
                background-color: #8e44ad;
                color: #ffffff;
                text-align: left;
                padding: 10px 8px;
                border: 1px solid #7d3c98;
            }}
            td {{
                padding: 8px;
                border: 1px solid #d5dbdb;
                vertical-align: top;
            }}
            tr:nth-child(even) {{
                background-color: #f8f9f9;
            }}
            tr {{
                page-break-inside: avoid;
            }}
            .badge {{
                background-color: #ebdef0;
                color: #5b2c6f;
                padding: 2px 8px;
                border-radius: 4px;
                font-size: 9pt;
                font-weight: bold;
                display: inline-block;
            }}
            .sandhi-card {{
                background-color: #f8f9f9;
                border: 1px solid #d5dbdb;
                border-radius: 6px;
                padding: 10px 15px;
                margin-bottom: 12px;
                page-break-inside: avoid;
            }}
            .sandhi-card ul {{
                margin: 0;
                padding-left: 18px;
            }}
            .page-break {{
                page-break-before: always;
            }}
            strong {{ color: #1a5276; }}
            em {{ color: #5d6d7e; }}
        </style>
    </head>
    <body>
        <h1>सोपे संस्कृत व्याकरण (मराठीतून संस्कृत शिका)</h1>
        <blockquote><strong>प्रस्तावना:</strong> हे पुस्तक केवळ मराठी भाषा समजणाऱ्या वाचकांसाठी अत्यंत सोप्या पद्धतीने तयार केले आहे.</blockquote>
        
        <h2>अनुक्रमणिका</h2>
        <ul>
            <li><strong>धडा १:</strong> शब्दांचे वचन बदलणे (ए.व., द्वि.व. आणि अ.व.)</li>
            <li><strong>धडा २:</strong> जोडशब्द आणि संधीचे सोपे नियम</li>
            <li><strong>धडा ३:</strong> क्रियापदे, काळ आणि न बदलणारे शब्द</li>
            <li><strong>धडा ४:</strong> सराव स्वाध्याय (उजळणी प्रश्नसंच)</li>
        </ul>

        <div class="page-break"></div>
        <h2>धडा १: शब्दांचे वचन बदलणे (ए.व., द्वि.व. आणि अ.व.)</h2>
        <p>संस्कृतमध्ये 'एक' (ए.व.), 'दोघे' (द्वि.व.) आणि 'अनेक' (अ.व.) असे तीन प्रकार असतात. खालील तक्त्यावरून शब्दांच्या शेवटी होणारा बदल पहा:</p>
        {vachan_table_html}

        <div class="page-break"></div>
        <h2>धडा २: जोडशब्द आणि संधीचे सोपे नियम</h2>
        <p>दोन संस्कृत शब्द एकत्र बोलताना त्यांचा उच्चार कसा बदलतो आणि नवीन शब्द कसा तयार होतो, हे खालील सोप्या नियमांमधून शिका:</p>
        {all_sandhi_html}

        <div class="page-break"></div>
        <h2>धडा ३: क्रियापदे, काळ आणि न बदलणारे शब्द</h2>
        <p>वाक्यातील कृती (वर्तमानकाळ, भूतकाळ, भविष्यकाळ, आज्ञा) आणि कधीही न बदलणारे शब्द खालीलप्रमाणे आहेत:</p>
        {kriya_html}

        <div class="page-break"></div>
        <h2>धडा ४: सराव स्वाध्याय (तुमची उजळणी)</h2>
        <p>वरील धड्यांचा अभ्यास केल्यानंतर खालील प्रश्नांची उत्तरे सोडवण्याचा प्रयत्न करा:</p>
        {quiz_html}
    </body>
    </html>
    """
    
    final_clean_html = clean_leftover_stars(styled_html)
    HTML(string=final_clean_html).write_pdf(pdf_output)
    print(f"यशस्वी! सर्व शॉर्ट फॉर्म्स आणि फूटर स्पष्टीकरणासह PDF आणि MD तयार झाले आहेत.")

if __name__ == "__main__":
    build_sanskrit_books()
