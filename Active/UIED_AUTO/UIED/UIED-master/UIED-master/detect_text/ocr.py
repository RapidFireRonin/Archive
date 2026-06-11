import cv2
import pytesseract
import time

# Set the Tesseract executable path (update this path if needed)
pytesseract.pytesseract.tesseract_cmd = r"C:\Users\Garrett\Desktop\HIERARCHY\Projects\Essential Programs\tesseract\tesseract.exe"

def ocr_detection_tesseract(imgpath):
    start = time.perf_counter()
    # Read the image using OpenCV
    img = cv2.imread(imgpath)
    if img is None:
        raise FileNotFoundError(f"Image at path {imgpath} not found.")
    
    # Optionally, convert image to grayscale for improved OCR accuracy
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    
    # Perform OCR using Tesseract
    text = pytesseract.image_to_string(gray)
    
    elapsed = time.perf_counter() - start
    print(f"*** Tesseract OCR Time Taken: {elapsed:.3f}s ***")
    
    return text

# Alias to maintain compatibility with existing calls that reference google OCR
def ocr_detection_google(imgpath):
    return ocr_detection_tesseract(imgpath)

# Example usage:
if __name__ == '__main__':
    image_path = "path_to_your_image.jpg"  # Replace with your image path
    extracted_text = ocr_detection_google(image_path)
    print("Extracted Text:")
    print(extracted_text)
