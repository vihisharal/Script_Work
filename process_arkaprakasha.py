import os
import glob
import re

def natural_sort_key(s):
    """फाईल्सचे क्रमांक १, २, ..., १० असे नैसर्गिक क्रमाने लावण्यासाठी"""
    return [int(text) if text.isdigit() else text.lower() for text in re.split(r'(\d+)', s)]

def merge_and_split(input_folder="before_marge", output_folder="after_marge"):
    if not os.path.exists(input_folder):
        print(f"Error: '{input_folder}' फोल्डर सापडले नाही.")
        return

    # आउटपुट फोल्डर अस्तित्वात नसल्यास तयार करणे
    os.makedirs(output_folder, exist_ok=True)

    merged_file = os.path.join(output_folder, "merged_input.md")
    output_a = os.path.join(output_folder, "A.md")
    output_b = os.path.join(output_folder, "B.md")

    # before_marge मधील सर्व .md फाइल्स नैसर्गिक क्रमाने घेणे
    md_files = sorted(glob.glob(os.path.join(input_folder, "*.md")), key=natural_sort_key)

    if not md_files:
        print(f"'{input_folder}' फोल्डरमध्ये एकही .md फाईल नाही.")
        return

    merged_sections = []
    disclaimer_pattern = re.compile(
        r'\n*---\s*\n*This is for informational purposes only\..*$',
        flags=re.DOTALL
    )

    for file_path in md_files:
        with open(file_path, "r", encoding="utf-8") as f:
            content = f.read().strip()
        content = re.sub(disclaimer_pattern, "", content).strip()
        if content:
            merged_sections.append(content)

    full_content = "\n\n<br>\n\n---\n---\n\n<br>\n\n".join(merged_sections) + "\n"
    with open(merged_file, "w", encoding="utf-8") as out:
        out.write(full_content)

    # एकत्र केलेल्या मजकुराचे A.md आणि B.md मध्ये विभाजन करणे
    sections = re.split(
        r'(?=^##\s+(?:प्रथमं|द्वितीयं|तृतीयं|चतुर्थं|पञ्चमं|षष्ठं|सप्तमं|अष्टमं|नवमं|दशमं)?\s*(?:शतकम्\s*—\s*)?\d+)',
        full_content,
        flags=re.MULTILINE
    )

    a_parts = []
    b_parts = []
    grammar_header = "## थोडक्यात व्याकरण (संस्कृत शिकण्यासाठी)"

    for section in sections:
        section = section.strip()
        if not section:
            continue

        if grammar_header in section:
            part_a, part_b = section.split(grammar_header, 1)
            a_parts.append(part_a.strip())
            clean_b = re.split(r'\n---|\n<br>', part_b.strip())[0].strip()
            b_parts.append(f"{grammar_header}\n\n{clean_b}")
        else:
            a_parts.append(section)

    with open(output_a, "w", encoding="utf-8") as fa:
        fa.write("\n\n---\n\n".join(a_parts) + "\n")

    with open(output_b, "w", encoding="utf-8") as fb:
        fb.write("\n\n---\n\n".join(b_parts) + "\n" if b_parts else "")

    print(f"पूर्ण झाले! {len(md_files)} फाइल्स एकत्र करून '{output_folder}' मध्ये A.md आणि B.md सेव्ह केल्या आहेत.")

if __name__ == "__main__":
    merge_and_split()
