
# Document-OCR-LLM-BASED

Document OCR for Indonesia Family Card (KK)





## Installation

Required:
- UV
- Python 3.10 (tested)

Clone and Sync packages

```bash
git clone https://github.com/erwinyo/Document-OCR-LLM-Based
```

```bash
cd Document-OCR-LLM-Based
uv sync
```
    
Specify .env file 
- Rename .env.example to .env
- Fill the empty fields
```text
OPENAI_API_KEY=""

DOCUMENTINTELLIGENCE_ENDPOINT=""
DOCUMENTINTELLIGENCE_API_KEY=""
```

Run the program

```python
uv run python 

```
## Response

**FAMILY CARD (KK)**

```json
{
  "ocr_id": "5075b5df-6dcd-453a-a15d-d35a93ec1eb9",
  "metadata": {
    "rotation": 0
  },
  "message": {
    "status": "valid",
    "errors": [],
    "reason_message": [],
    "reason_message_short": "Document detected is valid."
  },
  "validation": {
    "title": "KARTU KELUARGA",
    "document_context": true
  },
  "ocr_result": {
    "title": "KARTU KELUARGA",
    "family_card_number": "xxxxxxxxxxxxxxxxx",
    "family_card_header": {
      "head_family_name": "SALMON MANGALIK",
      "address": "AA' BATU",
      "rt/rw": "/-",
      "postal_code": "0",
      "sub_district": "RANTE DADA",
      "district": "MENGKENDEK",
      "regency": "TANA TORAJA",
      "province": "SULAWESI SELATAN",
      "garuda_bird_logo": true,
      "signature": "2 signature, 0 qr code"
    },
    "family_members": [
      {
        "full_name": "SALMON MANGALIK",
        "nik": "xxxxxxxxxxxxxxxxx",
        "gender": "LAKI-LAKI",
        "place_of_birth": "TANA TORAJA",
        "date_of_birth": "xx-xx-xxxx",
        "religion": "KRISTEN",
        "education": "SLTR/SEDERAJAT",
        "occupation": "PETANIMPEKEBUN",
        "marital_status": "KAWIN TERCATAT",
        "date_of_marriage": "xx-xx-xxxx",
        "family_relationship_status": "KEPALA KELUARGA",
        "citizenship": "WNI",
        "passport_number": null,
        "kitap_number": null,
        "father_name": "DAVIT TUKAN",
        "mother_name": "YUSTINA DUMA' "
      },
      {
        "full_name": "TUTU ANDARYANI",
        "nik": "xxxxxxxxxxxxxxxxx",
        "gender": "PEREMPUAN",
        "place_of_birth": "PALOPO",
        "date_of_birth": "xx-xx-xxxx",
        "religion": "KRISTEN",
        "education": "SLTP/BEDERAJAT",
        "occupation": "MENGURUS RUMAH TANGGA",
        "marital_status": "KAWIN TERCATAT",
        "date_of_marriage": "xx-xx-xxxx",
        "family_relationship_status": "ISTRI",
        "citizenship": "WNI",
        "passport_number": null,
        "kitap_number": null,
        "father_name": "AMBO UNGA",
        "mother_name": "WINARNI"
      },
      {
        "full_name": "WANDA ASTUTI",
        "nik": "xxxxxxxxxxxxxxxxx",
        "gender": "PEREMPUAN",
        "place_of_birth": "TANA TORAJA",
        "date_of_birth": "xx-xx-xxxx",
        "religion": "KRISTEN",
        "education": "BELUM SLTP/BEDERAJAT",
        "occupation": "PELAJAR/MAHASISWA",
        "marital_status": "BELUM KAWIN",
        "date_of_marriage": null,
        "family_relationship_status": "ANAK",
        "citizenship": "WNI",
        "passport_number": null,
        "kitap_number": null,
        "father_name": "SALMON MANGALIK",
        "mother_name": "TUTU ANDARYANI"
      },
      {
        "full_name": "LEON PRAMONO MANGALIK",
        "nik": "xxxxxxxxxxxxxxxxx",
        "gender": "LAKI-LAKI",
        "place_of_birth": "TANA TORAJA",
        "date_of_birth": "xx-xx-xxxx",
        "religion": "KRISTEN",
        "education": "TIDAK/BLM SEKOLAH",
        "occupation": "BELUM/TIDAK BEKERJA",
        "marital_status": "BELUM KAWIN",
        "date_of_marriage": null,
        "family_relationship_status": "ANAK",
        "citizenship": "WNI",
        "passport_number": null,
        "kitap_number": null,
        "father_name": "SALMON MANGALIK",
        "mother_name": "TUTU ANDARYANI"
      },
      {
        "full_name": "SOVIA TRIYANI",
        "nik": "xxxxxxxxxxxxxxxxx",
        "gender": "PEREMPUAN",
        "place_of_birth": "TANA TORAJA",
        "date_of_birth": "xx-xx-xxxx",
        "religion": "KRISTEN",
        "education": "TIDAK/BLM SEKOLAH",
        "occupation": "BELUM/TIDAK BEKERJA",
        "marital_status": "BELUM KAWIN",
        "date_of_marriage": null,
        "family_relationship_status": "ANAK",
        "citizenship": "WNI",
        "passport_number": null,
        "kitap_number": null,
        "father_name": "SALMON MANGALIK",
        "mother_name": "TUTU ANDARYANI"
      },
      {
        "full_name": "ARLAN OKTAVINO",
        "nik": "xxxxxxxxxxxxxxxxx",
        "gender": "LAKI-LAKI",
        "place_of_birth": "TANA TORAJA",
        "date_of_birth": "xx-xx-xxxx",
        "religion": "KRISTEN",
        "education": "TIDAK/BLM SEKOLAH",
        "occupation": "TIDAK",
        "marital_status": "BELUM KAWIN",
        "date_of_marriage": null,
        "family_relationship_status": "ANAK",
        "citizenship": "WNI",
        "passport_number": null,
        "kitap_number": null,
        "father_name": "SALMON MANGALIK",
        "mother_name": "TUTU ANDARYANI"
      }
    ],
    "date_of_issue": "xx-xx-xxxx",
    "file_clear": true
  }
}
```

