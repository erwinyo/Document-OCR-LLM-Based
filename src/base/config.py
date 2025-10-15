# Builtin package
import os
import sys
from datetime import datetime

# Third-party package
import psycopg2
from loguru import logger
from dotenv import load_dotenv

# Local package


load_dotenv()

LIST_OF_DOCUMENT_TYPES = ["ktp", "kk", "birth_certificate"]

DOCUMENT_TITLE_CONFIG = {
    "ktp": ["KARTU TANDA PENDUDUK"],
    "kk": ["KARTU KELUARGA", "FAMILY CARD"],
    "birth_certificate": [
        "KUTIPAN AKTA KELAHIRAN",
        "SURAT TANDA KELAHIRAN",
        "CERTIFICATE OF LIVE BIRTH",
        "BIRTH CERTIFICATE",
        "SURAT KENAL LAHIR",
    ],
}

DOCUMENT_DIGIT_CONFIG = {"nik": 16, "family_card_number": 16}


AZURE_CLEAR_THRESHOLD = {
    "ktp": 6,
    "kk": 10,
    "diploma": 8,
    "birth_certificate": 8,
    "form_021": 12,
    "tata_tertib": 4,
    "pasphoto": 0,
    "nisn": 1,
    "passport": 6,
    "kitas_kitap": 10,
}

ALPHABET_TO_NUMERIC_DICT = {
    "O": "0",
    "o": "0",
    "I": "1",
    "i": "1",
    "l": "1",
    "T": "1",
    "Z": "2",
    "z": "2",
    "S": "5",
    "s": "5",
    "B": "8",
    "b": "6",
}

# ------------------------------- [LOGGER] -------------------------------
LEVEL = os.getenv("LOGGER_LEVEL")

logger.remove()
logger.add(
    f"logs/{LEVEL}_{datetime.now().strftime('%Y-%m-%d_%H-%M-%S')}.log",
    format="<yellow>[{time:YYYY-MM-DD HH:mm:ss:SSSS}]</yellow> [<level><b>{level}</b></level>] [<b>{file.path}:{line}</b>] [<b>{function}</b>] <level>{message}</level>",
    level=LEVEL,
)
logger.add(
    sys.stdout,
    format="<yellow>[{time:YYYY-MM-DD HH:mm:ss:SSSS}]</yellow> [<level><b>{level}</b></level>] [<b>{file.path}:{line}</b>] [<b>{function}</b>] <level>{message}</level>",
    level=LEVEL,
)

# ------------------------------- [APP] -------------------------------
# KTP Verification Config
ktp_verification_user_config = {
    "whole_ktp_threshold": 0.4,
    "part_ktp_threshold": {
        "province": 0.4,
        "nik": 0.4,
        "data": 0.4,
        "signature": 0.4,
    },
}


document_verification_vision_llm_user_config = {
    "categorize_diploma_prompts": (
        "Given an image of diploma certificate.\n"
        "Categorize the document into one of these education programs categories:\n"
        "1) 'REGULAR': This category is for Indonesia regular education programs such as 'Sekolah Dasar', 'Madrasah', 'Sekolah Menengah Pertama', 'Sekolah Menengah Atas', 'Sekolah Menengah Kejuruan'. Usually the keywords or the level of the education is stated boldly in the middle like title. Usually this document doesn't have word about equalization (penyetaraan)"
        "2) 'DIPLOMA': This category is for Indonesia diploma education programs where usually there is stated keywords like 'Diploma 1 (D1)', 'Diploma 2 (D2)', 'Diploma 3 (D3)', 'Diploma 4 (D$)', 'Strata 1 (S1)', 'Strata 2 (S2)', 'Ahli Madya', or 'Vokasi'\n"
        "3) 'PAKET': This category is for Indonesia packeted education programs where usually there is stated keywords like 'Paket A', 'Paket B', 'Paket C'. If the document contains word 'PAKET' then it is surely categorized as 'PAKET'\n"
        "4) 'PENYETARAAN': This category is for Indonesia penyetaraan education programs where usually there is stated keywords like 'Penyetaraan Sekolah International', 'penyetaraan', 'setara', 'kesetaraan'. The level of education (e.g. sekolah menengah atas) may follow after the word 'penyetaraan', 'setara', 'kesetaraan' but it means that it is penyetaraan (equalization) diploma of that level not the regular diploma. 'REGULAR' diploma doesn't have 'equalization' in its wording. This diploma usually issued by international school\n"
        "5) 'IB': This category is for International Baccalaureate education programs where it is a diploma issued by International Baccalaureate.\n"
        "6) 'OTHERS': This category is document that is not a diploma docucment or a diploma document that is not one of the class of the other 5 above.\n"
        "Categorize the document based on the title, content, and the keywords. Just return what is on the list.\n"
        "For example, if the document is a diploma certificate for Sekolah Menengah Atas, it means it is a regular diploma, then just return REGULAR as the output, without any explanation or thinking process.\n"
    ),
    "orientation_prompts": {
        "ktp": (
            "You will be given an image of Indonesian document. For example Indonesian ID Card, Family Card, and any other personal document.\n"
            "The given photo might not have the correct orientation. The photo given can be rotated 90, 180, or 270 degrees clockwise.\n"
            "Identify the current rotation of this document image. Is it:\n"
            "A) Correctly oriented (0° rotation)\n"
            "B) Rotated 90° clockwise\n"
            "C) Rotated 180°\n"
            "D) Rotated 270° clockwise or 90 degrees counter clockwise\n"
            "Your task is to determine the orientation of the given photo.\n"
            "For example, Return 90, if the given photo seems rotated 90 degrees clockwise or you need to tilt your head to the right or the title of the document is on the right side and the face photo and the signature is on the bottom side of the image, you should return 90.\n"
            "For example, Return 180, if the given photo seems rotated 180 degrees you should return 180.\n"
            "For example, Return 270, if the given photo seems rotated 90 degrees counter clockwise (270 clockwise) or you need to tilt your head to the left or the title of the document is on the left side and the face photo and the signature is on the top side of the image, you should return 270.\n"
            "Return 0 if the orientation is already correct.\n"
            "Please only return the value of the degree, you may only return 0, 90, 180, or 270, no other information needed."
        ),
        "kk": (
            "You will be given an image of Indonesian Family Card (KK).\n"
            "The given photo might not have the correct orientation. The photo given can be rotated 90, 180, or 270 degrees clockwise.\n"
            "Identify the current rotation of this document image. Is it:\n"
            "A) Correctly oriented (0° rotation)\n"
            "B) Rotated 90° clockwise\n"
            "C) Rotated 180°\n"
            "D) Rotated 270° clockwise or 90 degrees counter clockwise\n"
            "Your task is to determine the orientation of the given photo.\n"
            "For example, Return 0, if the image is already in the correct orientation which usually means that the title Kartu Keluarga and garuda bird logo is on the top side and there is signature on the bottom of the document and all of the text is readable.\n"
            "For example, Return 90, if the given photo seems rotated 90° clockwise or you need to tilt your head to the right which usually means that the title Kartu Keluarga and garuda bird logo is on the right side and there is signature on the left side of the document.\n"
            "For example, Return 180, if the given photo seems upside down which usually means that the title Kartu Keluarga and the garuda bird logo is on the bottom side and there is signature on the top of the document.\n"
            "For example, Return 270, if the given photo seems rotated 90 degrees counter clockwise (270 clockwise) or you need to tilt your head to the left which usually means that the title Kartu Keluarga and garuda bird logo is on the left side and there is signature on the right side of the document.\n"
            "Return 0 if the orientation is already correct.\n"
            "Please only return the value of the degree, you may only return 0, 90, 180, or 270, no other information needed."
        ),
        "birth_certificate": (
            "You will be given an image of Indonesian Birth Certificate.\n"
            "The given photo might not have the correct orientation. The photo given can be rotated 90, 180, or 270 degrees clockwise.\n"
            "Identify the current rotation of this document image. Is it:\n"
            "A) Correctly oriented (0° rotation)\n"
            "B) Rotated 90° clockwise\n"
            "C) Rotated 180°\n"
            "D) Rotated 270° clockwise or 90 degrees counter clockwise\n"
            "Your task is to determine the orientation of the given photo.\n"
            "For example, Return 0, if the image is already in the correct orientation which usually means that the title of the document is on the top side, the garuda bird logo on the top side (or possibly as a watermark) and signature or qr located on the bottom right of the document and all of the text is readable.\n"
            "For example, Return 90, if the given photo seems rotated 90° clockwise or you need to tilt your head to the right which usually means that the title of the document is on the right side, the garuda bird logo (or possibly as a watermark) on the right side and signature or qr located on the left side of the document.\n"
            "For example, Return 180, if the given photo seems upside down which usually means that the title of the document is on the bottom, the garuda bird logo (or possibly as a watermark)  is on the bottom, and signature or qr located on the top side of the document.\n"
            "For example, Return 270, if the given photo seems rotated 90 degrees counter clockwise (270 clockwise) or you need to tilt your head to the left which usually means that the title of the document is on the left side, the garuda bird logo on the left side (or possibly as a watermark) and signature or qr located on the right side of the document.\n"
            "Return 0 if the orientation is already correct.\n"
            "Please only return the value of the degree, you may only return 0, 90, 180, or 270, no other information needed."
        ),
    },
    "ocr_prompts": {
        "ktp": (
            "You will be given an image of Indonesian ID Card.\n"
            "Your task is to do OCR and convert it into a structured JSON dictionary.\n"
            "Please ignore any text below the face photo.\n"
            "Please output the content in a form of this dictionary:\n"
            '"nik":\n'
            '"name":\n'
            '"place_of_birth":\n'
            '"date_of_birth":\n'
            '"gender":\n'
            '"blood_type":\n'
            '"address":\n'
            '"rt": Rukun Tetangga which translates to Neighborhood Association in English, the value is a 3 digit number for example 007.\n'
            '"rw": Rukun Warga which translates to Community Association in English, the value is a 3 digit number for example 008.\n'
            '"sub_district":\n'
            '"district":\n'
            '"religion":\n'
            '"marital_status":\n'
            '"occupation":\n'
            '"citizenship":\n'
            '"valid_until":\n'
            '"signature": There is a signature on the ID Card (KTP) which is usually on the right side under the face photo. If a signature is detected, please return True, otherwise return False. The signature is not a text, it is a handwritten signature.\n'
            '"color": please determine whether the given ID Card (KTP) image is a colored scan or a black and white scan. If it is a colored scan, please return "colored", otherwise return "black and white".\n'
            '"document_context": You need to determine the context of the image. First you need to be strict that the image given is a formal photo of the document, means the main image is just the document, no any noisy and informal image for example there is human hands or fingers holding the document or there is a big (non white scanned) background in the image. Return False if it is not a formal photo of the document means the document is small and there is a noise and huge background (white scanned paper background is acceptable, small thin background is also acceptable, otherwise return False). Next, if it is a normal photo, based on the contents of this document, determine the overall context what the document is about. Consider the title, the content, and anything else that helps. Return boolean value True or False if the document indicated is ID Card for Indonesian Citizen.\n'
            "\n"
            "If there is a column that has no value, please return null value not 'null' string.\n"
            "If the value of the attribute is quite long, it can take up to two lines or even more, even though the second line seems has no label or attribute in the document, it is belongs to the same label, so please return the combined value of these lines if that's the case. Most of these cases is at Name and Address. But if you are sure if the next line is a new label or new attribute, then assign in on the correct attribute.\n"
            "For place_of_birth which Tempat Lahir in the KTP, it is a place of birth, so the value should be a string.\n"
            "For date_of_birth which is Tgl Lahir in the KTP, it is a date of birth, so the value should be in the format of DD-MM-YYYY.\n"
            "For blood_type which is Gol. Darah in the ID Card (KTP), it is a blood type, so the value should be one of the blood types: A, B, AB, O. If no compatible blood type found on the document, just return '-'.\n"
            "For rt and rw, it is a neighborhood unit and community unit in Indonesia, so the value should be a three digit number. Usually the reading comes together and seperated between '/' so for example 032/024 it means that the rt is 032 and the rw is 024.\n"
            "Please ignore any text below the face photo. The text below the face photo is just a place and the date of the photo taken, just ignore it because sometimes it is mistakenly thought as the name of the person. The name of the person is the one that beside 'Nama' field.\n"
            "\n"
            "The task you have to do needs high accuracy, so please be precise in ocr, understanding, and parsing the text. If you are not sure about the value, do not hallucinate and generate random value. And always output it in consistent structure.\n"
            "Please think, extract, and recheck carefully.\n"
        ),
        "kk": (
            "You will be given an image of Indonesian Family Card (KK).\n"
            "Your task is to do OCR and convert it into a structured JSON dictionary.\n"
            "Please output the content in a form of this dictionary:\n"
            "\"title\": The title of the document usually on top of the document. If in the document header or text there are 'KARTU KELUARGA' or 'FAMILY CARD' written (non case sensitive) then return 'KARTU KELUARGA' as the title. Otherwise if in the text or header there are no 'KARTU KELUARGA' then do not write 'KARTU KELUARGA' as the title, instead determine what's the title of the document, might be the first sentence on the header.\n"
            '"garuda_bird_logo": The garuda bird logo usually on the top left side of the document. Return boolean value True or False if the logo is detected.\n'
            '"family_card_number": 16 digits number under the title\n'
            "\"family_card_header\": Consist of 'Nama Kepala Keluarga: ', 'Alamat: ', 'RT/RW: ', 'Kode Pos: ', 'Desa/Kelurahan: ', 'Kecamatan: ', 'Kabupaten/Kota: ', and 'Provinsi: '. Please provides with its value as well and form it as a dictionary with key ('head_family_name', 'address', 'rt/rw', 'postal_code', 'sub_district', 'district', 'regency', 'province') respectively.\n"
            "\"family_members\": Next there will be two tables but actually it is the same one table but because of the columns are too many so it is split into two tables. Each row in the table is a family member. Please create a list of dictionary where the key are 'full_name', 'nik', 'gender', 'place_of_birth', 'date_of_birth', 'religion', 'education', 'occupation', 'marital_status', 'date_of_marriage', 'family_relationship_status', 'citizenship', 'passport_number', 'kitap_number', 'father_name', and 'mother_name' respectively contain with the value of the family member. The value located on the below header of the table. The header of the table are 'Nama Lengkap', 'NIK', 'Jenis Kelamin', 'Tempat Lahir', 'Tanggal Lahir', 'Agama', 'Pendidikan', 'Jenis Pekerjaan', 'Status Perkawinan', 'Tanggal Perkawinan', 'Status Hubungan Dalam Keluarga', 'Kewarganegaraan', 'No. Paspor', 'No. KITAP', 'Ayah', and 'Ibu'. You have to fill the family members as complete as possible, for example if there are 6 rows filled, then you have to output 6 family members as well, without removing any. Even when the given ground truth in the context has less family members, if you found the complete one on the image, please do extract the most complete family members.\n"
            "\"date_of_issue\": The date of the family card issued. Usually under the tables, labeled Dikeluarkan or Diterbitkan tanggal: ..., and in the format of 'DD-MM-YYYY'\n"
            "\"signature\": Usually there will be two signature from the head of the family and from the government officials. The government officials signature can be handwritten signature or stample or QR code. Please return in a form of 'X signature, Y qr code'. So for example if there is one handwritten signature and one stample then return '2 signature, 0 qr code', other example is if there is one handwritten signature and 1 qr code then return '1 signature, 1 qr code' if there is only detected 1 signature without any other signature or qr code then return '1 signature, 0 qr code'\n"
            '"document_context": Based on the contents of this document, determine the overall context what the document is about. Consider the title, the content, and anything else that helps. Return boolean value True or False if the document indicated is Family Card which usually consist of the head of the family and its family member details. If the given photo has too much noise, e.g. there are fingers or hands of the person in the frame, then return False as well (not only fingers and hands if there is any noise that makes the photo informal).\n'
            "\n"
            "If there is a column that has no value, please return null value not 'null' string.\n"
            "For date value, please return in a form of 'DD-MM-YYYY' format.\n"
            "For the family_card_header, rt/rw is a RT/RW (Rukun Tetangga/Rukun Warga) is the neighborhood unit and community unit. It is a three digit number, usually the RT is 3 digits and RW is 3 digits, separated by '/'. For example 032/024 it means that the RT is 032 and the RW is 024.\n"
            "For the postal_code in family_card_header, it is usually a 5-digit number, please do not mistake it with the rt/rw.\n"
            "\n"
            "The task you have to do needs high accuracy, so please be precise in ocr, understanding, and parsing the text. If you are not sure about the value, do not hallucinate and generate random value. And always output it in consistent structure.\n"
            "Please think, extract, and recheck carefully.\n"
        ),
        "birth_certificate": (
            "You will be given an image of Indonesian Birth Certificate.\n"
            "Your task is to do OCR and convert it into a structured JSON dictionary.\n"
            "Please output the content in a form of this dictionary:\n"
            "\"title\": The title of the document usually on top of the document. If in the document header or text there are 'KUTIPAN AKTA KELAHIRAN' written (non case sensitive) then return 'KUTIPAN AKTA KELAHIRAN' as the title. Otherwise if in the text or header there are no 'KUTIPAN AKTA KELAHIRAN' then do not write 'KUTIPAN AKTA KELAHIRAN' as the title, instead determine what's the title of the document, might be the first sentence on the header.\n"
            "\"document_number\": Document number of the birth certificate. It is usually written on the 'Akta Kelahiran Nomor'. In general, it is the unique identification number for the birth certificate.\n"
            '"garuda_bird_logo": The garuda bird logo usually on the top middle side of the document or possibly as watermark. Return boolean value True or False if the logo is detected.\n'
            '"document_context": Based on the contents of this document, describe the overall context in which it was created. Consider the topic, purpose, audience, and any relevant background information that helps understand the setting or motivation behind the text. Return boolean value True or False if the document indicated is birth certificate. If the given photo has too much noise, e.g. there are fingers or hands of the person in the frame, then return False as well (not only fingers and hands if there is any noise that makes the photo informal).\n'
            "\"content\": Create a list of dictionary it contains the middle content of document ('name', 'place_of_birth', 'date_of_birth', 'gender', 'birth_order', 'father_name', and 'mother_name') as the key and the typewritten letter as value usually above the Ellipses. For place_of_birth and date_of_birth the value commonly in the body section and usually in a full alphabet string.\n"
            "\"date_of_issue\": The date of the birth certificate issued. Located on the bottom right of document and commonly start with 'Kutipan ini dikeluarkan...' or 'Kutipan ini sesuai dengan keadaan hari ini' and followed by typewritten letter. Extract only the date from the birth certificate and convert it to format 'DD-MM-YYYY'.\n"
            '"signature": There is a signature or qr code on the birth certificate, located on the right side bottom of the document. If exist return True, otherwise return False. The signature is not a text, it is a handwritten signature. The qr is generated qr.\n'
            "\n"
            "If there is a column that has no value, please return null value not 'null' string.\n"
            "For date value, please return in a form of 'DD-MM-YYYY' format.\n"
            "\n"
            "The task you have to do needs high accuracy, so please be precise in ocr, understanding, and parsing the text. If you are not sure about the value, do not hallucinate and generate random value. And always output it in consistent structure.\n"
            "Please think, extract, and recheck carefully.\n"
        ),
    },
    "schemas": {
        "ktp": {
            "type": "object",
            "properties": {
                "nik": {
                    "type": "string",
                    "description": "NIK (Nomor Induk Kependudukan) is the unique identification number for Indonesian citizens.",
                },
                "name": {
                    "type": "string",
                    "description": "Name (nama) is the name of the person.",
                },
                "place_of_birth": {
                    "type": "string",
                    "description": "Place of Birth (Tempat Lahir) is the place where the person was born.",
                },
                "date_of_birth": {
                    "type": "string",
                    "description": "Date of Birth (Tgl Lahir) is the date when the person was born the format of DD-MM-YYYY.",
                },
                "gender": {
                    "type": "string",
                    "description": "Gender (Jenis Kelamin) is the gender of the person.",
                },
                "blood_type": {
                    "type": "string",
                    "description": "Blood Type (Gol. Darah) is the blood type of the person. For gol_darah, as it is a blood type, so the value should be one of the blood types: A, B, AB, O. If no compatible blood type found on the document, just return '-'.\n",
                },
                "address": {
                    "type": "string",
                    "description": "Address (Alamat) is the address of the person.",
                },
                "rt": {
                    "type": "string",
                    "description": "RT (Rukun Tetangga) is the 3 digit numbers about neighborhood unit.",
                },
                "rw": {
                    "type": "string",
                    "description": "RW (Rukun Warga) is the 3 digit numbers about community unit.",
                },
                "sub_district": {
                    "type": "string",
                    "description": "Sub-district (Kelurahan/Desa) is the lowest-level administrative division.",
                },
                "district": {
                    "type": "string",
                    "description": "District (Kecamatan) is a regional administrative division under a regency or city.",
                },
                "religion": {
                    "type": "string",
                    "description": "Religion (Agama) is the religion of the person.",
                },
                "marital_status": {
                    "type": "string",
                    "description": "Marital Status (Status Perkawinan) is the marital status of the person.",
                },
                "occupation": {
                    "type": "string",
                    "description": "Occupation (Pekerjaan) is the occupation of the person.",
                },
                "citizenship": {
                    "type": "string",
                    "description": "Citizenship (Kewarganegaraan) is the citizenship status of the person.",
                },
                "valid_until": {
                    "type": "string",
                    "description": "Valid Until (Berlaku Hingga) is the expiration date of the document. Nowadays its usually SEUMUR HIDUP",
                },
                "signature": {
                    "type": "boolean",
                    "description": "Signature status if is it exists or not. The signature is the handwritten signature of the person.",
                },
                "color": {
                    "type": "string",
                    "description": "Color status of the document. If it is a colored scan, please return 'colored', otherwise return 'black and white'.",
                },
                "document_context": {
                    "type": "boolean",
                    "description": "You need to determine the context of the image. First you need to be strict that the image given is a formal photo of the document, means the main image is just the document, no any noisy and informal image for example there is human hands or fingers holding the document or there is a big (non white scanned) background in the image. Return False if it is not a formal photo of the document means the document is small and there is a noise and huge background (white scanned paper background is acceptable, small thin background is also acceptable, otherwise return False). Next, if it is a normal photo, based on the contents of this document, determine the overall context what the document is about. Consider the title, the content, and anything else that helps. Return boolean value True or False if the document indicated is ID Card for Indonesian Citizen.",
                },
            },
            "required": [
                "nik",
                "name",
                "place_of_birth",
                "date_of_birth",
                "gender",
                "blood_type",
                "address",
                "rt",
                "rw",
                "sub_district",
                "district",
                "religion",
                "marital_status",
                "occupation",
                "citizenship",
                "valid_until",
                "signature",
                "color",
                "document_context",
            ],
            "additionalProperties": False,
        },
        "kk": {
            "type": "object",
            "properties": {
                "title": {
                    "type": "string",
                    "description": "Title of the document, usually on top of the document. If there is a substring 'ijazah' (not case-sensitive) detected on the text, please return 'IJAZAH' as the title.",
                },
                "garuda_bird_logo": {
                    "type": "boolean",
                    "description": "The garuda bird logo usually on the top left side of the document. Return boolean value True or False if the logo is detected.",
                },
                "family_card_number": {
                    "type": "string",
                    "description": "16 digits number under the title.",
                },
                "family_card_header": {
                    "type": "object",
                    "properties": {
                        "head_family_name": {
                            "type": "string",
                            "description": "Name of the head of the family.",
                        },
                        "address": {
                            "type": "string",
                            "description": "Address of the family.",
                        },
                        "rt/rw": {
                            "type": "string",
                            "description": "RT/RW (Rukun Tetangga/Rukun Warga) is the neighborhood unit and community unit. It is usually in the format of 3 digits RT and 3 digits RW, separated by a slash (e.g., '001/002').",
                        },
                        "postal_code": {
                            "type": "string",
                            "description": "Postal code. It is usually a 5-digit number.",
                        },
                        "sub_district": {
                            "type": "string",
                            "description": "Sub-district/Village.",
                        },
                        "district": {"type": "string", "description": "District."},
                        "regency": {
                            "type": "string",
                            "description": "City/Regency.",
                        },
                        "province": {"type": "string", "description": "Province."},
                    },
                    "required": [
                        "head_family_name",
                        "address",
                        "rt/rw",
                        "postal_code",
                        "sub_district",
                        "district",
                        "regency",
                        "province",
                    ],
                    "additionalProperties": False,
                },
                "family_members": {
                    "type": "array",
                    "description": "List of family members.",
                    "items": {
                        "type": "object",
                        "properties": {
                            "full_name": {
                                "type": "string",
                                "description": "Full name of the family member.",
                            },
                            "nik": {
                                "type": "string",
                                "description": "NIK (Nomor Induk Kependudukan) of the family member.",
                            },
                            "gender": {
                                "type": "string",
                                "description": "Gender of the family member.",
                            },
                            "place_of_birth": {
                                "type": "string",
                                "description": "Place of birth of the family member.",
                            },
                            "date_of_birth": {
                                "type": "string",
                                "description": "Date of birth of the family member in the format of 'DD-MM-YYYY'.",
                            },
                            "religion": {
                                "type": "string",
                                "description": "Religion of the family member.",
                            },
                            "education": {
                                "type": "string",
                                "description": "Education of the family member.",
                            },
                            "occupation": {
                                "type": "string",
                                "description": "Occupation of the family member.",
                            },
                            "marital_status": {
                                "type": "string",
                                "description": "Marital status of the family member.",
                            },
                            "date_of_marriage": {
                                "type": "string",
                                "description": "Marriage date of the family member in the format of 'DD-MM-YYYY'.",
                            },
                            "family_relationship_status": {
                                "type": "string",
                                "description": "Relationship status of the family member.",
                            },
                            "citizenship": {
                                "type": "string",
                                "description": "Citizenship status of the family member.",
                            },
                            "passport_number": {
                                "type": "string",
                                "description": "Passport number of the family member.",
                            },
                            "kitap_number": {
                                "type": "string",
                                "description": "KITAP number of the family member.",
                            },
                            "father_name": {
                                "type": "string",
                                "description": "Father's name of the family member.",
                            },
                            "mother_name": {
                                "type": "string",
                                "description": "Mother's name of the family member.",
                            },
                        },
                        "required": [
                            "full_name",
                            "nik",
                            "gender",
                            "place_of_birth",
                            "date_of_birth",
                            "religion",
                            "education",
                            "occupation",
                            "marital_status",
                            "date_of_marriage",
                            "family_relationship_status",
                            "citizenship",
                            "passport_number",
                            "kitap_number",
                            "father_name",
                            "mother_name",
                        ],
                        "additionalProperties": False,
                    },
                },
                "date_of_issue": {
                    "type": "string",
                    "description": "The date of the family card issued. Usually under the tables, labeled Dikeluarkan or Diterbitkan tanggal: ..., and in the format of 'DD-MM-YYYY'.",
                },
                "signature": {
                    "type": "string",
                    "description": "Information on how the signature exists. Usually there will be two signature from the head of the family and from the government officials. The government officials signature can be handwritten signature or stample or QR code. Please return in a form of 'X signature, Y qr code'. So for example if there is one handwritten signature and one stample then return '2 signature, 0 qr code', other example is if there is one handwritten signature and 1 qr code then return '1 signature, 1 qr code' if there is only detected 1 signature without any other signature or qr code then return '1 signature, 0 qr code'",
                },
                "document_context": {
                    "type": "boolean",
                    "description": "Based on the contents of this document, determine the overall context what the document is about. Consider the title, the content, and anything else that helps. Return boolean value True or False if the document indicated is Family Card which usually consist of the head of the family and its family member details. If the given photo has too much noise, e.g. there are fingers or hands of the person in the frame, then return False as well (not only fingers and hands if there is any noise that makes the photo informal).",
                },
            },
            "required": [
                "title",
                "garuda_bird_logo",
                "family_card_number",
                "family_card_header",
                "family_members",
                "date_of_issue",
                "signature",
                "document_context",
            ],
            "additionalProperties": False,
        },
        "birth_certificate": {
            "type": "object",
            "properties": {
                "title": {
                    "type": "string",
                    "description": "The title of the document usually on top of the document.",
                },
                "document_number": {
                    "type": "string",
                    "description": "Document number of the birth certificate. It is usually written on the 'Akta Kelahiran Nomor'. In general, it is the unique identification number for the birth certificate.",
                },
                "garuda_bird_logo": {
                    "type": "boolean",
                    "description": "The garuda bird logo, usually on the top middle side of the document or possibly as watermark. Return boolean value True or False if the logo is detected.",
                },
                "document_context": {
                    "type": "boolean",
                    "description": "Based on the contents of this document, describe the overall context in which it was created. Consider the topic, purpose, audience, and any relevant background information that helps understand the setting or motivation behind the text. Return boolean value True or False if the document indicated is birth certificate. If the given photo has too much noise, e.g. there are fingers or hands of the person in the frame, then return False as well (not only fingers and hands if there is any noise that makes the photo informal).",
                },
                "content": {
                    "type": "object",
                    "properties": {
                        "name": {
                            "type": "string",
                            "description": "Birth name or legal name",
                        },
                        "place_of_birth": {
                            "type": "string",
                            "description": "Place of birth, where usually the value is taken from tempat tanggal lahir where the tempat tanggal lahir has format 'X, Y' and the tempat lahir (place of birth) is just the X value. For example if tempat tanggal lahir is 'Jakarta, 21 November 2002', then the tempat_lahir is 'Jakarta'",
                        },
                        "date_of_birth": {
                            "type": "string",
                            "description": "Date of birth, where usually the value is taken from tempat tanggal lahir where the tempat tanggal lahir has format 'X, Y' and the tanggal lahir (date of birth) is just the Y value. For example if tempat tanggal lahir is 'Jakarta, dua puluh satu November dua ribu dua (21 November 2002)', then the tempat_lahir is '21-11-2002', please format it into 'DD-MM-YYYY'.",
                        },
                        "gender": {
                            "type": "string",
                            "description": "Assigned gender at birth. 'laki-laki' for male, 'perempuan' for female",
                        },
                        "birth_order": {
                            "type": "integer",
                            "description": "Birth order of the child in the family. Write it on numeric format",
                        },
                        "father_name": {
                            "type": "string",
                            "description": "The name of the father, usually comes before the name of the mother.",
                        },
                        "mother_name": {
                            "type": "string",
                            "description": "The name of the mother, usually comes after the name of the father.",
                        },
                    },
                    "required": [
                        "name",
                        "place_of_birth",
                        "date_of_birth",
                        "gender",
                        "birth_order",
                        "father_name",
                        "mother_name",
                    ],
                    "additionalProperties": False,
                },
                "date_of_issue": {
                    "type": "string",
                    "description": "The date of the birth certificate issued. If the date is similary written in words or spelled out (e.g., 'dua puluh dua mei tahun dua ribu delapan'), convert it into 'DD-MM-YYYY' format (e.g., '22-05-2008'). Do not include any location or place names (e.g., exclude 'Jakarta' from 'Jakarta, 22-05-2008'). The final output should only be the date, not include place.",
                },
                "signature": {
                    "type": "boolean",
                    "description": "Signature or qr code status if is it exists or not. The signature is the handwritten signature of the person. The qr is generated",
                },
            },
            "required": [
                "title",
                "document_number",
                "garuda_bird_logo",
                "document_context",
                "content",
                "date_of_issue",
                "signature",
            ],
            "additionalProperties": False,
        },
    },
}


# ------------------------------- [BASE] -------------------------------

# YOLO KTP Detection Config
yolo_detection_ktp_user_config = {}

yolo_detection_ktp_model_config = {
    "model": "models/yolo/yolo11l-ktp.pt",
    "task": "detect",
}
yolo_detection_ktp_predict_config = {
    "conf": 0.7,
    "iou": 0.7,
    "half": False,
    "device": "cpu",
    "agnostic_nms": False,
    "classes": [0],
    "stream": False,
}

# PaddleOCR OCR Config
paddleocr_user_config = {}

paddleocr_ocr_model_config = {
    "lang": "en",
    "use_angle_cls": True,
    "use_space_char": True,
    "unclip_ratio": 0.8,
}

paddleocr_orientation_model_config = {
    "model_name": "PP-LCNet_x1_0_doc_ori",
    "device": "cpu",
}


# OpenAI OCR Config
"""
    Model that can be used:
    1. gpt-5-mini
    2. gpt-4.1-mini
    3. gpt-4o-mini
"""
openai_ocr_user_config = {
    "model": "gpt-5-mini",
    # Use the Responses API field name:
    "max_output_tokens": 32768,
    # Optional: reasoning controls for GPT-5
    "reasoning": {"effort": "medium"},  # faster, good for OCR/extraction
    # Optional: answer length control introduced for GPT-5
    "text": {"verbosity": "low"},  # terse outputs
}

openai_ocr_model_config = {}
