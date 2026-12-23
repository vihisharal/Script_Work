import os
import json
import glob
from json_repair import repair_json

def extract_objects(data):
    """JSON डेटा (list किंवा dict) मधून वैयक्तिक JSON objects वेगळे काढते."""
    objects = []
    if isinstance(data, dict):
        objects.append(data)
    elif isinstance(data, list):
        for item in data:
            objects.extend(extract_objects(item))
    return objects

def merge_and_repair_json(input_folder=".", output_filename="all_merge_valid.json"):
    unique_objects = []
    seen_hashes = set()  # डुप्लिकेट तपासण्यासाठी
    
    # फोल्डरमधील सर्व .json फाईल्स शोधा
    json_files = glob.glob(os.path.join(input_folder, "*.json"))
    
    print(f"एकूण {len(json_files)} JSON फाईल्स सापडल्या आहेत. प्रोसेसिंग सुरू होत आहे...\n")
    
    for file_path in json_files:
        # आउटपुट फाईल आणि स्क्रिप्ट स्वतः वगळा
        if os.path.basename(file_path) == output_filename:
            continue
            
        print(f"तपासत आहे: {os.path.basename(file_path)}")
        try:
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                raw_content = f.read().strip()
                
            if not raw_content:
                print(f"  -> रिकामी फाईल वगळली: {os.path.basename(file_path)}")
                continue

            # १. JSON दुरुस्त (Repair) आणि Validate करणे
            repaired_data = repair_json(raw_content, return_objects=True)
            
            # २. JSON objects ओळखणे आणि वेगळे करणे
            extracted = extract_objects(repaired_data)
            
            # ३. डुप्लिकेट्स (Repeats) काढून टाकणे
            added_count = 0
            for obj in extracted:
                # ऑब्जेक्टमधील keys क्रमवारीत लावून स्ट्रिंग बनवणे जेणेकरून अचूक तुलना होईल
                canonical_str = json.dumps(obj, sort_keys=True, ensure_ascii=False)
                
                if canonical_str not in seen_hashes:
                    seen_hashes.add(canonical_str)
                    unique_objects.append(obj)
                    added_count += 1
                    
            print(f"  -> यशस्वीरित्या प्रक्रिया पूर्ण ({added_count} नवीन युनिक ऑब्जेक्ट्स जोडले)")
            
        except Exception as e:
            print(f"  -> त्रुटी (Error) {os.path.basename(file_path)} मध्ये: {e}")

    # ४. नवीन व्हॅलिड JSON फाईल तयार करणे
    output_path = os.path.join(input_folder, output_filename)
    with open(output_path, 'w', encoding='utf-8') as out_f:
        json.dump(unique_objects, out_f, indent=4, ensure_ascii=False)
        
    print(f"\n✅ काम पूर्ण झाले! एकूण {len(unique_objects)} युनिक JSON objects '{output_filename}' मध्ये सेव्ह केले आहेत.")

if __name__ == "__main__":
    # सध्याच्या फोल्डरमधील सर्व फाईल्स एकत्र करण्यासाठी:
    merge_and_repair_json(input_folder="json_repair_marge", output_filename="json_repair_marge/output/all_merge_valid.json")
