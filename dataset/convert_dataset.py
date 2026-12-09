import os
import xml.etree.ElementTree as ET
import random
import shutil

# Paths configuration
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATASET_DIR = os.path.join(BASE_DIR, 'dataset')
IMAGES_DIR = os.path.join(DATASET_DIR, 'images')
ANNOTATIONS_DIR = os.path.join(DATASET_DIR, 'annotations')

SPLIT_DIR = os.path.join(BASE_DIR, 'split')
TRAIN_IMAGES_DIR = os.path.join(SPLIT_DIR, 'images', 'train')
VAL_IMAGES_DIR = os.path.join(SPLIT_DIR, 'images', 'val')
TRAIN_LABELS_DIR = os.path.join(SPLIT_DIR, 'labels', 'train')
VAL_LABELS_DIR = os.path.join(SPLIT_DIR, 'labels', 'val')

# Ensure directories exist
for d in [TRAIN_IMAGES_DIR, VAL_IMAGES_DIR, TRAIN_LABELS_DIR, VAL_LABELS_DIR]:
    os.makedirs(d, exist_ok=True)

def convert_coordinates(size, box):
    dw = 1.0 / size[0]
    dh = 1.0 / size[1]
    x_center = (box[0] + box[1]) / 2.0
    y_center = (box[2] + box[3]) / 2.0
    w = box[1] - box[0]
    h = box[3] - box[2]
    return (x_center * dw, y_center * dh, w * dw, h * dh)

def parse_voc_xml(xml_path):
    tree = ET.parse(xml_path)
    root = tree.getroot()
    
    size = root.find('size')
    width = int(size.find('width').text)
    height = int(size.find('height').text)
    
    yolo_boxes = []
    
    for obj in root.findall('object'):
        name = obj.find('name').text
        if name != 'pothole':
            continue
        
        bndbox = obj.find('bndbox')
        xmin = float(bndbox.find('xmin').text)
        xmax = float(bndbox.find('xmax').text)
        ymin = float(bndbox.find('ymin').text)
        ymax = float(bndbox.find('ymax').text)
        
        # YOLO box
        box = (xmin, xmax, ymin, ymax)
        yolo_box = convert_coordinates((width, height), box)
        
        # Class index 0 for pothole
        yolo_boxes.append(f"0 {' '.join([f'{val:.6f}' for val in yolo_box])}")
        
    return yolo_boxes

def process_dataset():
    print("Starting dataset conversion and split...")
    
    # Get all annotation files
    xml_files = [f for f in os.listdir(ANNOTATIONS_DIR) if f.endswith('.xml')]
    print(f"Found {len(xml_files)} annotation XML files.")
    
    dataset_records = []
    
    for xml_file in xml_files:
        basename = os.path.splitext(xml_file)[0]
        image_file = f"{basename}.png"
        
        xml_path = os.path.join(ANNOTATIONS_DIR, xml_file)
        image_path = os.path.join(IMAGES_DIR, image_file)
        
        if not os.path.exists(image_path):
            print(f"Warning: Image file not found for annotation: {image_file}")
            continue
            
        dataset_records.append({
            'basename': basename,
            'xml_path': xml_path,
            'image_path': image_path
        })
        
    # Shuffle and split 80% train, 20% val
    random.seed(42)
    random.shuffle(dataset_records)
    
    split_index = int(len(dataset_records) * 0.8)
    train_records = dataset_records[:split_index]
    val_records = dataset_records[split_index:]
    
    print(f"Splitting dataset: {len(train_records)} train, {len(val_records)} validation.")
    
    def save_records(records, dest_img_dir, dest_lbl_dir):
        for rec in records:
            # Parse XML and convert to YOLO format
            yolo_labels = parse_voc_xml(rec['xml_path'])
            
            # Copy image
            shutil.copy(rec['image_path'], os.path.join(dest_img_dir, f"{rec['basename']}.png"))
            
            # Write labels text file
            label_file_path = os.path.join(dest_lbl_dir, f"{rec['basename']}.txt")
            with open(label_file_path, 'w') as f:
                f.write('\n'.join(yolo_labels))
                
    save_records(train_records, TRAIN_IMAGES_DIR, TRAIN_LABELS_DIR)
    save_records(val_records, VAL_IMAGES_DIR, VAL_LABELS_DIR)
    
    # Write data.yaml
    data_yaml_path = os.path.join(SPLIT_DIR, 'data.yaml')
    yaml_content = f"""path: {os.path.abspath(SPLIT_DIR)}
train: images/train
val: images/val

nc: 1
names:
  0: pothole
"""
    with open(data_yaml_path, 'w') as f:
        f.write(yaml_content)
        
    print(f"Dataset successfully converted and saved to {SPLIT_DIR}")
    print(f"YAML configuration written to {data_yaml_path}")

if __name__ == '__main__':
    process_dataset()
