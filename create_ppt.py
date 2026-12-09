import subprocess
import sys
import os

# Ensure python-pptx is installed in the current environment
try:
    import pptx
except ImportError:
    print("Installing python-pptx library...")
    subprocess.check_call([sys.executable, "-m", "pip", "install", "python-pptx"])
    import pptx

from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN

def generate_presentation():
    prs = Presentation()
    
    # Configure slide dimensions for widescreen (16:9) layout
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    
    # Custom color palette matching the Orion UI dark theme
    DARK_BG = RGBColor(11, 11, 12)      # Pure black/dark canvas background
    WHITE = RGBColor(255, 255, 255)      # Clean white display typography
    LIGHT_GRAY = RGBColor(163, 163, 163) # Muted subtitle text
    RED = RGBColor(231, 76, 60)          # Alert red for title accents
    
    slides_data = [
        {
            "type": "title",
            "title": "AUTOMATED POTHOLE MAPPER 🚗💨",
            "subtitle": "A Zero-Cost, AI-Powered Civic Tech Solution for Road Audits\nJOVAC Ideation Round // August 22, 2026",
        },
        {
            "type": "content",
            "title": "THE PROBLEM STATEMENT ⚠️",
            "points": [
                "Manual & Reactive Auditing: Road health inspections rely on complaints or expensive specialized survey vehicles.",
                "Lack of Continuous Scalability: Municipalities cannot survey thousands of road kilometers continuously due to recurring costs.",
                "Deduplication Issue: No standard spatial algorithm exists to group multiple reports of the same physical pothole, causing duplicate work."
            ]
        },
        {
            "type": "content",
            "title": "PROPOSED SOLUTION & PROJECT IDEA 💡",
            "points": [
                "AI + GPS Correlation: Processes ordinary drive video frames and maps them with standard GPX timeline coordinates.",
                "Fully Automated Pipeline: Drivers record their drive -> upload assets -> system extracts, matches, and logs potholes.",
                "India-Centric Visual Map: Centered map dashboard automatically plots unique, merged potholes on Classic and Satellite overlays."
            ]
        },
        {
            "type": "content",
            "title": "KEY SYSTEM CAPABILITIES 🛠️",
            "points": [
                "Video Frame Sampling: Samples every Nth frame (e.g. 10th frame) to balance computation and compute efficiency.",
                "Timestamp Correlation: Uses binary search matching to pair frames to the nearest GPX track coordinate points.",
                "DBSCAN Deduplication: Aggregates duplicate detections of the same pothole within 7-8 meters.",
                "Orion UI Dashboard: Renders mapped points, custom popups with confidence scores, and crop thumbnails."
            ]
        },
        {
            "type": "content",
            "title": "AI/ML ROLE & TECH STACK 🤖",
            "points": [
                "Object Detection: Custom-trained YOLOv8 (nano) model to identify potholes on road surfaces.",
                "Location Deduplication: DBSCAN clustering to merge close-proximity coordinates.",
                "Zero-Cost Tech Stack: YOLOv8, Scikit-Learn, FastAPI (Python), SQLite / SQLAlchemy.",
                "Video & Map Layers: OpenCV, gpxpy, Leaflet.js (Classic, Satellite, and Dark views)."
            ]
        },
        {
            "type": "content_with_image",
            "title": "WORKING PRODUCT PROTOTYPE 🚀",
            "points": [
                "Widescreen Interface: Fully operational local client server runs mapping services on standard map tiles.",
                "Custom Trained YOLO model: YOLOv8 model trained on custom dataset for 100 epochs, reaching 81% mAP50 accuracy.",
                "Geotagged Potholes: Live New Delhi telemetry coordinates mapped and verified with active circle markers."
            ],
            "image_path": "C:\\Users\\Sumit\\.gemini\\antigravity-ide\\brain\\f03ff826-ec89-4130-bfaa-5f4a8fd9cd7d\\pothole_map_markers_1787303391811.png"
        },
        {
            "type": "content",
            "title": "EXPECTED OUTCOMES & ROADMAP 📊",
            "points": [
                "Fully functioning interactive dashboard centered on India showing mapped pothole locations.",
                "Zero recurring costs: Google Colab GPU training, free hosting (Render/Vercel) and map layers (OSM).",
                "Future expansion: Pothole severity estimation and real-time live browser camera capture streaming."
            ]
        }
    ]
    
    # Helper to apply the solid dark background
    def apply_background(slide):
        background = slide.background
        fill = background.fill
        fill.solid()
        fill.fore_color.rgb = DARK_BG
        
    for info in slides_data:
        if info["type"] == "title":
            slide = prs.slides.add_slide(prs.slide_layouts[6]) # Blank layout
            apply_background(slide)
            
            # Central Title box
            box = slide.shapes.add_textbox(Inches(1.0), Inches(2.2), Inches(11.3), Inches(3.5))
            tf = box.text_frame
            tf.word_wrap = True
            
            p = tf.paragraphs[0]
            p.text = info["title"]
            p.font.name = 'Arial'
            p.font.size = Pt(46)
            p.font.bold = True
            p.font.color.rgb = WHITE
            p.alignment = PP_ALIGN.CENTER
            
            p2 = tf.add_paragraph()
            p2.text = "\n" + info["subtitle"]
            p2.font.name = 'Arial'
            p2.font.size = Pt(18)
            p2.font.color.rgb = LIGHT_GRAY
            p2.alignment = PP_ALIGN.CENTER
            
        elif info["type"] == "content_with_image":
            slide = prs.slides.add_slide(prs.slide_layouts[6]) # Blank layout
            apply_background(slide)
            
            # Slide Title
            title_box = slide.shapes.add_textbox(Inches(1.0), Inches(0.8), Inches(11.3), Inches(1.0))
            tf_title = title_box.text_frame
            tf_title.word_wrap = True
            p_title = tf_title.paragraphs[0]
            p_title.text = info["title"]
            p_title.font.name = 'Arial'
            p_title.font.size = Pt(30)
            p_title.font.bold = True
            p_title.font.color.rgb = RED
            
            # Slide Bullet Points (Left Column)
            content_box = slide.shapes.add_textbox(Inches(0.8), Inches(2.0), Inches(5.8), Inches(4.5))
            tf_content = content_box.text_frame
            tf_content.word_wrap = True
            
            for i, point in enumerate(info["points"]):
                p_content = tf_content.add_paragraph() if i > 0 else tf_content.paragraphs[0]
                p_content.text = "•  " + point
                p_content.font.name = 'Arial'
                p_content.font.size = Pt(18)
                p_content.font.color.rgb = WHITE
                p_content.space_after = Pt(22)
                
            # Add Image (Right Column)
            if os.path.exists(info["image_path"]):
                slide.shapes.add_picture(
                    info["image_path"],
                    Inches(6.8),
                    Inches(2.0),
                    width=Inches(5.8),
                    height=Inches(4.2)
                )
            else:
                print(f"Warning: Image file not found: {info['image_path']}")
                
        else:
            slide = prs.slides.add_slide(prs.slide_layouts[6]) # Blank layout
            apply_background(slide)
            
            # Slide Title
            title_box = slide.shapes.add_textbox(Inches(1.0), Inches(0.8), Inches(11.3), Inches(1.0))
            tf_title = title_box.text_frame
            tf_title.word_wrap = True
            p_title = tf_title.paragraphs[0]
            p_title.text = info["title"]
            p_title.font.name = 'Arial'
            p_title.font.size = Pt(30)
            p_title.font.bold = True
            p_title.font.color.rgb = RED
            
            # Slide Bullet Points
            content_box = slide.shapes.add_textbox(Inches(1.0), Inches(2.2), Inches(11.3), Inches(4.5))
            tf_content = content_box.text_frame
            tf_content.word_wrap = True
            
            for i, point in enumerate(info["points"]):
                p_content = tf_content.add_paragraph() if i > 0 else tf_content.paragraphs[0]
                p_content.text = "•  " + point
                p_content.font.name = 'Arial'
                p_content.font.size = Pt(20)
                p_content.font.color.rgb = WHITE
                p_content.space_after = Pt(24)
                
    output_path = "Automated_Pothole_Mapper_Ideation.pptx"
    prs.save(output_path)
    print(f"Presentation saved to: {os.path.abspath(output_path)}")

if __name__ == "__main__":
    generate_presentation()
