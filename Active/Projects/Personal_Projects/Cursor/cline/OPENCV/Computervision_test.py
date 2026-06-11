# Step 1: Mount Google Drive to Access Files
from google.colab import drive
import os

# Mount Google Drive
drive.mount('/content/drive')

# Create directories for upload and results
upload_folder = '/content/drive/MyDrive/Real-ESRGAN/upload'
result_folder = '/content/drive/MyDrive/Real-ESRGAN/results'

# Ensure directories are clean before use
if os.path.isdir(upload_folder):
    !rm -rf /content/drive/MyDrive/Real-ESRGAN/upload
if os.path.isdir(result_folder):
    !rm -rf /content/drive/MyDrive/Real-ESRGAN/results

# Create new directories
os.makedirs(upload_folder)
os.makedirs(result_folder)

# Step 2: Check files in the Drive (upload the image via Google Drive first)
print("Files in Google Drive upload folder:")
!ls /content/drive/MyDrive/Real-ESRGAN/upload

# Step 3: Run Real-ESRGAN for Image Enhancement
# Adjust these parameters as needed: model, outscale, face_enhancement, etc.
input_image_path = '/content/drive/MyDrive/Real-ESRGAN/upload/your_image.jpeg'  # Modify this to your uploaded image
output_image_path = '/content/drive/MyDrive/Real-ESRGAN/results/enhanced_image.png'

# We upsample the image with the scale factor X3.5
!python inference_realesrgan.py -n RealESRGAN_x4plus -i {input_image_path} -o {output_image_path} --outscale 3.5 --face_enhance

# Step 4: Display Results
import cv2
import matplotlib.pyplot as plt

def display(img1, img2):
    fig = plt.figure(figsize=(25, 10))
    ax1 = fig.add_subplot(1, 2, 1)
    plt.title('Input image', fontsize=16)
    ax1.axis('off')
    ax2 = fig.add_subplot(1, 2, 2)
    plt.title('Real-ESRGAN output', fontsize=16)
    ax2.axis('off')
    ax1.imshow(img1)
    ax2.imshow(img2)

def imread(img_path):
    img = cv2.imread(img_path)
    img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
    return img

# Read input and output images
img_input = imread(input_image_path)
img_output = imread(output_image_path)

# Display images side by side
display(img_input, img_output)

# Step 5: Zip and Download Results from Google Drive
zip_filename = '/content/drive/MyDrive/Real-ESRGAN/Real-ESRGAN_result.zip'
if os.path.exists(zip_filename):
    os.remove(zip_filename)

# Create a zip file for the results
!zip -r -j {zip_filename} /content/drive/MyDrive/Real-ESRGAN/results/*

# Download the zip file
from google.colab import files
files.download(zip_filename)
