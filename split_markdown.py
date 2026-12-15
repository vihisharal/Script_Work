import re
import os

def split_arkaprakasha_md(input_file, output_a="A.md", output_b="B.md"):
    if not os.path.exists(input_file):
        print(f"Error: '{input_file}' ही फाईल सापडली नाही.")
        return

    with open(input_file, "r", encoding="utf-8") as f:
        content = f.read()

    # संपूर्ण मजकूर विभागांनुसार विभाजित करणे (प्रत्येक '## <क्रमांक किंवा शतक>' नुसार)
    sections = re.split(r'(?=^##\s+(?:\d+|द्वितीयं|तृतीयं))', content, flags=re.MULTILINE)

    a_parts = []
    b_parts = []

    for section in sections:
        section = section.strip()
        if not section:
            continue

        # जर विभागात 'थोडक्यात व्याकरण' हा भाग असेल तर त्याचे दोन भाग करणे
        grammar_header = "## थोडक्यात व्याकरण (संस्कृत शिकण्यासाठी)"
        if grammar_header in section:
            part_a, part_b = section.split(grammar_header, 1)
            
            # A.md साठी: व्याकरणाच्या आधीचा संपूर्ण भाग (शीर्षक, श्लोक, भावार्थ, शब्दशः अर्थ)
            a_parts.append(part_a.strip())
            
            # B.md साठी: शीर्षक वगळून फक्त व्याकरणाचा भाग (मजकुरातील अनावश्यक शेवटच्या रेषा काढून)
            clean_b = re.split(r'\n---|\n<br>', part_b.strip())[0].strip()
            b_parts.append(f"{grammar_header}\n\n{clean_b}")
        else:
            # ज्या भागात व्याकरण नसेल तो थेट A.md मध्ये जाईल
            a_parts.append(section)

    # A.md फाईल लिहिणे
    with open(output_a, "w", encoding="utf-8") as fa:
        fa.write("\n\n---\n\n".join(a_parts) + "\n")

    # B.md फाईल लिहिणे (शीर्षकांशिवाय)
    with open(output_b, "w", encoding="utf-8") as fb:
        fb.write("\n\n---\n\n".join(b_parts) + "\n")

    print(f"यशस्वीरित्या '{output_a}' आणि '{output_b}' तयार झाल्या आहेत!")

if __name__ == "__main__":
    # तुमच्या मूळ फाईलचे नाव येथे द्या (उदा. 'input.md')
    split_arkaprakasha_md("input.md")
