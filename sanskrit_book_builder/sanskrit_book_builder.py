import re
import os
import markdown
from weasyprint import HTML

def build_sanskrit_books():
    # ज्या फोल्डरमध्ये ही स्क्रिप्ट आहे, तोच मार्ग (Directory) घेणे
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

    sections = content.split('---')

    for sec in sections:
        vachan_match = re.search(r'\*\s+\*\*वचन बदल.*?\n(.*?)(?=\*\s+\*\*संधी नियम|\Z)', sec, re.DOTALL)
        if vachan_match:
            for line in vachan_match.group(1).strip().split('\n'):
                clean = line.strip()
                if clean.startswith('*') and clean not in seen_vachan:
                    seen_vachan.add(clean)
                    vachan_data.append(clean)

        sandhi_match = re.search(r'\*\s+\*\*संधी नियम.*?\n(.*?)(?=\*\s+\*\*क्रियापदे|\Z)', sec, re.DOTALL)
        if sandhi_match:
            blocks = re.split(r'\n\s*\*\s+\*\*', '\n' + sandhi_match.group(1).strip())
            for block in blocks:
                block = block.strip()
                if not block:
                    continue
                formatted_block = ('* **' + block) if not block.startswith('*') else block
                first_line = formatted_block.split('\n')[0].strip()
                if first_line not in seen_sandhi:
                    seen_sandhi.add(first_line)
                    sandhi_data.append(formatted_block)

        kriya_match = re.search(r'\*\s+\*\*क्रियापदे व काळ.*?\n(.*?)(?=\Z)', sec, re.DOTALL)
        if kriya_match:
            for line in kriya_match.group(1).strip().split('\n'):
                clean = line.strip()
                if clean.startswith('*'):
                    key = clean.split(':')[0].strip()
                    if key not in seen_kriya:
                        seen_kriya.add(key)
                        kriya_data.append(clean)

    # सराव स्वाध्याय तयार करणे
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

    # Markdown पुस्तक तयार करणे
    md_lines = [
        "# सोपे संस्कृत व्याकरण (मराठीतून संस्कृत शिका)\n",
        "> **प्रस्तावना:** हे पुस्तक केवळ मराठी भाषा समजणाऱ्या वाचकांसाठी अत्यंत सोप्या पद्धतीने तयार केले आहे.\n\n",
        "## अनुक्रमणिका\n",
        "* **धडा १:** शब्दांचे वचन बदलणे (एकवचन, द्विवचन आणि अनेकवचन)\n",
        "* **धडा २:** जोडशब्द आणि संधीचे सोपे नियम\n",
        "* **धडा ३:** क्रियापदे, काळ आणि न बदलणारे शब्द\n",
        "* **धडा ४:** सराव स्वाध्याय (उजळणी प्रश्नसंच)\n\n---\n\n",
        "## धडा १: शब्दांचे वचन बदलणे (एकवचन, द्विवचन आणि अनेकवचन)\n",
        "संस्कृतमध्ये 'एक' (एकवचन), 'दोघे' (द्विवचन) आणि 'अनेक' (अनेकवचन) असे तीन प्रकार असतात. खालील उदाहरणांवरून शब्दांच्या शेवटी होणारा बदल पहा:\n\n"
    ]
    md_lines.extend([f"{line}\n" for line in vachan_data])
    md_lines.extend(["\n<div class='page-break'></div>\n\n", "## धडा २: जोडशब्द आणि संधीचे सोपे नियम\n\n"])
    for block in sandhi_data:
        md_lines.append(f"<div class='sandhi-card'>\n\n{block}\n\n</div>\n\n")
    md_lines.extend(["\n<div class='page-break'></div>\n\n", "## धडा ३: क्रियापदे, काळ आणि न बदलणारे शब्द\n\n"])
    md_lines.extend([f"{line}\n" for line in kriya_data])
    md_lines.extend(["\n<div class='page-break'></div>\n\n", "## धडा ४: सराव स्वाध्याय (तुमची उजळणी)\n\n"])
    md_lines.extend([f"1. {q}\n" for q in quiz_questions])

    full_md_text = "".join(md_lines)
    with open(md_output, 'w', encoding='utf-8') as f:
        f.write(full_md_text)

    # PDF साठी HTML आणि CSS (UI)
    html_body = markdown.markdown(full_md_text, extensions=['extra'])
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
            .page-break {{
                page-break-before: always;
            }}
            strong {{ color: #1a5276; }}
        </style>
    </head>
    <body>{html_body}</body>
    </html>
    """
    HTML(string=styled_html).write_pdf(pdf_output)
    print(f"यशस्वी! दोन्ही फाईल्स '{base_dir}' मध्ये तयार झाल्या आहेत.")

if __name__ == "__main__":
    build_sanskrit_books()
