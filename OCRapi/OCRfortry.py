import cv2

from rapidocr_paddle import RapidOCR
# import paddle
#
# print(paddle.utils.run_check())
# 注意这里的参数
import time
engine = RapidOCR(det_use_cuda=True, cls_use_cuda=True, rec_use_cuda=True)

image_path = '/home/database/Milvus_DB/ocr_pic/picture_try.jpeg'
time1 = time.time()
img = cv2.imread(image_path)
if img is None:
    print("Failed to load image")
else:
    img = cv2.cvtColor(img, cv2.COLOR_RGB2BGR)

result, elapse_list = engine(image_path)
time2 = time.time()
time3 = time2 - time1
print(time3)
print(result)