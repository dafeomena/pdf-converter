from flask import Flask, render_template, request, send_from_directory
import os

from PIL import Image
from pdf2docx import Converter
from pdf2image import convert_from_path
from docx import Document
from reportlab.pdfgen import canvas

app = Flask(__name__)

UPLOAD_FOLDER = "uploads"
OUTPUT_FOLDER = "outputs"
MAX_FILE_SIZE = 5 * 1024 * 1024  # 5MB

# Allowed extensions per conversion type
ALLOWED_EXTENSIONS = {
    "img_to_pdf": ["jpg", "jpeg", "png"],
    "pdf_to_word": ["pdf"],
    "pdf_to_img": ["pdf"],
    "word_to_pdf": ["docx"]
}

os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(OUTPUT_FOLDER, exist_ok=True)

# Helper function to check allowed file type
def allowed_file(filename, conversion):
    ext = filename.rsplit(".", 1)[-1].lower()
    return ext in ALLOWED_EXTENSIONS.get(conversion, [])

@app.route("/", methods=["GET", "POST"])
def index():
    result = None
    error = None

    if request.method == "POST":
        file = request.files.get("file")
        convert_to = request.form.get("convert_to")

        if not file:
            error = "No file uploaded."
            return render_template("index.html", error=error)

        filename = file.filename

        # Validate file type
        if not allowed_file(filename, convert_to):
            error = "Invalid file type for the selected conversion."
            return render_template("index.html", error=error)

        # Validate file size
        file.seek(0, os.SEEK_END)
        file_size = file.tell()
        file.seek(0)
        if file_size > MAX_FILE_SIZE:
            error = "File too large. Maximum size is 5MB."
            return render_template("index.html", error=error)

        input_path = os.path.join(UPLOAD_FOLDER, filename)
        file.save(input_path)

        try:
            # 1️⃣ Image → PDF
            if convert_to == "img_to_pdf":
                image = Image.open(input_path)
                output_path = os.path.join(OUTPUT_FOLDER, "converted.pdf")
                image.convert("RGB").save(output_path)

            # 2️⃣ PDF → Word
            elif convert_to == "pdf_to_word":
                output_path = os.path.join(OUTPUT_FOLDER, "converted.docx")
                cv = Converter(input_path)
                cv.convert(output_path)
                cv.close()

            # 3️⃣ PDF → Image
            elif convert_to == "pdf_to_img":
                images = convert_from_path(input_path)
                output_path = os.path.join(OUTPUT_FOLDER, "converted.png")
                images[0].save(output_path, "PNG")

            # 4️⃣ Word → PDF
            elif convert_to == "word_to_pdf":
                doc = Document(input_path)
                output_path = os.path.join(OUTPUT_FOLDER, "converted.pdf")

                c = canvas.Canvas(output_path)
                y = 800

                for para in doc.paragraphs:
                    c.drawString(40, y, para.text)
                    y -= 20
                    if y < 40:
                        c.showPage()
                        y = 800

                c.save()
            else:
                error = "Invalid conversion type."
                return render_template("index.html", error=error)

            result = f"/download/{os.path.basename(output_path)}"

        except Exception as e:
            error = f"Conversion failed: {str(e)}"

    return render_template("index.html", result=result, error=error)

@app.route("/download/<filename>")
def download_file(filename):
    return send_from_directory(OUTPUT_FOLDER, filename, as_attachment=True)

if __name__ == "__main__":
    app.run(debug=True)
