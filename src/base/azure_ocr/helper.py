import cv2


def compress_image(img, max_size=2 * 1024 * 1024):
    """
    Compress the image to ensure it is less than max_size bytes.
    """
    img_size = img.nbytes
    if img_size > max_size:  # 2MB in bytes
        height, width = img.shape[:2]
        scale_factor = (max_size / img_size) ** 0.5
        new_width = int(width * scale_factor)
        new_height = int(height * scale_factor)
        img = cv2.resize(img, (new_width, new_height))

    return img
