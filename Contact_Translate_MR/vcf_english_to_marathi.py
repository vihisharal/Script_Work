import re
import os
import glob
import quopri
from indic_transliteration import sanscript
from indic_transliteration.sanscript import transliterate

def decode_if_quoted_printable(text, params):
    """vCard 2.1 मधील QUOTED-PRINTABLE एन्कोडिंग असल्यास ते डीकोड करणे"""
    if 'ENCODING=QUOTED-PRINTABLE' in params.upper():
        try:
            decoded_bytes = quopri.decodestring(text.encode('utf-8'))
            return decoded_bytes.decode('utf-8', errors='replace')
        except Exception:
            return text
    return text

def english_to_marathi_text(text_str):
    """इंग्रजी अक्षरांचे अचूक मराठी (देवनागरी) लिप्यंतरण करणे (उदा. samir -> समीर)"""
    if not text_str or not re.search(r'[a-zA-Z]', text_str):
        return text_str

    tokens = re.split(r'(\s+|;|,|\n|\\n)', text_str)
    converted_tokens = []

    for w in tokens:
        if not w or not re.search(r'[a-zA-Z]', w) or w in ('\n', '\\n'):
            converted_tokens.append(w)
            continue

        temp = w.lower()
        
        # भारतीय नावे व शब्दांच्या उच्चारानुसार दीर्घ मात्रा जुळवणे (उदा. samir -> sameer -> समीर)
        temp = re.sub(r'([bcdfghjklmnpqrstvwxyz])i([bcdfghjklmnpqrstvwxyz])$', r'\1ee\2', temp)
        temp = re.sub(r'([bcdfghjklmnpqrstvwxyz])u([bcdfghjklmnpqrstvwxyz])$', r'\1oo\2', temp)
        
        # शेवटच्या व्यंजनाला हलंत टाळण्यासाठी 'a' जोडणे
        if re.search(r'[bcdfghjklmnpqrstvwxyz]$', temp):
            temp = temp + 'a'

        marathi_word = transliterate(temp, sanscript.ITRANS, sanscript.DEVANAGARI)
        marathi_word = re.sub(r'्$', '', marathi_word)
        converted_tokens.append(marathi_word)

    return "".join(converted_tokens)

def unfold_vcf_lines(lines):
    """vCard 2.1, 3.0, 4.0 मधील तुटलेल्या ओळी एकत्र करणे"""
    unfolded = []
    for line in lines:
        raw_line = line.rstrip('\r\n')
        if raw_line.startswith((' ', '\t')) and unfolded:
            unfolded[-1] += raw_line[1:]
        elif unfolded and unfolded[-1].endswith('=') and 'QUOTED-PRINTABLE' in unfolded[-1].upper():
            unfolded[-1] = unfolded[-1][:-1] + raw_line
        else:
            unfolded.append(raw_line)
    return unfolded

def process_single_vcf(input_vcf, output_vcf):
    with open(input_vcf, 'r', encoding='utf-8', errors='replace') as f:
        raw_lines = f.readlines()

    unfolded_lines = unfold_vcf_lines(raw_lines)
    updated_lines = []

    skip_props = {
        'BEGIN', 'END', 'VERSION', 'PRODID', 'REV', 'UID', 'TZ', 'GEO',
        'TEL', 'EMAIL', 'IMPP', 'URL', 'PHOTO', 'LOGO', 'SOUND', 'KEY',
        'BDAY', 'ANNIVERSARY', 'GENDER', 'KIND', 'LANG', 'MEMBER', 'RELATED',
        'X-ANDROID-CUSTOM', 'X-AIM', 'X-ICQ', 'X-JABBER', 'X-MSN', 'X-SKYPE',
        'X-TWITTER', 'X-SIP', 'X-WHATSAPP', 'X-SOCIALPROFILE'
    }

    for line in unfolded_lines:
        match = re.match(r'^((?:item\d+\.)?([A-Za-z0-9-]+))((?:;[^:]*)?):(.*)$', line)
        
        if match:
            full_prop = match.group(1)
            base_prop = match.group(2).upper()
            params = match.group(3)
            value = match.group(4)

            if base_prop in skip_props or base_prop.startswith('X-'):
                updated_lines.append(line)
                continue

            decoded_value = decode_if_quoted_printable(value, params)
            marathi_value = english_to_marathi_text(decoded_value)

            clean_params = re.sub(r';?ENCODING=QUOTED-PRINTABLE', '', params, flags=re.IGNORECASE)
            if 'CHARSET=' not in clean_params.upper() and clean_params:
                clean_params += ';CHARSET=UTF-8'

            updated_lines.append(f"{full_prop}{clean_params}:{marathi_value}")
        else:
            updated_lines.append(line)

    with open(output_vcf, 'w', encoding='utf-8') as out:
        out.write('\n'.join(updated_lines) + '\n')

def convert_all_vcfs_in_folder():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    input_dir = os.path.join(base_dir, "Input_Vcf")
    output_dir = os.path.join(base_dir, "Output_Vcf")

    os.makedirs(input_dir, exist_ok=True)
    os.makedirs(output_dir, exist_ok=True)

    vcf_files = glob.glob(os.path.join(input_dir, "*.vcf")) + glob.glob(os.path.join(input_dir, "*.VCF"))

    if not vcf_files:
        print(f"'{input_dir}' या फोल्डरमध्ये कोणतीही .vcf फाईल सापडली नाही.")
        return

    for input_path in vcf_files:
        filename = os.path.basename(input_path)
        name_without_ext, _ = os.path.splitext(filename)
        clean_name = name_without_ext.strip()
        output_filename = f"{clean_name}_mr.vcf"
        output_path = os.path.join(output_dir, output_filename)

        try:
            process_single_vcf(input_path, output_path)
            if os.path.exists(output_path) and os.path.getsize(output_path) > 0:
                os.remove(input_path)
                print(f"यशस्वी: {filename} -> Output_Vcf/{output_filename} (आणि जुनी इनपुट फाईल डिलीट केली आहे)")
        except Exception as e:
            print(f"त्रुटी ({filename}): {e}")

if __name__ == "__main__":
    convert_all_vcfs_in_folder()
