
import subprocess
import os
import re
from datetime import datetime
import pytz
import json


EXIFTOOL_PATH = 'F:\\Dati\\Portable\\exiftool-13.54_64\\exiftool.exe'


def get_timezone_offset(date_str, time_str):
    """Calcola l'offset (+01:00 o +02:00) per l'Italia in base alla data del file"""
    naive_dt = datetime.strptime(f"{date_str}_{time_str}", "%Y:%m:%d_%H:%M:%S")
    italy_tz = pytz.timezone("Europe/Rome")
    localized_dt = italy_tz.localize(naive_dt)
    return localized_dt.strftime('%z')[:3] + ":" + localized_dt.strftime('%z')[3:]


def set_image_timezone(file_path, tags_data, missing_tags):
    """Imposta il fuso orario su foto che ne sono prive"""

    filename = os.path.basename(file_path)
    abs_path = os.path.abspath(file_path)

    date_time_split = tags_data['ExifIFD:DateTimeOriginal'].split(" ")
    
    # 1. Estrazione data dal nome file (YYYYMMDD_HHMMSS)
    #match = re.search(r'(\d{8})_(\d{6})', filename)
    #if not match:
    #    print(f"   ! Impossibile ricavare la data dal nome file: {filename}")
    #    return

    date_part, time_part = date_time_split[0], date_time_split[1]
    offset = get_timezone_offset(date_part, time_part)
    
    # Formato standard EXIF: YYYY:MM:DD HH:MM:SS
    if ':' in date_part:
        base_date = f"{date_part[:4]}:{date_part[5:7]}:{date_part[8:10]} {time_part[:2]}:{time_part[3:5]}:{time_part[6:8]}"
        print(date_part, time_part, base_date)
    else:
        base_date = f"{date_part[:4]}:{date_part[4:6]}:{date_part[6:8]} {time_part[:2]}:{time_part[2:4]}:{time_part[4:6]}"
    # Formato con Offset: YYYY:MM:DD HH:MM:SS+HH:MM
    full_date_with_tz = f"{base_date}{offset}"

    #print(f"   - Impostazione fuso {offset} per: {filename}")
    tags_to_set = []
    for t in missing_tags:
        match t:
            case 'ExifIFD:OffsetTimeOriginal':
                tags_to_set.append(f"ExifIFD:OffsetTimeOriginal={offset}")
            case 'ExifIFD:OffsetTimeDigitized':
                tags_to_set.append(f"ExifIFD:OffsetTimeDigitized={offset}")
            case 'ExifIFD:OffsetTime':
                tags_to_set.append(f"ExifIFD:OffsetTime={offset}")
            case 'XMP-photoshop:DateCreated':
                 tags_to_set.append(f"XMP-photoshop:DateCreated={full_date_with_tz}")
            case 'XMP-xmp:CreateDate':
                 tags_to_set.append(f"XMP-xmp:CreateDate={full_date_with_tz}")
            case 'XMP-xmp:ModifyDate':
                tags_to_set.append(f"XMP-xmp:ModifyDate={full_date_with_tz}")
        

    # 2. Comando ExifTool per coprire tutti i tag critici
    cmd = [
        EXIFTOOL_PATH,
        '-overwrite_original',
        *[f'-{tag}' for tag in tags_to_set],
        abs_path
    ]

    try:
        # Rimuovi shell=True che non è necessario e può causare problemi
        result = subprocess.run(cmd, capture_output=True, text=True, check=True)
        print(f"Impostati: {tags_to_set}")
    except subprocess.CalledProcessError as e:
        print(f"ERRORE nell'esecuzione di exiftool:")
        print(f"  Codice di uscita: {e.returncode}")
        print(f"  Stdout: {e.stdout}")
        print(f"  Stderr: {e.stderr}")
        print(f"  Comando: {' '.join(cmd)}")
        raise  # Rilancia l'eccezione per gestirla nel chiamante



def check_gps_and_print_dates(path_to_chek, file_path):
    tgt_tags = [
        'ExifIFD:DateTimeOriginal',  
        'ExifIFD:OffsetTimeOriginal',
        'ExifIFD:OffsetTimeDigitized',
        'ExifIFD:OffsetTime',
        'XMP-photoshop:DateCreated',
        'XMP-xmp:CreateDate',
        'XMP-xmp:ModifyDate'
    ]

    # Comando per estrarre solo i tag necessari
    # -G1 mostra il gruppo di appartenenza del tag (es. [ExifIFD] o [Composite])
    cmd = [
        EXIFTOOL_PATH, 
        '-j',                      # Restituisce solo il valore, senza etichette extra
        '-G1',
        *[f'-{tag}' for tag in tgt_tags],
        os.path.abspath(os.path.join(path_to_chek, file_path))
    ]
    
    result = subprocess.run(cmd, capture_output=True, text=True, check=True)
    data = json.loads(result.stdout)[0]

    missing_tags = []
    
    for t in tgt_tags:
        if t in data:
            if data['ExifIFD:DateTimeOriginal'] != data[t][:19] and t in ['XMP-photoshop:DateCreated', 'XMP-xmp:CreateDate', 'XMP-xmp:ModifyDate']:
               print(f"{t}: {data[t]} != {data['ExifIFD:DateTimeOriginal']} {data[t][:19]:}") 
               missing_tags.append(t)
            else:
                print(f"{t}: {data[t]}")
        else:
            missing_tags.append(t)
            print(f"{t}: TO UPDATE")

    return (data, missing_tags)


path_to_chek = "P:\\WIP\\Rullino\\2026\\2026 11 25 - 28 - Tirana"

i = 0
err = 0
upd = 0
no_change = 0
list_err = []
for filename in os.listdir(path_to_chek):
    if not filename.lower().endswith('.jpg'):
        continue

    i += 1
    print(f"--- {i} | {filename} ---")

    (tags_data, missing_tags) = check_gps_and_print_dates(path_to_chek, filename)

    print(f"Tag mancanti: {missing_tags}")
    if len(missing_tags) == 0:
        no_change += 1
        continue

    if 'ExifIFD:DateTimeOriginal' in missing_tags:
        print(f"Impossibile aggiornare manca 'ExifIFD:DateTimeOriginal'")
        list_err.append(filename)
        err += 1
        continue

    upd += 1
    set_image_timezone(os.path.join(path_to_chek, filename), tags_data, missing_tags)

    print(f"-------------------------")
 



print(f"Aggiornati: {upd}")
print(f"Non modificati: {no_change}")
print(f"Errori: {err} - {list_err}")