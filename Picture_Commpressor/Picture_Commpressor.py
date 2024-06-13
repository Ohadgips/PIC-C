from PIL import Image
import json,os
from pathlib import Path
import sys
import numpy as np
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QPixmap,QImage,QMovie
from PyQt5.QtWidgets import QMainWindow,QApplication,QPushButton, QWidget,QFrame\
    ,QLabel,QFileDialog,QSizePolicy
from PyQt5.uic import loadUi
from app_ui import Ui_PicCompressor
from itertools import groupby
import time,threading

global ui,old_img,path,name,new_img,decompress_image_name
class Main(QMainWindow):
    global ui,path,name,new_img,decompress_image_name
    def __init__(self):
        super(Main,self).__init__()

        self.ui = Ui_PicCompressor()
        self.ui.setupUi(self) 
        compress_button = self.findChild(QPushButton,"compress")
        compress_button.setEnabled(False)
        save_button = self.findChild(QPushButton,"save_button")
        save_button.setEnabled(False)
        full_original = self.findChild(QPushButton,"full_original")
        full_original.setEnabled(False)
        full_new = self.findChild(QPushButton,"full_new")
        full_new.setEnabled(False)

    def snr_update(self,old_path,new_path):
        snr = round(calculate_snr(old_path,new_path),2)
        name_label = self.findChild(QLabel,"snr_label")
        name_label.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        name_label.setText("SNR: "+str(snr)+ " dB")
        name_label.adjustSize() 


    def active_loading(self):
        loading_label = self.findChild(QLabel,"loading_label")
        loading_label.setVisible(True)
        gif_path = os.getcwd()
        gif = QMovie(gif_path+ '\loading.gif')
        loading_label.setMovie(gif)
        gif.start()
        loading_label.setAlignment(Qt.AlignCenter)
        return loading_label
    
    def on_compress_toggled(self):
        loading = self.active_loading()
        t1 = threading.Thread(target = self.start_compress)
        t1.start()

    def start_compress(self):
        global new_img,decompress_image_name
        print(name.split("."))
        new_path = path.replace(name,"")
        output_compressed_path = str(new_path)+str("".join(name.split(".")[0:-1]))+"_compressed.json"

        compress_image(path, output_compressed_path)
        output_decompressed_path = str(new_path)+str("".join(name.split(".")[0:-1]))+"_decompressed.jpg"
        decompress_image_name = str("".join(name.split(".")[0:-1]))+"_decompressed.jpg"
        decompress_image(output_compressed_path, output_decompressed_path)
        
        new_img.save(output_decompressed_path)
        set_size_and_name(self,output_decompressed_path,name,"final_size")
        os.remove(output_decompressed_path)
        
        image_data = new_img.tobytes("raw", "RGBA")
        q_image = QImage(image_data, new_img.width, new_img.height, QImage.Format_RGBA8888)
        display_pic(self,q_image,"new_pic")
        self.snr_update(old_img,new_img)
        loading_label = self.findChild(QLabel,"loading_label")
        loading_label.setVisible(False)
        self.active_save()
        full_button = self.findChild(QPushButton,"full_new")
        full_button.setEnabled(True)


    def open_file_dialog(self):
        global path,name,old_img
        print("open_file_dialog")
        dialog = QFileDialog()
        path, ok = dialog.getOpenFileName(self,"Select A Photo", r'C:/Users/USER/Downloads/',filter= "Images (*.png *.xpm *.jpg *.jpeg);;All Files(*)")
                    
        print(path)
        old_img = Image.open(path)
        name = path.split("/")[len(path.split("/"))-1]
        set_size_and_name(self,path,name,"start_size")
        display_pic(self,path,"original_pic")
        self.active_compress()
        # enable full for original and disable new because pic changed
        full_button = self.findChild(QPushButton,"full_original")
        full_button.setEnabled(True)
        full_button = self.findChild(QPushButton,"full_new")
        full_button.setEnabled(False)

    def get_folder_place(self):
        global new_img
        dialog = QFileDialog()
        save_path = dialog.getExistingDirectory(self,"Select Folder To Save Image")
        print(str(save_path)+"/"+decompress_image_name)
        new_img.save(str(save_path)+"/"+decompress_image_name)

    def on_open_button_toggled(self):
        self.open_file_dialog()    

    def active_compress(self):
        print(path)
        compress_button = self.findChild(QPushButton,"compress")
        if path != None:
           compress_button.setEnabled(True)
    
    def active_save(self):
        print(path)
        save_button = self.findChild(QPushButton,"save_button")
        save_button.setEnabled(True)

    
    def on_full_original_toggled(self):
        t1 = threading.Thread(old_img.show())
        t1.start()
    
    def on_full_new_toggled(self):
        t1 = threading.Thread(new_img.show())
        t1.start()
    
    def on_save_button_toggled(self):
        self.get_folder_place()
    

    


def set_size_and_name(window,path,name,label):
    stats = os.stat(path)
    size = round(stats.st_size / (1024 * 1024),2)
    size_label = window.findChild(QLabel,label)
    size_label.setText("Size: "+str(size)+" MB")   
    name_label = window.findChild(QLabel,"file_name")
    name_label.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
    name_label.setText(name)
    name_label.adjustSize() 

def display_pic(window,path,label):
    print(label)
    if type(path) != QImage:
        print("path")
        img = QPixmap(path)
    else:
        img = QPixmap.fromImage(path)
        print("img")
    label = window.findChild(QLabel,label)
    label.setPixmap(img)
    label.setAlignment(Qt.AlignCenter)

####################################################################################### Function #####################################################################

global result

def rle_compress(data):
    t1 = time.time()
    compressed_data = []

    count = 1
    for i in range(1, len(data)):
        if data[i] == data[i - 1]:
            count += 1
        else:
            compressed_data.extend([data[i - 1], count])
            count = 1

    compressed_data.extend([data[-1], count])

    t2 = time.time()
    print("the time: " + str(t2-t1))
    
    return compressed_data

def compress_thread(args):
    global result
    data = rle_compress(args)
    result.append(data)


def compress_image(input_path, output_path):
    global result
    result = []
    # Open the image
    img = Image.open(input_path)
    pixels = list(img.getdata())

    # RGB pic
    if img.mode == "RGB":
        red, green, blue = zip(*pixels)
        t1 = threading.Thread(compress_thread(red))
        t2 = threading.Thread(compress_thread(green))
        t3 = threading.Thread(compress_thread(blue))
        t1.start()
        t2.start()
        t3.start()
        
        t1.join()
        t2.join()
        t3.join()

        compressed_red = result[0]
        compressed_green = result[1]
        compressed_blue = result[2]
        result = []
        compressed_data = {
            "mode": "RGB",
            "width": img.width,
            "height": img.height,
            "red": compressed_red,
            "green": compressed_green,
            "blue": compressed_blue,
        }
    else:
        # Grayscale image
        compressed_data = {
            "mode": "L",
            "width": img.width,
            "height": img.height,
            "data": rle_compress(pixels),
        }

    # Convert to JSON-formatted string
    compressed_data_str = json.dumps(compressed_data)

    # Save the compressed data
    with open(output_path, "w") as file:
        file.write(compressed_data_str)



def rle_decompress(compressed_data):
    decompressed_data = []

    for i in range(0, len(compressed_data), 2):
        pixel_value = compressed_data[i]
        count = compressed_data[i + 1]
        decompressed_data.extend([pixel_value] * count)

    return decompressed_data

def decompress_image(input_path, output_path):
    global result,new_img
    result = []
    with open(input_path, "rb") as file:
        compressed_data_str = file.read().decode("utf-8")

    compressed_data = json.loads(compressed_data_str)
    if compressed_data["mode"] == "RGB":
        decompressed_red = rle_decompress(compressed_data["red"])
        decompressed_green = rle_decompress(compressed_data["green"])
        decompressed_blue = rle_decompress(compressed_data["blue"])

        decompressed_data = list(zip(decompressed_red, decompressed_green, decompressed_blue))
    else:
        # Grayscale image
        decompressed_data = rle_decompress(compressed_data["data"])

    # Reconstruct the image
    decompressed_img = Image.new(compressed_data["mode"], (compressed_data["width"], compressed_data["height"]))
    decompressed_img.putdata(decompressed_data)
    #decompressed_img.save(output_path)
    os.remove(input_path)
    new_img = decompressed_img


def calculate_snr(original_image, decompressed_image):
    compress_array = np.array(original_image)
    decompress_array = np.array(decompressed_image)
    energy_s = np.sum(compress_array.astype(np.float64) ** 2)
    energy_n = np.sum((compress_array.astype(np.float64) - decompress_array.astype(np.float64)) ** 2)
    print(energy_s,energy_n)

    if energy_n == 0:
        return float(0)
    else:
        snr_value = 10 * np.log10(energy_s / energy_n)
        return snr_value


if __name__ == "__main__":
    app = QApplication(sys.argv)
    uiwindow = Main()
    uiwindow.show()
    sys.exit(app.exec_())




    
