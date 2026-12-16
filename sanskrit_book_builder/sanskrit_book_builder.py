import re
import os
import markdown
from weasyprint import HTML

def clean_leftover_stars(html_text):
    # HTML रूपांतरणानंतरही चुकून राहिलेले *** किंवा ** स्वच्छ करणे
    html_text = re.sub(r'\*{2,3}', '', html_text)
    return html_text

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

    vachan_data, sandhi_data, kriya_data = [], [], []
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
                    if clean not in seen_vachan:
                        seen_vachan.add(clean)
                        vachan_data.append(clean)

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
                    
                    final_block = "\n".join(clean_block_lines)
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
                        kriya_data.append(clean)

    # ४. सराव स्वाध्याय
    quiz_questions = []
    for item in vachan_data[:10]:
        parts = item.split('->')
        if len(parts) >= 2:
            q_word = parts[0].replace('*', '').strip()
            quiz_questions.append(f"**{q_word}** या शब्दाचे अनेकवचन रूप लिहा: ___________________")

    for block in sandhi_data[:10]:
        first_line = block.split('\n')[0]
        match = re.search(r'\*\*(.*?)\*\*\s*\*\((.*?)\)\*', first_line)
        if match:
            quiz_questions.append(f"संधी एकत्र करा: **{match.group(2)}** = ___________________")

    # ५. स्वच्छ Markdown (.md) फाईल तयार करणे
    md_lines = [
        "# सोपे संस्कृत व्याकरण (मराठीतून संस्कृत शिका)\n\n",
        "> **प्रस्तावना:** हे पुस्तक केवळ मराठी भाषा समजणाऱ्या वाचकांसाठी अत्यंत सोप्या पद्धतीने तयार केले आहे.\n\n",
        "## अनुक्रमणिका\n\n",
        "* **धडा १:** शब्दांचे वचन बदलणे (एकवचन, द्विवचन आणि अनेकवचन)\n",
        "* **धडा २:** जोडशब्द आणि संधीचे सोपे नियम\n",
        "* **धडा ३:** क्रियापदे, काळ आणि न बदलणारे शब्द\n",
        "* **धडा ४:** सराव स्वाध्याय (उजळणी प्रश्नसंच)\n\n---\n\n",
        "## धडा १: शब्दांचे वचन बदलणे (एकवचन, द्विवचन आणि अनेकवचन)\n\n",
        "संस्कृतमध्ये 'एक' (एकवचन), 'दोघे' (द्विवचन) आणि 'अनेक' (अनेकवचन) असे तीन प्रकार असतात. खालील उदाहरणांवरून शब्दांच्या शेवटी होणारा बदल पहा:\n\n"
    ]
    md_lines.extend([f"{line}\n" for line in vachan_data])
    md_lines.extend(["\n---\n\n## धडा २: जोडशब्द आणि संधीचे सोपे नियम\n\n"])
    md_lines.extend([f"{block}\n\n" for block in sandhi_data])
    md_lines.extend(["\n---\n\n## धडा ३: क्रियापदे, काळ आणि न बदलणारे शब्द\n\n"])
    md_lines.extend([f"{line}\n" for line in kriya_data])
    md_lines.extend(["\n---\n\n## धडा ४: सराव स्वाध्याय (तुमची उजळणी)\n\n"])
    md_lines.extend([f"1. {q}\n" for q in quiz_questions])

    full_md_text = "".join(md_lines)
    with open(md_output, 'w', encoding='utf-8') as f:
        f.write(full_md_text)

    # ६. PDF साठी HTML आणि CSS (UI)
    vachan_html = markdown.markdown("\n".join(vachan_data))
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
                margin: 2cm 1.8cm;
                @top-right {{
                    content: "सोपे संस्कृत व्याकरण";
                    font-family: 'Noto Sans Devanagari', sans-serif;
                    font-size: 9pt;
                    color: #7f8c8d;
                }}
                @bottom-center {{
                    content: "पान क्रमांक " counter(page);
                    font-family: 'Noto Sans Devanagari', sans-serif;
                    font-size: 9pt;
                    color: #7f8c8d;
                }}
            }}
            body {{
                font-family: 'Noto Sans Devanagari', sans-serif;
                line-height: 1.7;
                color: #2c3e50;
                font-size: 11pt;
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
            <li><strong>धडा १:</strong> शब्दांचे वचन बदलणे (एकवचन, द्विवचन आणि अनेकवचन)</li>
            <li><strong>धडा २:</strong> जोडशब्द आणि संधीचे सोपे नियम</li>
            <li><strong>धडा ३:</strong> क्रियापदे, काळ आणि न बदलणारे शब्द</li>
            <li><strong>धडा ४:</strong> सराव स्वाध्याय (उजळणी प्रश्नसंच)</li>
        </ul>

        <div class="page-break"></div>
        <h2>धडा १: शब्दांचे वचन बदलणे (एकवचन, द्विवचन आणि अनेकवचन)</h2>
        <p>संस्कृतमध्ये 'एक' (एकवचन), 'दोघे' (द्विवचन) आणि 'अनेक' (अनेकवचन) असे तीन प्रकार असतात. खालील उदाहरणांवरून शब्दांच्या शेवटी होणारा बदल पहा:</p>
        {vachan_html}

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
    print(f"यशस्वी! स्वच्छ PDF आणि MD तयार झाले आहेत.")

if __name__ == "__main__":
    build_sanskrit_books()
